<div align="center">

<img src="assets/curumim.svg" alt="" width="112">

# Curumim Linux

**O espírito do Kurumin vive.**

Debian leve, bonito e fácil de usar, em português

<a href="https://github.com/leoberbert/curumim/releases/latest"><img src="docs/imagens/baixar.svg" alt="Baixar o Curumim" width="340"></a>

[![Release](https://img.shields.io/github/v/tag/leoberbert/curumim?label=release&color=1266ad&labelColor=2E3440)](https://github.com/leoberbert/curumim/releases)
[![Downloads](https://img.shields.io/github/downloads/leoberbert/curumim/total?label=downloads&color=1266ad&labelColor=2E3440)](https://github.com/leoberbert/curumim/releases)
[![Gerar release](https://github.com/leoberbert/curumim/actions/workflows/release.yml/badge.svg)](https://github.com/leoberbert/curumim/actions/workflows/release.yml)
![Debian 13](https://img.shields.io/badge/Debian-13%20trixie-4C566A?logo=debian&logoColor=white&labelColor=2E3440)
![Wayland](https://img.shields.io/badge/Wayland-Labwc-4C566A?logo=wayland&logoColor=white&labelColor=2E3440)
![ISO](https://img.shields.io/badge/ISO-menos%20de%201%20GB-4C566A?labelColor=2E3440)
[![Licença](https://img.shields.io/badge/Licen%C3%A7a-MIT-4C566A?labelColor=2E3440)](LICENSE)

[Baixar e usar](#baixar-e-usar) · [Telas](#telas) · [Instalador](#instalador) · [Driver da NVIDIA](#driver-da-nvidia) · [Gerar a ISO](#gerar-a-iso-no-arch-linux)

</div>

![Área de trabalho do Curumim](docs/imagens/area-de-trabalho.webp)

**Versão 1.0:** Debian 13 (trixie) com Labwc, Waybar e
[karamba-rs](https://github.com/leoberbert/karamba-rs). Já vem com Firefox, arquivos, editor de
texto, PDF, imagens, vídeo, compactador e particionador. A loja LinuxToys (com
LibreOffice, jogos e mais) e codecs extras são instalados pelos *Ícones Mágicos*. Roda direto
do pendrive, sem instalar, e pode ser instalado no computador em **menos de dois minutos**
([veja a medição](#tempo-de-instalação)).

## Baixar e usar

1. Baixe o arquivo `.iso` na [página da versão mais recente](https://github.com/leoberbert/curumim/releases/latest).
2. Copie-o para um pendrive com [Ventoy](https://www.ventoy.net) ou grave-o com o
   [balenaEtcher](https://etcher.balena.io), que apaga o pendrive.
3. Inicie o computador pelo pendrive e experimente. Nada muda no seu disco.
4. Gostou? Clique em **Instalar**, na área de trabalho.

Na sessão do pendrive, o usuário é `curumim` e a senha é `live`.

## Telas

| | |
| --- | --- |
| ![Menu de aplicativos](docs/imagens/menu.webp) Menu de aplicativos | ![Ícones Mágicos](docs/imagens/icones-magicos.webp) Ícones Mágicos |
| ![Ajustes no modo escuro](docs/imagens/modo-escuro.webp) Ajustes, no modo escuro | ![Instalador](docs/imagens/instalador.webp) Instalador |
| ![Tela de entrada](docs/imagens/tela-de-entrada.webp) Tela de entrada | ![Instalar ao lado do Windows](docs/imagens/ao-lado-do-windows.webp) Instalação ao lado do Windows |

## Gerar a ISO no Arch Linux

O build acontece dentro de um container Debian. Você só precisa de Docker ou Podman:

```bash
sudo pacman -S podman          # ou docker
./scripts/build.sh
```

A ISO sai em `dist/curumim-1.0-amd64.iso`, com o log e a lista de pacotes ao lado.
O script tenta o Podman e, se não houver, usa o Docker. O Podman é chamado com
`sudo`, porque o `debootstrap` não funciona em container rootless.

O build usa todos os núcleos e, com 12 GB de RAM livres ou mais, monta o sistema em
memória, o que é bem mais rápido do que em disco.

| Comando | O que faz |
| --- | --- |
| `./scripts/build.sh --rapido` | Comprime menos: build mais curto e ISO maior, para testes |
| `./scripts/build.sh --limpo` | Apaga o cache de pacotes e refaz tudo |
| `./scripts/build.sh --pacote` | Gera só o pacote `curumim` (`.deb`), em segundos |
| `./scripts/build.sh --shell` | Abre um shell no container de build |
| `CURUMIM_ENGINE=docker ./scripts/build.sh` | Força um dos motores |
| `CURUMIM_MIRROR=http://ftp.br.debian.org/debian/ ./scripts/build.sh` | Usa outro espelho no build |

## Lançar uma versão

No GitHub, abra **Actions > Gerar release > Run workflow**. Com a versão em branco, sai a
próxima (`1.0` → `1.1`, `1.0.1` → `1.0.2`, `1.1-beta1` → `1.1-beta2`); para escolher outra,
digite-a. O resto é automático: a versão é gravada nos arquivos, a ISO é gerada e testada em
BIOS e UEFI, e só então saem o commit, a tag e a release com a ISO, o SHA-256, a lista de
pacotes e o `.deb` que atualiza quem já instalou ([veja como](#atualizações)). Versões com `-alfa`, `-beta` ou `-rc` saem como pré-lançamento.

A lista "O que mudou" da release vem dos títulos dos commits desde a versão anterior; por
isso, escreva-os pensando em quem usa o Curumim. Em versão estável, conta desde a última
estável.

Commits enviados para a `main` durante a geração ficam para a versão seguinte. Se algo falhar,
a tag é desfeita e basta executar de novo.

Com o GitHub CLI: `gh workflow run release.yml` ou, com a versão, `-f versao=1.0`.

Para mudar a versão só no seu computador, use `./scripts/definir-versao.sh 1.0`.

## Testar no QEMU

`./scripts/testar-iso.sh` inicia a ISO sem janela, em BIOS e UEFI, e confere se a área de
trabalho abre sem falhas. Para usá-la em uma janela:

```bash
sudo pacman -S qemu-desktop edk2-ovmf
./scripts/run-qemu.sh
```

| Opção | O que faz |
| --- | --- |
| `--sem-gl` | Desliga a aceleração 3D, para testar o vídeo seguro |
| `--uefi` | Inicia por UEFI em vez de BIOS |
| `--resolucao 1920x1080` | Muda a resolução (padrão: 1280x720) |
| `--memoria 2G` | Muda a memória (padrão: 4G) |

A janela da VM não abre com aceleração? Use `--sem-gl`.

A sessão entra sozinha. Se precisar: usuário `curumim`, senha `live`.

## Vídeo seguro

Em placas antigas e VMs sem 3D, o Curumim desenha a tela pela CPU
(`WLR_RENDERER=pixman` e `WLR_NO_HARDWARE_CURSORS=1`). Isso é ativado:

- sozinho, quando não há GPU com aceleração ou quando o Labwc falha ao iniciar;
- na mão, pela opção **Iniciar com vídeo seguro** do menu de boot (tela preta ou com falhas).

A lógica está em `curumim-sessao`. Para ver o que foi decidido:
`journalctl -t curumim-sessao`.

## Onde fica cada coisa

```
Containerfile             ambiente de build (Debian + live-build)
VERSION                   versão usada no nome da ISO, no sistema e no instalador
.github/workflows/        geração automática da release
auto/config               opções do live-build
assets/                   artes em SVG, convertidas durante o build
docs/imagens/             capturas de tela deste README
config/
  package-lists/          pacotes, separados por assunto
  hooks/normal/           ajustes finais dentro do sistema
  bootloaders/grub-pc/    menu de boot (BIOS e UEFI)
  includes.chroot/        arquivos copiados para o sistema
    etc/skel/.config/     Labwc, Waybar, karamba-rs, Fuzzel, foot e mako
    etc/calamares/        instalador: páginas, textos e aparência
    etc/nwg-hello/        tela de entrada
    usr/share/curumim/    cores dos modos claro e escuro, manual
    usr/bin/curumim-*     sessão, papel de parede, captura, ajustes, monitor e outros
src/curumim-magicos/      Ícones Mágicos e atualizador
src/pacote/               pacote curumim: dependências, scripts e o que fica só na ISO
scripts/                  build, versão e testes em máquina virtual
```

## Aparência

O modo claro é o padrão; o escuro é escolhido em **Ajustes > Aparência**. As cores de cada
modo ficam em `usr/share/curumim/temas/claro/` e `temas/escuro/`, com a mesma estrutura de
`~/.config`. O `curumim-tema` copia a pasta escolhida para o usuário; por isso, mudanças
feitas à mão nesses arquivos se perdem ao trocar de modo. Dock, ícones da área de
trabalho, painel de recursos, terminal e tela de bloqueio são iguais nos dois modos.

O terminal é configurado em `usr/share/curumim/terminal.bash` (cores, pena de abertura e dicas),
que o `~/.bash_aliases` de cada usuário carrega.

O tema [adw-gtk3](https://github.com/lassekongo83/adw-gtk3)
não existe no Debian: o build baixa uma versão fixa e confere o SHA-256.

O `labwc/autostart` inicia as partes da área de trabalho:

| Configuração em `~/.config` | O que é |
| --- | --- |
| `waybar/config-bar.jsonc` | Barra de baixo: menu, atalhos, janelas, bandeja e relógio |
| `karamba-rs/kurumin_dock.rc` | Dock, ajustada pelo botão direito nela |
| `waybar/config-desktop-icons.jsonc` | Ícones da coluna esquerda |
| Tema `kurumin_classic` do karamba-rs | Monitor de recursos à direita; um clique abre o detalhe no btop |

O [karamba-rs](https://github.com/leoberbert/karamba-rs) vem da release dele no GitHub, com
versão e SHA-256 fixados em `scripts/container/montar-iso.sh`, e vai dentro do pacote `curumim`.

O botão direito no fundo abre o menu (`labwc/menu.xml`), com atalhos para o `curumim-ajustes`:
papel de parede, resolução e tamanho da tela.

O papel de parede padrão é `usr/share/backgrounds/curumim-wallpaper.jpg`, gerado de
`assets/papel-de-parede.png`. O céu e o mar são estendidos por espelhamento para que telas
16:10 não cortem o logo:

```bash
magick assets/papel-de-parede.png -virtual-pixel mirror \
    -set option:distort:viewport 1672x1045+0-52 -distort SRT 0 +repage -quality 93 \
    config/includes.chroot/usr/share/backgrounds/curumim-wallpaper.jpg
```

Para oferecer mais opções de fundo, coloque um SVG em `assets/fundos/`.

## Instalador

O ícone **Instalar** da sessão live abre o [Calamares](https://calamares.io) do Debian com a
configuração em `etc/calamares/`. A instalação funciona sem internet, em BIOS e em UEFI, no
disco inteiro ou ao lado do Windows.

O passo próprio do Curumim, `usr/lib/calamares/modules/curumim/main.py`, remove o que é só do
live, gera o initramfs e instala o GRUB. O `grub-pc` e o `grub-efi-amd64` não podem conviver
no mesmo sistema; por isso o hook `0200-instalador` guarda os dois na ISO e o instalador usa
o que servir. No menu da UEFI, a entrada aparece como **Curumim**; a pasta na partição EFI
continua `debian`, porque o GRUB assinado do Debian a exige para o Secure Boot.

O registro fica em `/var/log/curumim-instalacao.log` no sistema instalado.

### Tempo de instalação

| Etapa | Tempo |
| --- | --- |
| Ligar pela ISO até a área de trabalho | 30 s |
| **Instalar, de "Instalar Agora" até "Tudo pronto"** | **1 min 42 s** |
| Reiniciar até a tela de entrada | 17 s |
| Da senha até a área de trabalho | 9 s |

Medido uma vez, em 29/12/2026, com a versão 0.1 em uma máquina virtual (BIOS, 4 núcleos de
um Xeon E5-2640 v3, 4 GB de RAM e disco virtual em SSD NVMe), apagando o disco inteiro. O
tempo para responder às perguntas do instalador não entra na conta. Com pendrive lento ou HD,
espere mais.

## Driver da NVIDIA

A ISO usa o driver livre (`nouveau`). No sistema instalado, os Ícones Mágicos oferecem o driver
oficial quando há uma placa compatível com a versão do Debian 13 (550); a lista está em
`src/curumim-magicos/dados/nvidia.ids`. Tudo é baixado da internet.

Com Secure Boot, a chave que assina o driver precisa ser autorizada uma vez. Ao reiniciar,
aparece uma tela azul por 10 segundos:

1. aperte uma tecla e escolha **Enroll MOK**, **Continue** e **Yes**;
2. digite a senha `curumim` e escolha **Reboot**.

Em HD externo, escolha-o de novo no menu de boot do computador depois do **Reboot**.

Perdeu a tela? Clique em **Instalar** de novo e reinicie. Se o driver não carregar, o
`curumim-video-reserva.service` volta ao `nouveau`, para o computador não ficar sem tela
gráfica.

## Atualizações

O Curumim não tem repositório próprio. O programa **Atualizações** junta três fontes:

| O que | De onde vem |
| --- | --- |
| Sistema e programas | Repositórios oficiais do Debian |
| O próprio Curumim | O `.deb` anexado à [release estável mais recente](https://github.com/leoberbert/curumim/releases/latest), conferido pelo SHA-256 do GitHub |
| Aplicativos da loja | Flathub, se a loja estiver instalada |

O `curumim-atualizacoes.timer` procura novidades uma vez por dia, a partir de 5 minutos depois
de ligar e com prioridade mínima, para não atrasar a inicialização. Correções de segurança do
Debian são instaladas sozinhas; para o resto, aparece um ícone
na barra, perto do relógio, que abre o atualizador.
Na sessão live, nada disso roda.

Tudo o que está em `config/includes.chroot`, menos o que `src/pacote/so-da-iso` lista, vai para
o pacote `curumim`, que a ISO também usa. Ao atualizar, as cópias em `~/.config` são trocadas só
se o usuário não as editou; arquivos do Curumim fora da pasta pessoal são sempre trocados.

Para atualizar também outro projeto seu, publique um `.deb` nas releases dele e acrescente uma
linha em `PACOTES_GITHUB`, no arquivo `src/curumim-magicos/atualizar`.

## Criar um Ícone Mágico

Adicione um arquivo em `src/curumim-magicos/acoes/`; não é preciso programar:

```ini
[acao]
titulo = Instalar GIMP
descricao = Edição de fotos e imagens
icone = gimp
pacotes = gimp
```

O campo opcional `comando_final` roda um comando como administrador depois da
instalação (veja `10-linuxtoys.ini`), e `aviso` mostra uma orientação no final (veja
`30-firmware.ini`). Com `reiniciar = sim`, a janela exige reiniciar no final (veja
`15-nvidia.ini`). Com `abrir`, o botão passa a abrir o programa depois de instalado. Para um
`.deb` de fora do Debian, use `deb_pacote`, `deb_url` e
`deb_sha256` (veja `10-linuxtoys.ini`); ao atualizar a versão, troque também o SHA-256.

No sistema instalado, a janela abre junto com a sessão enquanto a ação com `destaque = sim`
(a loja LinuxToys) não estiver instalada. O usuário desliga isso em **Mostrar ao iniciar**.

## Atalhos

| Tecla | Ação |
| --- | --- |
| Super | Menu de aplicativos |
| Super + E | Arquivos |
| Super + Enter ou Ctrl + Alt + T | Terminal |
| Alt + Tab | Trocar de janela |
| Super + setas | Encaixar a janela na metade da tela |
| Super + L | Bloquear a tela |
| Print | Capturar a área marcada com o mouse: salva em Imagens e copia (Esc cancela) |
| Shift + Print | Capturar a tela inteira: salva em Imagens e copia |
| Ctrl + Alt + Del | Desligar, reiniciar ou sair |

## Créditos

O Curumim é uma homenagem ao [Kurumin](https://pt.wikipedia.org/wiki/Kurumin), criado por
Carlos E. Morimoto. O pinguim guerreiro do papel de parede é inspirado no mascote daquele
projeto. A arte é do autor do Curumim e não está coberta pela licença deste repositório.

O aviso de modo de boot e o registro da instalação seguem ideias do
[biglinux-livecd](https://github.com/biglinux/biglinux-livecd).

O ícone "Instalar Loja LinuxToys" baixa o [LinuxToys](https://linux.toys), projeto
independente de Victor Gregory (psygreg) com licença própria (GSPL). O programa não faz
parte da ISO; só o seu ícone, para identificá-lo.

Os ícones em `assets/instalador/icones` são do
[Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) (GPL-3.0). Logotipos e
marcas pertencem aos seus donos.

## Licença

Veja [LICENSE](LICENSE).
