"""Janela do atualizador: o que há de novo e um botão para instalar tudo."""

import json
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from . import sistema  # noqa: E402
from .acoes import DIRETORIO  # noqa: E402
from .janela import Janela, moldura  # noqa: E402

ATUALIZAR = str(DIRETORIO.parent / "atualizar")


def ler_atualizacoes() -> dict[str, list]:
    try:
        return json.loads(sistema.ATUALIZACOES.read_text())["grupos"]
    except FileNotFoundError:
        return {}


class PaginaAtualizacoes(Adw.NavigationPage):
    def __init__(self, janela: Janela):
        super().__init__(title="Atualizações")
        self.janela = janela
        # Ao abrir e ao voltar de uma atualização
        self.connect("showing", lambda _pagina: self._montar())
        # A verificação diária pode terminar com a janela aberta
        arquivo = Gio.File.new_for_path(str(sistema.ATUALIZACOES))
        self.monitor = arquivo.monitor_file(Gio.FileMonitorFlags.NONE)
        self.monitor.connect("changed", lambda *_: self._montar())

    def _montar(self) -> None:
        grupos = ler_atualizacoes()
        icone = "system-software-update"
        if sistema.e_live():
            titulo = "Disponível depois de instalar"
            texto = "Na sessão do pendrive, as atualizações se perderiam ao desligar."
        elif grupos:
            titulo = "Há novidades para o seu computador"
            texto = "Pode continuar usando enquanto o Curumim atualiza."
        else:
            icone = "curumim-pronto"
            titulo = "Seu computador está atualizado"
            texto = "O Curumim procura atualizações todos os dias e avisa na barra."

        caixa = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=20,
            margin_bottom=32,
            margin_start=16,
            margin_end=16,
        )
        caixa.append(Gtk.Image(icon_name=icone, pixel_size=88))
        for item, classe in ((titulo, "title-1"), (texto, "dim-label")):
            caixa.append(
                Gtk.Label(
                    label=item, css_classes=[classe], wrap=True, justify=Gtk.Justification.CENTER
                )
            )
        if not sistema.e_live():
            botao = Gtk.Button(
                label="Atualizar agora" if grupos else "Procurar agora",
                halign=Gtk.Align.CENTER,
                margin_top=8,
                margin_bottom=8,
                css_classes=["pill", "suggested-action"] if grupos else ["pill"],
            )
            botao.connect("clicked", self._ao_clicar)
            caixa.append(botao)
            if grupos:
                caixa.append(self._lista(grupos))
        self.set_child(
            moldura(
                Gtk.ScrolledWindow(
                    hscrollbar_policy=Gtk.PolicyType.NEVER,
                    child=Adw.Clamp(maximum_size=560, child=caixa),
                )
            )
        )

    def _lista(self, grupos: dict[str, list]) -> Adw.PreferencesGroup:
        lista = Adw.PreferencesGroup()
        for grupo, itens in grupos.items():
            quantos = f"{len(itens)} itens" if len(itens) > 1 else "1 item"
            linha = Adw.ExpanderRow(title=grupo, subtitle=quantos)
            for nome, atual, nova in itens:
                versoes = f"{atual} → {nova}" if atual else nova
                linha.add_row(
                    Adw.ActionRow(
                        title=GLib.markup_escape_text(nome),
                        subtitle=GLib.markup_escape_text(versoes),
                    )
                )
            lista.add(linha)
        return lista

    def _ao_clicar(self, _botao: Gtk.Button) -> None:
        self.janela.executar("Atualização", "system-software-update", ATUALIZAR)


class Aplicativo(Adw.Application):
    def __init__(self):
        super().__init__(application_id="br.org.curumim.Atualizador")

    def do_activate(self):
        janela = self.props.active_window or Janela(self, "Atualizações", PaginaAtualizacoes)
        janela.present()


sys.exit(Aplicativo().run(sys.argv))
