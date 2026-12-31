#!/usr/bin/env bash
# Confere as somas da ISO e a inicia em BIOS e em UEFI, sem janela, para ver se a
# área de trabalho abre.
# Uso: scripts/testar-iso.sh [arquivo.iso]
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSAO="$(cat "$RAIZ/VERSION")"
ISO="${1:-$RAIZ/dist/curumim-$VERSAO-amd64.iso}"
LIMITE=240
ESPERA=150
ACELERACAO=(-enable-kvm -cpu host)
if [ ! -w /dev/kvm ]; then
	LIMITE=1200
	ESPERA=900
	ACELERACAO=(-cpu max)
fi
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# O systemd do Curumim recebe esta unidade pela SMBIOS: a ISO testada é a mesma
# que será publicada, sem nenhum arquivo a mais.
cat >"$TMP/teste.service" <<FIM
[Unit]
DefaultDependencies=no
After=basic.target

[Service]
ExecStart=/bin/sh -c 'n=0; while [ \$\$(pgrep -xc "waybar|karamba-rs") -lt 3 ] && [ \$\$n -lt $ESPERA ]; do sleep 1; n=\$\$((n+1)); done; sleep 5; . /etc/os-release; echo "CURUMIM barras=\$\$(pgrep -xc waybar) karamba=\$\$(pgrep -xc karamba-rs) falhas=\$\$(systemctl --failed --no-legend | wc -l) nome=\$\$PRETTY_NAME;" >/dev/ttyS0; systemctl --failed --no-legend >/dev/ttyS0; systemctl poweroff'
FIM
printf '[Unit]\nWants=teste.service\n' >"$TMP/alvo.conf"
credencial() { echo "type=11,value=io.systemd.credential.binary:$1=$(base64 -w0 "$2")"; }

testar() {
	local modo="$1" esperado
	shift
	echo "==> Iniciando em $modo"
	timeout "$LIMITE" qemu-system-x86_64 "${ACELERACAO[@]}" -machine q35 -smp 2 -m 3G \
		-cdrom "$ISO" -boot d -device virtio-vga -display none -nic user,model=virtio \
		-serial "file:$TMP/$modo.log" -no-reboot \
		-smbios "$(credencial systemd.extra-unit.teste.service "$TMP/teste.service")" \
		-smbios "$(credencial systemd.unit-dropin.multi-user.target "$TMP/alvo.conf")" \
		"$@" || true
	esperado="CURUMIM barras=2 karamba=1 falhas=0 nome=Curumim Linux $VERSAO;"
	if ! grep -qF "$esperado" "$TMP/$modo.log"; then
		echo "FALHOU em $modo. Esperado: $esperado" >&2
		tail -n 30 "$TMP/$modo.log" >&2
		return 1
	fi
	echo "    ok: $esperado"
}

for OVMF in /usr/share/edk2/x64 /usr/share/OVMF; do
	[ -f "$OVMF/OVMF_CODE.4m.fd" ] && CODIGO="$OVMF/OVMF_CODE.4m.fd" VARIAVEIS="$OVMF/OVMF_VARS.4m.fd"
	[ -f "$OVMF/OVMF_CODE_4M.fd" ] && CODIGO="$OVMF/OVMF_CODE_4M.fd" VARIAVEIS="$OVMF/OVMF_VARS_4M.fd"
done
cp "${VARIAVEIS:?instale o OVMF (edk2-ovmf)}" "$TMP/vars.fd"

echo "==> Conferindo as somas (o mesmo que \"Verificar o pendrive\" faz)"
xorriso -osirrox on -indev "$ISO" -extract / "$TMP/iso" >/dev/null 2>&1
chmod -R u+w "$TMP/iso"
(cd "$TMP/iso" && sha256sum --quiet -c sha256sum.txt)
rm -r "$TMP/iso"
echo "    ok"

testar BIOS
testar UEFI \
	-drive "if=pflash,format=raw,readonly=on,file=$CODIGO" \
	-drive "if=pflash,format=raw,file=$TMP/vars.fd"
