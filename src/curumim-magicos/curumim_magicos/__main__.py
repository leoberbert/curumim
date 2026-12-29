import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")

from gi.repository import Adw  # noqa: E402

from .janela import Janela  # noqa: E402


class Aplicativo(Adw.Application):
    def __init__(self):
        super().__init__(application_id="br.org.curumim.Magicos")

    def do_activate(self):
        janela = self.props.active_window or Janela(self)
        janela.present()


sys.exit(Aplicativo().run(sys.argv))
