"""Preflight checks that the inherited PATH cannot leak host tools into fixtures."""

import os
from pathlib import Path

CONTAMINATING_BINARIES = ("sshd", "ufw", "auditctl", "rsyslogd")


def find_contaminating_binaries(path_value: str) -> list[tuple[str, str]]:
    """Return (name, path) pairs for forbidden binaries found in PATH entries."""
    found = []
    for directory in path_value.split(os.pathsep):
        directory = directory or str(Path.cwd())
        for name in CONTAMINATING_BINARIES:
            candidate = Path(directory) / name
            if candidate.is_file():
                found.append((name, str(candidate)))
    return found


def require_clean_host_path(path_value: str) -> None:
    """Abort with actionable guidance when real host tools can shadow shims."""
    found = find_contaminating_binaries(path_value)
    if found:
        details = ", ".join(f"{name} ({location})" for name, location in found)
        raise SystemExit(
            "PATH heredado contaminado con binarios del anfitrión: "
            f"{details}. Use el PATH aislado documentado en experimento/README.md."
        )
