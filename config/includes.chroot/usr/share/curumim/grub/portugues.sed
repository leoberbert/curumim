s/"Advanced options for %s"/"Opções avançadas: %s"/
s/"%s, with Linux %s\( (%s)\)\?"/"%s, com Linux %s\1"/
s/"${GRUB_RECOVERY_TITLE}"/"recuperação"/
s/"Loading Linux %s \.\.\."/"Carregando o Linux %s..."/
s/"Loading initial ramdisk \.\.\."/"Carregando os arquivos iniciais..."/
s/"(on %s)"/"(em %s)"/
s/^LABEL="UEFI Firmware Settings"/LABEL="Configurações UEFI"/
# Na entrada principal, nenhuma mensagem por cima da tela de carregando (06_curumim)
s/^quiet_boot="0"/quiet_boot="1"/
