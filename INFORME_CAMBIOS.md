# Informe de cambios

Fecha: 2026-12-02

## Tarea H: automatización de validación Día 2

- Se añadió el orquestador reanudable `experimento/scripts/run_vm_validation.py`, escenarios de estado, verificación previa, mediciones sudo/unprivileged y resultados OpenSCAP con hashes; `analyze_vm_validation.py` genera resumen y matriz por fuente. Los XML quedan ignorados por Git.
- Se documentó ejecución PowerShell y límite de diseño: una VM restaurada desde snapshot y una versión de Ubuntu. No se ejecutó el experimento ni se midió ninguna VM; no se afirman resultados.
- Se agregaron pruebas unitarias con transporte y VBoxManage simulados. Suite pytest completa: **87 passed, 79 warnings**. El experimento y la VM no se ejecutaron.

## Tarea I: espera de SSH y errores por par

- La espera de arranque valida el banner con TCP antes de Paramiko, usa un timeout configurable de 300 s, muestra progreso cada 30 s y silencia el logger de transporte durante la espera. Paramiko conecta con `banner_timeout=60` y conserva la verificación ED25519 fijada.
- Los fallos ahora identifican paso, estado, repetición y causa resumida sin contraseña; dejan fila de error y continúan. `--fail-fast` detiene el bucle y `--verbose` agrega el traceback redactado. Se agregaron pruebas de banners ausentes/reiniciados, timeout/progreso, registro, continuidad, fail-fast y redacción.
- Suite pytest completa: **92 passed, 79 warnings**. No se conectó a una VM ni a VBoxManage real.

## Tarea actual: arnés, estadística y artículo v3

- **Arnés:** `shim.py` usa `#!/usr/bin/env python3` y se registra ejecutable en Git. `build_dataset.py` comprueba el PATH heredado antes de crear resultados y aborta si encuentra `sshd`, `ufw`, `auditctl` o `rsyslogd` reales. Se añadieron pruebas para PATH contaminado y limpio.
- **Reproducción:** el Makefile y `experimento/README.md` establecen el PATH aislado `$PWD/.venv/bin:$HOME/sysbin:/usr/bin:/bin`, preparan `~/sysbin/sysctl` como enlace a `/usr/sbin/sysctl`, documentan cómo conservar PATH y `PYTHONPATH` al usar sudo, y fijan dependencias de análisis en `experimento/requirements-analysis.txt`. La contaminación de una primera ejecución produjo 75,8 % de concordancia; no se repitió el experimento en esta tarea.
- **Pruebas:** suite completa: **66 passed, 79 warnings**. No se ejecutó ni simuló el experimento; se usaron los artefactos v0.2 existentes, generados en Ubuntu 24.04.
- **Intervalos exactos:** Clopper–Pearson bilateral al 95 % desde las filas evaluables. v0.1: 80/3.197 discrepancias, 2,5023 % [1,9891 %; 3,1048 %], concordancia complementaria [96,8952 %; 98,0109 %]. v0.2: 0/3.197, 0 % [0 %; 0,1153 %], concordancia [99,8847 %; 100 %]. En la base binaria, v0.1: 80/3.126, 2,5592 % [2,0344 %; 3,1751 %]; v0.2: 0/3.126, 0 % [0 %; 0,1179 %]. Los datos y el método quedan en `docs/tablas/intervalos_discrepancia_cp.{json,md}`. Cuando no hay discrepancias en ninguna remuestra, el bootstrap por host produce IC degenerado de concordancia [1,00; 1,00]; el informe del artículo añade Clopper–Pearson para reflejar incertidumbre muestral.
- **Resultados v0.2 usados:** 3.197/3.197 concordancias; matriz TP=1.206, FP=0, FN=0, TN=1.920. La regresión fue 80→0 discrepancias; cambiaron 80 estados, todos dentro de los tres controles reparados, y hubo 0 cambios fuera de alcance. De 3.360 filas, 163 no se evaluaron: 154 por host offline (11 host-rondas) y 9 por timeout. Bootstrap: 10.000 réplicas, semilla 42. La concordancia perfecta es contra un oráculo que comparte umbrales con el motor y no demuestra corrección en servidores reales.
- **Latencia:** v0.1 (98,9 ms) y v0.2 fueron medidos en máquinas distintas y no son comparables. El modelo de v0.2 es 672,794 ms + 337,467 ms por invocación del shim, n=3.197; grupos de 0/1/2 llamadas: 1.213/1.095/889. Describe el arnés en la VM, no el rendimiento aislado del motor. Especificaciones registradas: Ubuntu 24.04.5 LTS, kernel 6.8.0-147-generic, Python 3.12.3, 4 vCPU (Intel Core i7-13645HX anfitrión), 5,8 GiB RAM.
- **Artículo:** se generaron `Articulo_ES_v3.docx` y `Articulo_ES_v3_ANONIMO.docx` desde v2. Se actualizaron resumen, RQ1/RQ2, resultados, Tabla 4, Tabla 5, Figuras 1 y 2, limitaciones y Apéndice A completo con Tabla 7. Se usó Word para insertar las figuras finales porque la exportación de los dibujos heredados las recortaba. El apéndice evita dejar aislado el paréntesis final de su última función. La versión anónima no conserva nombres, correo, afiliación ni nombre del repositorio; su referencia [9] queda como «Repositorio anónimo del proyecto (código, pruebas y artefactos del experimento; enlace facilitado en la plataforma de envío)».
- **Validación:** `verificar_cifras_articulo.py` reportó 0 discrepancias para ambas versiones; `validar_citas_articulo.py` no encontró citas sin referencia ni referencias no citadas. Búsqueda de `TODO` en el contenido de ambos DOCX: 0. Se exportaron y revisaron visualmente las 23 páginas de cada versión; las dos figuras se ven completas. El validador de cifras encontró una mención bibliográfica de Wazuh (44 %→59 %) además de las métricas experimentales; corresponde al antecedente citado [12], no al dataset.

