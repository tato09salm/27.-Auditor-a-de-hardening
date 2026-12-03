# Apéndice A. Especificación implementada de los controles

Generado desde `CONTROLS`, `CHECKS`, las constantes de comandos y las funciones `eval_*`. Las condiciones completas PASS/FAIL/N/A/not_evaluated se reproducen desde el código del evaluador para mantener la especificación trazable. Los valores observados dependen de una ejecución; no se sustituyen por ejemplos inventados.

> La numeración declarada corresponde a CIS Ubuntu 22.04 LTS v1.0.0, mientras los perfiles del experimento representan Ubuntu 24.04 LTS. No se asigna numeración de 24.04 sin verificarla.

## SSH-ROOT — Acceso SSH directo de root deshabilitado

- Severidad: high
- Referencia 22.04: 5.2.7 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"expected": "no"}; evaluar con eval_ssh_root_login`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
{ if command -v sshd >/dev/null 2>&1; then
  echo '__SSHD__=1';
  sshd -T 2>/dev/null || cat /etc/ssh/sshd_config 2>/dev/null;
else
  echo '__SSHD__=0';
fi; } | grep -Ei '^(__SSHD__=|permitrootlogin|maxauthtries|permitemptypasswords|passwordauthentication|pubkeyauthentication)' | tail -n 40
```
- Condiciones de estado (función fuente):
```python
def eval_ssh_root_login(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    present = _sshd_present(result.stdout)
    if present is False:
        return Evaluation(CheckStatus.NOT_APPLICABLE, "OpenSSH no está instalado.")
    if present is None:
        return Evaluation(
            CheckStatus.NOT_EVALUATED,
            "No fue posible leer la configuración efectiva de sshd.",
            error=(result.stderr or result.stdout)[:500],
        )
    value = _kv(result.stdout, "permitrootlogin")
    if value is None:
        return Evaluation(
            CheckStatus.FAILED,
            "PermitRootLogin no está definido explícitamente (valor por defecto no cumple).",
            {"effective": "default"},
        )
    passed = value == "no"
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"PermitRootLogin = {value}",
        {"effective": value},
    )
```

## SSH-MAXAUTH — SSH limita los intentos de autenticación

- Severidad: medium
- Referencia 22.04: 5.2.18 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"max": 4}; evaluar con eval_ssh_max_auth_tries`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
{ if command -v sshd >/dev/null 2>&1; then
  echo '__SSHD__=1';
  sshd -T 2>/dev/null || cat /etc/ssh/sshd_config 2>/dev/null;
else
  echo '__SSHD__=0';
fi; } | grep -Ei '^(__SSHD__=|permitrootlogin|maxauthtries|permitemptypasswords|passwordauthentication|pubkeyauthentication)' | tail -n 40
```
- Condiciones de estado (función fuente):
```python
def eval_ssh_max_auth_tries(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    present = _sshd_present(result.stdout)
    if present is False:
        return Evaluation(CheckStatus.NOT_APPLICABLE, "OpenSSH no está instalado.")
    if present is None:
        return Evaluation(CheckStatus.NOT_EVALUATED, "No se pudo leer sshd.", error=result.stderr[:500])
    maximum = int(config.get("max", 4))
    value = _kv(result.stdout, "maxauthtries")
    if value is None:
        return Evaluation(
            CheckStatus.FAILED,
            f"MaxAuthTries no definido; valor por defecto (6) supera {maximum}.",
            {"effective": "default"},
        )
    try:
        number = int(value)
    except ValueError:
        return Evaluation(CheckStatus.FAILED, f"MaxAuthTries inválido: {value}")
    return Evaluation(
        CheckStatus.PASSED if number <= maximum else CheckStatus.FAILED,
        f"MaxAuthTries = {number} (máximo {maximum})",
        {"effective": number},
    )
```

## SSH-EMPTY — SSH rechaza contraseñas vacías

