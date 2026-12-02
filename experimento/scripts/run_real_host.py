#!/usr/bin/env python3
"""Harness de investigación para ejecutar los controles por SSH en una VM autorizada.

Este script no levanta FastAPI ni PostgreSQL. Omite validate_audit_target solo
en este proceso de laboratorio; la protección del producto no se modifica.
"""

from __future__ import annotations

import argparse
import csv
import getpass
import hmac
import json
import os
import re
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.enums import AuthMethod  # noqa: E402
from app.reference_data import CONTROLS  # noqa: E402
from app.services.checks import CheckOutcome, run_check  # noqa: E402
from app.services.ssh_connector import (  # noqa: E402
    AuditConnectionError,
    CommandResult,
    HostKeyMismatch,
    SSHConnector,
    canonical_fingerprint,
    key_fingerprint,
)

OUTPUT_ROOT = REPO_ROOT / "experimento" / "real_vm"
RESULT_COLUMNS = (
    "control_code",
    "check_key",
    "status",
    "observed_value",
    "error_message",
    "duration_ms",
    "mode",
    "ubuntu_version",
    "checked_at_utc",
)


class LabRunnerError(Exception):
    """Error controlado sin incluir credenciales ni respuestas arbitrarias."""


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ejecutor de laboratorio para los 14 controles CIS por SSH."
    )
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--user", required=True)
    parser.add_argument("--fingerprint", required=True, help="Huella SSH esperada SHA256:...")
    parser.add_argument("--mode", choices=("unprivileged", "sudo"), required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args(argv)


def validate_arguments(args: argparse.Namespace) -> None:
    if not 1 <= args.port <= 65535:
        raise LabRunnerError("El puerto debe estar entre 1 y 65535.")
    if not args.fingerprint.startswith("SHA256:") or len(args.fingerprint) <= len("SHA256:"):
        raise LabRunnerError("La huella debe usar el formato SHA256:... .")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", args.label):
        raise LabRunnerError("Etiqueta inválida; use hasta 64 caracteres alfanuméricos, punto, guion o guion bajo.")


def wrap_command(command: str, mode: str) -> str:
    if mode == "sudo":
        # El comando de catálogo completo (script bash multilínea) debe ser un
        # único argumento de bash -c; no se antepone sudo a cada línea.
        return f"sudo -n bash -c {shlex.quote(command)}"
    return command


class ModeConnector:
    """Aplica el modo experimental sin alterar los comandos del catálogo."""

    def __init__(self, connector: Any, mode: str) -> None:
        self.connector = connector
        self.mode = mode
        self.commands: dict[str, str] = {}

    def run_command(self, command: str, check_key: str | None = None) -> CommandResult:
        actual = wrap_command(command, self.mode)
        if check_key:
            self.commands[check_key] = actual
        return self.connector.run_command(actual, check_key=check_key)


def assert_fingerprint_matches(expected: str, actual: str) -> None:
    if not hmac.compare_digest(canonical_fingerprint(expected), canonical_fingerprint(actual)):
        raise HostKeyMismatch("La huella SSH del host no coincide; no se enviaron comandos.")


def _connected_fingerprint(connector: SSHConnector) -> str:
    # Se comprueba la clave negociada antes de ejecutar comandos. Esto también
    # detecta una clave conocida localmente que no coincida con la huella fijada.
    client = connector._connect()
    transport = client.get_transport()
    if transport is None or not transport.is_active():
        raise AuditConnectionError("No se pudo establecer la conexión SSH.")
    return key_fingerprint(transport.get_remote_server_key())


def _lab_target_bypass(server: Any) -> Any:
    """Destino directo solo para la VM de laboratorio local del autor."""
    return SimpleNamespace(address=server.host)


def _redact(value: Any, secret: str) -> Any:
    if isinstance(value, str):
        return value.replace(secret, "[REDACTADO]") if secret else value
    if isinstance(value, dict):
        return {key: _redact(item, secret) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact(item, secret) for item in value]
    if isinstance(value, tuple):
        return tuple(_redact(item, secret) for item in value)
    return value


def _parse_ubuntu_version(stdout: str) -> str:
    values: dict[str, str] = {}
    for line in stdout.splitlines():
        key, separator, value = line.partition("=")
        if separator:
            values[key.strip()] = value.strip().strip('"')
    if values.get("PRETTY_NAME"):
        return values["PRETTY_NAME"]
    name = values.get("NAME", "Ubuntu")
    version = values.get("VERSION_ID", "desconocida")
    return f"{name} {version}"


def _control_view(item: dict[str, Any], number: int) -> SimpleNamespace:
    return SimpleNamespace(
        id=number,
        check_key=item["check_key"],
        config=item.get("config") or {},
    )


def _outcome_row(
    control_code: str,
    outcome: CheckOutcome,
    mode: str,
    ubuntu_version: str,
    checked_at: str,
    secret: str,
) -> dict[str, Any]:
    row = {
        "control_code": control_code,
        "check_key": outcome.check_key,
        "status": outcome.status.value,
        "observed_value": outcome.observed_value,
        "error_message": outcome.error_message or "",
        "duration_ms": outcome.duration_ms,
        "mode": mode,
        "ubuntu_version": ubuntu_version,
        "checked_at_utc": checked_at,
    }
    return _redact(row, secret)


def run_lab(
    args: argparse.Namespace,
    *,
    password: str,
    connector: Any | None = None,
    connector_factory: Callable[[Any, str], Any] = lambda server, secret: SSHConnector(server, secret),
    output_root: Path = OUTPUT_ROOT,
) -> Path:
    validate_arguments(args)
    if not password:
        raise LabRunnerError("La contraseña está vacía.")
    if password in args.label:
        raise LabRunnerError("La etiqueta no puede contener la contraseña.")

    run_dir = output_root / args.label
    if run_dir.exists() and not args.overwrite:
        raise LabRunnerError("Ya existe una corrida con esa etiqueta; use --overwrite para reemplazarla.")

    server = SimpleNamespace(
        host=args.host,
        port=args.port,
        username=args.user,
        auth_method=AuthMethod.PASSWORD,
        host_key_fingerprint=args.fingerprint,
    )
    active_connector = connector or connector_factory(server, password)
    # Excepción estrictamente local al arnés: no se modifica ni se llama la
    # política anti-SSRF del producto. Usar únicamente con la VM autorizada.
    bypass = patch("app.services.ssh_connector.validate_audit_target", _lab_target_bypass)
    mode_connector = ModeConnector(active_connector, args.mode)
    try:
        with bypass:
            actual_fingerprint = _connected_fingerprint(active_connector)
            assert_fingerprint_matches(args.fingerprint, actual_fingerprint)
            os_result = mode_connector.run_command("cat /etc/os-release", "host_os_release")
            ubuntu_version = _parse_ubuntu_version(os_result.stdout)

            run_dir.mkdir(parents=True, exist_ok=True)
            csv_path = run_dir / "resultados.csv"
            evidence_path = run_dir / "evidencia.jsonl"
            rows: list[dict[str, Any]] = []
            evidence_records: list[dict[str, Any]] = [
                _redact(
                    {
                        "record_type": "host_metadata",
                        "command": mode_connector.commands.get("host_os_release", ""),
                        "stdout": os_result.stdout,
                        "stderr": os_result.stderr,
                        "exit_status": os_result.exit_status,
                        "ubuntu_version": ubuntu_version,
                    },
                    password,
                )
            ]
            for number, item in enumerate(CONTROLS, start=1):
                control = _control_view(item, number)
                outcome = run_check(mode_connector, control)
                checked_at = datetime.now(timezone.utc).isoformat()
                row = _outcome_row(
                    item["code"], outcome, args.mode, ubuntu_version, checked_at, password
                )
                rows.append(row)
                evidence_records.append(
                    _redact(
                        {
                            "control_code": item["code"],
                            "check_key": item["check_key"],
                            "mode": args.mode,
                            "ubuntu_version": ubuntu_version,
                            "checked_at_utc": checked_at,
                            "command": mode_connector.commands.get(item["check_key"], ""),
                            "stdout": outcome.evidence.get("stdout", ""),
                            "stderr": outcome.evidence.get("stderr", ""),
                            "exit_status": outcome.evidence.get("exit_status"),
                            "error_message": outcome.error_message,
                        },
                        password,
                    )
                )

            with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=RESULT_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
            with evidence_path.open("w", encoding="utf-8") as handle:
                for record in evidence_records:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            return run_dir
    except HostKeyMismatch:
        raise
    except AuditConnectionError as exc:
        # No se propaga texto arbitrario de biblioteca/servidor a la terminal.
        raise LabRunnerError("Falló la conexión SSH o la autenticación; revise conectividad y credenciales.") from exc
    finally:
        try:
            active_connector.close()
        except Exception:  # noqa: BLE001 - nunca propagar mensajes arbitrarios del transporte
            pass


def main(
    argv: list[str] | None = None,
    *,
    connector_factory: Callable[[Any, str], Any] = lambda server, secret: SSHConnector(server, secret),
    output_root: Path = OUTPUT_ROOT,
    password_provider: Callable[[str], str] = getpass.getpass,
) -> int:
    args = parse_args(argv)
    validate_arguments(args)
    password = os.environ.get("CIS_SSH_PASSWORD")
    if password is None:
        password = password_provider("Contraseña SSH (no se guardará): ")
    try:
        run_dir = run_lab(
            args,
            password=password,
            connector_factory=connector_factory,
            output_root=output_root,
        )
    except HostKeyMismatch:
        print("Error: la huella SSH no coincide; no se enviaron comandos.", file=sys.stderr)
        return 2
    except LabRunnerError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except Exception:  # noqa: BLE001 - evita imprimir errores de transporte con datos sensibles
        print("Error inesperado del arnés SSH; revise la configuración sin compartir credenciales.", file=sys.stderr)
        return 2
    safe_path = _redact(str(run_dir / "resultados.csv"), password)
    print(f"Controles ejecutados: {len(CONTROLS)}. Resultados: {safe_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
