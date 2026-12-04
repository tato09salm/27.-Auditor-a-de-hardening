from __future__ import annotations
import csv, importlib.util, sys
from pathlib import Path
import pytest

SCRIPTS=Path(__file__).resolve().parents[2]/"experimento/scripts"
sys.path.insert(0,str(SCRIPTS))
import run_vm_validation as vm
import analyze_vm_validation as analysis

@pytest.fixture(scope="session",autouse=True)
def database():
    """These unit tests mock SSH and VBoxManage and need no database."""

def test_interleaved_plan_and_dry_run(capsys):
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","2","--states","sshroot-pass","sshroot-fail","--dry-run"])
    assert vm.run(args)==0
    assert [x.split()[0] for x in capsys.readouterr().out.splitlines()]==["rep=1","rep=1","rep=2","rep=2"]

def test_oscap_parser_handles_cr_and_missing_rule():
    assert vm.parse_oscap("Title\r\nResult  pass\r\n","some_rule")=="pass"
    assert vm.parse_oscap("Error: rule not in profile\r\n","some_rule")=="error"
    assert vm.parse_oscap("Rule some_rule not found in profile\n","some_rule")=="error"

def test_transport_banner_retries(monkeypatch):
    class Client:
        def set_missing_host_key_policy(self,_): pass
        def connect(self,*a,**kw): raise vm.paramiko.SSHException("Error reading SSH protocol banner")
        def close(self): pass
    now=[0]
    sleeps=[]
    args=vm.parse_args(["--fingerprint","SHA256:abc"])
    with pytest.raises(RuntimeError,match="240 s"):
        vm.ssh_connect(args,"sensitive",client_factory=Client,clock=lambda: now[0],sleep=lambda n:(sleeps.append(n),now.__setitem__(0,now[0]+n)),timeout=240)
    assert 5 in sleeps

def test_analysis_agreement_and_source_separated_matrix():
    rows=[dict(state_id="x",control_code="C",rep="1",scenario_expected="pass",truth_source="cac",verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="failed",oscap_result="pass"),
          dict(state_id="y",control_code="C",rep="1",scenario_expected="fail",truth_source="own",verify_ok="ok",engine_sudo_status="failed",engine_unpriv_status="passed",oscap_result="fail"),
          dict(state_id="baseline",control_code="C",rep="1",scenario_expected="baseline",truth_source="none",verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="passed",oscap_result="pass")]
    summary,matrix=analysis.analyze(rows)
    result=next(r for r in summary if r["state_id"]=="x")
    assert result["concordancia_sudo"]=="true"
    assert result["concordancia_unprivileged"]=="false"
    assert {(r["truth_source"],r["evaluator"]) for r in matrix}=={(s,e) for s in ("cac","own") for e in ("engine_sudo","engine_unprivileged","oscap")}
    assert sum(r["true_pass"]+r["true_fail"]+r["false_pass"]+r["false_fail"] for r in matrix)==6

def test_resume_only_skips_complete_pairs(tmp_path):
    path=tmp_path/"corridas.csv"
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["state_id","rep","verify_ok","engine_sudo_status","engine_unpriv_status","oscap_result"]); writer.writeheader()
        writer.writerow(dict(state_id="done",rep=1,verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="passed",oscap_result="pass"))
        writer.writerow(dict(state_id="verify_failed",rep=1,verify_ok="verify_failed"))
        writer.writerow(dict(state_id="partial",rep=1,verify_ok="ok",engine_sudo_status="passed"))
    assert vm.completed_pairs(path)=={("done",1)}

def test_failed_verification_skips_engine_and_records_row(tmp_path,monkeypatch):
    scenarios=tmp_path/"scenarios"; scenarios.mkdir(); (scenarios/"ufw_active__correct.pass.sh").write_text("#!/bin/bash\ntrue\n")
    monkeypatch.setattr(vm,"SCENARIOS",scenarios); monkeypatch.setattr(vm,"DAY2",tmp_path/"dia2")
    monkeypatch.setattr(vm,"write_hashes",lambda:None)
    class Client:
        def open_sftp(self):
            class Sftp:
                def __enter__(self): return self
                def __exit__(self,*a): pass
                def put(self,*a): pass
            return Sftp()
        def close(self): pass
    calls=[]
    def fake_vbox(argv,**kwargs):
        calls.append(argv)
        return type("Result",(),{"returncode":0})()
    monkeypatch.setattr(vm,"exec_remote",lambda client,command,password=None:"Status: inactive")
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","fwenabled-pass"])
    vm.run(args,password="secret-sentinel",vbox=fake_vbox,connector=lambda *a:Client())
    with (vm.DAY2/"corridas.csv").open(newline="") as f: rows=list(csv.DictReader(f))
    assert [call[1] for call in calls]==["controlvm","snapshot","startvm"]
    assert len(rows)==1 and rows[0]["verify_ok"]=="verify_failed"
    assert rows[0]["engine_sudo_status"]=="" and rows[0]["oscap_result"]==""

def test_password_is_redacted_from_error_output(monkeypatch,capsys):
    sentinel="private-password-value"
    monkeypatch.setenv("CIS_SSH_PASSWORD",sentinel)
    monkeypatch.setattr(vm,"run",lambda args: (_ for _ in ()).throw(RuntimeError("failure "+sentinel)))
    assert vm.main(["--fingerprint","SHA256:abc","--dry-run"])==2
    captured=capsys.readouterr(); output=captured.out+captured.err
    assert sentinel not in output and "[REDACTADO]" in output
