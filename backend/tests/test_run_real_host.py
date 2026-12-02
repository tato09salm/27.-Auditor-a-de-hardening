from __future__ import annotations

import csv
import json
import shlex
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parents[2] / "experimento" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import run_real_host as runner  # noqa: E402
from app.services.ssh_connector import AuditConnectionError, CommandResult, HostKeyMismatch  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def database():
    """The SSH harness tests use only a fake connector and need no database."""


EXPECTED_FINGERPRINT = "SHA256:PdyoGWi1Mc+tBu8oMnlfh0ueHKck0WMYuI6tMe7WAZQ"


def make_args(mode: str = "unprivileged", label: str = "test-run", overwrite: bool = False):
    return runner.parse_args(
        [
            "--host", "127.0.0.1", "--port", "2222", "--user", "usuario",
            "--fingerprint", EXPECTED_FINGERPRINT, "--mode", mode, "--label", label,
            *( ["--overwrite"] if overwrite else [] ),
        ]
    )


class FakeTransport:
    def __init__(self, key_bytes: bytes = b"laboratory-ed25519-public-key"):
        self.key_bytes = key_bytes

    def is_active(self):
        return True

    def get_remote_server_key(self):
        class FakeKey:
            def asbytes(self):
                return b"laboratory-ed25519-public-key"

        return FakeKey()


class FakeClient:
    def __init__(self):
        self.transport = FakeTransport()

    def get_transport(self):
        return self.transport


class FakeConnector:
    def __init__(self, password: str = "", connection_error: Exception | None = None):
        self.password = password
        self.connection_error = connection_error
        self.commands = []
        self.connect_calls = 0
        self.closed = False
        self._client = FakeClient()

    def _connect(self):
        self.connect_calls += 1
        if self.connection_error:
            raise self.connection_error
        return self._client

    def run_command(self, command: str, check_key: str | None = None):
        self.commands.append((command, check_key))
        if check_key == "host_os_release":
            out = 'NAME="Ubuntu"\nVERSION_ID="24.04"\nPRETTY_NAME="Ubuntu 24.04 LTS"\n'
        else:
            out = f"Observed fixture output {self.password}" if self.password else "Observed fixture output"
        return CommandResult(0, out, f"fixture stderr {self.password}", 7)

    def close(self):
        self.closed = True


def make_expected_fingerprint(fake: FakeConnector) -> str:
    key = fake._client.get_transport().get_remote_server_key()
    return runner.key_fingerprint(key)


def use_fake_fingerprint(monkeypatch, fake: FakeConnector):
    monkeypatch.setattr(runner, "_connected_fingerprint", lambda connector: make_expected_fingerprint(fake))