## Estado de las fases anteriores

- Fase 0: baseline preservado en `experimento/baseline_v0.1/`; commit `4754fe4`, tag local `v0.1-baseline`.
- Fase 1: pruebas que reprodujeron los tres defectos; commit `dcd5853`.
- Fase 2: correcciones y suite aprobada; commit `a3219f4`, tag local `v0.2-fix`.
- Fase 3: análisis y artefactos v0.2; commit `903764a`.
- Fase 4: no ejecutada; no se adopta el criterio «0640 o más restrictivo» hasta verificar CIS 6.1.5 en fuente primaria; no existe tag `v0.3-sensibilidad`.
- Fase 5: reproducibilidad y metadatos; commit `6cbf27d`.
- Fase 6: Apéndice A generado desde el código; commit `7fb0787`.
- Fase 7: protocolo de validación externa documentado, no ejecutado; commit `5b9cc8f`.
- Utilidades de verificación de manuscrito: commit `ee8fd40`.
- La tarea actual se cierra con el único commit local de esta tarea, `Harden experiment harness and finalize v0.2 article` (HEAD en `SW_DIR`); no se hizo push ni se creó release.

## Pendientes manuales

1. Elegir la licencia; `LICENSE` mantiene la propuesta MIT como `TODO-DECIDIR`.
2. Crear manualmente la release `v1.0.0` y el depósito en Zenodo; insertar el DOI real en `CITATION.cff` y en el manuscrito completo.
3. Ejecutar el protocolo de VM contra OpenSCAP/USG y validar el conector SSH real y sudo.
4. Verificar CIS 6.1.5 antes de adoptar el criterio alternativo de SHADOW-PERMS.
5. Antes del envío, sustituir el marcador anónimo de [9] por el enlace proporcionado por la plataforma.
6. Revisar referencias y la correspondencia CIS Ubuntu 22.04/24.04 en fuente oficial. El manuscrito no deja marcadores TODO; el informe registra esta tarea pendiente.

No se modificaron `Articulo_ES.docx`, los documentos previos del autor ni los scripts anteriores de formato. Los artículos nuevos permanecen en la raíz de `final/`; el experimento no se reejecutó.

## Tarea E — Arnés SSH de laboratorio

- Se añadió `experimento/scripts/run_real_host.py`, que importa el `SSHConnector` real, `CONTROLS` y `run_check`, y permite los modos `unprivileged` y `sudo`. No inicia FastAPI/PostgreSQL. El bypass de `validate_audit_target` está limitado al proceso del arnés de laboratorio; la comprobación anti-SSRF del producto no se tocó.
- La clave SSH negociada se compara con la huella fijada antes de enviar comandos. La contraseña procede solo de `CIS_SSH_PASSWORD` o `getpass`; se redacta de stdout/stderr, evidencia y CSV y no se guarda. Sudo envuelve el comando multilínea completo con `sudo -n bash -c` y `shlex.quote`.
- La salida por etiqueta registra un CSV por control y evidencia JSONL con las salidas de cada comando, incluida la versión de `/etc/os-release`. Etiquetas existentes requieren `--overwrite`. Se añadió la plantilla de 14 controles para anotación manual independiente.
- Verificación de esta tarea: 7 pruebas nuevas con conector falso y suite completa **73 passed, 79 warnings**. No se ejecutó `run_real_host.py` contra un host. No se modificó `.gitignore`: los secretos solo se leen desde el entorno o `getpass`, y el `.gitignore` existente ya excluye `.env`, claves PEM y `.key`; las salidas del arnés permanecen versionables.
- La tarea se registra en un único commit local en `SW_DIR`; sin push.

## Tarea F — Política efectiva para FW-DEFAULT

