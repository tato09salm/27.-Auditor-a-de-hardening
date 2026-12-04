#!/bin/bash
# Fuente: ComplianceAsCode v0.1.83, sshd_set_max_auth_tries/tests/wrong_value_more_than.fail.sh
# Renderizado a mano: sshd_main_config_file=/etc/ssh/sshd_config
SSHD_CONFIG="/etc/ssh/sshd_config"
if grep -q "^MaxAuthTries" $SSHD_CONFIG; then
        sed -i "s/^MaxAuthTries.*/MaxAuthTries 1000/" $SSHD_CONFIG
else
        echo "MaxAuthTries 1000" >> $SSHD_CONFIG
fi