def test_unprivileged_runs_all_catalog_controls_and_writes_rows(tmp_path, monkeypatch):
    fake = FakeConnector()
    use_fake_fingerprint(monkeypatch, fake)
    args = make_args()
    args.fingerprint = make_expected_fingerprint(fake)

    run_dir = runner.run_lab(args, password="not-written", connector=fake, output_root=tmp_path)

    with (run_dir / "resultados.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 14
    assert {row["control_code"] for row in rows} == {item["code"] for item in runner.CONTROLS}
    assert all(row["mode"] == "unprivileged" for row in rows)
    assert all(row["ubuntu_version"] == "Ubuntu 24.04 LTS" for row in rows)
    assert len(fake.commands) == 15  # os-release + catorce controles
    assert all(not command.startswith("sudo ") for command, _ in fake.commands)
    evidence = [json.loads(line) for line in (run_dir / "evidencia.jsonl").read_text().splitlines()]
    assert len(evidence) == 15
    assert evidence[0]["record_type"] == "host_metadata"
    assert fake.closed


def test_sudo_quotes_entire_multiline_command_as_one_bash_argument(tmp_path, monkeypatch):
    fake = FakeConnector()
    use_fake_fingerprint(monkeypatch, fake)
    args = make_args(mode="sudo")
    args.fingerprint = make_expected_fingerprint(fake)

    runner.run_lab(args, password="secret", connector=fake, output_root=tmp_path)

    command, key = next((command, key) for command, key in fake.commands if key == "password_quality")
    parsed = shlex.split(command, posix=True)
    assert parsed[:4] == ["sudo", "-n", "bash", "-c"]
    assert parsed[4].startswith("# cis-check:password_quality\n")
    assert "if [ -r /etc/security/pwquality.conf ]" in parsed[4]
    assert "\n" in parsed[4]
    assert key == "password_quality"
    assert fake.commands[0] == ("sudo -n bash -c 'cat /etc/os-release'", "host_os_release")


def test_wrong_fingerprint_aborts_before_any_remote_command(tmp_path, monkeypatch):
    fake = FakeConnector()
    use_fake_fingerprint(monkeypatch, fake)
    args = make_args()

    with pytest.raises(HostKeyMismatch, match="no se enviaron comandos"):
        runner.run_lab(args, password="secret", connector=fake, output_root=tmp_path)

    assert fake.commands == []
    assert fake.closed
    assert not (tmp_path / args.label).exists()


def test_connection_failure_is_sanitized_and_does_not_write_outputs(tmp_path):
    sentinel = "secret-password-sentinel"
    fake = FakeConnector(connection_error=AuditConnectionError(f"failure {sentinel}"))
    args = make_args()

    with pytest.raises(runner.LabRunnerError) as error:
        runner.run_lab(args, password=sentinel, connector=fake, output_root=tmp_path)

    assert sentinel not in str(error.value)
    assert fake.closed
    assert not (tmp_path / args.label).exists()


def test_password_never_appears_in_terminal_or_saved_output(tmp_path, monkeypatch, capsys):
    sentinel = "secret-password-sentinel"
    fake = FakeConnector(password=sentinel)
    use_fake_fingerprint(monkeypatch, fake)
    args = make_args(label="redaction")
    args.fingerprint = make_expected_fingerprint(fake)
    monkeypatch.setenv("CIS_SSH_PASSWORD", sentinel)
    code = runner.main(
        [
            "--host", args.host, "--port", str(args.port), "--user", args.user,
            "--fingerprint", args.fingerprint, "--mode", args.mode, "--label", args.label,
        ],
        connector_factory=lambda server, password: fake,
        output_root=tmp_path,
        password_provider=lambda _prompt: pytest.fail("No se debe pedir contraseña si existe la variable"),
    )

    captured = capsys.readouterr()
    assert code == 0
    assert sentinel not in captured.out + captured.err
    run_dir = tmp_path / args.label
    saved = (run_dir / "resultados.csv").read_text(encoding="utf-8-sig")
    saved += (run_dir / "evidencia.jsonl").read_text(encoding="utf-8")
    assert sentinel not in saved
    assert "[REDACTADO]" in saved


def test_prompts_with_getpass_when_environment_password_is_absent(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("CIS_SSH_PASSWORD", raising=False)
    sentinel = "interactive-password-sentinel"
    fake = FakeConnector(password=sentinel)
    use_fake_fingerprint(monkeypatch, fake)
    args = make_args(label="interactive")
    args.fingerprint = make_expected_fingerprint(fake)
    prompts = []

    code = runner.main(
        [
            "--host", args.host, "--port", str(args.port), "--user", args.user,
            "--fingerprint", args.fingerprint, "--mode", args.mode, "--label", args.label,
        ],
        connector_factory=lambda server, password: fake,
        output_root=tmp_path,
        password_provider=lambda prompt: (prompts.append(prompt) or sentinel),
    )

    captured = capsys.readouterr()
    assert code == 0
    assert prompts == ["Contraseña SSH (no se guardará): "]
    assert sentinel not in captured.out + captured.err
    saved = (tmp_path / args.label / "evidencia.jsonl").read_text(encoding="utf-8")
    assert sentinel not in saved


def test_existing_label_requires_overwrite_before_connecting(tmp_path):
    args = make_args(label="already-there")
    run_dir = tmp_path / args.label
    run_dir.mkdir()
    sentinel_file = run_dir / "keep.txt"
    sentinel_file.write_text("existing run")
    fake = FakeConnector()

    with pytest.raises(runner.LabRunnerError, match="--overwrite"):
        runner.run_lab(args, password="secret", connector=fake, output_root=tmp_path)

    assert fake.connect_calls == 0
    assert sentinel_file.read_text() == "existing run"