- Hallazgo informado desde un host real Ubuntu 24.04: `ufw status` inactivo y `iptables -S INPUT` con `-P INPUT ACCEPT`, mientras `/etc/default/ufw` declaraba `DEFAULT_INPUT_POLICY=DROP`. El criterio anterior podía marcar PASS leyendo solo la configuración; era un falso positivo.
- El comando de `FW-DEFAULT` ahora recolecta `ufw status verbose`, `iptables -S INPUT` y los dos `DEFAULT_*` configurados bajo marcadores. El evaluador usa `Default (incoming)` de UFW si está activo; si está inactivo usa la política efectiva de INPUT. Configuración estática solo informativa. Sin evidencia parseable, devuelve FAIL con “No se puede demostrar la política efectiva de entrada”; si UFW no está instalado conserva N/A.
- `FW-ENABLED` no cambió. GOOD/BAD de la fixture simulada conservan sus veredictos PASS/FAIL con el formato de salida nuevo. No se modificó el oráculo/dataset ni los resultados sintéticos guardados; no se ejecutó el experimento ni host alguno, y `experimento/real_vm/` quedó intacto.
- Se actualizaron los criterios en `CONTROLS.md`, Apéndice A Markdown/CSV, catálogo, CSV de publicación, fuente del artículo e informe técnico. Este último reconoce el test parametrizado existente para FW-ENABLED/FW-DEFAULT y los nuevos casos dedicados de FW-DEFAULT.
- Suite completa: **80 passed, 79 warnings**. Los datos de `experimento/real_vm/` no se incluyeron ni modificaron. Cierre con un único commit local; sin push.

## Tarea G — Cierre del Día 1 en el artículo

- **A0, cadena de v3:** `docs/scripts/build_article_v3.py` parte de `Articulo_ES_v2.docx` y artefactos v0.2; no lee `docs/scripts/articulo.md` para reconstruir el cuerpo. El script actualiza el manuscrito, tablas y apéndice. Su función `load_figures` retira los dibujos del DOCX por problemas de recorte; el registro de v3 indica que las figuras finales se reinsertaron manualmente en Word. Luego `build_anonymous()` crea la versión anónima desde la completa. Los scripts de formato de `final/` y `_anon2.py` pertenecen a documentos previos (`Articulo_ES.docx`/`Articulo_ES_anonimizado.docx`), no a esta cadena.
- **A0, comparación v2→v3:** v2 pesa 5.298.209 bytes y v3 3.890.261 (−1.407.948). Ambos contienen 2 figuras visibles y 2 ecuaciones; ambos definen 31 estilos. V3 conserva las dos figuras visibles y las dos ecuaciones. Sin embargo, las figuras se reexportaron a 1.315×657 px cada una, desde 2.139×1.359 y 2.079×1.359 px en v2: no desaparecieron, pero sí bajó su resolución raster. El paquete pasó de 8 a 2 medios (seis archivos no eran usados por dibujos del documento) y de 8 a 6 variantes de fuentes incrustadas; el ahorro comprimido de medios y fuentes explica aproximadamente la caída de tamaño. Se detectaron cambios heredados en cuatro definiciones de estilo (Normal, Textoindependiente, Título 1 y Título 2) y variantes tipográficas incrustadas, con posible sustitución de fuente según el equipo.
- **v4:** se creó desde una copia de v3, porque la cadena de construcción no permite regenerarlo desde la fuente Markdown sin reconstruir el artículo y cambiar otros elementos. Se añadieron el estudio de caso y su tabla (Tabla 7; el resumen del apéndice pasa a Tabla 8), la corrección de alcance y FW-DEFAULT, y la frase de resumen/conclusión. La fila OpenSCAP de la Tabla 1 quedó igual. Comparación v3→v4: párrafos 665→672, tablas 8→9, figuras 2→2, estilos 31→31 y ecuaciones 2→2. La versión anónima quedó sin nombres, afiliaciones, correo ni propiedades de autor/título del documento. En Word se revisaron la portada y la última página del apéndice; no se generó un render PDF página por página porque LibreOffice no está disponible en este Windows.
- **Apéndice y validadores:** Apéndice A regenerado con `docs/scripts/generar_apendice.py` desde `CONTROLS`, `CHECKS` y `eval_*`; FW-DEFAULT consulta política efectiva UFW/INPUT, falla si no hay evidencia parseable y sigue devolviendo N/A si UFW no está instalado. En v4, `validar_citas_articulo.py`: 0 citas sin referencia y 0 referencias no citadas; `verificar_cifras_articulo.py`: 0 discrepancias.
- **Pruebas de backend:** la primera corrida de `python -m pytest backend/tests -q` recolectó 80 casos; 62 pasaron y 18 no pudieron inicializarse porque se denegó el acceso al PostgreSQL local en 127.0.0.1:5432. Se repitió la misma suite con el acceso autorizado a ese servicio local: **80 passed, 79 warnings**. No se ejecutó el experimento ni se conectó a la VM.
- **Entregables DOCX fuera de Git:** `final/Articulo_ES_v4.docx` y `final/Articulo_ES_v4_ANONIMO.docx`. Los DOCX anteriores no se sobrescribieron. La validación preliminar se informa como caso único y no como generalización.
