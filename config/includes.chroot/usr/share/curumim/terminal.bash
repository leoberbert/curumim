# shellcheck shell=bash
# Aparência do terminal, carregada por ~/.bash_aliases.

# O Debian deixa ifconfig e outros comandos de administração fora do caminho do usuário
case ":$PATH:" in
	*:/usr/sbin:*) ;;
	*) PATH="$PATH:/usr/local/sbin:/usr/sbin" ;;
esac

alias ll='ls -lh' ..='cd ..'

# O console de texto não tem estas cores nem estes símbolos
[ "$TERM" = linux ] && return

# usuario@host:pasta (ramo do git) ✗código do erro ❯
__curumim_prompt() {
	local erro=$? ramo
	ramo=$(git branch --show-current 2>/dev/null)
	PS1='\[\e[1;38;2;134;214;92m\]\u@\h\[\e[0;90m\]:\[\e[1;38;2;86;182;247m\]\w'
	[ "$ramo" ] && PS1+=" \[\e[0;38;2;45;212;191m\]($ramo)"
	((erro)) && PS1+=" \[\e[0;38;2;251;113;133m\]✗$erro"
	PS1+=' \[\e[1;38;2;45;212;191m\]❯\[\e[0m\] '
}
PROMPT_COMMAND=__curumim_prompt

__curumim_saudacao() {
	local verde=$'\e[38;2;160;214;80m' turquesa=$'\e[38;2;45;212;191m' azul=$'\e[38;2;56;150;240m'
	local forte=$'\e[1;37m' fraco=$'\e[90m' n=$'\e[0m' versao
	# Uma é sorteada a cada terminal aberto
	local dicas=(
		"a tecla Super abre o menu de aplicativos"
		"Super + E abre os seus arquivos"
		"Super + L bloqueia a tela"
		"Super + Enter abre outro terminal"
		"Super + setas encaixa a janela na metade da tela"
		"Alt + Tab troca de janela"
		"Print captura a área que você marcar"
		"Shift + Print captura a tela inteira"
		"a seta para cima repete o último comando"
		"Tab completa nomes de arquivos e comandos"
		"Ctrl + R procura nos comandos que você já usou"
		"Ctrl + Shift + C copia e Ctrl + Shift + V cola no terminal"
		"ip a mostra os endereços de rede"
		"fastfetch mostra um resumo do computador"
		"btop mostra o que está usando o processador e a memória"
		"botão direito na dock muda os ícones dela"
		"clique nos itens do painel da direita para ver os detalhes"
		"curumim-manual abre o manual"
	)
	read -r versao </usr/lib/curumim/versao
	printf '%s\n' \
		"$verde      ,/$n" \
		"$turquesa    ,o#/#$n    ${forte}Curumim Linux $versao$n" \
		"$turquesa   o##/##'$n   O espírito do Kurumin vive." \
		"$azul   ##/##'$n" \
		"$azul   '/#'$n      ${fraco}Dica: ${dicas[RANDOM % ${#dicas[@]}]}$n" \
		"$fraco   /$n" ""
}
# Só no primeiro shell da janela
if [ -z "$CURUMIM_SAUDACAO" ]; then
	export CURUMIM_SAUDACAO=1
	__curumim_saudacao
fi
