DESTDIR ?=
PREFIX  ?= /usr
APP     := $(DESTDIR)$(PREFIX)/lib/curumim-magicos
DADOS   := $(DESTDIR)$(PREFIX)/share

.PHONY: install
install:
	install -d $(APP)/curumim_magicos $(APP)/acoes
	install -m 644 curumim_magicos/*.py $(APP)/curumim_magicos/
	install -m 644 acoes/*.ini $(APP)/acoes/
	install -m 755 executar atualizar nvidia-final $(APP)/
	install -D -m 644 dados/nvidia.ids -t $(APP)/dados
	install -D -m 755 curumim-magicos curumim-atualizador -t $(DESTDIR)$(PREFIX)/bin
	install -D -m 644 dados/*.desktop -t $(DADOS)/applications
	install -D -m 644 dados/*.svg -t $(DADOS)/icons/hicolor/scalable/apps
	install -D -m 644 dados/br.org.curumim.magicos.policy -t $(DADOS)/polkit-1/actions
