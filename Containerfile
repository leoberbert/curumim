# Ambiente de build do Curumim Linux: Debian + live-build.
# A imagem só contém ferramentas; o projeto entra montado em /src (somente leitura).
FROM docker.io/library/debian:trixie-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        live-build debootstrap ca-certificates wget xz-utils \
        squashfs-tools xorriso mtools dosfstools \
        grub-common librsvg2-bin make \
        fonts-inter fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /obra
ENTRYPOINT ["/bin/bash", "/src/scripts/container/montar-iso.sh"]