- Severidad: high
- Referencia 22.04: 5.2.9 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"expected": "no"}; evaluar con eval_ssh_empty_passwords`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
{ if command -v sshd >/dev/null 2>&1; then
  echo '__SSHD__=1';
  sshd -T 2>/dev/null || cat /etc/ssh/sshd_config 2>/dev/null;
else
  echo '__SSHD__=0';
fi; } | grep -Ei '^(__SSHD__=|permitrootlogin|maxauthtries|permitemptypasswords|passwordauthentication|pubkeyauthentication)' | tail -n 40
```
- Condiciones de estado (función fuente):
```python
def eval_ssh_empty_passwords(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    present = _sshd_present(result.stdout)
    if present is False:
        return Evaluation(CheckStatus.NOT_APPLICABLE, "OpenSSH no está instalado.")
    if present is None:
        return Evaluation(CheckStatus.NOT_EVALUATED, "No se pudo leer sshd.")
    value = _kv(result.stdout, "permitemptypasswords")
    if value is None:
        return Evaluation(
            CheckStatus.PASSED,
            "PermitEmptyPasswords no definido; valor por defecto 'no'.",
            {"effective": "default-no"},
        )
    passed = value == "no"
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"PermitEmptyPasswords = {value}",
    )
```

## SSH-KEYONLY — SSH prefiere autenticación por clave pública

- Severidad: medium
- Referencia 22.04: Control interno (No aplica (control interno))
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"expected": "no"}; evaluar con eval_ssh_password_auth`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Control interno sin referencia CIS directa.
- Comando literal:
```sh
{ if command -v sshd >/dev/null 2>&1; then
  echo '__SSHD__=1';
  sshd -T 2>/dev/null || cat /etc/ssh/sshd_config 2>/dev/null;
else
  echo '__SSHD__=0';
fi; } | grep -Ei '^(__SSHD__=|permitrootlogin|maxauthtries|permitemptypasswords|passwordauthentication|pubkeyauthentication)' | tail -n 40
```
- Condiciones de estado (función fuente):
```python
def eval_ssh_password_auth(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    present = _sshd_present(result.stdout)
    if present is False:
        return Evaluation(CheckStatus.NOT_APPLICABLE, "OpenSSH no está instalado.")
    if present is None:
        return Evaluation(CheckStatus.NOT_EVALUATED, "No se pudo leer sshd.")
    password_auth = _kv(result.stdout, "passwordauthentication")
    pubkey_auth = _kv(result.stdout, "pubkeyauthentication")
    if password_auth is None:
        password_auth = "yes (default)"
    passed = password_auth == "no" and pubkey_auth != "no"
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"PasswordAuthentication = {password_auth}; PubkeyAuthentication = {pubkey_auth or 'default'}",
        {"password_authentication": password_auth, "pubkey_authentication": pubkey_auth},
    )
```

## AUTH-PWQUALITY — Requisitos de complejidad de contraseñas

- Severidad: high
- Referencia 22.04: 5.4.1 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"minlen": 14}; evaluar con eval_password_quality`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
if [ -r /etc/security/pwquality.conf ]; then
  echo '__PWCONF__=1';
  grep -Eis '^[[:space:]]*(minlen|minclass|dcredit|ucredit|lcredit|ocredit|maxrepeat|retry)[[:space:]]*=' /etc/security/pwquality.conf || true;
else
  echo '__PWCONF__=0';
