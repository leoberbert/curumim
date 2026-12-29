#!/usr/bin/env bash
# Define a versão em todos os arquivos que a citam. O sistema, o instalador e o
# nome da ISO leem o arquivo VERSION durante o build.
set -euo pipefail

versao="${1:-}"
if ! [[ "$versao" =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?(-(alfa|beta|rc)[0-9]*)?$ ]]; then
	echo "Uso: scripts/definir-versao.sh <versão>   (exemplos: 0.2, 1.0.1, 1.0-beta1)" >&2
	exit 2
fi

cd "$(dirname "${BASH_SOURCE[0]}")/.."
echo "$versao" >VERSION
sed -i -E \
	-e "s/^\*\*Versão [^:]+:\*\*/**Versão $versao:**/" \
	-e "s/curumim-[0-9][^ \`]*-amd64\.iso/curumim-$versao-amd64.iso/g" \
	README.md
echo "Versão definida: $versao"
