#!/bin/bash
# Fuente: ComplianceAsCode v0.1.83, sshd_set_max_auth_tries/tests/correct_value_equals.pass.sh
# Renderizado a mano: sshd_main_config_file=/etc/ssh/sshd_config
SSHD_CONFIG="/etc/ssh/sshd_config"
if grep -q "^MaxAuthTries" $SSHD_CONFIG; then
        sed -i "s/^MaxAuthTries.*/MaxAuthTries 4/" $SSHD_CONFIG
else
        echo "MaxAuthTries 4" >> $SSHD_CONFIG
fi
