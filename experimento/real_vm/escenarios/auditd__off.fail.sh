#!/bin/bash
# Origen: propio
systemctl disable auditd
service auditd stop || true