fi
grep -Eis 'pam_pwquality|pam_cracklib' /etc/pam.d/common-password 2>/dev/null || true
```
- Condiciones de estado (función fuente):
```python
def eval_password_quality(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    minimum = int(config.get("minlen", 14))
    text = _active_text(result.stdout)
    has_conf = "__PWCONF__=1" in text
    minlen_value = _kv_equals(text, "minlen")
    pam_present = bool(re.search(r"pam_(pwquality|cracklib)", text, re.I))
    if not has_conf:
        return Evaluation(
            CheckStatus.FAILED,
            "No existe /etc/security/pwquality.conf legible; no se puede demostrar la política.",
        )
    try:
        minlen = int(minlen_value) if minlen_value else None
    except ValueError:
        minlen = None
    details = {"minlen": minlen, "pam_module_present": pam_present}
    if minlen is None:
        return Evaluation(
            CheckStatus.FAILED,
            "La política no define minlen explícitamente (valor por defecto insuficiente).",
            details,
        )
    passed = minlen >= minimum and pam_present
    reason = f"minlen = {minlen} (mínimo {minimum}); pam_pwquality {'presente' if pam_present else 'ausente'}."
    return Evaluation(CheckStatus.PASSED if passed else CheckStatus.FAILED, reason, details)
```

## AUTH-FAILLOCK — Bloqueo de cuentas por intentos fallidos

- Severidad: high
- Referencia 22.04: 5.4.2 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"deny": 5, "unlock_time": 900}; evaluar con eval_account_lockout`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: pam_tally2 se recolecta, pero el evaluador solo acepta pam_faillock.
- Comando literal:
```sh
grep -Eis 'pam_faillock|pam_tally2' /etc/pam.d/common-auth /etc/pam.d/common-account 2>/dev/null || true
grep -Eis '^[[:space:]]*(deny|unlock_time|fail_interval)[[:space:]]*=' /etc/security/faillock.conf 2>/dev/null || true
```
- Condiciones de estado (función fuente):
```python
def eval_account_lockout(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    text = _active_text(result.stdout)
    has_faillock = bool(re.search(r"pam_faillock", text, re.I))
    deny_raw = _kv_equals(text, "deny")
    unlock_raw = _kv_equals(text, "unlock_time")
    # Algunos PAM incluyen deny=5 en la propia línea.
    if deny_raw is None:
        match = re.search(r"deny=(\d+)", text, re.I)
        deny_raw = match.group(1) if match else None
    if unlock_raw is None:
        match = re.search(r"unlock_time=(\d+)", text, re.I)
        unlock_raw = match.group(1) if match else None
    try:
        deny = int(deny_raw) if deny_raw else None
        unlock = int(unlock_raw) if unlock_raw else None
    except ValueError:
        deny, unlock = None, None
    details = {"pam_faillock": has_faillock, "deny": deny, "unlock_time": unlock}
    passed = (
        has_faillock
        and deny is not None
        and deny <= int(config.get("deny", 5))
        and unlock is not None
        and unlock >= int(config.get("unlock_time", 900))
    )
    observed = (
        f"pam_faillock {'presente' if has_faillock else 'ausente'}; "
        f"deny={deny if deny is not None else 'no definido'}; "
        f"unlock_time={unlock if unlock is not None else 'no definido'}."
    )
    return Evaluation(CheckStatus.PASSED if passed else CheckStatus.FAILED, observed, details)
```

## FW-ENABLED — Firewall UFW habilitado

- Severidad: high
- Referencia 22.04: 3.5.1.3 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"service": "ufw"}; evaluar con eval_firewall_enabled`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: FW-ENABLED devuelve FAIL si UFW no está instalado.
- Comando literal:
```sh
if command -v ufw >/dev/null 2>&1; then
  echo '__UFW__=1';
  systemctl is-enabled ufw 2>&1 || true;
  systemctl is-active ufw 2>&1 || true;
  grep -Eis '^ENABLED=' /etc/ufw/ufw.conf 2>/dev/null || true;
else
  echo '__UFW__=0';
fi
```
- Condiciones de estado (función fuente):
```python
def eval_firewall_enabled(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    if "__UFW__=0" in result.stdout:
        return Evaluation(CheckStatus.FAILED, "UFW no está instalado.")
    enabled_conf = _kv_equals(result.stdout, "ENABLED")
    lines = {line.strip().lower() for line in result.stdout.splitlines()}
    service_enabled = "enabled" in lines
    service_active = "active" in lines
    passed = enabled_conf == "yes" and service_enabled and service_active
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"UFW conf={enabled_conf or 'ausente'}, servicio={'active' if service_active else 'inactive'}, "
        f"arranque={'enabled' if service_enabled else 'disabled'}.",
        {"enabled_conf": enabled_conf, "active": service_active, "enabled": service_enabled},
    )
