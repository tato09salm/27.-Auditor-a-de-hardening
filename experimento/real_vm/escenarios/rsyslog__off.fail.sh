#!/bin/bash
# Origen: propio
systemctl disable --now rsyslog
systemctl disable --now syslog.socket 2>/dev/null || true
