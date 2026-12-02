# Informe técnico reproducible: CIS Hardening Auditor

**Fecha de inspección:** 2026-12-01  
**Revisión local:** `b95ceea` (`loNuevo`), rama `main`.  
**Criterio:** se documenta lo que está en el árbol de trabajo, separando el producto, el experimento sintético y los borradores editoriales. Si no hay evidencia en el código o archivos revisados, se indica **NO ENCONTRADO**. Las cifras del experimento no representan una cohorte real.

## 1. ESTRUCTURA

### Árbol de directorios (hasta dos niveles)

```text
.
├── backend/
│   ├── app/                 API, configuración, modelos y servicios del motor
│   ├── alembic/             migraciones de PostgreSQL
│   ├── tests/               pruebas pytest
│   ├── requirements.txt     dependencias Python del backend
│   └── Dockerfile           imagen del backend
├── frontend/
│   ├── src/                 SPA React y TypeScript
│   ├── package.json         dependencias/scripts frontend
│   └── package-lock.json    árbol de dependencias npm resuelto
├── docker/
│   └── initdb/              SQL de inicialización de PostgreSQL
├── docs/
│   ├── scripts/             análisis y generación de documentos
│   ├── tablas/              resultados tabulares de la evaluación sintética
│   ├── figuras/             figuras para documentación/artículo
│   └── *.md                 instalación, operación, controles, pruebas, etc.
├── experimento/
│   ├── scripts/             generación/ejecución del experimento sintético
│   └── *.csv, *.jsonl       flota, controles, resultados y evidencias sintéticas
├── jmeter/
│   ├── plans/               planes de prueba de carga
│   ├── sql/                 preparación/verificación de datos de carga
│   └── reportes/            resultados JMeter guardados
├── n8n/
│   └── workflows/           flujos de automatización importables
├── publication/
│   ├── data/                catálogo para el anexo editorial
│   └── *.py                 generación del anexo y métricas de demo
├── streamlit_app/
│   ├── modules/             pantallas/módulos de un prototipo editorial ML/XAI
│   ├── utils/               generador de muestras sintéticas
│   └── train_model.py       entrenamiento experimental de clasificadores
├── ARTICULO DOCUMENTOS/    manuscritos, plantillas y scripts de documentos
├── docker-compose.yml
├── README.md
└── streamlit_app.py
```

