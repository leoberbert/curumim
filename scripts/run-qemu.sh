#!/usr/bin/env bash
# Testa a ISO do Curumim no QEMU.
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MEMORIA=4G
RESOLUCAO=1280x720
VIDEO=gl
UEFI=0
ISO=""
EXTRA=()

uso() {
	cat <<-FIM
	Uso: scripts/run-qemu.sh [opções] [arquivo.iso] [-- argumentos do QEMU]

	  --sem-gl            vídeo sem aceleração 3D (testa o modo de vídeo seguro)
	  --uefi              inicia por UEFI (padrão: BIOS)
	  --resolucao LxA     padrão: $RESOLUCAO
	  --memoria TAM       padrão: $MEMORIA

	Sem arquivo.iso, usa a mais recente em dist/.
	FIM
}

while [ $# -gt 0 ]; do
	case "$1" in
		--sem-gl) VIDEO=simples ;;
		--uefi) UEFI=1 ;;
		--resolucao) RESOLUCAO="${2:?--resolucao precisa de um valor}"; shift ;;
		--memoria) MEMORIA="${2:?--memoria precisa de um valor}"; shift ;;
		-h|--help) uso; exit 0 ;;
		--) shift; EXTRA=("$@"); break ;;
		-*) uso >&2; exit 2 ;;
		*) ISO="$1" ;;
	esac
	shift
done

if [[ ! "$RESOLUCAO" =~ ^[0-9]+x[0-9]+$ ]]; then
	echo "Resolução inválida: $RESOLUCAO (exemplo: 1920x1080)" >&2
	exit 2
fi

if [ -z "$ISO" ]; then
	# shellcheck disable=SC2012  # nomes gerados por nós, sem espaços
	ISO="$(ls -t "$RAIZ"/dist/curumim-*.iso 2>/dev/null | head -n1 || true)"
fi
if [ ! -f "$ISO" ]; then
	echo "ISO não encontrada. Rode antes: ./scripts/build.sh" >&2
	exit 1
fi
if ! command -v qemu-system-x86_64 >/dev/null; then
	echo "QEMU não encontrado. No Arch: sudo pacman -S qemu-desktop" >&2
	exit 1
fi

ARGS=(
	-name "Curumim Linux"
	-machine q35
	-m "$MEMORIA"
	-smp "$(($(nproc) > 4 ? 4 : $(nproc)))"
	-cdrom "$ISO"
	-boot d
	-nic user,model=virtio-net-pci
	-device virtio-tablet-pci
	-device ich9-intel-hda
)

if [ -w /dev/kvm ]; then
	ARGS+=(-accel kvm -cpu host)
else
	echo "Aviso: sem acesso a /dev/kvm; a VM ficará muito lenta." >&2
	ARGS+=(-accel tcg -cpu max)
fi

TAMANHO="xres=${RESOLUCAO%x*},yres=${RESOLUCAO#*x}"
if [ "$VIDEO" = gl ]; then
	ARGS+=(-device "virtio-vga-gl,$TAMANHO" -display gtk,gl=on)
else
	ARGS+=(-device "virtio-vga,$TAMANHO" -display gtk,gl=off)
fi

# Áudio: usa o primeiro backend que este QEMU tiver
BACKENDS="$(qemu-system-x86_64 -audiodev help)"
for backend in pipewire pa alsa none; do
	if grep -qx "$backend" <<<"$BACKENDS"; then
		ARGS+=(-audiodev "$backend,id=som" -device hda-duplex,audiodev=som)
		break
	fi
done

if [ "$UEFI" -eq 1 ]; then
	OVMF=/usr/share/edk2/x64
	if [ ! -f "$OVMF/OVMF_CODE.4m.fd" ]; then
		echo "Firmware UEFI não encontrado. No Arch: sudo pacman -S edk2-ovmf" >&2
		exit 1
	fi
	VARS="$(mktemp --tmpdir curumim-vars.XXXXXX.fd)"
	trap 'rm -f "$VARS"' EXIT
	cp "$OVMF/OVMF_VARS.4m.fd" "$VARS"
	ARGS+=(
		-drive "if=pflash,format=raw,readonly=on,file=$OVMF/OVMF_CODE.4m.fd"
		-drive "if=pflash,format=raw,file=$VARS"
	)
fi

echo "==> $(basename "$ISO") | vídeo: $VIDEO | $RESOLUCAO | $MEMORIA"
qemu-system-x86_64 "${ARGS[@]}" "${EXTRA[@]}"
