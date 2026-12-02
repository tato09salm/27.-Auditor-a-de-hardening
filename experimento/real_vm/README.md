# Ejecución manual en una VM real por SSH

Este arnés de investigación ejecuta `run_check` y los evaluadores reales del motor directamente a través de `SSHConnector`. No inicia FastAPI ni PostgreSQL. El autor debe ejecutar el script contra una VM de laboratorio autorizada; durante este trabajo no se contactó ningún host.

## Alcance y seguridad

- El script omite `validate_audit_target` exclusivamente en su proceso para alcanzar la VM local del laboratorio. La protección anti-SSRF del producto no se modifica y continúa activa en el flujo de la aplicación.
- Antes de enviar comandos, compara la clave SSH negociada con la huella `SHA256:...` indicada. Una diferencia aborta la corrida.
- La contraseña se lee de `CIS_SSH_PASSWORD` o se solicita de forma interactiva con `getpass`. No se pasa como argumento, no se almacena y se redacta en CSV/evidencia si apareciera en alguna respuesta del host.
- `unprivileged` envía cada script multilínea del catálogo tal cual. `sudo` es una variante experimental: envuelve el comando completo como `sudo -n bash -c <comando citado con shlex.quote>`. No antepone `sudo` a líneas individuales, pipes ni bloques `if`. Esto requiere que el usuario remoto pueda ejecutar sudo sin interacción; esa capacidad no forma parte del motor del producto.
- Ejecutar solo en una VM controlada por el autor. Este arnés no reemplaza la validación de destino ni la autorización requeridas en el producto.

## Requisitos

Windows PowerShell, Python del entorno backend, acceso SSH a la VM y permisos de lectura adecuados para las comprobaciones. El modo `sudo` requiere además `sudo -n` autorizado en el host remoto.

## Ejemplo PowerShell

Desde la raíz del repositorio (`27.-Auditor-a-de-hardening`), escriba la contraseña solo en la variable de entorno de la sesión y ejecute:

```powershell
$env:CIS_SSH_PASSWORD="<tu-contraseña>"
backend\.venv\Scripts\python.exe experimento\scripts\run_real_host.py `
  --host 127.0.0.1 `
  --port 2222 `
  --user usuario `
  --fingerprint "SHA256:PdyoGWi1Mc+tBu8oMnlfh0ueHKck0WMYuI6tMe7WAZQ" `
  --mode unprivileged `
  --label vm-ubuntu-24
Remove-Item Env:CIS_SSH_PASSWORD
```

Para la variante experimental con sudo, cambie a `--mode sudo`. No escriba la contraseña real en el historial, archivos, logs ni evidencia; el marcador del ejemplo debe sustituirse solo en la variable de sesión.

Si no define la variable, el programa la solicitará sin mostrar lo que escribe. Una etiqueta existente se rechaza; para reemplazar deliberadamente los dos archivos de resultados de esa etiqueta, agregue `--overwrite`.

## Archivos de salida

Se crean en `experimento/real_vm/<label>/`:

- `resultados.csv`: un registro por control con código, `check_key`, estado, valor observado, error, duración en ms, modo, versión Ubuntu y fecha UTC.
- `evidencia.jsonl`: stdout, stderr y código de salida de cada comando, incluida la lectura de `/etc/os-release`.

Las salidas pueden versionarse después de que el autor revise que no contengan información sensible del host. La contraseña no se guarda en esos archivos.

## Etiquetado manual independiente

`etiquetas_manuales.csv` es una plantilla vacía salvo el código del control. El autor debe anotar el resultado esperado y justificarlo manualmente, sin copiar el estado calculado por el motor. `comando_usado` debe registrar el comando o fuente observada durante esa revisión.
