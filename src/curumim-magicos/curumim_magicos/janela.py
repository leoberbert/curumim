"""Janela com a tela de progresso, também usada pelo atualizador, e a lista de ícones mágicos."""

from collections.abc import Callable

from gi.repository import Adw, Gio, GioUnix, GLib, Gtk

from . import inicio
from .acoes import DIRETORIO, Acao, carregar
from .sistema import REINICIO

EXECUTAR = str(DIRETORIO.parent / "executar")

# 126 e 127 vêm do pkexec; os demais, do script "executar"
MENSAGENS_ERRO = {
    126: "A senha não foi confirmada. Nada foi alterado.",
    # O lxpolkit também devolve este ao clicar em Cancelar
    127: "A senha não foi confirmada. Nada foi alterado.",
    10: "Não foi possível baixar. Verifique sua conexão com a internet e tente de novo.",
}
ERRO_PADRAO = "A instalação não terminou. Abra os detalhes abaixo para ver o motivo."


class Janela(Adw.ApplicationWindow):
    def __init__(
        self,
        aplicativo: Adw.Application,
        titulo: str,
        criar_pagina: Callable[["Janela"], Adw.NavigationPage],
    ):
        super().__init__(
            application=aplicativo,
            title=titulo,
            default_width=620,
            default_height=660,
        )
        self.navegacao = Adw.NavigationView()
        self.navegacao.add(criar_pagina(self))
        self.set_content(self.navegacao)
        self.trabalhando = False
        # Ligado ao terminar uma instalação que só vale depois de reiniciar
        self.falta_reiniciar = False
        self.connect("close-request", self._ao_fechar)

    def executar(self, titulo: str, icone: str, *comando: str, aviso: str | None = None) -> None:
        """Mostra o progresso de um comando que roda como administrador."""
        pagina = PaginaProgresso(self, titulo, icone, comando, aviso)
        self.navegacao.push(pagina)
        pagina.iniciar()

    def pedir_reinicio(self, ao_adiar=None) -> None:
        dialogo = Adw.AlertDialog(
            heading="Falta reiniciar o computador",
            body=texto_do_aviso(REINICIO.read_text()) + "\n\nSalve seus arquivos abertos antes.",
        )
        dialogo.add_response("depois", "Reiniciar depois")
        dialogo.add_response("agora", "Reiniciar agora")
        dialogo.set_response_appearance("agora", Adw.ResponseAppearance.SUGGESTED)
        dialogo.set_close_response("depois")

        def respondeu(_dialogo, resposta):
            if resposta == "agora":
                reiniciar()
            elif ao_adiar:
                ao_adiar()

        dialogo.connect("response", respondeu)
        dialogo.present(self)

    def _ao_fechar(self, _janela) -> bool:
        if self.falta_reiniciar:
            self.pedir_reinicio(ao_adiar=self.destroy)
            return True
        if not self.trabalhando:
            return False
        aviso = Adw.AlertDialog(
            heading="Instalação em andamento",
            body="Aguarde terminar para fechar a janela.",
        )
        aviso.add_response("ok", "Entendi")
        aviso.present(self)
        return True


def reiniciar() -> None:
    Gio.Subprocess.new(["systemctl", "reboot", "--no-wall"], Gio.SubprocessFlags.NONE)


def texto_do_aviso(aviso: str) -> str:
    return aviso.replace("\\n", "\n")


def moldura(conteudo: Gtk.Widget) -> Adw.ToolbarView:
    visao = Adw.ToolbarView()
    visao.add_top_bar(Adw.HeaderBar())
    visao.set_content(conteudo)
    return visao


