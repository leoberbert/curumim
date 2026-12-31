#!/usr/bin/env bash
# Constrói a ISO do Curumim dentro de um container Debian (Podman ou Docker).
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGEM="localhost/curumim-build"
CACHE="curumim-cache"
OBRA="curumim-obra"
# Memória livre a partir da qual o sistema é montado em RAM (pico de ~6 GB)
RAM_MINIMA_GB=12

uso() {
	cat <<-FIM
	Uso: scripts/build.sh [--rapido] [--limpo] [--pacote] [--shell]

	  --rapido  comprime menos: build mais curto, ISO maior (para testes)
	  --limpo   apaga o cache de pacotes e começa do zero
	  --pacote  gera só o pacote curumim (.deb), em segundos
	  --shell   abre um shell no container de build (depuração)

	Variáveis:
	  CURUMIM_ENGINE=podman|docker   força o motor (padrão: podman, depois docker)
	  CURUMIM_MIRROR=URL             espelho Debian usado durante o build
	  CURUMIM_EM_DISCO=1             não monta em RAM, mesmo que haja de sobra
	FIM
}

LIMPO=0
COMPRESSAO=19
SO_PACOTE=""
SHELL_INTERATIVO=0
for arg in "$@"; do
	case "$arg" in
		--rapido) COMPRESSAO=3 ;;
		--limpo) LIMPO=1 ;;
		--pacote) SO_PACOTE=1 ;;
		--shell) SHELL_INTERATIVO=1 ;;
		-h|--help) uso; exit 0 ;;
		*) uso >&2; exit 2 ;;
	esac
done

# debootstrap precisa de mknod e mount reais, que containers rootless não têm:
# o Podman de usuário comum passa por sudo.
detectar_motor() {
	local candidato
	for candidato in ${CURUMIM_ENGINE:-podman docker}; do
		command -v "$candidato" >/dev/null || continue
		case "$candidato" in
			podman)
				if [ "$(id -u)" -eq 0 ]; then MOTOR=(podman); else MOTOR=(sudo podman); fi ;;
			docker)
				MOTOR=(docker) ;;
			*)
				echo "Motor desconhecido: $candidato (use podman ou docker)" >&2; exit 2 ;;
		esac
		if "${MOTOR[@]}" info >/dev/null; then
			NOME_MOTOR="$candidato"
			return
		fi
		echo "Aviso: $candidato está instalado, mas não respondeu." >&2
	done
	cat >&2 <<-FIM
	Nenhum motor de container disponível. No Arch Linux:
	  sudo pacman -S podman
	ou
	  sudo pacman -S docker && sudo systemctl enable --now docker && sudo usermod -aG docker \$USER
	FIM
	exit 1
}

detectar_motor
echo "==> Motor de container: ${MOTOR[*]}"

echo "==> Preparando a imagem de build"
"${MOTOR[@]}" build -t "$IMAGEM" - <"$RAIZ/Containerfile"

if [ "$LIMPO" -eq 1 ]; then
	"${MOTOR[@]}" volume rm -f "$CACHE" "$OBRA" >/dev/null
fi

mkdir -p "$RAIZ/dist"

# O Podman monta volumes com nodev/nosuid, o que quebra o debootstrap.
OPCOES_VOLUME=""
[ "$NOME_MOTOR" = podman ] && OPCOES_VOLUME=":exec,dev,suid"

ARGS=(
	--rm
	# Só o necessário para chroot + mount; sem --privileged, os discos do host não aparecem.
	--cap-add SYS_ADMIN
	--cap-add MKNOD
	--security-opt seccomp=unconfined
	--security-opt apparmor=unconfined
	--security-opt label=disable
	-e "CURUMIM_MIRROR=${CURUMIM_MIRROR:-}"
	-e "CURUMIM_COMPRESSAO=$COMPRESSAO"
	-e "SO_PACOTE=$SO_PACOTE"
	-e "DONO=$(id -u):$(id -g)"
	-v "$RAIZ:/src:ro"
	-v "$RAIZ/dist:/saida"
)

# O squashfs já usa todos os núcleos; a etapa lenta é o dpkg, que é serial e
# espera o disco a cada arquivo. Em RAM essa espera some.
RAM_GB="$(awk '/^MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo)"
if [ -z "${CURUMIM_EM_DISCO:-}" ] && [ "$RAM_GB" -ge "$RAM_MINIMA_GB" ]; then
	echo "==> Montando em RAM (${RAM_GB} GB livres), $(nproc) núcleos"
	ARGS+=(
		--tmpfs "/obra:rw,exec,dev,suid,size=${RAM_MINIMA_GB}g"
		-v "$CACHE:/obra/cache$OPCOES_VOLUME"
	)
else
	echo "==> Montando em disco (${RAM_GB} GB de RAM livres), $(nproc) núcleos"
	# O cache fica no mesmo volume: o live-build cria links entre os dois
	ARGS+=(-v "$OBRA:/obra$OPCOES_VOLUME")
fi
[ -t 0 ] && [ -t 1 ] && ARGS+=(-it)

if [ "$SHELL_INTERATIVO" -eq 1 ]; then
	exec "${MOTOR[@]}" run "${ARGS[@]}" --entrypoint /bin/bash "$IMAGEM"
fi
exec "${MOTOR[@]}" run "${ARGS[@]}" "$IMAGEM"
