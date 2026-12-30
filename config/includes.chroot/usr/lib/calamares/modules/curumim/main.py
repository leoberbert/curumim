"""Transforma a cópia do sistema live em um sistema instalado e instala o GRUB.

Nada aqui usa a internet: os pacotes do GRUB que variam entre BIOS e UEFI
são guardados na ISO pelo hook 0200-instalador.
"""

import glob
import os
import re
import shutil
import subprocess

import libcalamares
from libcalamares.utils import check_target_env_call, debug, warning

GRUB = "/usr/lib/curumim/grub"
AMBIENTE = ["env", "DEBIAN_FRONTEND=noninteractive", "LC_ALL=C.UTF-8"]

# Pacotes que só servem à sessão live e ao instalador
SO_DO_LIVE = [
    "calamares", "rsync", "squashfs-tools", "qt6-translations-l10n",
    "live-boot", "live-boot-initramfs-tools", "live-config", "live-config-systemd",
]

_etapa = "Preparando o sistema..."


def pretty_name():
    return "Preparar o sistema instalado."


def pretty_status_message():
    return _etapa


def etapa(texto, progresso):
    global _etapa
    _etapa = texto
    libcalamares.job.setprogress(progresso)


def alvo(caminho):
    raiz = libcalamares.globalstorage.value("rootMountPoint")
    return os.path.join(raiz, caminho.lstrip("/"))


def executar(*comando):
    check_target_env_call(AMBIENTE + list(comando))


def responder(*respostas):
    """Guarda respostas do debconf, usadas nas atualizações futuras do GRUB."""
    check_target_env_call(["debconf-set-selections"], "\n".join(respostas) + "\n")


def remover_live():
    executar("apt-get", "purge", "--yes", "--autoremove", *SO_DO_LIVE)
    for item in glob.glob(alvo("/etc/systemd/system/*.d/curumim-live.conf")):
        os.remove(item)
        if not os.listdir(os.path.dirname(item)):
            os.rmdir(os.path.dirname(item))
    for item in ("/etc/calamares", "/usr/lib/calamares"):
        shutil.rmtree(alvo(item), ignore_errors=True)
    for item in (
        "/usr/bin/curumim-instalar",
        "/usr/lib/curumim/aviso-modo-boot",
        "/usr/share/applications/curumim-instalar.desktop",
        "/usr/share/backgrounds/curumim/bloqueio-live.png",
    ):
        if os.path.exists(alvo(item)):
            os.remove(alvo(item))


def configurar_login():
    """Tira o login automático e a senha do live da tela de entrada."""
    textos = alvo("/etc/nwg-hello/pt_BR")
    with open(textos) as f:
        texto = f.read()
    with open(textos, "w") as f:
        f.write(texto.replace("Sessão live · a senha é: live", "Bem-vindo ao Curumim"))


    arquivo = alvo("/etc/curumim/greetd.toml")
    with open(arquivo) as f:
        texto = f.read()
    texto = re.sub(r"# Entra direto.*?(?=\[default_session\])", "", texto, flags=re.S)
    usuario = libcalamares.globalstorage.value("autoLoginUser")
    if usuario:
        texto += f'\n[initial_session]\ncommand = "curumim-sessao"\nuser = "{usuario}"\n'
    with open(arquivo, "w") as f:
        f.write(texto)


def teclado_abnt2():
    """O instalador grava pc105 para o teclado brasileiro; o live usa abnt2."""
    arquivo = alvo("/etc/default/keyboard")
    with open(arquivo) as f:
        texto = f.read()
    if re.search(r'^XKBLAYOUT="?br"?$', texto, flags=re.M):
        texto = re.sub(r'^XKBMODEL="?pc105"?$', 'XKBMODEL="abnt2"', texto, flags=re.M)
        with open(arquivo, "w") as f:
            f.write(texto)