class PaginaInicial(Adw.NavigationPage):
    def __init__(self, janela: Janela, boas_vindas: bool):
        super().__init__(title="Ícones Mágicos")
        self.janela = janela
        self.botoes: list[tuple[Acao, Gtk.Button]] = []

        caixa = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=12,
            margin_bottom=32,
            margin_start=16,
            margin_end=16,
        )
        caixa.append(Gtk.Image(icon_name="curumim", pixel_size=72))
        if boas_vindas:
            titulo = "Bem-vindo ao Curumim"
            texto = "Instale a loja para ter LibreOffice, jogos e muito mais."
        else:
            titulo = "O que vamos fazer hoje?"
            texto = "Escolha uma opção e deixe o resto com o Curumim."
        caixa.append(Gtk.Label(label=titulo, css_classes=["title-1"]))
        caixa.append(Gtk.Label(label=texto, css_classes=["dim-label"], margin_bottom=8))

        destaque = Adw.PreferencesGroup(title="Comece por aqui")
        outras = Adw.PreferencesGroup(title="Outras opções")
        for acao in carregar().values():
            if acao.disponivel():
                (destaque if acao.destaque else outras).add(self._linha(acao))
        caixa.append(destaque)
        caixa.append(outras)

        visao = moldura(
            Gtk.ScrolledWindow(
                hscrollbar_policy=Gtk.PolicyType.NEVER,
                child=Adw.Clamp(maximum_size=560, child=caixa),
            )
        )
        self.mostrar = Gtk.CheckButton(
            label="Mostrar ao iniciar",
            active=inicio.ativado(),
            halign=Gtk.Align.CENTER,
            margin_top=8,
            margin_bottom=8,
        )
        self.mostrar.connect("toggled", lambda caixa: inicio.ativar(caixa.get_active()))
        visao.add_bottom_bar(self.mostrar)
        self.set_child(visao)
        # Ao abrir e ao voltar de uma instalação
        self.connect("showing", lambda _pagina: self._atualizar())

    def _linha(self, acao: Acao) -> Adw.ActionRow:
        linha = Adw.ActionRow(title=acao.titulo, subtitle=acao.descricao)
        linha.add_prefix(
            Gtk.Image(icon_name=acao.icone, pixel_size=40, margin_top=10, margin_bottom=10)
        )
        botao = Gtk.Button(valign=Gtk.Align.CENTER)
        botao.connect("clicked", lambda botao: self._ao_clicar(acao, botao))
        linha.add_suffix(botao)
        linha.set_activatable_widget(botao)
        self.botoes.append((acao, botao))
        return linha

    def _ao_clicar(self, acao: Acao, botao: Gtk.Button) -> None:
        if acao.reiniciar and acao.instalada():
            self.janela.pedir_reinicio()
        elif acao.abrir and acao.instalada():
            contexto = botao.get_display().get_app_launch_context()
            GioUnix.DesktopAppInfo.new(acao.abrir).launch(None, contexto)
        else:
            self.janela.executar(acao.titulo, acao.icone, EXECUTAR, acao.id, aviso=acao.aviso)

    def _atualizar(self) -> None:
        for acao, botao in self.botoes:
            instalada = acao.instalada()
            falta_reiniciar = acao.reiniciar and REINICIO.exists()
            if not instalada:
                botao.set_label("Instalar")
            elif falta_reiniciar:
                botao.set_label("Reiniciar")
            else:
                botao.set_label("Abrir" if acao.abrir else "Pronto")
            botao.set_sensitive(not instalada or falta_reiniciar or acao.abrir is not None)
            botao.set_css_classes(["pill", "suggested-action"] if acao.destaque else ["pill"])
        # Sem efeito no live e depois da loja instalada: não oferece a escolha
        self.mostrar.set_visible(inicio.disponivel())


