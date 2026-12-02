"""Pruebas unitarias de los catorce evaluadores de controles."""

import pytest

from app.enums import CheckStatus
from app.services.ssh_connector import CommandResult
from app.services.checks import (
    eval_account_lockout, eval_aslr, eval_auditd_enabled, eval_firewall_default,
    eval_firewall_enabled, eval_logging_enabled, eval_password_quality,
    eval_pending_updates, eval_shadow_permissions, eval_ssh_empty_passwords,
    eval_ssh_max_auth_tries, eval_ssh_password_auth, eval_ssh_root_login,
    eval_unnecessary_services,
)


@pytest.fixture(scope="session", autouse=True)
def database():
    """Pure evaluator tests do not require the PostgreSQL integration fixture."""


def run(evaluator, stdout, config=None, stderr=""):
    return evaluator(CommandResult(0, stdout, stderr, 1), config or {})


@pytest.mark.parametrize("mode", ["0", "000", "400", "600", "640"])
def test_shadow_allowed_octal_modes(mode):
    config = {"allowed_modes": ["640", "600", "400", "000"]}
    assert run(eval_shadow_permissions, f"{mode} root shadow /etc/shadow\n", config).status == CheckStatus.PASSED


@pytest.mark.parametrize("mode", ["644", "660"])
def test_shadow_disallowed_modes(mode):
    assert run(eval_shadow_permissions, f"{mode} root shadow /etc/shadow\n").status == CheckStatus.FAILED


@pytest.mark.parametrize("owner,group", [("nobody", "shadow"), ("root", "users")])
def test_shadow_wrong_owner_or_group(owner, group):
    assert run(eval_shadow_permissions, f"640 {owner} {group} /etc/shadow\n").status == CheckStatus.FAILED


def test_shadow_missing_row_is_not_evaluated():
    assert run(eval_shadow_permissions, "", stderr="stat: missing").status == CheckStatus.NOT_EVALUATED


def test_shadow_non_octal_mode_fails_with_evidence():
    result = run(eval_shadow_permissions, "xyz root shadow /etc/shadow\n")
    assert result.status == CheckStatus.FAILED
    assert "inválido" in result.observed


@pytest.mark.parametrize("pam", ["password requisite pam_pwquality.so", "#password requisite pam_pwquality.so", "  # password requisite pam_pwquality.so", "\t# password requisite pam_pwquality.so", "password requisite pam_pwquality.so # disabled in next step"])
def test_password_quality_pam_comment_handling(pam):
    result = run(eval_password_quality, f"__PWCONF__=1\nminlen = 14\n{pam}\n")
    expected = CheckStatus.FAILED if pam.lstrip().startswith("#") else CheckStatus.PASSED
    assert result.status == expected


@pytest.mark.parametrize("line,expected", [("minlen = 14", CheckStatus.PASSED), ("minlen = 13", CheckStatus.FAILED), ("# minlen = 14", CheckStatus.FAILED)])
def test_password_quality_minlen(line, expected):
    assert run(eval_password_quality, f"__PWCONF__=1\n{line}\npam_pwquality.so\n").status == expected


def test_password_quality_missing_file_fails():
    assert run(eval_password_quality, "__PWCONF__=0\npam_pwquality.so").status == CheckStatus.FAILED


@pytest.mark.parametrize("pam,deny,unlock,expected", [
    ("auth required pam_faillock.so", "deny = 5", "unlock_time = 900", CheckStatus.PASSED),
    ("auth required pam_faillock.so", "deny = 6", "unlock_time = 900", CheckStatus.FAILED),
    ("auth required pam_faillock.so", "deny = 5", "unlock_time = 899", CheckStatus.FAILED),
    ("# auth required pam_faillock.so", "deny = 5", "unlock_time = 900", CheckStatus.FAILED),
    ("  # auth required pam_faillock.so", "deny = 5", "unlock_time = 900", CheckStatus.FAILED),
    ("\tauth required pam_faillock.so", "deny = 5", "unlock_time = 900", CheckStatus.PASSED),
    ("auth required pam_faillock.so deny=5 unlock_time=900", "# deny = 6", "# unlock_time = 1", CheckStatus.PASSED),
    ("auth required pam_faillock.so", "# deny = 5", "unlock_time = 900", CheckStatus.FAILED),
])
def test_account_lockout_active_settings(pam, deny, unlock, expected):
    output = f"{pam}\n{deny}\n{unlock}\n"
    assert run(eval_account_lockout, output).status == expected


def test_account_lockout_ignores_commented_fallback_arguments():
    output = "auth required pam_faillock.so\n# deny=5\n# unlock_time=900\n"
    assert run(eval_account_lockout, output).status == CheckStatus.FAILED


@pytest.mark.parametrize("evaluator,good,bad,na", [
    (eval_ssh_root_login, "__SSHD__=1\npermitrootlogin no", "__SSHD__=1\npermitrootlogin yes", "__SSHD__=0"),
    (eval_ssh_max_auth_tries, "__SSHD__=1\nmaxauthtries 4", "__SSHD__=1\nmaxauthtries 5", "__SSHD__=0"),
    (eval_ssh_empty_passwords, "__SSHD__=1\npermitemptypasswords no", "__SSHD__=1\npermitemptypasswords yes", "__SSHD__=0"),
    (eval_ssh_password_auth, "__SSHD__=1\npasswordauthentication no\npubkeyauthentication yes", "__SSHD__=1\npasswordauthentication yes", "__SSHD__=0"),
    (eval_firewall_enabled, "__UFW__=1\nENABLED=yes\nenabled\nactive", "__UFW__=0", None),
    (eval_firewall_default, "__UFW__=1\nDEFAULT_INPUT_POLICY=DROP", "__UFW__=1\nDEFAULT_INPUT_POLICY=ACCEPT", "__UFW__=0"),
    (eval_pending_updates, "__PENDING__=0", "__PENDING__=2", "__APT__=0"),
    (eval_logging_enabled, "enabled\nactive\n/usr/sbin/rsyslogd", "disabled\ninactive", None),
    (eval_auditd_enabled, "enabled\nactive\n/usr/sbin/auditctl", "disabled\ninactive", None),
    (eval_aslr, "2", "0", None),
    (eval_unnecessary_services, "ssh.service enabled", "telnet.socket enabled", None),
])
def test_other_evaluators_have_pass_fail_and_applicable_states(evaluator, good, bad, na):
    config = {"services": ["telnet.socket"]} if evaluator is eval_unnecessary_services else {}
    assert run(evaluator, good, config).status == CheckStatus.PASSED
    assert run(evaluator, bad, config).status == CheckStatus.FAILED
    if na is not None:
        expected = CheckStatus.NOT_APPLICABLE if na in ("__SSHD__=0", "__UFW__=0", "__APT__=0") else CheckStatus.FAILED
        assert run(evaluator, na).status == expected


@pytest.mark.parametrize("evaluator", [eval_ssh_root_login, eval_ssh_max_auth_tries, eval_ssh_empty_passwords, eval_ssh_password_auth])
def test_ssh_without_openssh_is_not_applicable(evaluator):
    assert run(evaluator, "__SSHD__=0").status == CheckStatus.NOT_APPLICABLE


def test_aslr_empty_and_services_empty_are_not_evaluated():
    assert run(eval_aslr, "").status == CheckStatus.NOT_EVALUATED
    assert run(eval_unnecessary_services, "").status == CheckStatus.NOT_EVALUATED


def test_updates_missing_apt_is_not_applicable():
    assert run(eval_pending_updates, "__APT__=0").status == CheckStatus.NOT_APPLICABLE
