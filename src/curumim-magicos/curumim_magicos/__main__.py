import sys

from . import inicio

# Aberto pela sessão: sai antes de carregar o GTK se não houver o que mostrar
AO_INICIAR = inicio.OPCAO in sys.argv
if AO_INICIAR and not inicio.deve_abrir():
    sys.exit()

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from .janela import Janela, PaginaInicial  # noqa: E402


class Aplicativo(Adw.Application):
    def __init__(self):
        super().__init__(application_id="br.org.curumim.Magicos")

    def do_activate(self):
        janela = self.props.active_window or Janela(
            self, "Ícones Mágicos", lambda janela: PaginaInicial(janela, boas_vindas=AO_INICIAR)
        )
        janela.present()


sys.exit(Aplicativo().run([arg for arg in sys.argv if arg != inicio.OPCAO]))