La estructura de aplicación principal y los propósitos generales están descritos en el README ([README.md:L164](../README.md#L164), [README.md:L167](../README.md#L167), [README.md:L176](../README.md#L176)). El backend separa routers, `core`, `services`, `schemas`, modelos y migraciones; el motor está en `backend/app/services/checks.py` y el conector en `backend/app/services/ssh_connector.py` ([checks.py:L1](../backend/app/services/checks.py#L1), [ssh_connector.py:L1](../backend/app/services/ssh_connector.py#L1)). El directorio `experimento/` se describe como ejecución del motor real sobre hosts sintéticos en [experimento/README.md:L1](../experimento/README.md#L1). Los lenguajes identificables son Python (backend/scripts), TypeScript/JavaScript (frontend) y SQL (migraciones/inicialización); las cadenas Bash de comprobación se definen en Python ([README.md:L167](../README.md#L167), [checks.py:L18](../backend/app/services/checks.py#L18), [docker-compose.yml:L1](../docker-compose.yml#L1)). El árbol anterior omite dependencias vendorizadas/instaladas (`node_modules`, `.venv`, `publication/.libs`) y archivos generados temporales.

### Versión y runtimes

| Elemento | Evidencia y valor |
|---|---|
| Versión de aplicación | `1.0.0` en configuración ([config.py:L30](../backend/app/config.py#L30)). `frontend/package.json` también declara `1.0.0` ([package.json:L4](../frontend/package.json#L4)). |
| Python requerido en README | Python 3.11+ ([README.md:L93](../README.md#L93)). El contenedor declara `python:3.12-slim` ([Dockerfile:L1](../backend/Dockerfile#L1)). No hay `.python-version`, `pyproject.toml` ni lockfile Python: **NO ENCONTRADO**. |
| Python en este entorno de inspección | `3.12.10` (observado en el intérprete local); el documento histórico de pruebas registra Python `3.11.9` ([TESTING.md:L8](./TESTING.md#L8)). No son una única versión fijada por el proyecto. |
| FastAPI | `0.115.0`, fijado en `backend/requirements.txt` ([requirements.txt:L1](../backend/requirements.txt#L1)). |
| PostgreSQL | Compose usa la etiqueta móvil `postgres:17-alpine` ([docker-compose.yml:L5](../docker-compose.yml#L5)); `docs/TESTING.md` registra PostgreSQL `17.7` en un entorno de validación ([TESTING.md:L9](./TESTING.md#L9)). La etiqueta del contenedor no fija el patch release. |
| React | `18.3.1`, en `package.json` y lockfile ([package.json:L16](../frontend/package.json#L16), [package-lock.json:L14](../frontend/package-lock.json#L14)). |
| Otros runtimes | README requiere Node.js 20+; el informe histórico de pruebas registra Node 22.12.0 ([README.md:L93](../README.md#L93), [TESTING.md:L10](./TESTING.md#L10)). Compose fija la imagen n8n en `2.8.4` ([docker-compose.yml:L69](../docker-compose.yml#L69)). |

### Dependencias declaradas

`backend/requirements.txt` fija las dependencias directas de Python; no fija de forma independiente todos los paquetes transitivos. No existe lockfile Python (**NO ENCONTRADO**). Versiones tal como aparecen en el archivo ([requirements.txt:L1](../backend/requirements.txt#L1)):

```text
fastapi==0.115.0
uvicorn[standard]==0.30.6
python-multipart==0.0.12
SQLAlchemy==2.0.35
alembic==1.13.3
psycopg[binary]==3.2.3
pydantic==2.9.2
pydantic-settings==2.5.2
email-validator==2.2.0
croniter==5.0.1
python-jose[cryptography]==3.3.0
bcrypt==4.2.0
cryptography==43.0.1
paramiko==3.5.0
httpx==0.27.2
reportlab==4.1.0
python-docx==1.2.0
openpyxl==3.1.5
langchain-core==0.3.15
langchain-ollama==0.2.0
pytest==8.4.2
```

Dependencias directas frontend declaradas en `package.json` ([package.json:L11](../frontend/package.json#L11)):

| Producción | Versión | Desarrollo | Versión |
|---|---:|---|---:|
| `@tanstack/react-query` | 5.59.16 | `@types/react` | 18.3.12 |
| `clsx` | 2.1.1 | `@types/react-dom` | 18.3.1 |
| `lucide-react` | 0.468.0 | `@vitejs/plugin-react` | 4.3.3 |
| `react` | 18.3.1 | `autoprefixer` | 10.4.20 |
| `react-dom` | 18.3.1 | `postcss` | 8.4.49 |
| `react-router-dom` | 6.28.0 | `tailwindcss` | 3.4.15 |
| `recharts` | 2.13.3 | `typescript` | 5.6.3 |
|  |  | `vite` | 5.4.11 |

`package-lock.json` es un lockfile npm (formato `lockfileVersion: 3`) con **227 entradas de paquetes resueltas** en este snapshot, incluidos los transitivos ([package-lock.json:L4](../frontend/package-lock.json#L4)). Los siguientes son los requisitos del anexo editorial; expresan rangos y **no** versiones exactas ([publication/requirements.txt:L1](../publication/requirements.txt#L1)):

```text
streamlit>=1.35,<2
pandas>=2.1,<3
numpy>=1.26,<3
matplotlib>=3.8,<4
openpyxl>=3.1,<4
reportlab>=4.1,<5
psycopg[binary]>=3.2,<4
python-dotenv>=1.0,<2
Pillow>=10,<12
```

No hay un `requirements.txt` ni lockfile propio para `streamlit_app/`; su resolución exacta de dependencias es **NO ENCONTRADO**.

### Cómo ejecutar el motor y el experimento

El motor no tiene un comando CLI aislado documentado (**NO ENCONTRADO**). Se inicia el servicio FastAPI y se solicita una auditoría autorizada por API. Comandos de inicio en PowerShell, desde la raíz ([README.md:L98](../README.md#L98), [README.md:L107](../README.md#L107), [README.md:L110](../README.md#L110)):

```powershell
Copy-Item .env.example .env
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Una ejecución de auditoría se solicita con `POST /api/v1/audits`; requiere permiso `audits:execute` y queda como tarea de fondo ([audits.py:L107](../backend/app/api/v1/audits.py#L107), [audits.py:L115](../backend/app/api/v1/audits.py#L115), [audits.py:L216](../backend/app/api/v1/audits.py#L216)).

El generador experimental debe ejecutarse en Linux con permisos para `unshare`/mount namespace, overlayfs y los comandos requeridos. Desde la raíz del proyecto:

```bash
cd experimento
PYTHONPATH=../backend python3 scripts/build_dataset.py /ruta/de/salida
```

La forma de uso y requisitos están en [experimento/README.md:L37](../experimento/README.md#L37); el script requiere `unshare -m`, overlayfs y establece 20 segundos como timeout por proceso ([build_dataset.py:L39](../experimento/scripts/build_dataset.py#L39), [build_dataset.py:L304](../experimento/scripts/build_dataset.py#L304), [build_dataset.py:L319](../experimento/scripts/build_dataset.py#L319)). **Ese experimento no se puede reproducir con el mismo mecanismo en Windows**.

## 2. LOS 14 CONTROLES

### Convenciones comunes del evaluador

- Los comandos son constantes de solo lectura; cada control enlaza `check_key`, comando y función evaluadora en `CHECKS` ([checks.py:L399](../backend/app/services/checks.py#L399)).
- Los parsers comunes `_kv` y `_kv_equals` usan expresiones regulares ancladas por línea, insensibles a mayúsculas; no interpretan líneas comentadas cuando el comentario ocupa toda la línea, salvo las búsquedas PAM descritas más adelante ([checks.py:L92](../backend/app/services/checks.py#L92), [checks.py:L99](../backend/app/services/checks.py#L99)).
- `run_check` antepone `# cis-check:<check_key>`, registra `stdout`, `stderr`, estado de salida, truncamiento y fecha; incorpora `details` del evaluador. `observed_value` se limita a 1.000 caracteres y la evidencia guarda como máximo 8.000 bytes de stdout y 2.000 de stderr ([checks.py:L440](../backend/app/services/checks.py#L440), [checks.py:L459](../backend/app/services/checks.py#L459), [checks.py:L463](../backend/app/services/checks.py#L463)).
- Un `AuditConnectionError` o excepción del evaluador produce `not_evaluated` en `run_check`; no es una política específica de cada control ([checks.py:L481](../backend/app/services/checks.py#L481), [checks.py:L498](../backend/app/services/checks.py#L498)).
- La versión de benchmark declarada en catálogo es **CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0** ([reference_data.py:L28](../backend/app/reference_data.py#L28), [reference_data.py:L29](../backend/app/reference_data.py#L29)). Es la versión declarada, no una verificación independiente del contenido del benchmark.
- **Cobertura unitaria de evaluadores:** existe el test parametrizado `test_other_evaluators_have_pass_fail_and_applicable_states` en `backend/tests/test_checks.py`, que cubre PASS/FAIL para FW-ENABLED y FW-DEFAULT. FW-DEFAULT tiene además pruebas dedicadas para actividad efectiva, cadena INPUT, salidas no parseables y UFW ausente; no debe afirmarse que estos dos controles carecen de test unitario. El experimento sigue siendo una prueba adicional, no un sustituto de esos tests ([test_checks.py](../backend/tests/test_checks.py)).

### Comandos de recolección literales

Los cuatro controles SSH comparten `SSHD_PROBE`; los restantes usan la constante indicada. Código literal de `checks.py` ([checks.py:L18](../backend/app/services/checks.py#L18), [checks.py:L25](../backend/app/services/checks.py#L25), [checks.py:L33](../backend/app/services/checks.py#L33), [checks.py:L36](../backend/app/services/checks.py#L36), [checks.py:L45](../backend/app/services/checks.py#L45), [checks.py:L52](../backend/app/services/checks.py#L52), [checks.py:L58](../backend/app/services/checks.py#L58), [checks.py:L60](../backend/app/services/checks.py#L60), [checks.py:L64](../backend/app/services/checks.py#L64), [checks.py:L68](../backend/app/services/checks.py#L68), [checks.py:L70](../backend/app/services/checks.py#L70)):

```bash
# SSHD_PROBE
{ if command -v sshd >/dev/null 2>&1; then
  echo '__SSHD__=1';
  sshd -T 2>/dev/null || cat /etc/ssh/sshd_config 2>/dev/null;
else
  echo '__SSHD__=0';
fi; } | grep -Ei '^(__SSHD__=|permitrootlogin|maxauthtries|permitemptypasswords|passwordauthentication|pubkeyauthentication)' | tail -n 40

# PASSWORD_QUALITY
if [ -r /etc/security/pwquality.conf ]; then
  echo '__PWCONF__=1';
  grep -Eis '^[[:space:]]*(minlen|minclass|dcredit|ucredit|lcredit|ocredit|maxrepeat|retry)[[:space:]]*=' /etc/security/pwquality.conf || true;
else
  echo '__PWCONF__=0';
fi
grep -Eis 'pam_pwquality|pam_cracklib' /etc/pam.d/common-password 2>/dev/null || true

# ACCOUNT_LOCKOUT
grep -Eis 'pam_faillock|pam_tally2' /etc/pam.d/common-auth /etc/pam.d/common-account 2>/dev/null || true
grep -Eis '^[[:space:]]*(deny|unlock_time|fail_interval)[[:space:]]*=' /etc/security/faillock.conf 2>/dev/null || true

# FIREWALL_ENABLED
if command -v ufw >/dev/null 2>&1; then
  echo '__UFW__=1';
  systemctl is-enabled ufw 2>&1 || true;
  systemctl is-active ufw 2>&1 || true;
  grep -Eis '^ENABLED=' /etc/ufw/ufw.conf 2>/dev/null || true;
else
  echo '__UFW__=0';
fi

# FIREWALL_DEFAULT
if command -v ufw >/dev/null 2>&1; then
  echo '__UFW__=1';
  grep -Eis '^[[:space:]]*DEFAULT_(INPUT|FORWARD)_POLICY[[:space:]]*=' /etc/default/ufw 2>/dev/null || true;
else
  echo '__UFW__=0';
fi

# PENDING_UPDATES
if command -v apt-get >/dev/null 2>&1; then
  apt-get -s -o Debug::NoLocking=1 upgrade 2>/dev/null | awk '/^Inst / {c++} END {print "__PENDING__=" c+0}';
else
  echo '__APT__=0';
fi

# SHADOW_PERMISSIONS
stat -c '%a %U %G %n' /etc/shadow /etc/shadow- /etc/gshadow 2>&1 || true

# LOGGING_ENABLED
systemctl is-enabled rsyslog 2>&1 || true
systemctl is-active rsyslog 2>&1 || true
command -v rsyslogd 2>/dev/null || true

# AUDITD_ENABLED
systemctl is-enabled auditd 2>&1 || true
systemctl is-active auditd 2>&1 || true
command -v auditctl 2>/dev/null || true

# ASLR_ENABLED
sysctl -n kernel.randomize_va_space 2>/dev/null || true

# UNNECESSARY_SERVICES
systemctl list-unit-files --state=enabled --type=service --no-pager --no-legend 2>/dev/null || true
systemctl list-unit-files --state=enabled --type=socket --no-pager --no-legend 2>/dev/null || true
```

### Detalle control por control

La referencia, título, severidad, `check_key` y configuración se toman del catálogo `CONTROLS`:

1. **SSH-ROOT** — título: “Acceso SSH directo de root deshabilitado”; severidad **HIGH**; CIS `5.2.7`, CIS Ubuntu Linux 22.04 LTS v1.0.0. Inspecciona `sshd -T` o fallback `/etc/ssh/sshd_config` mediante `SSHD_PROBE`. Lógica literal: `value = _kv(stdout, "permitrootlogin")`; falta de directiva → **FAIL**; `value == "no"` → **PASS**; cualquier otro valor → **FAIL**. Sin OpenSSH → **N/A**; marca `__SSHD__` ausente/ilegible → **not_evaluated**. Observado: valor efectivo o “default”; evidencia: salida/errores y `effective`. Tests específicos de `eval_ssh_root_login`: **NO ENCONTRADO**. Fuentes: [reference_data.py:L119](../backend/app/reference_data.py#L119), [checks.py:L118](../backend/app/services/checks.py#L118), [checks.py:L18](../backend/app/services/checks.py#L18).

2. **SSH-MAXAUTH** — “SSH limita los intentos de autenticación”; **MEDIUM**; CIS `5.2.18`, v1.0.0. Mismo comando SSH, parámetro `MaxAuthTries`. Lógica: `number <= int(config.get("max", 4))` → **PASS**, si no → **FAIL**; falta valor (default efectivo asumido 6) o número inválido → **FAIL**. Sin OpenSSH → **N/A**; no se pudo leer `sshd` → **not_evaluated**. Observado: número y máximo, o default; evidencia agrega `effective`. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L151](../backend/app/reference_data.py#L151), [checks.py:L143](../backend/app/services/checks.py#L143).

3. **SSH-EMPTY** — “SSH rechaza contraseñas vacías”; **HIGH**; CIS `5.2.9`, v1.0.0. Mismo comando SSH, `PermitEmptyPasswords`. `value == "no"` → **PASS**, otro valor → **FAIL**; si la directiva no está presente asume default `no` y da **PASS**. Sin OpenSSH → **N/A**; fallo de lectura → **not_evaluated**. Observado: valor/default; evidencia registra stdout y estado evaluado. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L171](../backend/app/reference_data.py#L171), [checks.py:L168](../backend/app/services/checks.py#L168).

4. **SSH-KEYONLY** — “SSH prefiere autenticación por clave pública”; **MEDIUM**; referencia CIS **NO ENCONTRADO** (marcado como control interno, no exigencia universal CIS). Mismo comando SSH, lee `PasswordAuthentication` y `PubkeyAuthentication`. Lógica literal: `passed = password_auth == "no" and pubkey_auth != "no"` → **PASS**; si no → **FAIL**. Directiva de password ausente se considera `yes (default)`. Sin OpenSSH → **N/A**; no lectura → **not_evaluated**. Observado: ambos valores; evidencia agrega `password_authentication` y `pubkey_authentication`. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L192](../backend/app/reference_data.py#L192), [reference_data.py:L217](../backend/app/reference_data.py#L217), [checks.py:L188](../backend/app/services/checks.py#L188).

5. **AUTH-PWQUALITY** — “Requisitos de complejidad de contraseñas”; **HIGH**; CIS `5.4.1`, v1.0.0. Inspecciona `/etc/security/pwquality.conf` y `/etc/pam.d/common-password`; grep de PAM literal en el comando anterior. Lógica: si no es legible el archivo de configuración → **FAIL**; extrae `minlen` con `_kv_equals`; `minlen is None` → **FAIL**; `minlen >= int(config.get("minlen", 14)) and pam_present` → **PASS**, de otro modo **FAIL**. La función no devuelve N/A ni not_evaluated por contenido ordinario; errores lanzados se convierten en `not_evaluated` por `run_check`. Observado: mínimo y presencia de módulo; evidencia incluye `minlen` y `pam_module_present`. La detección PAM no descarta comentarios. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L221](../backend/app/reference_data.py#L221), [checks.py:L206](../backend/app/services/checks.py#L206), [checks.py:L25](../backend/app/services/checks.py#L25).

6. **AUTH-FAILLOCK** — “Bloqueo de cuentas por intentos fallidos”; **HIGH**; CIS `5.4.2`, v1.0.0. Inspecciona `/etc/pam.d/common-auth`, `/etc/pam.d/common-account` y `/etc/security/faillock.conf`. **PASS** solo si se detecta `pam_faillock`, `deny` está presente y `<= 5`, y `unlock_time` está presente y `>= 900`; de otro modo **FAIL**. La función no devuelve N/A/not_evaluated por contenido ordinario. `pam_tally2` aparece en el grep de recolección pero el evaluador solo exige `pam_faillock`. Observado: presencia, deny/unlock; evidencia contiene `pam_faillock`, `deny`, `unlock_time`. Cuenta comentarios PAM. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L246](../backend/app/reference_data.py#L246), [checks.py:L232](../backend/app/services/checks.py#L232), [checks.py:L33](../backend/app/services/checks.py#L33).

7. **FW-ENABLED** — “Firewall UFW habilitado”; **HIGH**; CIS `3.5.1.3`, v1.0.0. Inspecciona presencia de binario `ufw`, `systemctl is-enabled/is-active ufw` y `/etc/ufw/ufw.conf` (`ENABLED=`). **PASS** si `enabled_conf == "yes" and service_enabled and service_active`; si no, **FAIL**. UFW no instalado también es **FAIL** (a diferencia de FW-DEFAULT); la función no produce N/A/not_evaluated por salida normal. Observado: estado de configuración/servicio; evidencia agrega esos tres booleanos. Tiene PASS/FAIL parametrizados en `test_other_evaluators_have_pass_fail_and_applicable_states`. [reference_data.py:L271](../backend/app/reference_data.py#L271), [checks.py:L265](../backend/app/services/checks.py#L265), [test_checks.py](../backend/tests/test_checks.py).

8. **FW-DEFAULT** — “Política efectiva por defecto del firewall: denegar entrada”; **HIGH**; CIS `3.5.1.7`, v1.0.0. El comando recolecta `ufw status verbose`, `iptables -S INPUT` y `DEFAULT_INPUT_POLICY`/`DEFAULT_FORWARD_POLICY` de `/etc/default/ufw`. Sin UFW → **N/A**. Con UFW activo, **PASS** solo si `Default` declara `deny (incoming)` o `reject (incoming)`; con UFW inactivo, **PASS** solo si `iptables -S INPUT` declara `-P INPUT DROP` o `-P INPUT REJECT`. En los otros casos efectivos → **FAIL**. Si la fuente efectiva no se puede parsear (incluida salida inaccesible/sin privilegios) → **FAIL**, mensaje “No se puede demostrar la política efectiva de entrada”; no devuelve `not_evaluated` por salida normal. Los valores `DEFAULT_*` solo son informativos y nunca aprueban el control. Observado/evidencia: fuente, estado UFW, política efectiva y políticas configuradas informativas. Pruebas: test parametrizado PASS/FAIL/N/A y casos dedicados en `test_checks.py`, incluida la reproducción del falso positivo real. [reference_data.py:L293](../backend/app/reference_data.py#L293), [checks.py:L281](../backend/app/services/checks.py#L281), [test_checks.py](../backend/tests/test_checks.py).

9. **UPDATES** — “Actualizaciones y parches de seguridad instalados”; **HIGH**; CIS `1.9`, v1.0.0. El catálogo declara que CIS marca esta recomendación como manual y que el chequeo es automatización propia ([reference_data.py:L314](../backend/app/reference_data.py#L314), [reference_data.py:L335](../backend/app/reference_data.py#L335)). Ejecuta `apt-get -s -o Debug::NoLocking=1 upgrade` y cuenta líneas `Inst`. Sin `apt-get` → **N/A**; si no aparece `__PENDING__=<n>` → **not_evaluated**; **PASS** si `count <= max_pending` (0), **FAIL** si hay paquetes pendientes. Observado: contador y límite; evidencia agrega `pending`. Test unitario por control: **NO ENCONTRADO**. [checks.py:L52](../backend/app/services/checks.py#L52), [checks.py:L297](../backend/app/services/checks.py#L297).

10. **SHADOW-PERMS** — “Permisos restrictivos sobre `/etc/shadow`”; **HIGH**; CIS `6.1.5`, v1.0.0. Ejecuta literalmente `stat -c '%a %U %G %n' /etc/shadow /etc/shadow- /etc/gshadow`; busca la fila cuyo último campo sea `/etc/shadow`. Si no encuentra fila → **not_evaluated**; **PASS** si modo está en `640,600,400,000`, propietario `root` y grupo `shadow` o `root`; de otro modo **FAIL**. Observado: modo/owner/group; evidencia agrega esas claves. El bug `000`/`0` está presente (ver sección 3). Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L341](../backend/app/reference_data.py#L341), [checks.py:L58](../backend/app/services/checks.py#L58), [checks.py:L316](../backend/app/services/checks.py#L316).

11. **LOGGING** — “Servicio de registro rsyslog habilitado”; **MEDIUM**; CIS `4.2.2.2`, v1.0.0. Inspecciona `systemctl is-enabled rsyslog`, `is-active rsyslog` y `command -v rsyslogd`. **PASS** si `active and enabled and installed`; en otro caso **FAIL**. No hay N/A/not_evaluated específico del evaluador para salida ordinaria. Observado y evidencia: `installed`, `active`, `enabled`. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L362](../backend/app/reference_data.py#L362), [checks.py:L60](../backend/app/services/checks.py#L60), [checks.py:L344](../backend/app/services/checks.py#L344).

12. **AUDITD** — “auditd habilitado y activo”; **MEDIUM**; CIS `4.1.1.2`, v1.0.0. Inspecciona `systemctl is-enabled auditd`, `is-active auditd` y `command -v auditctl`. **PASS** si `active and enabled and installed`; si no, **FAIL**. Sin N/A/not_evaluated específico por contenido normal. Observado/evidencia: mismos tres booleanos. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L383](../backend/app/reference_data.py#L383), [checks.py:L64](../backend/app/services/checks.py#L64), [checks.py:L357](../backend/app/services/checks.py#L357).

13. **ASLR** — “Aleatorización del espacio de direcciones (ASLR)”; **MEDIUM**; CIS `1.5.1`, v1.0.0. Inspecciona salida literal de `sysctl -n kernel.randomize_va_space`. Salida vacía → **not_evaluated**; **PASS** si el texto coincide con `str(config.get("expected", 2))`, es decir `"2"`; otro valor → **FAIL**. Observado/evidencia: valor efectivo. Test unitario por control: **NO ENCONTRADO**. [reference_data.py:L404](../backend/app/reference_data.py#L404), [checks.py:L68](../backend/app/services/checks.py#L68), [checks.py:L370](../backend/app/services/checks.py#L370).

14. **SERVICES** — “Servicios de red innecesarios deshabilitados”; **MEDIUM**; referencia CIS directa **NO ENCONTRADO**; control interno inspirado en sección manual CIS 2.4 ([reference_data.py:L425](../backend/app/reference_data.py#L425), [reference_data.py:L458](../backend/app/reference_data.py#L458)). Inspecciona servicios y sockets habilitados con `systemctl list-unit-files`. Salida vacía → **not_evaluated**. Construye `enabled` con el primer token por línea e intersecta con `config["services"]`: si `found` está vacío → **PASS**; si no → **FAIL**. Observado/evidencia: lista `enabled_risky_services`. Test unitario por control: **NO ENCONTRADO**. [checks.py:L70](../backend/app/services/checks.py#L70), [checks.py:L382](../backend/app/services/checks.py#L382).

### Código literal de las tres funciones defectuosas

**SHADOW-PERMS**, literal del evaluador ([checks.py:L316](../backend/app/services/checks.py#L316)):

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
    allowed_modes = set(config.get("allowed_modes", ["640", "600", "400"]))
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

**AUTH-PWQUALITY**, literal ([checks.py:L206](../backend/app/services/checks.py#L206)):

```python
def eval_password_quality(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    minimum = int(config.get("minlen", 14))
    has_conf = "__PWCONF__=1" in result.stdout
    minlen_value = _kv_equals(result.stdout, "minlen")
    pam_present = bool(re.search(r"pam_(pwquality|cracklib)", result.stdout, re.I))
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

**AUTH-FAILLOCK**, literal ([checks.py:L232](../backend/app/services/checks.py#L232)):

```python
def eval_account_lockout(result: CommandResult, config: dict[str, Any]) -> Evaluation:
    text = result.stdout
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

## 3. BUGS CONOCIDOS Y PARCHE PROPUESTO (NO APLICADO)

Los tres defectos se confirman en los evaluadores y también se describen en el informe experimental: 55 falsos positivos de SHADOW-PERMS, 17 falsos negativos de AUTH-PWQUALITY y 8 de AUTH-FAILLOCK ([experimento/README.md:L32](../experimento/README.md#L32)).

### (a) SHADOW-PERMS: modo `000` leído como `0`

GNU `stat -c '%a'` puede representar permisos cero como el texto `"0"`, mientras el catálogo configura `"000"` ([reference_data.py:L350](../backend/app/reference_data.py#L350), [checks.py:L58](../backend/app/services/checks.py#L58)). El evaluador hace comparación textual directa `mode in allowed_modes` ([checks.py:L330](../backend/app/services/checks.py#L330)); por ello no acepta ese modo aunque esté configurado como permitido.

**Parche mínimo propuesto:** normalizar el modo tras parsearlo antes de comparar:

```python
mode = f"{int(target_line[0], 8):03o}"
```

Con la salida actual, `"0"` se normalizaría a `"000"`; los demás valores octales quedan normalizados a tres dígitos. No aplicado.

### (b) AUTH-PWQUALITY: cuenta directivas PAM comentadas

El recolector ejecuta `grep -Eis 'pam_pwquality|pam_cracklib' ...` sin excluir comentarios ([checks.py:L25](../backend/app/services/checks.py#L25)); el evaluador hace `re.search(r"pam_(pwquality|cracklib)", stdout, re.I)` sin anclar a línea activa ([checks.py:L210](../backend/app/services/checks.py#L210)). Una línea `# password requisite pam_pwquality.so` basta para `pam_present=True`.

**Parche mínimo propuesto:** evaluar solo líneas activas:

```python
active_text = "\n".join(
    line for line in result.stdout.splitlines()
    if line.lstrip().startswith("__") or not line.lstrip().startswith("#")
)
pam_present = bool(re.search(r"(?im)^[ \t]*(?!#)\S.*pam_(pwquality|cracklib)\b", active_text))
```

El marcador `__PWCONF__` se conserva. Alternativamente, parsear explícitamente solo la línea activa de `/etc/pam.d/common-password`. Añadir tests para comentario total, línea activa y archivo ausente. No aplicado.

### (c) AUTH-FAILLOCK: cuenta módulos y parámetros en líneas comentadas

La recolección PAM devuelve líneas que incluyan `pam_faillock` incluso si comienzan por `#` ([checks.py:L33](../backend/app/services/checks.py#L33)); el evaluador busca `pam_faillock` en cualquier parte del texto y el fallback `deny=(\d+)` / `unlock_time=(\d+)` también es no anclado ([checks.py:L234](../backend/app/services/checks.py#L234), [checks.py:L237](../backend/app/services/checks.py#L237)). Por tanto, tanto presencia como parámetros de líneas comentadas pueden influir en PASS.

**Parche mínimo propuesto:** antes de todas las búsquedas `has_faillock`, `deny` y `unlock_time`, formar `active_text` filtrando líneas cuyo primer carácter no blanco sea `#`; aplicar las regex sobre `active_text` en vez de `text`. Añadir tests que demuestren que comentarios no cuentan y que los parámetros activos sí. No aplicado.

## 4. GENERADOR SINTÉTICO

### Cohorte, arquetipos y entornos

`build_dataset.py` fija semilla base `20261104`, 40 hosts y seis rondas ([build_dataset.py:L34](../experimento/scripts/build_dataset.py#L34), [build_dataset.py:L35](../experimento/scripts/build_dataset.py#L35), [build_dataset.py:L36](../experimento/scripts/build_dataset.py#L36)). Los cuatro arquetipos codifican probabilidades base de cumplimiento: `hardened=0.90`, `partial=0.55`, `default_install=0.30`, `neglected=0.12`; las ponderaciones para asignarlos son 20/30/30/20 % ([build_dataset.py:L51](../experimento/scripts/build_dataset.py#L51), [build_dataset.py:L54](../experimento/scripts/build_dataset.py#L54)). Son parámetros del generador, no categorías observadas en una cohorte real.

Los entornos son `production`, `staging`, `development`, seleccionados con pesos 0.4/0.3/0.3 ([build_dataset.py:L50](../experimento/scripts/build_dataset.py#L50), [build_dataset.py:L336](../experimento/scripts/build_dataset.py#L336)). Cada host recibe una de cuatro áreas sintéticas; todos se etiquetan Ubuntu 24.04 LTS y hay una probabilidad de 5 % de no tener OpenSSH ([build_dataset.py:L48](../experimento/scripts/build_dataset.py#L48), [build_dataset.py:L337](../experimento/scripts/build_dataset.py#L337), [build_dataset.py:L338](../experimento/scripts/build_dataset.py#L338), [build_dataset.py:L346](../experimento/scripts/build_dataset.py#L346)). La probabilidad base de cada control se ajusta por control (por ejemplo auditd −0.25, actualizaciones −0.20 y ASLR +0.35) antes de generar la configuración ([build_dataset.py:L343](../experimento/scripts/build_dataset.py#L343)).

### Verdad esperada por control: código literal

El oráculo usa la configuración sembrada de forma independiente a la salida del evaluador. Este es el código literal de `ground_truth` ([build_dataset.py:L126](../experimento/scripts/build_dataset.py#L126)):

```python
def ground_truth(code: str, v: dict, ssh_installed: bool, fw_installed: bool = True) -> str:
    """Resultado esperado según el criterio documentado del control (independiente del evaluador)."""
    ssh_codes = {"SSH-ROOT", "SSH-MAXAUTH", "SSH-EMPTY", "SSH-KEYONLY"}
    if code in ssh_codes and not ssh_installed:
        return "not_applicable"
    P, F = "passed", "failed"
    if code == "SSH-ROOT":
        return P if v["v"] == "no" else F
    if code == "SSH-MAXAUTH":
        return P if v["v"] != "unset" and int(v["v"]) <= 4 else F
    if code == "SSH-EMPTY":
        return F if v["v"] == "yes" else P
    if code == "SSH-KEYONLY":
        return P if v["pw"] == "no" and v["pubkey"] != "no" else F
    if code == "AUTH-PWQUALITY":
        ok = v["conf"] and v["minlen"] is not None and not v["minlen_commented"] and v["minlen"] >= 14 \
            and v["pam"] and not v["pam_commented"]
        return P if ok else F
    if code == "AUTH-FAILLOCK":
        ok = v["pam"] and not v["pam_commented"] and v["deny"] is not None and v["deny"] <= 5 \
            and v["unlock"] is not None and v["unlock"] >= 900
        return P if ok else F
    if code == "FW-ENABLED":
        return P if v["installed"] and v["conf"] == "yes" and v["enabled"] and v["active"] else F
    if code == "FW-DEFAULT":
        # El criterio es la política de UFW: sin UFW instalado no hay política que evaluar (N/A).
        # (Corregido tras la corrida piloto: la primera versión asignaba passed/failed sin archivo de política.)
        if not fw_installed:
            return "not_applicable"
        return P if v["policy"] in ("DROP", "REJECT") else F
    if code == "UPDATES":
        return P if v["pending"] == 0 else F
    if code == "SHADOW-PERMS":
        return P if v["mode"] in ("640", "600", "400", "000") and v["owner"] == "root" and v["group"] in ("shadow", "root") else F
    if code in ("LOGGING", "AUDITD"):
        return P if v["installed"] and v["enabled"] and v["active"] else F
    if code == "ASLR":
        return P if v["v"] == 2 else F
    if code == "SERVICES":
        return P if not v["risky"] else F
    raise KeyError(code)
```

Este oráculo sintético hace explícito `FW-DEFAULT=N/A` si UFW no está instalado. La descripción corresponde a los datos sintéticos ya guardados. El evaluador actual conserva ese N/A, pero ahora exige evidencia de política efectiva con UFW activo o `iptables -S INPUT` con UFW inactivo; el oráculo/dataset y los resultados guardados no se modificaron ni regeneraron en esta corrección ([build_dataset.py:L150](../experimento/scripts/build_dataset.py#L150), [checks.py:L281](../backend/app/services/checks.py#L281)).

### Inyección de fallas y 163 filas no evaluadas

Las probabilidades declaradas son `P_OFFLINE=0.03` por host-ronda y `P_TIMEOUT=0.005` por control individual ([build_dataset.py:L37](../experimento/scripts/build_dataset.py#L37), [build_dataset.py:L38](../experimento/scripts/build_dataset.py#L38)). Cada host-ronda tiene un `Random` derivado de `f"{SEED}-run-{host_id}-{round}"`; la evolución usa otra semilla derivada ([build_dataset.py:L411](../experimento/scripts/build_dataset.py#L411), [build_dataset.py:L413](../experimento/scripts/build_dataset.py#L413)). Se calcula `offline = hrng.random() < P_OFFLINE` y se extrae de forma independiente cada control timeout con `hrng.random() < P_TIMEOUT` ([build_dataset.py:L376](../experimento/scripts/build_dataset.py#L376), [build_dataset.py:L377](../experimento/scripts/build_dataset.py#L377)).

Conteo observado en los archivos generados: 3.360 filas = `40 hosts × 6 rondas × 14 controles`; 154 filas afectadas por host offline equivalen a 11 host-rondas completas (`11 × 14`), y hay 9 timeouts individuales adicionales, total `154 + 9 = 163`. La probabilidad esperada no fuerza esos conteos: 3 % de 240 host-rondas es un valor esperado de 7,2, no el número realizado. En caso de host offline, la etiqueta `fault` prioriza `host_offline`; los timeouts simultáneos de ese host no se contabilizan aparte. Los resultados guardados confirman `host_offline=154`, `command_timeout=9`, 3.197 filas sin fallo inyectado y 163 `not_evaluated` ([metricas.json:L1](./tablas/metricas.json#L1), [metricas.json:L7](./tablas/metricas.json#L7), [metricas.json:L13](./tablas/metricas.json#L13)).

### Cambio de FW-DEFAULT y evolución entre rondas

El comentario del código dice que la primera versión asignaba pass/fail sin archivo de política, y que se cambió a N/A cuando UFW no está instalado ([build_dataset.py:L150](../experimento/scripts/build_dataset.py#L150)). El historial de `git` disponible no contiene una versión previa de este archivo que permita producir un diff de la corrección: el script aparece en el historial disponible con la corrección ya incorporada. Por eso el diff histórico del piloto es **NO ENCONTRADO**; no se debe inventar el contenido anterior. En una revisión posterior de un host real Ubuntu 24.04 se observó el falso positivo con UFW inactivo, `DEFAULT_INPUT_POLICY=DROP` y `-P INPUT ACCEPT`. El motor se corrigió para no inferir aplicación desde el archivo: consulta `ufw status verbose` cuando UFW está activo y usa la política de `iptables -S INPUT` cuando está inactivo. El valor configurado se conserva solo con fin informativo. Las fixtures simuladas mantienen los mismos veredictos GOOD=PASS y BAD=FAIL; los resultados sintéticos guardados no se tocaron y no se ejecutó una nueva corrida.

Para rondas 2–6, cada host evoluciona antes de auditarse: incumplimientos se corrigen con probabilidad por entorno (prod .30, staging .20, dev .10), multiplicada por 1.3 para severidad alta; controles que cumplen pueden regresar a fallo con probabilidad .03 (excepto UPDATES). Actualizaciones pendientes se vuelven a muestrear según entorno o aumentan entre 1 y 8 ([build_dataset.py:L55](../experimento/scripts/build_dataset.py#L55), [build_dataset.py:L356](../experimento/scripts/build_dataset.py#L356), [build_dataset.py:L360](../experimento/scripts/build_dataset.py#L360), [build_dataset.py:L361](../experimento/scripts/build_dataset.py#L361), [build_dataset.py:L363](../experimento/scripts/build_dataset.py#L363), [build_dataset.py:L367](../experimento/scripts/build_dataset.py#L367)).

## 5. EMULACIÓN Y LATENCIA

El experimento usa archivos reales de `/etc` en un overlay y ejecuta el motor real, pero reemplaza determinadas herramientas mediante symlinks a `shim.py` ([experimento/README.md:L8](../experimento/README.md#L8), [build_dataset.py:L282](../experimento/scripts/build_dataset.py#L282)). La README del experimento declara emulados systemctl, `sshd -T`, apt-get simulado y presencia de ejecutables; no es una máquina virtual Linux completa ([experimento/README.md:L9](../experimento/README.md#L9)).

### Fragmentos literales de `shim.py`

**Defaults y `sshd -T`:** ([shim.py:L16](../experimento/scripts/shim.py#L16), [shim.py:L29](../experimento/scripts/shim.py#L29))

```python
SSHD_DEFAULTS = {
    "permitrootlogin": "without-password",
    "maxauthtries": "6",
    "permitemptypasswords": "no",
    "passwordauthentication": "yes",
    "pubkeyauthentication": "yes",
}

if name == "sshd":
    if "-T" in args:
        cfg = dict(SSHD_DEFAULTS)
        seen = set()
        try:
            for line in open("/etc/ssh/sshd_config"):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split(None, 1)
                if len(parts) == 2:
                    k = parts[0].lower()
                    if k in SSHD_DEFAULTS and k not in seen:  # sshd: gana la primera aparición
                        cfg[k] = parts[1].split()[0].lower()
                        seen.add(k)
        except OSError:
            sys.exit(1)
        for k, v in cfg.items():
            print(f"{k} {v}")
    sys.exit(0)
```

El shim lee solo `/etc/ssh/sshd_config`; no implementa resolución real de `Include` ni ejecutar el binario OpenSSH. La misma configuración del experimento incluye una directiva Include, por lo que la simulación no equivale a `sshd -T` real ([build_dataset.py:L190](../experimento/scripts/build_dataset.py#L190), [shim.py:L34](../experimento/scripts/shim.py#L34)).

**systemctl:** ([shim.py:L50](../experimento/scripts/shim.py#L50))

```python
if name == "systemctl":
    if args and args[0] in ("is-enabled", "is-active"):
        u = unit(args[1])
        if args[0] == "is-enabled":
            if u is None or not u.get("installed"):
                print(f"Failed to get unit file state for {args[1]}.service: No such file or directory")
                sys.exit(1)
            print("enabled" if u["enabled"] else "disabled")
            sys.exit(0 if u["enabled"] else 1)
        else:
            print("active" if (u and u.get("active")) else "inactive")
            sys.exit(0 if (u and u.get("active")) else 3)
    if args and args[0] == "list-unit-files":
        kind = "socket" if "--type=socket" in args else "service"
        for uname in sorted(state["services"]):
            u = state["services"][uname]
            if u.get("installed") and u.get("enabled") and uname.endswith("." + kind):
                print(f"{uname:<40} enabled         enabled")
        sys.exit(0)
    sys.exit(0)
```

**apt-get simulado:** ([shim.py:L71](../experimento/scripts/shim.py#L71))

```python
if name == "apt-get":
    if "upgrade" in args:
        for i in range(int(state["pending_updates"])):
            print(f"Inst paquete{i:03d} [1.{i}-0ubuntu1] (1.{i}-0ubuntu1.1 Ubuntu:24.04/noble-updates [amd64])")
        print("Conf paquete000 (1.0-0ubuntu1.1)")
    sys.exit(0)
```

La presencia de ejecutables no se calcula en un “emulador command -v” separado: `render_host` construye `HD/bin`, incluye `systemctl` y `apt-get`, añade `sshd`, `ufw`, `rsyslogd` o `auditctl` según el estado y crea symlinks a `shim.py`; los comandos del motor encuentran esos nombres por `PATH` ([build_dataset.py:L282](../experimento/scripts/build_dataset.py#L282), [build_dataset.py:L284](../experimento/scripts/build_dataset.py#L284), [build_dataset.py:L286](../experimento/scripts/build_dataset.py#L286)). La comprobación de presencia se hace por `command -v` en el shell del motor ([checks.py:L18](../backend/app/services/checks.py#L18), [checks.py:L36](../backend/app/services/checks.py#L36)).

### Latencia observada; retardos artificiales

En `build_dataset.py` y `shim.py`: llamadas a `time.perf_counter()` y `subprocess.run()` miden tiempo de pared; **NO ENCONTRADO** `sleep()` o retardos fijos artificiales ([build_dataset.py:L318](../experimento/scripts/build_dataset.py#L318), [build_dataset.py:L319](../experimento/scripts/build_dataset.py#L319), [build_dataset.py:L321](../experimento/scripts/build_dataset.py#L321)). Los grupos abajo se calcularon de `check_results.csv`, 240 observaciones por control. Miden el coste de invocar `unshare`, montar el namespace/overlay, ejecutar shell y recolectar el resultado en este entorno; no son latencias de una red SSH ni una constante prometida por el software.

| Grupo medido | Controles y media aproximada |
|---|---|
| Rápido (~35–42 ms) | ASLR 35.21 ms; FW-DEFAULT 36.25 ms; SHADOW-PERMS 35.62 ms; AUTH-PWQUALITY 41.73 ms; AUTH-FAILLOCK 41.48 ms. |
| Intermedio (~97–102 ms) | UPDATES 97.33 ms; SSH-ROOT 102.50 ms; SSH-MAXAUTH 100.73 ms; SSH-EMPTY 101.55 ms; SSH-KEYONLY 100.57 ms. |
| Lento (~151–158 ms) | FW-ENABLED 151.23 ms; AUDITD 157.15 ms; LOGGING 158.30 ms; SERVICES 158.05 ms. |

El informe experimental redondea promedio total por control a ~99 ms y por auditoría a ~1,4 s ([experimento/README.md:L28](../experimento/README.md#L28)); para valores por control, usar los CSV generados y no interpretar los grupos como “sleep” incorporado.

## 6. CONECTOR SSH

- `connector_for_server` solo acepta modo SSH o simulado; exige `is_simulated` para modo simulado, y para SSH exige credencial, descifra el secreto y construye `SSHConnector` ([ssh_connector.py:L179](../backend/app/services/ssh_connector.py#L179)).
- Antes de conectar invoca `validate_audit_target`; la dirección validada se utiliza como hostname/IP conectado. Requiere huella registrada; `PinnedFingerprintPolicy` calcula SHA-256, canonicaliza `SHA256:` y compara con `hmac.compare_digest`; si no coincide rechaza la conexión ([ssh_connector.py:L68](../backend/app/services/ssh_connector.py#L68), [ssh_connector.py:L91](../backend/app/services/ssh_connector.py#L91), [ssh_connector.py:L98](../backend/app/services/ssh_connector.py#L98)).
- Paramiko recibe timeout de conexión/banner/auth de configuración (default 10 s) y timeout de canal/comando (default 20 s), sin ssh-agent ni búsqueda de claves automática; contraseña se usa para PASSWORD y si no, interpreta clave privada Ed25519/ECDSA/RSA sin passphrase ([ssh_connector.py:L108](../backend/app/services/ssh_connector.py#L108), [config.py:L65](../backend/app/config.py#L65)).
- El `test()` ejecuta `printf 'cis-audit-ok'`; cada control se ejecuta con `client.exec_command(command, timeout=..., get_pty=False)` ([ssh_connector.py:L132](../backend/app/services/ssh_connector.py#L132), [ssh_connector.py:L151](../backend/app/services/ssh_connector.py#L151)).
- **sudo:** **NO ENCONTRADO** en el conector ni en los comandos `CHECKS`; no invoca `sudo` ni escala privilegios. Los permisos efectivos son los del usuario SSH.
- Errores de autenticación, huella, conectividad y comandos se convierten a excepciones controladas (`AuditConnectionError`, `HostKeyMismatch`, `CommandExecutionError`); problemas de ejecución/timeout se devuelven como error de control y acaban como not_evaluated. La salida se limita a `ssh_max_output_bytes` (262.144 bytes por stream) y se marca `truncated` ([ssh_connector.py:L119](../backend/app/services/ssh_connector.py#L119), [ssh_connector.py:L160](../backend/app/services/ssh_connector.py#L160), [config.py:L67](../backend/app/config.py#L67)).
- Hay test de API que intenta loopback y verifica bloqueo/fallo cerrado, pero **no** test de conexión SSH exitosa contra servidor real; README y pruebas documentan que SSH real no se validó ([test_api.py:L135](../backend/tests/test_api.py#L135), [README.md:L204](../README.md#L204), [TESTING.md:L50](./TESTING.md#L50)).
- En el experimento sintético no se usa este conector: `NamespaceConnector.run_command` ejecuta localmente `unshare` y `bash`; la autenticación, huella, anti-SSRF y conexión SSH no se prueban ([build_dataset.py:L298](../experimento/scripts/build_dataset.py#L298), [build_dataset.py:L312](../experimento/scripts/build_dataset.py#L312), [experimento/README.md:L10](../experimento/README.md#L10)).

## 7. ANÁLISIS ESTADÍSTICO

### Script de bootstrap que está en el árbol de trabajo

Hay un `docs/scripts/bootstrap_by_host.py` y salida `docs/tablas/metricas_bootstrap_por_host.json`, pero ambos aparecen **sin seguimiento por Git** en el estado local al momento de inspección. El script declara 10.000 réplicas y seed 42 ([bootstrap_by_host.py:L15](./scripts/bootstrap_by_host.py#L15), [bootstrap_by_host.py:L16](./scripts/bootstrap_by_host.py#L16)); agrupa las filas limpias por host para preservar juntas las seis rondas/controles, excluyendo `injected_fault` ([bootstrap_by_host.py:L18](./scripts/bootstrap_by_host.py#L18), [bootstrap_by_host.py:L21](./scripts/bootstrap_by_host.py#L21)).

Fragmentos literales para las métricas binarias, cuantiles y el remuestreo ([bootstrap_by_host.py:L26](./scripts/bootstrap_by_host.py#L26), [bootstrap_by_host.py:L48](./scripts/bootstrap_by_host.py#L48), [bootstrap_by_host.py:L56](./scripts/bootstrap_by_host.py#L56)):

```python
def metricas(sample_rows: list[dict]) -> dict[str, float]:
    exact = sum(r["status"] == r["ground_truth"] for r in sample_rows) / len(sample_rows)
    binary = [r for r in sample_rows if r["status"] in ("passed", "failed") and r["ground_truth"] in ("passed", "failed")]
    tp = sum(r["status"] == "failed" and r["ground_truth"] == "failed" for r in binary)
    fp = sum(r["status"] == "failed" and r["ground_truth"] == "passed" for r in binary)
    fn = sum(r["status"] == "passed" and r["ground_truth"] == "failed" for r in binary)
    tn = sum(r["status"] == "passed" and r["ground_truth"] == "passed" for r in binary)
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    f1 = 2 * precision * recall / (precision + recall)
    accuracy = (tp + tn) / len(binary)
    return {"exact_agreement": exact, "binary_accuracy": accuracy, "precision_failed": precision, "recall_failed": recall, "f1_failed": f1}

def ci(values: list[float]) -> list[float]:
    values.sort()
    return [values[int(0.025 * REPS)], values[int(0.975 * REPS)]]

rng = random.Random(SEED)
boot = {key: [] for key in point}
for _ in range(REPS):
    sampled = [rng.choice(hosts) for _ in hosts]
    sample_rows = [row for host in sampled for row in by_host[host]]
    for key, value in metricas(sample_rows).items():
        boot[key].append(value)
```

Definiciones en uso: `TP` = incumplido predicho y verdad incumplida; `FP` = incumplido predicho y verdad aprobada; `FN` = aprobado predicho y verdad incumplida; `TN` = ambas aprobadas. Precisión = `TP/(TP+FP)`, sensibilidad/recall = `TP/(TP+FN)`, F1 = media armónica de precisión y recall. El script reporta acuerdo exacto de cuatro estados aparte, pero calcula estas métricas binarias sobre filas passed/failed.

El script calcula **kappa solo en la muestra original**; no incluye kappa en el bucle de bootstrap ni en `ci95` (**NO IMPLEMENTADO en ese script**). La fórmula literal del punto kappa es:

```python
accuracy = (tp + tn) / (tp + fp + fn + tn)
pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (tp + fp + fn + tn) ** 2
kappa = (accuracy - pe) / (1 - pe)
```

### IC solicitado para κ de Cohen

Lo calculé de forma independiente con el diseño cluster/host que describe el script: 40 host IDs muestreados con reemplazo por réplica; se mantienen juntas todas las filas limpias de cada host; se excluyen fallas inyectadas; κ se calcula sobre pares binarios PASS/FAIL, no N/A ni not_evaluated. Percentiles empíricos en índices `int(0.025*10000)` y `int(0.975*10000)`. Resultado:

| Métrica | Estimación |
|---|---:|
| Hosts originales / réplicas | 40 / 10.000 |
| Filas sin fallas inyectadas | 3.197 |
| Filas binarias usadas para κ | 3.126 |
| κ (motor contra oráculo sintético) | 0,9462478 |
| IC bootstrap percentil 95 % | **[0,9174120; 0,9724201]** |
| Seed | 42 |

La salida local guarda κ puntual `0.946247...`, pero no el intervalo de κ porque el script mencionado no lo calcula ([metricas.json:L36](./tablas/metricas.json#L36), [metricas_bootstrap_por_host.json:L43](./tablas/metricas_bootstrap_por_host.json#L43)). Este κ compara el resultado del motor con la **verdad sintética del generador**; no es acuerdo entre anotadores humanos. No se encontraron anotaciones de dos auditores ni cálculo de κ interevaluador: **NO ENCONTRADO**.

## 8. ESTADO DEL REPOSITORIO

| Elemento | Estado comprobado |
|---|---|
| Licencia del proyecto | Archivo `LICENSE`/`COPYING` en raíz: **NO ENCONTRADO**. Las licencias dentro de `publication/.libs` pertenecen a dependencias empaquetadas, no establecen por sí solas la licencia del proyecto. |
| README | Presente en la raíz y describe límites, arquitectura, instalación y pruebas ([README.md:L1](../README.md#L1)). |
| Tests | 18 pruebas backend. La primera ejecución falló durante importación porque el venv carecía de `python-multipart`, aunque estaba fijado en requirements. Instalé la versión declarada y ejecuté `backend\.venv\Scripts\python.exe -m pytest backend\tests -q`: **18 passed**, 79 warnings, en 46,56 s. El resultado previo guardado en `docs/TESTING.md` también declara 18 pasadas en otro entorno ([TESTING.md:L47](./TESTING.md#L47)). |
| Cobertura de tests de los 14 controles | Existe el test parametrizado `test_other_evaluators_have_pass_fail_and_applicable_states`, que incluye PASS/FAIL de FW-ENABLED y FW-DEFAULT; FW-DEFAULT tiene además casos dedicados para la política efectiva y salidas indeterminadas (`backend/tests/test_checks.py`). La suite también tiene tests de scoring/API; el experimento es una comprobación adicional, no sustituye tests unitarios de parsers. |
| Historial | `b95ceea loNuevo` es HEAD local; entre los commits previos figuran `704ea02 ultimas_mejoras`, `d02dd50 Pruebas de carga JMeter...`, `1bddfca Para el articulo` y `456414f Initial project upload` (historial Git local). |
| Diff del piloto FW-DEFAULT | **NO ENCONTRADO**: el comentario de corrección ya está en la versión disponible del generador y no hay un estado anterior confirmado para comparar. |
| Tags/releases | `git tag --list` no devuelve tags; GitHub Releases API devuelve lista vacía al consultar el repositorio el 2026-12-01 ([GitHub Releases API](https://api.github.com/repos/tato09salm/27.-Auditor-a-de-hardening/releases)). |
| DOI del software/repositorio | **NO ENCONTRADO** en archivos de citación ni configuración del repositorio. DOI citados en bibliografía de artículos no son DOI de este software. |

### Observaciones para citación científica

1. Presentar los datos del generador como evaluación sintética/controlada: 40 hosts, Ubuntu 24.04 de prueba, seis rondas, comandos reales sobre `/etc` overlay y emulación parcial de herramientas. No describirlos como mediciones de 50 hosts empresariales ([experimento/README.md:L6](../experimento/README.md#L6), [experimento/README.md:L13](../experimento/README.md#L13)).
2. Las métricas del experimento miden acuerdo contra un oráculo creado a partir del mismo estado sintetizado. No aportan etiquetas independientes de dos auditores.
3. Antes de reportar eficacia del producto, corregir y probar los defectos de comentarios PAM y normalización de permisos; indicar que las pruebas no validaron una sesión SSH real.
4. Distinguir el producto principal (motor determinista de 14 controles) de `streamlit_app/`, un prototipo separado con generador sintético y clasificadores tradicionales; no hay base en esos archivos para afirmar que el motor desplegado entrene una CNN ([train_model.py:L13](../streamlit_app/train_model.py#L13), [sample_generator.py:L17](../streamlit_app/utils/sample_generator.py#L17)).
