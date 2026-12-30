#!/usr/bin/env bash
# Define a versão em todos os arquivos que a citam. O sistema, o instalador e o
# nome da ISO leem o arquivo VERSION durante o build.
# Sem argumento, usa a versão atual se ela ainda não foi lançada; senão, a seguinte.
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
versao="${1:-}"
if [ -z "$versao" ]; then
	versao="$(cat VERSION)"
	lancadas="$(git ls-remote --tags origin)"
	# 1.0-beta5 -> 1.0-beta6; 1.0 -> 1.1; 1.0.1 -> 1.0.2
	while grep -q "refs/tags/v$versao\$" <<<"$lancadas"; do
		[[ "$versao" =~ ^(.*[^0-9])([0-9]*)$ ]]
		versao="${BASH_REMATCH[1]}$((${BASH_REMATCH[2]:-1} + 1))"
	done
fi
if ! [[ "$versao" =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?(-(alfa|beta|rc)[0-9]*)?$ ]]; then
	echo "Uso: scripts/definir-versao.sh [versão]   (exemplos: 0.2, 1.0.1, 1.0-beta1)" >&2
	exit 2
fi

echo "$versao" >VERSION
sed -i -E \
	-e "s/^\*\*Versão [^:]+:\*\*/**Versão $versao:**/" \
	-e "s/curumim-[0-9][^ \`]*-amd64\.iso/curumim-$versao-amd64.iso/g" \
	README.md
echo "Versão definida: $versao"