```

## FW-DEFAULT — Política por defecto del firewall: denegar entrada

- Severidad: high
- Referencia 22.04: 3.5.1.7 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"incoming": "deny"}; evaluar con eval_firewall_default`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: FW-DEFAULT devuelve N/A si UFW no está instalado. Con UFW activo evalúa Default (incoming) de ufw status verbose; con UFW inactivo evalúa la política efectiva de INPUT de iptables -S INPUT. Sin evidencia parseable falla con No se puede demostrar la política efectiva de entrada. DEFAULT_* es informativo y no basta para aprobar.
- Comando literal:
```sh
if command -v ufw >/dev/null 2>&1; then
  echo '__UFW__=1';
  echo '__UFW_STATUS_BEGIN__';
  ufw status verbose 2>/dev/null || true;
  echo '__UFW_STATUS_END__';
  echo '__IPTABLES_INPUT_BEGIN__';
  iptables -S INPUT 2>/dev/null || true;
  echo '__IPTABLES_INPUT_END__';
  echo '__UFW_CONFIG_BEGIN__';
  grep -Eis '^[[:space:]]*DEFAULT_(INPUT|FORWARD)_POLICY[[:space:]]*=' /etc/default/ufw 2>/dev/null || true;
  echo '__UFW_CONFIG_END__';
else
  echo '__UFW__=0';
fi
```
- Condiciones de estado (función fuente):
```python
def eval_firewall_default(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    if "__UFW__=0" in result.stdout:
        return Evaluation(
            CheckStatus.NOT_APPLICABLE,
            "UFW no está instalado; la política por defecto de UFW no aplica.",
        )

    def marker_block(text: str, start: str, end: str) -> str:
        match = re.search(rf"(?s){re.escape(start)}\s*(.*?)\s*{re.escape(end)}", text)
        return match.group(1) if match else ""

    status_output = marker_block(
        result.stdout, "__UFW_STATUS_BEGIN__", "__UFW_STATUS_END__"
    )
    iptables_output = marker_block(
        result.stdout, "__IPTABLES_INPUT_BEGIN__", "__IPTABLES_INPUT_END__"
    )
    configured_input = _kv_equals(result.stdout, "DEFAULT_INPUT_POLICY")
    configured_forward = _kv_equals(result.stdout, "DEFAULT_FORWARD_POLICY")
    status_match = re.search(r"(?im)^\s*Status:\s*(active|inactive)\s*$", status_output)
    status = status_match.group(1).lower() if status_match else None

    source: str | None = None
    effective: str | None = None
    if status == "active":
        source = "ufw"
        default_match = re.search(r"(?im)^\s*Default:\s*(.*?)\s*$", status_output)
        incoming_match = (
            re.search(r"(?i)\b(deny|reject|allow)\s*\(\s*incoming\s*\)", default_match.group(1))
            if default_match
            else None
        )
        effective = incoming_match.group(1).lower() if incoming_match else None
        determined = effective is not None
        passed = effective in {"deny", "reject"}
    elif status == "inactive":
        source = "iptables"
        for line in iptables_output.splitlines():
            policy_match = re.match(r"^\s*-P\s+INPUT\s+(ACCEPT|DROP|REJECT)\b", line, re.I)
            if policy_match:
                effective = policy_match.group(1).lower()
                break
        determined = effective is not None
        passed = effective in {"drop", "reject"}
    else:
        determined = False
        passed = False

    configured = (
        f"DEFAULT_INPUT_POLICY={configured_input or 'no definida'}; "
        f"DEFAULT_FORWARD_POLICY={configured_forward or 'no definida'} (informativo)"
    )
    if not determined:
        message = "No se puede demostrar la política efectiva de entrada"
        observed = f"{message}. Fuente=indeterminada; {configured}."
        return Evaluation(
            CheckStatus.FAILED,
            observed,
            {
                "source": "indeterminada",
                "ufw_status": status,
                "effective_policy": None,
                "configured_input": configured_input,
                "configured_forward": configured_forward,
            },
            error=message,
        )

    observed = (
        f"Fuente={source}; estado UFW={status}; política efectiva de entrada={effective}; "
        f"{configured}."
    )
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        observed,
        {
            "source": source,
            "ufw_status": status,
            "effective_policy": effective,
            "configured_input": configured_input,
            "configured_forward": configured_forward,
        },
    )
```

