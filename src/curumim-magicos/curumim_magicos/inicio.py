"""Abertura automática junto com a sessão, até a loja ser instalada."""

import os
from pathlib import Path

from .acoes import carregar

OPCAO = "--inicio"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
DESATIVADO = CONFIG / "curumim" / "magicos-nao-mostrar"


def ativado() -> bool:
    return not DESATIVADO.exists()


def ativar(sim: bool) -> None:
    if sim:
        DESATIVADO.unlink(missing_ok=True)
    else:
        DESATIVADO.parent.mkdir(parents=True, exist_ok=True)
        DESATIVADO.touch()


def disponivel() -> bool:
    """No live, o que se instala some ao desligar: ali a janela não abre sozinha."""
    if "boot=live" in Path("/proc/cmdline").read_text().split():
        return False
    return any(acao.destaque and not acao.instalada() for acao in carregar().values())


def deve_abrir() -> bool:
    return ativado() and disponivel()
