"""Catálogo de ícones mágicos, lido de acoes/*.ini.

Para criar um ícone novo basta acrescentar um arquivo .ini:

    [acao]
    titulo, descricao, icone   o que aparece na janela
    pacotes                    pacotes Debian, separados por espaço
    comando_final              (opcional) comando rodado como root no fim
    exige                      (opcional) "nvidia": só aparece no sistema
                               instalado e com uma placa compatível
    componente                 (opcional) área do repositório Debian a ativar
    arquivo                    (opcional) só conta como instalado se existir
    aviso                      (opcional) orientação mostrada quando termina bem
    reiniciar                  (opcional) "sim" exige reiniciar no fim; pede aviso
    abrir                      (opcional) atalho .desktop que o botão abre
                               depois de instalado
    destaque                   (opcional) "sim" põe a ação no topo; enquanto
                               faltar instalar, a janela abre com a sessão
    deb_pacote, deb_url,       (opcional) pacote de fora do Debian; só é
    deb_sha256                 instalado se o arquivo bater com o SHA-256
"""

import configparser
import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from . import sistema

DIRETORIO = Path(__file__).resolve().parent.parent / "acoes"


@dataclass(frozen=True)
class Acao:
    id: str
    titulo: str
    descricao: str
    icone: str
    pacotes: tuple[str, ...]
    comando_final: tuple[str, ...]
    exige: str | None
    componente: str | None
    arquivo: str | None
    aviso: str | None
    reiniciar: bool
    abrir: str | None
    destaque: bool
    deb_pacote: str | None
    deb_url: str | None
    deb_sha256: str | None

    def disponivel(self) -> bool:
        # O driver só passa a valer ao reiniciar, e o live esquece tudo
        return self.exige != "nvidia" or (not sistema.e_live() and sistema.tem_nvidia())

    def instalada(self) -> bool:
        if self.arquivo and not Path(self.arquivo).exists():
            return False
        pacotes = [*self.pacotes, *([self.deb_pacote] if self.deb_pacote else [])]
        consulta = subprocess.run(
            ["dpkg-query", "-W", "-f", "${db:Status-Status}\n", *pacotes],
            capture_output=True,
            text=True,
        )
        estados = consulta.stdout.split()
        return consulta.returncode == 0 and set(estados) == {"installed"}


def carregar() -> dict[str, Acao]:
    acoes = {}
    for caminho in sorted(DIRETORIO.glob("*.ini")):
        # interpolation=None: "%" em URLs não é variável
        ini = configparser.ConfigParser(interpolation=None)
        ini.read(caminho, encoding="utf-8")
        dados = ini["acao"]
        acoes[caminho.stem] = Acao(
            id=caminho.stem,
            titulo=dados["titulo"],
            descricao=dados["descricao"],
            icone=dados["icone"],
            pacotes=tuple(dados["pacotes"].split()),
            comando_final=tuple(shlex.split(dados.get("comando_final", ""))),
            exige=dados.get("exige"),
            componente=dados.get("componente"),
            arquivo=dados.get("arquivo"),
            aviso=dados.get("aviso"),
            reiniciar=dados.get("reiniciar") == "sim",
            abrir=dados.get("abrir"),
            destaque=dados.get("destaque") == "sim",
            deb_pacote=dados.get("deb_pacote"),
            deb_url=dados.get("deb_url"),
            deb_sha256=dados.get("deb_sha256"),
        )
    return acoes
