"""Preflight regression test for host binaries leaking into synthetic hosts."""

import sys
from pathlib import Path

import pytest

@pytest.fixture(scope="session", autouse=True)
def database():
    """Path preflight tests need no PostgreSQL integration database."""


SCRIPT_DIR = Path(__file__).resolve().parents[2] / "experimento" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

from path_guard import find_contaminating_binaries, require_clean_host_path  # noqa: E402


def test_abort_when_inherited_path_contains_real_host_binary(tmp_path):
    (tmp_path / "sshd").write_text("host sshd placeholder", encoding="utf-8")
    with pytest.raises(SystemExit, match="PATH heredado contaminado.*sshd"):
        require_clean_host_path(str(tmp_path))


def test_clean_path_has_no_contaminating_binaries(tmp_path):
    (tmp_path / "sysctl").write_text("shim-safe utility", encoding="utf-8")
    assert find_contaminating_binaries(str(tmp_path)) == []
    require_clean_host_path(str(tmp_path))
