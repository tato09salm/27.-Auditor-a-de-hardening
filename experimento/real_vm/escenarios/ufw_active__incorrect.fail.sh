#!/bin/bash
# Origen: ComplianceAsCode, check_ufw_active/tests/incorrect.fail.sh
systemctl enable --now ufw
ufw allow ssh
ufw -f enable || exit 1
ufw disable
