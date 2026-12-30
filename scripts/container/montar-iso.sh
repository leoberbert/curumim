#!/bin/bash
# Executado DENTRO do container de build. Use scripts/build.sh.
set -euo pipefail

# O bloco { } faz o bash ler o arquivo inteiro antes de começar: editar o projeto
# durante um build não afeta o que já está rodando.
{

VERSAO="$(cat /src/VERSION)"
ISO="curumim-$VERSAO-amd64.iso"
LIMITE=$((1200 * 1000 * 1000))

# Tema GTK3 com a aparência da libadwaita; não é empacotado no Debian.
ADW_GTK3=v6.5
ADW_GTK3_SHA256=a81780fadfc432be0fc3d89c4ebb41aa28e4f032d42c36f9789c57dd10cfa41c

cd /obra

# Mantém cache/ (pacotes baixados) entre builds; o resto é refeito.
lb clean --all
rm -rf auto config
cp -r --no-preserve=ownership /src/auto /src/config .

INCLUDES=config/includes.chroot

echo "==> Gerando imagens a partir de assets/"
FUNDOS="$INCLUDES/usr/share/backgrounds/curumim"
ICONES="$INCLUDES/usr/share/icons/hicolor/scalable/apps"
GRUB=config/bootloaders/grub-pc
mkdir -p "$FUNDOS" "$ICONES"
rsvg-convert -w 1280 -h 720 /src/assets/boot.svg -o "$GRUB/splash.png"
rsvg-convert /src/assets/splash/carregando.svg -o "$GRUB/carregando.png"
for fundo in /src/assets/fundos/*.svg; do
	rsvg-convert -w 2560 -h 1440 "$fundo" -o "$INCLUDES/usr/share/backgrounds/$(basename "$fundo" .svg).png"
done
# Tela de bloqueio: o papel de parede escurecido, com uma instrução.
# Quem entrou pelo login automático da sessão live nunca viu a senha.
tela_de_bloqueio() {
	# O librsvg só carrega imagens que estejam na pasta do próprio SVG
	local pasta
	pasta="$(mktemp -d)"
	cp "$INCLUDES/usr/share/backgrounds/curumim-wallpaper.jpg" "$pasta/fundo.jpg"
	cat >"$pasta/bloqueio.svg" <<-FIM
	<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1920 1080">
	<image xlink:href="fundo.jpg" width="1920" height="1080" preserveAspectRatio="xMidYMid slice"/>
	<rect width="1920" height="1080" fill="#061222" opacity=".68"/>
	<text x="960" y="760" text-anchor="middle" font-family="Inter" font-size="26" fill="#e6eef7">$1</text>
	</svg>
	FIM
	rsvg-convert -w 1920 -h 1080 "$pasta/bloqueio.svg" -o "$FUNDOS/$2"
	rm -r "$pasta"
}
tela_de_bloqueio "Digite sua senha e tecle Enter" bloqueio.png
tela_de_bloqueio "" entrada.png
tela_de_bloqueio "Sessão live  ·  a senha é: live" bloqueio-live.png
cp /src/assets/curumim.svg "$ICONES/curumim.svg"
for imagem in marca ponto; do
	rsvg-convert "/src/assets/splash/$imagem.svg" -o "$INCLUDES/usr/share/plymouth/themes/curumim/$imagem.png"
done
MARCA="$INCLUDES/etc/calamares/branding/curumim"
rsvg-convert -w 160 -h 160 /src/assets/curumim.svg -o "$MARCA/logo.png"
for imagem in /src/assets/instalador/*.svg; do
	rsvg-convert "$imagem" -o "$MARCA/$(basename "$imagem" .svg).png"
done
sed -i "s/@VERSAO@/$VERSAO/" "$MARCA/branding.desc"
grub-mkfont -s 20 -o "$GRUB/live-theme/dejavu20.pf2" /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
grub-mkfont -s 14 -o "$GRUB/live-theme/dejavu14.pf2" /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf

# O sistema instalado usa o mesmo tema no menu de inicialização
TEMA_GRUB="$INCLUDES/usr/share/grub/themes/curumim"
mkdir -p "$TEMA_GRUB"
cp "$GRUB/splash.png" "$GRUB/carregando.png" "$GRUB"/live-theme/*.pf2 "$TEMA_GRUB/"
sed 's|"../splash.png"|"splash.png"|' "$GRUB/live-theme/theme.txt" >"$TEMA_GRUB/theme.txt"

# Usuário novo começa no modo claro (curumim-tema troca depois)
cp -r "$INCLUDES/usr/share/curumim/temas/claro/." "$INCLUDES/etc/skel/.config/"

echo "==> Tema adw-gtk3 $ADW_GTK3"
PACOTE_TEMA="cache/adw-gtk3$ADW_GTK3.tar.xz"
mkdir -p cache "$INCLUDES/usr/share/themes"
if ! sha256sum --status -c <<<"$ADW_GTK3_SHA256  $PACOTE_TEMA" 2>/dev/null; then
	wget -nv -O "$PACOTE_TEMA" \
		"https://github.com/lassekongo83/adw-gtk3/releases/download/$ADW_GTK3/adw-gtk3$ADW_GTK3.tar.xz"
	sha256sum -c <<<"$ADW_GTK3_SHA256  $PACOTE_TEMA"
fi
tar -xf "$PACOTE_TEMA" -C "$INCLUDES/usr/share/themes" --no-same-owner

echo "==> Instalando curumim-magicos"
make -C /src/src/curumim-magicos install DESTDIR="/obra/$INCLUDES"
mkdir -p "$INCLUDES/usr/lib/curumim"
echo "$VERSAO" >"$INCLUDES/usr/lib/curumim/versao"

# As permissões do checkout (umask do host) não devem vazar para a ISO.
chmod -R u=rwX,go=rX config

# O xorriso altera este arquivo depois das somas, e "Verificar o pendrive" falharia.
# O live-build só conhece o nome antigo dele.
SOMAS=/usr/lib/live/build/binary_checksums
sed -i 's|boot/grub/stage2_eltorito|boot/grub/grub_eltorito|' "$SOMAS"
grep -q 'boot/grub/grub_eltorito' "$SOMAS"

# Blocos maiores que os 128 KB padrão: 67 MB a menos na ISO
export MKSQUASHFS_OPTIONS="-b 1M"

lb config
lb build 2>&1 | tee /saida/build.log

[ -f curumim-amd64.hybrid.iso ] || { echo "ERRO: o live-build não gerou a ISO; veja dist/build.log" >&2; exit 1; }
mv curumim-amd64.hybrid.iso "/saida/$ISO"
cp chroot.packages.live "/saida/curumim-$VERSAO-amd64.pacotes"
(cd /saida && sha256sum "$ISO" >"$ISO.sha256")
chown -R "$DONO" /saida

TAMANHO="$(stat -c %s "/saida/$ISO")"
echo "==> dist/$ISO: $((TAMANHO / 1000000)) MB"
if [ "$TAMANHO" -gt "$LIMITE" ]; then
	echo "AVISO: a ISO passou da meta de 1,2 GB" >&2
fi
exit 0
}
