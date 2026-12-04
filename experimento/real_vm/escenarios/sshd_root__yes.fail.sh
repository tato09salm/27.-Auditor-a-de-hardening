#!/bin/bash
# Origen: propio
sed -i '/^#\?PermitRootLogin/d' /etc/ssh/sshd_config
printf '%s\n' 'PermitRootLogin yes' >> /etc/ssh/sshd_config
