"""Instalação de pacotes como root, usada por "executar" e "atualizar".

Escreve em stdout o log do apt misturado a linhas de controle, lidas pela janela:

    @@etapa:<texto>
    @@progresso:<0.0 a 1.0>:<texto>
    @@aviso:<texto>              orientação final; "\\n" escrito no texto quebra a linha
    @@reiniciar                  a mudança só vale depois de reiniciar
"""

import hashlib
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

ERRO_USO = 2
ERRO_REDE = 10
ERRO_INSTALACAO = 11

# Fatia da barra de progresso de cada fase
FASES = {"atualizar": (0.0, 0.1), "dlstatus": (0.1, 0.6), "pmstatus": (0.6, 0.98)}

trava = threading.Lock()
aviso = ""
mostrar_progresso = True


def emitir(linha: str) -> None:
    """Escreve sem nunca falhar: se a janela morrer, o dpkg precisa terminar."""
    with trava:
        try:
            sys.stdout.write(linha.rstrip("\n") + "\n")
            sys.stdout.flush()
        except BrokenPipeError:
            sys.stdout = open(os.devnull, "w")


def progresso(fase: str, porcento: float, texto: str) -> None:
    if not mostrar_progresso:
        return
    inicio, fim = FASES[fase]
    emitir(f"@@progresso:{inicio + (fim - inicio) * porcento / 100:.4f}:{texto}")


def ler_estado(descritor: int, atualizando: bool) -> None:
    """Traduz APT::Status-Fd: <tipo>:<pacote>:<porcento>:<mensagem>"""
    with os.fdopen(descritor, encoding="utf-8", errors="replace") as estado:
        for linha in estado:
            tipo, _, resto = linha.rstrip("\n").partition(":")
            if tipo not in ("dlstatus", "pmstatus"):
                continue
            _, _, resto = resto.partition(":")
            porcento, _, texto = resto.partition(":")
            try:
                progresso("atualizar" if atualizando else tipo, float(porcento), texto)
            except ValueError:
                continue


def rodar(*comando: str, descritores: tuple[int, ...] = ()) -> int:
    processo = subprocess.Popen(
        comando,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        pass_fds=descritores,
        text=True,
        errors="replace",
        env={**os.environ, "DEBIAN_FRONTEND": "noninteractive"},
    )
    for descritor in descritores:
        os.close(descritor)
    global aviso
    for linha in processo.stdout:
        if linha.startswith("@@aviso:"):
            aviso = linha.removeprefix("@@aviso:").strip()
        emitir(linha)
    return processo.wait()


def apt(*argumentos: str) -> int:
    leitura, escrita = os.pipe()
    leitor = threading.Thread(target=ler_estado, args=(leitura, argumentos[0] == "update"))
    leitor.start()
    codigo = rodar(
        "apt-get",
        "-y",
        "-o", f"APT::Status-Fd={escrita}",
        "-o", "DPkg::Lock::Timeout=120",
        # Sem isto, "apt-get update" sem internet termina com sucesso
        "-o", "APT::Update::Error-Mode=any",
        # Configuração editada pelo usuário fica como está, sem perguntar
        "-o", "Dpkg::Options::=--force-confdef",
        "-o", "Dpkg::Options::=--force-confold",
        *argumentos,
        descritores=(escrita,),
    )
    leitor.join()
    return codigo


def instalar_deb(url: str, sha256: str) -> int:
    """Baixa e instala um .deb externo, só se for exatamente o arquivo esperado."""
    with tempfile.TemporaryDirectory() as pasta:
        # O apt baixa e lê como o usuário _apt
        os.chmod(pasta, 0o755)
        arquivo = Path(pasta) / "pacote.deb"
        resumo = hashlib.sha256()
        try:
            with urllib.request.urlopen(url, timeout=60) as origem, arquivo.open("wb") as destino:
                total = int(origem.headers.get("Content-Length") or 0)
                recebido = 0
                while bloco := origem.read(256 * 1024):
                    destino.write(bloco)
                    resumo.update(bloco)
                    recebido += len(bloco)
                    if total:
                        progresso("dlstatus", 100 * recebido / total, "Baixando o pacote")
        except OSError as erro:
            emitir(f"Falha ao baixar {url}: {erro}")
            return ERRO_REDE
        if resumo.hexdigest() != sha256:
            emitir("O arquivo baixado não é o esperado (SHA-256 diferente). Nada foi instalado.")
            return ERRO_INSTALACAO
        return ERRO_INSTALACAO if apt("install", str(arquivo)) != 0 else 0
