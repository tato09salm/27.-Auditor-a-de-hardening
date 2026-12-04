#!/bin/bash
# Origen: propio
sed -i '/^#\?PermitEmptyPasswords/d' /etc/ssh/sshd_config
printf '%s\n' 'PermitEmptyPasswords no' >> /etc/ssh/sshd_config
