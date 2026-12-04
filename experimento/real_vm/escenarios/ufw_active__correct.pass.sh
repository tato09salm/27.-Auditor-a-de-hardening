#!/bin/bash
# Origen: ComplianceAsCode v0.1.83, check_ufw_active/tests/correct.pass.sh
systemctl enable --now ufw
ufw allow ssh
ufw -f enable
