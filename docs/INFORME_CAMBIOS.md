# Informe de cambios

Fecha: 2026-12-02

## Estado por fases

- **Fase 0 — completada.** Se conservó el baseline sin alteraciones en `experimento/baseline_v0.1/`; commit `4754fe4` y tag local `v0.1-baseline`.
- **Fase 1 — completada.** Se añadieron pruebas parametrizadas. Antes del parche: 7 casos fallaron y 38 pasaron; los fallos reprodujeron el tratamiento de modos octales y texto comentado PAM. Commit `dcd5853`.
- **Fase 2 — código completado; ejecución experimental pendiente de Linux.** Se corrigieron los tres defectos solicitados. Suite completa: **64 passed**. Commit `a3219f4`, tag local `v0.2-fix`. WSL devolvió `WSL/E_ACCESSDENIED`; no se generaron ni simularon resultados v0.2. La comparación 80 → 0, regresión de estados, métricas y figuras v0.2 quedan TODO-VERIFICAR.
- **Fase 3 — análisis baseline y preparación completados; comparación v0.2 pendiente de Linux.** Se amplió bootstrap por host y se añadieron el análisis binomial, la instrumentación de invocaciones del shim, scripts de regresión y generadores de tablas/figuras. κ baseline: 0,9462478; IC 95 % [0,9174120; 0,9724201], coincidente con la referencia al redondeo. Exclusiones: 154 filas por 11 host-rondas offline y 9 timeouts; esperanzas 7,2 host-rondas offline y 16,03 filas timeout; p bilaterales 0,22006 y 0,08459. El código sortea timeout por control y host-ronda disponible. No se midió latencia instrumentada hasta poder ejecutar en Linux.
- **Fase 4 — no ejecutada.** No se adoptó el criterio alternativo de SHADOW-PERMS ni se creó `v0.3-sensibilidad`: la recomendación 6.1.5 no se pudo confirmar en una fuente primaria verificable. El criterio queda TODO-VERIFICAR.
- **Fase 5 — completada.** Se añadieron propuesta de licencia MIT marcada TODO-DECIDIR, metadatos de citación/Zenodo con DOI placeholder, lockfile, versión Python local (3.12.10), instrucciones y Makefile. Se fijó `postgres:17.7-alpine`; la etiqueta fue comprobada en Docker Hub. No hubo versión Linux de Python que registrar.
- **Fase 6 — completada.** Apéndice A en Markdown/CSV generado desde el catálogo y evaluadores; incluye las advertencias sobre FW, pam_tally2, controles internos y desajuste CIS 22.04/Ubuntu 24.04.
- **Fase 7 — completada como protocolo documental.** Se añadió el protocolo de validación de 10–15 VM; no se ejecutó.
- **Fase 8 — completada con cifras pendientes marcadas.** Se generaron las versiones completa y anónima y la portada desde el manuscrito fuente. La verificación automática reportó 0 discrepancias; los datos v0.2 permanecen marcados como pendientes. El validador encontró todas las citas y referencias emparejadas. La anonimización se comprobó por extracción de texto y metadatos. Se exportaron y revisaron visualmente las 9 páginas de cada artículo y la página de portada; la tabla comparativa se ajustó para empezar en una página nueva y repetir encabezado.
- **Fase 9 — suite completa aprobada y verificaciones del manuscrito realizadas.** Las figuras comparativas finales no pudieron regenerarse sin la ejecución v0.2 en Linux.

## Commits y tags

- Fase 0: `4754fe4` — tag `v0.1-baseline`
- Fase 1: `dcd5853`
- Fase 2: `a3219f4` — tag `v0.2-fix`
- Fase 3: `903764a`
- Fase 5: `6cbf27d`
- Fase 6: `7fb0787`
- Fase 7: `5b9cc8f`
- Herramientas de verificación de manuscrito: `ee8fd40`
- Fase 9 (este informe): ver commit de informe.
- No se hizo push ni se creó release. No existe tag `v1.0.0`; tampoco `v0.3-sensibilidad`.

## Verificación

- `PYTHONPATH=backend python -m pytest backend/tests -q --tb=short`: **64 passed, 79 warnings** (incluye avisos deprecados).
- `docs/scripts/verificar_cifras_articulo.py` con `Articulo_ES_v2.docx`: discrepancias **0**; estado v0.2 pendiente de ejecución en Linux.
- `docs/scripts/validar_citas_articulo.py`: citas sin referencia **0**; referencias no citadas **0**.
- No se modificaron el artículo fuente ni los otros documentos/scripts preexistentes del autor.

## TODO-VERIFICAR y pasos manuales

1. Ejecutar en Linux con `unshare -m` y overlayfs el dataset v0.2 con semillas 20261104/42, 40 hosts, 6 rondas y 10.000 réplicas; generar regresión, métricas, bootstrap, latencia y figuras; actualizar el artículo y repetir sus verificadores.
2. Verificar en fuente primaria la recomendación CIS 6.1.5 y la correspondencia de controles CIS para Ubuntu 24.04. Hasta entonces, conservar TODO-VERIFICAR y no adoptar la sensibilidad.
3. Verificar autores del DOI WPMC `10.1109/WPMC67460.2025.11351249`; se conserva TODO-VERIFICAR porque no se pudo resolver el registro oficial.
4. Elegir la licencia; crear manualmente la release `v1.0.0`, depositar en Zenodo, insertar el DOI real en `CITATION.cff` y en el artículo.
5. Ejecutar el protocolo de VM y revisión de referencias. El conector SSH real y `sudo` no fueron validados.

## Artefactos

Las copias del artículo se guardan en la raíz de `final/`: `Articulo_ES_v2.docx`, `Articulo_ES_v2_ANONIMO.docx` y `PORTADA_AUTORES.docx`. Las figuras incluidas son las del manuscrito original; las figuras nuevas dependen de la ejecución Linux pendiente.



