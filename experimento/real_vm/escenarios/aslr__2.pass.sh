#!/bin/bash
# Origen: propio
printf '%s\n' 'kernel.randomize_va_space = 2' > /etc/sysctl.d/99-aslr.conf
sysctl -w kernel.randomize_va_space=2