## UPDATES — Actualizaciones y parches de seguridad instalados

- Severidad: high
- Referencia 22.04: 1.9 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"max_pending": 0}; evaluar con eval_pending_updates`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: La actualización es recomendación manual en CIS; aquí se automatiza como criterio propio.
- Comando literal:
```sh
if command -v apt-get >/dev/null 2>&1; then
  apt-get -s -o Debug::NoLocking=1 upgrade 2>/dev/null | awk '/^Inst / {c++} END {print "__PENDING__=" c+0}';
else
  echo '__APT__=0';
fi
```
- Condiciones de estado (función fuente):
```python
def eval_pending_updates(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    if "__APT__=0" in result.stdout:
        return Evaluation(CheckStatus.NOT_APPLICABLE, "apt no está disponible en el servidor.")
    match = re.search(r"__PENDING__=(\d+)", result.stdout)
    if not match:
        return Evaluation(
            CheckStatus.NOT_EVALUATED,
            "No se pudo determinar el número de actualizaciones pendientes.",
            error=result.stderr[:500],
        )
    count = int(match.group(1))
    maximum = int(config.get("max_pending", 0))
    return Evaluation(
        CheckStatus.PASSED if count <= maximum else CheckStatus.FAILED,
        f"{count} paquete(s) actualizables; máximo permitido {maximum}.",
        {"pending": count},
    )
```

## SHADOW-PERMS — Permisos restrictivos sobre /etc/shadow

- Severidad: high
- Referencia 22.04: 6.1.5 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"allowed_modes": ["640", "600", "400", "000"], "group": "shadow", "owner": "root"}; evaluar con eval_shadow_permissions`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
stat -c '%a %U %G %n' /etc/shadow /etc/shadow- /etc/gshadow 2>&1 || true
```
- Condiciones de estado (función fuente):
```python
def eval_shadow_permissions(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    target_line = None
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[-1] == "/etc/shadow":
            target_line = parts
            break
    if target_line is None:
        return Evaluation(
            CheckStatus.NOT_EVALUATED,
            "No se pudo leer metadata de /etc/shadow.",
            error=result.stderr[:500],
        )
    mode, owner, group = target_line[0], target_line[1], target_line[2]
    try:
        mode = f"{int(mode, 8):03o}"
        allowed_modes = {
            f"{int(str(value), 8):03o}"
            for value in config.get("allowed_modes", ["640", "600", "400"])
        }
    except ValueError:
        return Evaluation(
            CheckStatus.FAILED,
            f"/etc/shadow contiene un modo octal inválido: {mode}.",
            {"mode": mode, "owner": owner, "group": group},
        )
    allowed_groups = {config.get("group", "shadow"), "root"}
    passed = (
        mode in allowed_modes
        and owner == config.get("owner", "root")
        and group in allowed_groups
    )
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"/etc/shadow modo {mode}, propietario {owner}:{group}.",
        {"mode": mode, "owner": owner, "group": group},
    )
```

## LOGGING — Servicio de registro rsyslog habilitado

- Severidad: medium
- Referencia 22.04: 4.2.2.2 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"service": "rsyslog"}; evaluar con eval_logging_enabled`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
systemctl is-enabled rsyslog 2>&1 || true
systemctl is-active rsyslog 2>&1 || true
command -v rsyslogd 2>/dev/null || true
```
- Condiciones de estado (función fuente):
```python
def eval_logging_enabled(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    lines = {line.strip().lower() for line in result.stdout.splitlines()}
    active = "active" in lines
    enabled = "enabled" in lines
    installed = bool(re.search(r"/rsyslogd\b", result.stdout))
    passed = active and enabled and installed
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"rsyslog instalado={installed}, activo={active}, habilitado={enabled}.",
        {"installed": installed, "active": active, "enabled": enabled},
    )
```

## AUDITD — auditd habilitado y activo

- Severidad: medium
- Referencia 22.04: 4.1.1.2 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"service": "auditd"}; evaluar con eval_auditd_enabled`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
systemctl is-enabled auditd 2>&1 || true
systemctl is-active auditd 2>&1 || true
command -v auditctl 2>/dev/null || true
```
- Condiciones de estado (función fuente):
```python
def eval_auditd_enabled(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    lines = {line.strip().lower() for line in result.stdout.splitlines()}
    active = "active" in lines
    enabled = "enabled" in lines
    installed = "/auditctl" in result.stdout
    passed = active and enabled and installed
    return Evaluation(
        CheckStatus.PASSED if passed else CheckStatus.FAILED,
        f"auditd instalado={installed}, activo={active}, habilitado={enabled}.",
        {"installed": installed, "active": active, "enabled": enabled},
    )
```

## ASLR — Aleatorización del espacio de direcciones (ASLR)

- Severidad: medium
- Referencia 22.04: 1.5.1 (CIS Ubuntu Linux 22.04 LTS v1.0.0)
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"expected": 2}; evaluar con eval_aslr`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Sin nota adicional.
- Comando literal:
```sh
sysctl -n kernel.randomize_va_space 2>/dev/null || true
```
- Condiciones de estado (función fuente):
```python
def eval_aslr(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    value = result.stdout.strip()
    if not value:
        return Evaluation(CheckStatus.NOT_EVALUATED, "No se pudo leer kernel.randomize_va_space.")
    expected = str(config.get("expected", 2))
    return Evaluation(
        CheckStatus.PASSED if value == expected else CheckStatus.FAILED,
        f"kernel.randomize_va_space = {value} (esperado {expected}).",
        {"effective": value},
    )
```

## SERVICES — Servicios de red innecesarios deshabilitados

- Severidad: medium
- Referencia 22.04: Control interno (No aplica (control interno))
- Ref. CIS Ubuntu 24.04: TODO-VERIFICAR
- Umbrales: `config={"services": ["telnet.socket", "rsh.socket", "rlogin.socket", "rexec.socket", "vsftpd.service", "xinetd.service", "tftp.socket", "avahi-daemon.service", "cups.service"]}; evaluar con eval_unnecessary_services`
- Valor/evidencia en ejecución: En ejecución: Evaluation.observed, Evaluation.details, Evaluation.error y stdout/stderr de CommandResult; no existe un valor único estático.
- Nota: Control interno sin referencia CIS directa.
- Comando literal:
```sh
systemctl list-unit-files --state=enabled --type=service --no-pager --no-legend 2>/dev/null || true
systemctl list-unit-files --state=enabled --type=socket --no-pager --no-legend 2>/dev/null || true
```
- Condiciones de estado (función fuente):
```python
def eval_unnecessary_services(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    if not result.stdout.strip():
        return Evaluation(CheckStatus.NOT_EVALUATED, "systemctl no devolvió unidades habilitadas.")
    enabled = set()
    for line in result.stdout.splitlines():
        parts = line.split()
        if parts:
            enabled.add(parts[0].strip().lower())
    forbidden = {str(item).lower() for item in config.get("services", [])}
    found = sorted(enabled & forbidden)
    return Evaluation(
        CheckStatus.PASSED if not found else CheckStatus.FAILED,
        "Sin servicios de riesgo habilitados." if not found else f"Servicios habilitados: {', '.join(found)}",
        {"enabled_risky_services": found},
    )
```
