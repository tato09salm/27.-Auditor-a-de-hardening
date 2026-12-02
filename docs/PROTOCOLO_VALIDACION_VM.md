# Protocolo de validación externa en máquinas virtuales

## Objetivo y alcance

Validar, en infraestructura separada del emulador, la ejecución del motor mediante el conector SSH real y contrastar los 12 controles que tienen referencia CIS declarada con OpenSCAP o Canonical Ubuntu Security Guide (USG). Este protocolo está pendiente; no se ejecutó como parte del experimento sintético y sus resultados no deben describirse como hallazgos observados.

## Controles del motor y escenarios existentes

En el repositorio, el código legible del control (`code`) identifica la regla en el catálogo y `check_key` identifica el evaluador del motor. No son nombres de reglas OpenSCAP/USG ni prueban equivalencia con ellas. Las referencias de la tabla son las declaradas en el catálogo para CIS Ubuntu Linux 22.04 LTS Benchmark v1.0.0; la correspondencia con CIS Ubuntu 24.04 debe verificarse por separado.

| Código del control | `check_key` del motor | Ref. CIS declarada |
|---|---|---|
| SSH-ROOT | `ssh_root_login` | 5.2.7 |
| SSH-MAXAUTH | `ssh_max_auth_tries` | 5.2.18 |
| SSH-EMPTY | `ssh_permit_empty_passwords` | 5.2.9 |
| SSH-KEYONLY | `ssh_password_authentication` | Interno |
| AUTH-PWQUALITY | `password_quality` | 5.4.1 |
| AUTH-FAILLOCK | `account_lockout` | 5.4.2 |
| FW-ENABLED | `firewall_enabled` | 3.5.1.3 |
| FW-DEFAULT | `firewall_default_deny` | 3.5.1.7 |
| UPDATES | `pending_updates` | 1.9 |
| SHADOW-PERMS | `shadow_permissions` | 6.1.5 |
| LOGGING | `logging_enabled` | 4.2.2.2 |
| AUDITD | `auditd_enabled` | 4.1.1.2 |
| ASLR | `aslr_enabled` | 1.5.1 |
| SERVICES | `unnecessary_services` | Interno |

El repositorio sí contiene resultados sintéticos etiquetados Ubuntu 24.04 LTS en `experimento/` (40 hosts, seis rondas) y una línea base en `experimento/baseline_v0.1/`. No son escenarios de máquinas virtuales ni validación del conector SSH real. Los escenarios/configuraciones del experimento se materializan al ejecutar `experimento/scripts/build_dataset.py`; para crear una salida nueva, consulte `experimento/README.md` y genere el contenido primero. El generador requiere Linux, permisos para `unshare`/overlayfs y dependencias del backend. Los ejemplos de `docs/ejemplos/` son reportes simulados, no escenarios de VM. No se encontró una cohorte o plantilla de VM Ubuntu 24.04 lista para ejecutar; la prueba en VM descrita abajo sigue pendiente.

## Cohorte

- 10–15 máquinas virtuales desechables, con Ubuntu 22.04 LTS y 24.04 LTS representados.
- Para cada versión: estados por defecto, endurecimiento parcial y endurecimiento completo según el perfil aplicable.
- Registrar imagen, versión exacta, paquetes, perfil CIS, fecha, arquitectura y cambios aplicados. Tomar una instantánea limpia antes de cada perfil.
- No exponer las VM a redes públicas. Usar cuentas de prueba y datos no sensibles.

## Ejecución y comparación

1. Validar el fingerprint SSH del host y ejecutar cada control con un usuario no privilegiado.
2. Repetir con `sudo` habilitado y comparar estados, errores, evidencia y cobertura. Registrar por separado los casos que exijan privilegios.
3. Ejecutar OpenSCAP con contenido compatible o Canonical USG en la misma instantánea. Mapear los 12 controles referenciados por identificador y documentar diferencias de versión; no asumir equivalencia de reglas.
4. Revisar manualmente SSH-KEYONLY y SERVICES, que son controles internos sin referencia CIS directa.
5. Repetir con concurrencia 1, 5 y 10 hosts; registrar duración por host y control, timeouts, errores de conexión y carga de la VM.
6. Repetir cada configuración al menos tres veces desde la misma instantánea para separar variación del sistema y del transporte.

## Hipótesis y riesgos que deben comprobarse

- `sshd -T` podría fallar sin privilegios. El fallback `cat /etc/ssh/sshd_config` no evalúa la semántica efectiva de `Include` ni de bloques `Match`.
- El emulador usado en el experimento tampoco resuelve `Include`; por ello, no puede confirmar la configuración SSH efectiva.
- El acceso mediante `sudo`, el conector SSH real y la equivalencia con OpenSCAP/USG no fueron validados en el estudio. Son trabajo futuro, no resultados.

## Evidencia a conservar

Guardar versiones y comandos exactos, perfiles, salidas nativas, logs del motor, códigos de salida, tiempos, tabla de correspondencias y decisiones de revisión manual. Anonimizar nombres/IP antes de publicar y conservar hashes de los artefactos sin reemplazar la evidencia original.