def manter_video_seguro():
    """Quem precisou do vídeo seguro para instalar também precisa dele depois."""
    with open("/proc/cmdline") as f:
        if "curumim.video=seguro" not in f.read().split():
            return
    with open(alvo("/etc/default/grub.d/curumim-video.cfg"), "w") as f:
        f.write('GRUB_CMDLINE_LINUX="$GRUB_CMDLINE_LINUX curumim.video=seguro"\n')


def nome_estavel(disco):
    """/dev/sda pode mudar de letra; o nome em by-id não."""
    for link in sorted(glob.glob("/dev/disk/by-id/*")):
        if os.path.realpath(link) == os.path.realpath(disco):
            return link
    return disco


def grub_uefi():
    executar("dpkg", "--install", *pacote("grub-efi-amd64"))
    # O GRUB assinado do Debian só procura a configuração em EFI/debian.
    # A cópia extra em EFI/BOOT permite iniciar um disco externo em outro computador.
    executar(
        "grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi",
        "--bootloader-id=debian", "--force-extra-removable", "--recheck", "--no-nvram",
    )
    # Sem isto, cada atualização do GRUB criaria de novo a entrada "debian"
    responder(
        "grub-efi-amd64 grub2/force_efi_extra_removable boolean true",
        "grub-efi-amd64 grub2/update_nvram boolean false",
    )
    try:
        registrar_na_uefi()
    except (OSError, subprocess.CalledProcessError) as erro:
        # O disco ainda inicia por EFI/BOOT
        warning(f"A entrada de inicialização não foi gravada na UEFI: {erro}")


def registrar_na_uefi():
    """Cria a entrada "Curumim" no menu da placa-mãe; o grub-install a chamaria de debian."""
    def saida(*comando):
        return subprocess.run(comando, check=True, capture_output=True, text=True).stdout

    # Restos de instalações anteriores, em partições que não existem mais
    for linha in saida("efibootmgr").splitlines():
        entrada = re.match(r"Boot([0-9A-F]{4})\*? Curumim\t.*?GPT,([0-9a-f-]{36})", linha)
        if entrada and not os.path.exists(f"/dev/disk/by-partuuid/{entrada[2]}"):
            saida("efibootmgr", "--quiet", "--delete-bootnum", "--bootnum", entrada[1])

    particao = saida("findmnt", "-no", "SOURCE", alvo("/boot/efi")).strip()
    disco = saida("lsblk", "-dno", "PKNAME", particao).strip()
    with open(f"/sys/class/block/{os.path.basename(particao)}/partition") as f:
        numero = f.read().strip()
    saida(
        "efibootmgr", "--quiet", "--create", "--disk", f"/dev/{disco}", "--part", numero,
        "--label", "Curumim", "--loader", r"\EFI\debian\shimx64.efi",
    )


def grub_bios():
    executar("dpkg", "--install", *pacote("grub-pc"))
    destino = (libcalamares.globalstorage.value("bootLoader") or {}).get("installPath")
    if not destino:
        debug("Instalação do GRUB dispensada pelo usuário")
        return
    executar("grub-install", "--target=i386-pc", "--recheck", destino)
    responder(f"grub-pc grub-pc/install_devices multiselect {nome_estavel(destino)}")


def pacote(nome):
    return [f"{GRUB}/{os.path.basename(p)}" for p in glob.glob(alvo(f"{GRUB}/{nome}_*.deb"))]


def run():
    etapa("Removendo o que é só da sessão live...", 0.05)
    remover_live()
    configurar_login()
    teclado_abnt2()
    manter_video_seguro()

    etapa("Preparando a inicialização...", 0.35)
    executar("update-initramfs", "-c", "-k", "all")

    etapa("Instalando o menu de inicialização...", 0.75)
    if libcalamares.globalstorage.value("firmwareType") == "efi":
        grub_uefi()
    else:
        grub_bios()
    # Com o idioma do sistema, para o menu de boot não sair em inglês
    check_target_env_call(["sh", "-c", ". /etc/default/locale; export LANG; update-grub"])
    shutil.rmtree(alvo(GRUB), ignore_errors=True)
    etapa("Pronto", 1.0)
