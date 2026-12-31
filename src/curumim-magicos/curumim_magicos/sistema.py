"""O que os Ícones Mágicos e o atualizador precisam saber sobre este computador."""

from pathlib import Path

DISPOSITIVOS_PCI = Path("/sys/bus/pci/devices")
# Placas do driver do Debian 13 (550), copiadas do pacote nvidia-detect
PLACAS_NVIDIA = Path(__file__).resolve().parent.parent / "dados" / "nvidia.ids"
# Existe enquanto falta reiniciar para concluir uma instalação; guarda a orientação
REINICIO = Path("/run/curumim-reiniciar")
# Existe enquanto houver o que atualizar; também é lido pela barra (config-bar.jsonc)
ATUALIZACOES = Path("/var/lib/curumim/atualizacoes.json")


def e_live() -> bool:
    return "boot=live" in Path("/proc/cmdline").read_text().split()


def tem_nvidia() -> bool:
    """Há uma placa de vídeo NVIDIA que o driver do Debian suporta?"""
    suportadas = set(PLACAS_NVIDIA.read_text().split())
    for placa in DISPOSITIVOS_PCI.glob("*"):
        fabricante, classe, modelo = (
            (placa / campo).read_text().strip() for campo in ("vendor", "class", "device")
        )
        if fabricante == "0x10de" and classe.startswith("0x03"):
            if modelo.removeprefix("0x").upper() in suportadas:
                return True
    return False
