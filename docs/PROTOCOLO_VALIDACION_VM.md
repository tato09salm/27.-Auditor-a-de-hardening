# Protocolo de validación externa en máquinas virtuales

## Objetivo y alcance

Validar, en infraestructura separada del emulador, la ejecución del motor mediante el conector SSH real y contrastar los 12 controles que tienen referencia CIS declarada con OpenSCAP o Canonical Ubuntu Security Guide (USG). Este protocolo está pendiente; no se ejecutó como parte del experimento sintético y sus resultados no deben describirse como hallazgos observados.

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