class PaginaProgresso(Adw.NavigationPage):
    def __init__(
        self, janela: Janela, titulo: str, icone: str, comando: tuple[str, ...], aviso: str | None
    ):
        super().__init__(title=titulo, can_pop=False)
        self.janela = janela
        self.comando = comando
        self.aviso = aviso
        self.reiniciar = False

        self.imagem = Gtk.Image(icon_name=icone, pixel_size=88)
        self.titulo = Gtk.Label(label="Preparando…", css_classes=["title-2"], wrap=True)
        self.detalhe = Gtk.Label(
            css_classes=["dim-label"],
            wrap=True,
            justify=Gtk.Justification.CENTER,
        )
        self.barra = Gtk.ProgressBar(margin_top=8)
        self.botao = Gtk.Button(
            label="Voltar",
            halign=Gtk.Align.CENTER,
            css_classes=["pill", "suggested-action"],
            visible=False,
        )
        self.botao.connect("clicked", self._ao_clicar)

        self.texto = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            monospace=True,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            top_margin=10,
            bottom_margin=10,
            left_margin=12,
            right_margin=12,
        )
        self.fim_do_log = self.texto.get_buffer().create_mark(
            None, self.texto.get_buffer().get_end_iter(), False
        )
        self.registro = Gtk.Expander(
            label="Mostrar detalhes",
            vexpand=True,
            child=Gtk.ScrolledWindow(
                child=self.texto, vexpand=True, css_classes=["card"], margin_top=8
            ),
        )

        caixa = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=20,
            margin_bottom=24,
            margin_start=16,
            margin_end=16,
        )
        for item in (
            self.imagem, self.titulo, self.detalhe, self.barra, self.botao, self.registro,
        ):
            caixa.append(item)
        self.set_child(moldura(Adw.Clamp(maximum_size=560, child=caixa)))

    def _ao_clicar(self, _botao: Gtk.Button) -> None:
        if self.janela.falta_reiniciar:
            reiniciar()
        else:
            self.janela.navegacao.pop()

    def iniciar(self) -> None:
        self.janela.trabalhando = True
        self.processo = Gio.Subprocess.new(
            ["pkexec", *self.comando],
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE,
        )
        self.resto = b""
        self._ler_bloco()

    # Não usa DataInputStream.read_line: no PyGObject, linha vazia e fim do
    # arquivo são indistinguíveis.
    def _ler_bloco(self) -> None:
        self.processo.get_stdout_pipe().read_bytes_async(
            # Abaixo do redesenho: um log intenso não congela a barra
            65536, GLib.PRIORITY_DEFAULT_IDLE, None, self._ao_ler
        )

    def _ao_ler(self, saida: Gio.InputStream, resultado: Gio.AsyncResult) -> None:
        bloco = saida.read_bytes_finish(resultado).get_data()
        if not bloco:
            if self.resto:
                self._interpretar(self.resto.decode("utf-8", "replace"))
            self.processo.wait_async(None, self._ao_terminar)
            return
        *linhas, self.resto = (self.resto + bloco).split(b"\n")
        for linha in linhas:
            self._interpretar(linha.decode("utf-8", "replace"))
        self._ler_bloco()

    def _interpretar(self, linha: str) -> None:
        if linha.startswith("@@etapa:"):
            self.titulo.set_label(linha.removeprefix("@@etapa:") + "…")
            self.detalhe.set_label("")
        elif linha.startswith("@@aviso:"):
            self.aviso = texto_do_aviso(linha.removeprefix("@@aviso:"))
        elif linha == "@@reiniciar":
            self.reiniciar = True
        elif linha.startswith("@@progresso:"):
            fracao, _, texto = linha.removeprefix("@@progresso:").partition(":")
            self.barra.set_fraction(float(fracao))
            self.detalhe.set_label(texto)
        else:
            registro = self.texto.get_buffer()
            registro.insert(registro.get_end_iter(), linha + "\n")
            self.texto.scroll_mark_onscreen(self.fim_do_log)

    def _ao_terminar(self, processo: Gio.Subprocess, resultado: Gio.AsyncResult) -> None:
        processo.wait_finish(resultado)
        self.janela.trabalhando = False
        codigo = processo.get_exit_status() if processo.get_if_exited() else -1
        self.janela.falta_reiniciar = codigo == 0 and self.reiniciar
        self.set_can_pop(not self.janela.falta_reiniciar)
        if self.janela.falta_reiniciar:
            self.botao.set_label("Reiniciar agora")
        self.botao.set_visible(True)
        if codigo == 0:
            self.imagem.set_from_icon_name("curumim-pronto")
            self.titulo.set_label("Prontinho!")
            self.detalhe.set_label(
                self.aviso or f"{self.get_title()}: concluído com sucesso."
            )
            self.barra.set_fraction(1.0)
        else:
            self.imagem.set_from_icon_name("dialog-warning")
            self.titulo.set_label("Não deu certo desta vez")
            self.detalhe.set_label(MENSAGENS_ERRO.get(codigo, ERRO_PADRAO))
            self.barra.set_visible(False)
