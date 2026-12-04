from __future__ import annotations
import csv, logging, shlex, sys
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
    class Sock:
        def settimeout(self,_): pass
        def recv(self,_): return b"SSH-2.0-test\r\n"
        def __enter__(self): return self
        def __exit__(self,*args): pass
    class Client:
        def set_missing_host_key_policy(self,_): pass
        def connect(self,*a,**kw): raise vm.paramiko.SSHException("Error reading SSH protocol banner")
        def close(self): pass
    now=[0]
    sleeps=[]
    args=vm.parse_args(["--fingerprint","SHA256:abc"])
    with pytest.raises(TimeoutError,match="240 s"):
        vm.ssh_connect(args,"sensitive",client_factory=Client,clock=lambda: now[0],sleep=lambda n:(sleeps.append(n),now.__setitem__(0,now[0]+n)),timeout=240,socket_connector=lambda *a,**k:Sock())
    assert 5 in sleeps

def test_analysis_agreement_and_source_separated_matrix():
    rows=[dict(state_id="x",control_code="C",rep="1",scenario_expected="pass",truth_source="cac",verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="failed",oscap_result="pass"),
          dict(state_id="y",control_code="C",rep="1",scenario_expected="fail",truth_source="own",verify_ok="ok",engine_sudo_status="failed",engine_unpriv_status="passed",oscap_result="fail"),
          dict(state_id="baseline",control_code="C",rep="1",scenario_expected="baseline",truth_source="none",verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="passed",oscap_result="pass")]
    summary,matrix,_,details=analysis.analyze(rows)
    result=next(r for r in summary if r["state_id"]=="x")
    assert result["concordancia_sudo"]=="true"
    assert result["concordancia_unprivileged"]=="false"
    assert {(r["truth_source"],r["evaluator"]) for r in matrix}=={(s,e) for s in ("cac","own") for e in ("engine_sudo","engine_unprivileged","oscap")}
    assert sum(r["true_pass"]+r["true_fail"]+r["false_pass"]+r["false_fail"] for r in matrix)==6
    assert all(r["clasificacion_desacuerdo"].strip() for r in details)

def test_analysis_counts_only_valid_repetitions_and_classifies_every_discrepancy():
    rows=[]
    for rep,verify,priv,unpriv,oscap in [
        (1,"ok","passed","failed","fail"),
        (2,"ok","passed","failed","fail"),
        (3,"verify_failed","","",""),
    ]:
        rows.append(dict(state_id="fwdefault-deny",rep=str(rep),control_code="FW-DEFAULT",scenario_expected="pass",truth_source="cac",verify_ok=verify,engine_sudo_status=priv,engine_unpriv_status=unpriv,oscap_result=oscap))
    summary,_,views,details=analysis.analyze(rows)
    item=summary[0]
    assert (item["n_repeticiones"],item["n_validas"],item["n_invalidas"])==(3,2,1)
    assert item["sudo_identico"]=="true"
    assert item["unprivileged_identico"]=="true"
    assert not [r for r in details if r["evaluator"]=="sudo"]
    assert {r["clasificacion_desacuerdo"] for r in details if r["evaluator"]=="unprivileged"}=={"limitacion_privilegios"}
    assert {r["clasificacion_desacuerdo"] for r in details if r["evaluator"]=="oscap"}=={"alcance_distinto_escenario_regla"}
    assert all(r["clasificacion_desacuerdo"] for r in details)
    corrected={r["evaluator"]:r for r in views if r["view"]=="alcance_corregido"}
    assert all(r["denominador"]==0 and r["numerador"]==0 and not r["filas_discrepantes"] for r in corrected.values())

def test_analysis_relabels_scope_mismatch_explicitly():
    row=dict(state_id="fwdefault-deny",rep="1",control_code="FW-DEFAULT",scenario_expected="pass",truth_source="cac",verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="failed",oscap_result="fail")
    _,_,views,details=analysis.analyze([row],fwdefault_scope="relabel")
    assert any(r["view"]=="alcance_corregido" and r["fwdefault_scope"]=="relabel" for r in views)
    assert [(r["view"],r["evaluator"],r["clasificacion_desacuerdo"]) for r in details if r["evaluator"]=="sudo"]==[("alcance_corregido","sudo","motor_evalua_solo_entrada")]
    assert all(r["clasificacion_desacuerdo"] for r in details)

def test_main_reports_real_vm_matrix_totals_and_classified_discrepancies(tmp_path):
    source=Path(analysis.SOURCE)
    summary_path=tmp_path/"resumen.csv"; matrix_path=tmp_path/"matriz.csv"
    views_path=tmp_path/"vistas.csv"; discrepancies_path=tmp_path/"discrepancias.csv"
    assert analysis.main(["--input",str(source),"--summary",str(summary_path),"--matrix",str(matrix_path),
                          "--report",str(views_path),"--discrepancies",str(discrepancies_path)])==0
    with matrix_path.open(encoding="utf-8",newline="") as f: matrix=list(csv.DictReader(f))
    with views_path.open(encoding="utf-8",newline="") as f: views=list(csv.DictReader(f))
    with discrepancies_path.open(encoding="utf-8",newline="") as f: discrepancies=list(csv.DictReader(f))
    buckets=("true_pass","false_pass","true_fail","false_fail")
    aliases={"sudo":"engine_sudo","unprivileged":"engine_unprivileged","oscap":"oscap"}
    for view in views:
        evaluator=view["evaluator"]
        original=[r for r in matrix if r["evaluator"]==aliases[evaluator]]
        original_den=sum(int(r[k]) for r in original for k in buckets)
        original_num=sum(int(r[k]) for r in original for k in ("true_pass","true_fail"))
        expected_den=original_den; expected_num=original_num
        if view["view"]=="alcance_corregido":
            with source.open(encoding="utf-8-sig",newline="") as f: raw=list(csv.DictReader(f))
            scoped=[r for r in raw if r["state_id"]=="fwdefault-deny" and r["verify_ok"]=="ok" and r["truth_source"] in ("cac","own")]
            expected_den-=sum(1 for r in scoped if r["oscap_result" if evaluator=="oscap" else {"sudo":"engine_sudo_status","unprivileged":"engine_unpriv_status"}[evaluator]] in ("pass","passed","fail","failed"))
            expected_num-=sum(1 for r in scoped if r["scenario_expected"]==("pass" if evaluator=="oscap" else "pass") and r[{"sudo":"engine_sudo_status","unprivileged":"engine_unpriv_status","oscap":"oscap_result"}[evaluator]] in ("pass","passed"))
        assert int(view["denominador"])==expected_den
        assert int(view["numerador"])==expected_num
        assert int(view["denominador"])>0
    original={(r["evaluator"]):r for r in views if r["view"]=="original"}
    assert {e:(int(r["numerador"]),int(r["denominador"])) for e,r in original.items()}=={
        "sudo":(53,53),"unprivileged":(50,53),"oscap":(50,53)}
    assert original["sudo"]["filas_discrepantes"]==""
    assert original["unprivileged"]["filas_discrepantes"]=="fwdefault-deny:1;fwdefault-deny:2;fwdefault-deny:3"
    assert original["oscap"]["filas_discrepantes"]=="fwdefault-deny:1;fwdefault-deny:2;fwdefault-deny:3"
    assert discrepancies and all(r["clasificacion_desacuerdo"].strip() for r in discrepancies)
    assert not any(r["view"]=="original" and r["evaluator"]=="sudo" for r in discrepancies)
    for evaluator,label in (("unprivileged","limitacion_privilegios"),("oscap","alcance_distinto_escenario_regla")):
        matches=[r for r in discrepancies if r["view"]=="original" and r["state_id"]=="fwdefault-deny" and r["evaluator"]==evaluator]
        assert len(matches)==3 and all(r["clasificacion_desacuerdo"]==label for r in matches)

def test_main_relabel_adds_sudo_scope_discrepancy_only_to_corrected_view(tmp_path):
    paths={key:tmp_path/f"{key}.csv" for key in ("summary","matrix","report","discrepancies")}
    assert analysis.main(["--input",str(analysis.SOURCE),"--summary",str(paths["summary"]),"--matrix",str(paths["matrix"]),
                          "--report",str(paths["report"]),"--discrepancies",str(paths["discrepancies"]),"--fwdefault-scope","relabel"])==0
    with paths["discrepancies"].open(encoding="utf-8",newline="") as f: rows=list(csv.DictReader(f))
    sudo=[r for r in rows if r["state_id"]=="fwdefault-deny" and r["evaluator"]=="sudo"]
    assert len(sudo)==3 and all(r["view"]=="alcance_corregido" and r["clasificacion_desacuerdo"]=="motor_evalua_solo_entrada" for r in sudo)

def test_resume_only_skips_complete_pairs(tmp_path):
    path=tmp_path/"corridas.csv"
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["state_id","rep","verify_ok","engine_sudo_status","engine_unpriv_status","oscap_result"]); writer.writeheader()
        writer.writerow(dict(state_id="done",rep=1,verify_ok="ok",engine_sudo_status="passed",engine_unpriv_status="passed",oscap_result="pass"))
        writer.writerow(dict(state_id="verify_failed",rep=1,verify_ok="verify_failed"))
        writer.writerow(dict(state_id="partial",rep=1,verify_ok="ok",engine_sudo_status="passed"))
    assert vm.completed_pairs(path)=={("done",1)}

def test_only_missing_selects_absent_or_invalid_pairs(tmp_path):
    path=tmp_path/"corridas.csv"
    fields=["state_id","rep","verify_ok","oscap_result","notes"]
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader()
        writer.writerow(dict(state_id="valid",rep=1,verify_ok="ok",oscap_result="pass",notes=""))
        writer.writerow(dict(state_id="noted",rep=1,verify_ok="ok",oscap_result="pass",notes="warning"))
        writer.writerow(dict(state_id="unverified",rep=1,verify_ok="verify_failed",oscap_result="pass",notes=""))
        writer.writerow(dict(state_id="no_oscap",rep=1,verify_ok="ok",oscap_result="",notes=""))
    assert vm.valid_pairs(path)=={("valid",1)}

def test_only_missing_dry_run_preserves_valid_pairs_and_includes_failed_rows(tmp_path,monkeypatch,capsys):
    day2=tmp_path/"dia2"; day2.mkdir(); monkeypatch.setattr(vm,"DAY2",day2)
    with (day2/"corridas.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=vm.COLUMNS); writer.writeheader()
        writer.writerow(dict(state_id="sshroot-pass",rep=1,verify_ok="ok",oscap_result="pass",notes=""))
        writer.writerow(dict(state_id="sshroot-fail",rep=1,verify_ok="verify_failed",oscap_result="",notes="broken"))
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","sshroot-pass","sshroot-fail","--only-missing","--dry-run"])
    assert vm.run(args)==0
    output=capsys.readouterr().out
    assert "sshroot-pass" not in output
    assert "sshroot-fail" in output

def test_ssh_timeout_retries_full_pair_once_and_records_retry_note(tmp_path,monkeypatch):
    monkeypatch.setattr(vm,"DAY2",tmp_path/"dia2"); monkeypatch.setattr(vm,"write_hashes",lambda:None)
    events=[]
    def fake_vbox(argv,**kwargs):
        events.append(tuple(argv[1:3]))
        return type("Result",(),{"returncode":0,"stderr":""})()
    def timed_out(*args):
        events.append(("ssh","timeout"))
        raise TimeoutError("timeout esperando SSH")
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","sshmaxauth-pass"])
    assert vm.run(args,password="secret",vbox=fake_vbox,connector=timed_out)==1
    assert events.count(("controlvm","ubuntu-fugas"))==2
    assert events.count(("snapshot","ubuntu-fugas"))==2
    with (vm.DAY2/"corridas.csv").open(encoding="utf-8-sig",newline="") as handle:
        rows=list(csv.DictReader(handle))
    assert len(rows)==1 and "reintento=1" in rows[0]["notes"]

def test_openscap_channel_timeout_retries_full_pair_once(tmp_path,monkeypatch):
    monkeypatch.setattr(vm,"DAY2",tmp_path/"dia2"); monkeypatch.setattr(vm,"write_hashes",lambda:None)
    calls=[]
    def fake_vbox(argv,**kwargs):
        calls.append(tuple(argv[1:3]))
        return type("Result",(),{"returncode":0,"stderr":""})()
    class Client:
        def close(self): pass
    monkeypatch.setattr(vm,"exec_remote",lambda *a,**k: (_ for _ in ()).throw(RuntimeError("Timeout opening channel")))
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","baseline"])
    result=vm.run(args,password="secret",vbox=fake_vbox,connector=lambda *a:Client(),
                  engine_runner=lambda *a,**k:type("Engine",(),{"returncode":0,"stdout":"","stderr":""})())
    assert result==1
    assert calls.count(("controlvm","ubuntu-fugas"))==2
    assert calls.count(("snapshot","ubuntu-fugas"))==2
    with (vm.DAY2/"corridas.csv").open(encoding="utf-8-sig",newline="") as handle:
        rows=list(csv.DictReader(handle))
    assert len(rows)==1 and "Timeout opening channel" in rows[0]["notes"]
    assert "reintento=1" in rows[0]["notes"]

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
    monkeypatch.setattr(vm,"exec_remote",lambda client,command,password=None,**kwargs:"Status: inactive")
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","fwenabled-pass"])
    vm.run(args,password="secret-sentinel",vbox=fake_vbox,connector=lambda *a:Client())
    with (vm.DAY2/"corridas.csv").open(newline="") as f: rows=list(csv.DictReader(f))
    assert [call[1] for call in calls]==["controlvm","snapshot","startvm"]
    assert calls[1][4]=="dia2-rapido"
    assert len(rows)==1 and rows[0]["verify_ok"]==""
    assert rows[0]["engine_sudo_status"]=="" and rows[0]["oscap_result"]==""

def test_password_is_redacted_from_error_output(monkeypatch,capsys):
    sentinel="private-password-value"
    monkeypatch.setenv("CIS_SSH_PASSWORD",sentinel)
    monkeypatch.setattr(vm,"run",lambda args: (_ for _ in ()).throw(RuntimeError("failure "+sentinel)))
    assert vm.main(["--fingerprint","SHA256:abc","--dry-run"])==2
    captured=capsys.readouterr(); output=captured.out+captured.err
    assert sentinel not in output and "[REDACTADO]" in output

class FakeKey:
    def asbytes(self): return b"test-ed25519-public-key"
    def get_name(self): return "ssh-ed25519"

class ReadyClient:
    def set_missing_host_key_policy(self,_): pass
    def connect(self,*args,**kwargs): self.kwargs=kwargs
    def get_transport(self):
        class Transport:
            def get_remote_server_key(self): return FakeKey()
        return Transport()
    def exec_command(self,*args,**kwargs):
        class Output:
            def read(self): return b"running"
        return None,Output(),None
    def close(self): pass

@pytest.mark.parametrize("first_response",[b"HTTP/1.1 200\r\n",ConnectionResetError("reset")])
def test_tcp_probe_retries_before_paramiko_and_suppresses_banner_traceback(first_response,capsys):
    class FakeSocket:
        def __init__(self,response): self.response=response
        def settimeout(self,_): pass
        def recv(self,_):
            if isinstance(self.response,Exception): raise self.response
            response,self.response=self.response,b""
            return response
        def __enter__(self): return self
        def __exit__(self,*args): pass
    responses=iter([first_response,b"SSH-2.0-test\r\n"])
    transport_logger=logging.getLogger("paramiko.transport"); original_level=transport_logger.level
    def socket_connector(*args,**kwargs):
        assert transport_logger.level==logging.CRITICAL
        return FakeSocket(next(responses))
    now=[0]
    args=vm.parse_args(["--fingerprint",vm.key_fingerprint(FakeKey())])
    connected=vm.ssh_connect(args,"secret",client_factory=ReadyClient,clock=lambda:now[0],sleep=lambda n:now.__setitem__(0,now[0]+n),timeout=100,socket_connector=socket_connector)
    assert isinstance(connected,ReadyClient)
    assert connected.kwargs["banner_timeout"]==60
    assert transport_logger.level==original_level
    captured=capsys.readouterr()
    assert "traceback" not in (captured.out+captured.err).lower()

def test_boot_timeout_reports_step_elapsed_and_progress(capsys):
    now=[5_000_000]
    def refused(*args,**kwargs): raise ConnectionRefusedError("connection refused")
    args=vm.parse_args(["--fingerprint","SHA256:abc","--boot-timeout","65"])
    with pytest.raises(TimeoutError) as caught:
        vm.ssh_connect(args,"secret",clock=lambda:now[0],sleep=lambda n:now.__setitem__(0,now[0]+n),
                       socket_connector=refused,progress=print)
    assert "esperado 65 s" in str(caught.value) and "transcurrido 65 s" in str(caught.value)
    assert capsys.readouterr().out.splitlines()==["esperando SSH, 30/65 s","esperando SSH, 60/65 s"]
    defaults=vm.parse_args(["--fingerprint","SHA256:abc"])
    assert defaults.boot_timeout==600 and defaults.snapshot=="dia2-rapido"

def test_pair_csv_writer_replaces_prior_rows_with_utf8_bom(tmp_path):
    path=tmp_path/"corridas.csv"
    with path.open("w",encoding="utf-8-sig",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=vm.COLUMNS); writer.writeheader()
        writer.writerow(dict(state_id="baseline",rep=1,control_code="OLD-A"))
        writer.writerow(dict(state_id="baseline",rep=1,control_code="OLD-B"))
        writer.writerow(dict(state_id="other",rep=1,control_code="KEEP"))
    with vm.PairCsvWriter(path) as writer:
        writer.begin_pair("baseline",1)
        writer.writerow(dict(state_id="baseline",rep=1,control_code="NEW-A"))
        writer.writerow(dict(state_id="baseline",rep=1,control_code="NEW-B"))
    raw=path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    with path.open(encoding="utf-8-sig",newline="") as handle: rows=list(csv.DictReader(handle))
    assert [(row["state_id"],row["control_code"]) for row in rows]==[
        ("other","KEEP"),("baseline","NEW-A"),("baseline","NEW-B")]
    assert analysis.main(["--input",str(path),"--summary",str(tmp_path/"summary.csv"),
                          "--matrix",str(tmp_path/"matrix.csv")])==0

def test_verify_state_runs_one_privileged_command_and_normalizes_results(monkeypatch):
    state=next(s for s in vm.STATES if s["id"]=="sshmaxauth-pass")
    calls=[]
    monkeypatch.setattr(vm,"exec_remote",lambda client,command,password=None:(calls.append((command,password)) or "MAXAUTHtries    4\r\n"))
    vm.verify_state(state,object(),"secret")
    assert len(calls)==1 and calls[0][1]=="secret"
    parsed=shlex.split(calls[0][0])
    assert parsed[:4]==["sudo","-S","-p",""] and parsed[-1]==state["command"]
    assert calls[0][0].find(state["command"])>=0
    assert state["verify"][0] not in (calls[0][0],)

    calls.clear(); raw="secret"+"X"*500
    monkeypatch.setattr(vm,"exec_remote",lambda client,command,password=None:(calls.append((command,password)) or raw))
    with pytest.raises(vm.StepFailure) as caught:
        vm.verify_state(state,object(),"secret")
    message=str(caught.value.cause)
    shown=message.partition("salida obtenida: ")[2]
    assert len(calls)==1 and calls[0][1]=="secret" and shlex.split(calls[0][0])[-1]==state["command"]
    assert "[REDACTADO]" in shown and "secret" not in shown and len(shown)<=300

def test_step_failure_records_and_continues_but_fail_fast_stops(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr(vm,"DAY2",tmp_path/"normal"); monkeypatch.setattr(vm,"write_hashes",lambda:None)
    class Sftp:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def put(self,*args): raise OSError("upload failed secret-sentinel")
    class Client:
        def open_sftp(self): return Sftp()
        def close(self): pass
    def fake_vbox(argv,**kwargs): return type("Result",(),{"returncode":0,"stderr":""})()
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","fwenabled-pass","fwenabled-fail"])
    assert vm.run(args,password="secret-sentinel",vbox=fake_vbox,connector=lambda *a:Client(),engine_runner=lambda *a,**k:pytest.fail("motor no debía ejecutarse"))==1
    with (vm.DAY2/"corridas.csv").open(newline="") as handle: rows=list(csv.DictReader(handle))
    assert len(rows)==2 and all(row["verify_ok"]=="" for row in rows)
    assert all("paso=subida del escenario" in row["notes"] and "[REDACTADO]" in row["notes"] for row in rows)
    output=capsys.readouterr().err
    assert "secret-sentinel" not in output and output.count("paso=subida del escenario")==2
    assert "Traceback" not in output

    monkeypatch.setattr(vm,"DAY2",tmp_path/"fast")
    assert vm.run(args,password="secret-sentinel",vbox=fake_vbox,connector=lambda *a:Client(),fail_fast=True,
                  verbose=True,engine_runner=lambda *a,**k:pytest.fail("motor no debía ejecutarse"))==1
    with (vm.DAY2/"corridas.csv").open(newline="") as handle: rows=list(csv.DictReader(handle))
    assert len(rows)==1
    verbose_output=capsys.readouterr().err
    assert "Traceback" in verbose_output and "secret-sentinel" not in verbose_output

def test_pair_timeout_error_identifies_step_state_rep_and_times(tmp_path,monkeypatch,capsys):
    monkeypatch.setattr(vm,"DAY2",tmp_path); monkeypatch.setattr(vm,"write_hashes",lambda:None)
    def fake_vbox(argv,**kwargs): return type("Result",(),{"returncode":0,"stderr":""})()
    def timeout(*args): raise TimeoutError("timeout esperando SSH: esperado 17 s, transcurrido 17 s; causa: reset")
    args=vm.parse_args(["--fingerprint","SHA256:abc","--reps","1","--states","sshmaxauth-pass","--boot-timeout","17"])
    assert vm.run(args,password="secret",vbox=fake_vbox,connector=timeout)==1
    with (tmp_path/"corridas.csv").open(newline="") as handle: row=next(csv.DictReader(handle))
    assert row["verify_ok"]==""
    assert "espera de SSH" in row["notes"] and "estado=sshmaxauth-pass" in row["notes"]
    assert "esperado 17 s" in row["notes"] and "transcurrido 17 s" in row["notes"]
    output=capsys.readouterr().err
    assert "paso=espera de SSH" in output and "repetición=1" in output
