#!/usr/bin/env python3
"""Orquesta validaciones Día 2 en una VM Ubuntu restaurada desde snapshot."""
from __future__ import annotations

import argparse
import csv
import getpass
import hashlib
import logging
import os
import re
import shlex
import socket
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import paramiko

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"backend"))
from app.services.ssh_connector import PinnedFingerprintPolicy, canonical_fingerprint, key_fingerprint

REAL_VM = ROOT / "experimento" / "real_vm"
SCENARIOS = REAL_VM / "escenarios"
DAY2 = REAL_VM / "dia2"
RUNNER = ROOT / "experimento" / "scripts" / "run_real_host.py"
PROFILE = "xccdf_org.ssgproject.content_profile_cis_level1_server"
DATASTREAM = "/home/usuario/ssg/scap-security-guide-0.1.83/ssg-ubuntu2404-ds.xml"
BASELINE_RULES = ("sshd_set_max_auth_tries", "set_ufw_default_rule", "check_ufw_active",
    "file_permissions_etc_shadow", "sshd_disable_root_login", "sshd_disable_empty_passwords",
    "service_rsyslog_enabled", "service_auditd_enabled", "sysctl_kernel_randomize_va_space")
RULE_CONTROL = {"sshd_set_max_auth_tries":"SSH-MAXAUTH", "set_ufw_default_rule":"FW-DEFAULT",
    "check_ufw_active":"FW-ENABLED", "file_permissions_etc_shadow":"SHADOW-PERMS",
    "sshd_disable_root_login":"SSH-ROOT", "sshd_disable_empty_passwords":"SSH-EMPTY",
    "service_rsyslog_enabled":"LOGGING", "service_auditd_enabled":"AUDITD",
    "sysctl_kernel_randomize_va_space":"ASLR"}
COLUMNS = ("state_id", "rep", "control_code", "scenario_expected", "truth_source", "verify_ok",
    "engine_sudo_status", "engine_sudo_observed", "engine_unpriv_status", "engine_unpriv_observed",
    "oscap_rule", "oscap_result", "started_utc", "finished_utc", "notes")

def state(sid, code, expected, truth, script, command, verifies, rule):
    return {"id":sid,"control":code,"expected":expected,"truth":truth,"script":script,
            "command":command,"verify":verifies,"rule":rule}

STATES = [
 state("sshmaxauth-pass","SSH-MAXAUTH","pass","cac","sshd_set_max_auth_tries__correct_value_equals.pass.sh","sshd -T | grep -i maxauthtries",["maxauthtries 4"],"sshd_set_max_auth_tries"),
 state("sshmaxauth-fail","SSH-MAXAUTH","fail","cac","sshd_set_max_auth_tries__wrong_value_more_than.fail.sh","sshd -T | grep -i maxauthtries",["maxauthtries 1000"],"sshd_set_max_auth_tries"),
 state("fwdefault-deny","FW-DEFAULT","pass","cac","ufw_default_incoming_rule__deny.pass.sh","ufw status verbose",["Default: deny (incoming)"],"set_ufw_default_rule"),
 state("fwdefault-allow","FW-DEFAULT","fail","cac","ufw_default_incoming_rule__allow.fail.sh","ufw status verbose",["Default: allow (incoming)"],"set_ufw_default_rule"),
 state("fwenabled-pass","FW-ENABLED","pass","cac","ufw_active__correct.pass.sh","ufw status",["Status: active"],"check_ufw_active"),
 state("fwenabled-fail","FW-ENABLED","fail","cac","ufw_active__incorrect.fail.sh","ufw status",["Status: inactive"],"check_ufw_active"),
 state("shadow-pass","SHADOW-PERMS","pass","cac","shadow__0640.pass.sh","stat -c %a /etc/shadow",["640"],"file_permissions_etc_shadow"),
 state("shadow-fail","SHADOW-PERMS","fail","own","shadow__0644.fail.sh","stat -c %a /etc/shadow",["644"],"file_permissions_etc_shadow"),
 state("sshroot-pass","SSH-ROOT","pass","own","sshd_root__no.pass.sh","sshd -T | grep -i permitrootlogin",["permitrootlogin no"],"sshd_disable_root_login"),
 state("sshroot-fail","SSH-ROOT","fail","own","sshd_root__yes.fail.sh","sshd -T | grep -i permitrootlogin",["permitrootlogin yes"],"sshd_disable_root_login"),
 state("sshempty-pass","SSH-EMPTY","pass","own","sshd_empty__no.pass.sh","sshd -T | grep -i permitemptypasswords",["permitemptypasswords no"],"sshd_disable_empty_passwords"),
 state("sshempty-fail","SSH-EMPTY","fail","own","sshd_empty__yes.fail.sh","sshd -T | grep -i permitemptypasswords",["permitemptypasswords yes"],"sshd_disable_empty_passwords"),
 state("logging-pass","LOGGING","pass","own","rsyslog__on.pass.sh","echo $(systemctl is-enabled rsyslog) $(systemctl is-active rsyslog)",["enabled active"],"service_rsyslog_enabled"),
 state("logging-fail","LOGGING","fail","own","rsyslog__off.fail.sh","echo $(systemctl is-enabled rsyslog) $(systemctl is-active rsyslog)",["disabled inactive"],"service_rsyslog_enabled"),
 state("auditd-pass","AUDITD","pass","own","auditd__on.pass.sh","echo $(systemctl is-enabled auditd) $(systemctl is-active auditd)",["enabled active"],"service_auditd_enabled"),
 state("auditd-fail","AUDITD","fail","own","auditd__off.fail.sh","echo $(systemctl is-enabled auditd) $(systemctl is-active auditd)",["disabled inactive"],"service_auditd_enabled"),
 state("aslr-pass","ASLR","pass","own","aslr__2.pass.sh","sysctl -n kernel.randomize_va_space",["2"],"sysctl_kernel_randomize_va_space"),
 state("aslr-fail","ASLR","fail","own","aslr__0.fail.sh","sysctl -n kernel.randomize_va_space",["0"],"sysctl_kernel_randomize_va_space"),
 state("baseline","","baseline","none","","",[],""),
]

def parse_args(argv=None):
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--vm",default="ubuntu-fugas"); p.add_argument("--snapshot",default="dia2-rapido")
 p.add_argument("--vboxmanage",default=r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=2222)
 p.add_argument("--user",default="usuario"); p.add_argument("--fingerprint",required=True); p.add_argument("--reps",type=int,default=3); p.add_argument("--states",nargs="*"); p.add_argument("--dry-run",action="store_true"); p.add_argument("--overwrite",action="store_true"); p.add_argument("--only-missing",action="store_true")
 p.add_argument("--boot-timeout",type=int,default=600); p.add_argument("--verbose",action="store_true"); p.add_argument("--fail-fast",action="store_true"); return p.parse_args(argv)

class PinnedEd25519Policy(PinnedFingerprintPolicy):
 def missing_host_key(self,client,hostname,key):
  if key.get_name()!="ssh-ed25519": raise RuntimeError("La VM no presentó una clave ED25519.")
  super().missing_host_key(client,hostname,key)

class StepFailure(RuntimeError):
 def __init__(self,step,cause):
  self.step=step; self.cause=cause
  super().__init__(f"{step}: {cause}")

def read_ssh_banner(host,port,timeout,*,socket_connector=socket.create_connection):
 """Lee un saludo SSH sin iniciar el transporte Paramiko."""
 with socket_connector((host,port),timeout=timeout) as sock:
  sock.settimeout(timeout); banner=bytearray()
  while len(banner)<255 and b"\n" not in banner:
   chunk=sock.recv(255-len(banner))
   if not chunk: break
   banner.extend(chunk)
  if banner.startswith(b"SSH-"): return bytes(banner)
  return None

def ssh_connect(args,password,*,client_factory=paramiko.SSHClient,clock=time.monotonic,sleep=time.sleep,
                timeout=None,socket_connector=socket.create_connection,progress=print):
    total=timeout if timeout is not None else args.boot_timeout
    started=clock(); deadline=started+total; last="sin banner SSH"; next_progress=started+30
    transport_logger=logging.getLogger("paramiko.transport"); old_level=transport_logger.level
    transport_logger.setLevel(logging.CRITICAL)
    try:
        while clock()<deadline:
            probe_started=clock(); now=probe_started; remaining=deadline-now
            try:
                banner=read_ssh_banner(args.host,args.port,min(5,max(.1,remaining)),socket_connector=socket_connector)
                if banner is None:
                    last="conexión sin banner SSH válido"
                elif deadline-clock()<80:
                    last="tiempo restante insuficiente para completar el handshake SSH"
                else:
                    client=client_factory(); client.set_missing_host_key_policy(PinnedEd25519Policy(args.fingerprint))
                    try:
                        remaining=deadline-clock()
                        client.connect(args.host,port=args.port,username=args.user,password=password,
                                       timeout=min(10,max(1,remaining)),banner_timeout=60,
                                       auth_timeout=min(10,max(1,remaining-70)),look_for_keys=False,allow_agent=False)
                        key=client.get_transport().get_remote_server_key(); actual=key_fingerprint(key)
                        if key.get_name()!="ssh-ed25519" or canonical_fingerprint(actual)!=canonical_fingerprint(args.fingerprint):
                            raise RuntimeError("la huella SSH ED25519 no coincide")
                        _,out,_=client.exec_command("systemctl is-system-running",timeout=min(10,max(1,deadline-clock())))
                        status=out.read().decode(errors="replace").strip()
                        if status in ("running","degraded"):
                            sleep(10); return client
                        last=f"systemctl is-system-running devolvió {status or 'salida vacía'}"
                        client.close()
                    except paramiko.AuthenticationException:
                        client.close(); raise
                    except (paramiko.SSHException,OSError,EOFError) as exc:
                        client.close(); last=str(exc).replace("\r"," ").replace("\n"," ").strip() or type(exc).__name__
                    except Exception:
                        client.close(); raise
            except (OSError,EOFError,ConnectionError) as exc:
                last=str(exc).replace("\r"," ").replace("\n"," ").strip() or type(exc).__name__
            now=clock()
            while now>=next_progress and next_progress<=deadline:
                progress(f"esperando SSH, {int(next_progress-started)}/{total} s"); next_progress+=30
            if now<deadline:
                probe_elapsed=max(0,now-probe_started)
                delay=max(0,5-probe_elapsed)
                if delay: sleep(min(delay,deadline-now))
        elapsed=max(0,clock()-started)
        raise TimeoutError(f"timeout esperando SSH: esperado {total} s, transcurrido {int(elapsed)} s; causa: {last}")
    finally:
        transport_logger.setLevel(old_level)

def exec_remote(client, command, password=None, *, check=False):
 _,out,err=client.exec_command(command,timeout=180)
 if password is not None:
  channel=out.channel; channel.send(password+"\n"); channel.shutdown_write()
 stdout=out.read().decode(errors="replace").replace("\r",""); stderr=err.read().decode(errors="replace").replace("\r","")
 status=out.channel.recv_exit_status()
 if check and status:
  raise RuntimeError(f"comando remoto terminó con código {status}: {(stderr or stdout).strip()[:300]}")
 return stdout+stderr

def verify_state(s,client,password):
    """Run the state's single verification command as root, then match all expected strings."""
    remote_command="sudo -S -p '' bash -c "+shlex.quote(s["command"])
    output=exec_remote(client,remote_command,password)
    safe_output=output.replace(password,"[REDACTADO]") if password else output
    normalized_output=re.sub(r"\s+"," ",output).strip().casefold()
    missing=[expected for expected in s["verify"]
             if re.sub(r"\s+"," ",expected).strip().casefold() not in normalized_output]
    if missing:
        raise StepFailure("verificación",RuntimeError(
            f"no se encontraron {missing!r}; salida obtenida: {safe_output[:300]}"))
    return output

def parse_oscap(text, rule):
 if re.search(r"error",text,re.I) or re.search(rf"Rule\s+{re.escape(rule)}\s+not found|{re.escape(rule)}.*not.*profile",text,re.I): return "error"
 m=re.search(r"^\s*Result\s+([^\s]+)",text.replace("\r",""),re.M|re.I)
 return m.group(1).lower() if m else "error"

def mapped_controls():
 import sys; sys.path.insert(0,str(ROOT/"backend")); from app.reference_data import CONTROLS
 needed={s["control"] for s in STATES if s["control"]}
 return {item["check_key"]:item["code"] for item in CONTROLS if item["code"] in needed}

def engine_values(label, code):
 found={}
 for mode,suffix in (("sudo","sudo"),("unprivileged","unpriv")):
  f=REAL_VM/ f"{label}-{suffix}"/"resultados.csv"
  if f.exists():
   with f.open(encoding="utf-8-sig",newline="") as h:
    found[mode]=next((r for r in csv.DictReader(h) if r["control_code"]==code),{})
 return found

def write_hashes():
 folder=DAY2/"oscap_xml"; target=DAY2/"hashes_sha256.csv"; target.parent.mkdir(parents=True,exist_ok=True)
 with target.open("w",newline="",encoding="utf-8") as f:
  w=csv.writer(f); w.writerow(["file","sha256"])
  for p in sorted(folder.glob("*.xml")) if folder.exists() else []: w.writerow([p.name,hashlib.sha256(p.read_bytes()).hexdigest()])

def completed_pairs(path):
 completed=set()
 if path.exists():
  with path.open(encoding="utf-8-sig",newline="") as f:
   for row in csv.DictReader(f):
    if row.get("verify_ok")!="verify_failed" and row.get("engine_sudo_status") and row.get("engine_unpriv_status") and row.get("oscap_result"):
     completed.add((row["state_id"],int(row["rep"])))
 return completed

def valid_pairs(path):
 """Pairs whose every row has successful verification, OpenSCAP data and no note."""
 grouped={}
 if path.exists():
  with path.open(encoding="utf-8-sig",newline="") as handle:
   for row in csv.DictReader(handle):
    pair=(row.get("state_id"),int(row.get("rep",0)))
    grouped.setdefault(pair,[]).append(row)
 return {pair for pair,rows in grouped.items() if rows and all(
  not (row.get("notes") or "").strip() and row.get("verify_ok")=="ok" and
  (row.get("oscap_result") or "").strip() for row in rows)}

class PairCsvWriter:
 """Persists each pair idempotently while retaining multiple control rows (baseline)."""
 def __init__(self,path,fieldnames=COLUMNS):
  self.path=path; self.fieldnames=fieldnames; self.active=None; self.active_rows=[]
  if path.exists():
   with path.open(encoding="utf-8-sig",newline="") as handle: self.rows=list(csv.DictReader(handle))
  else: self.rows=[]
  self._persist()
 def __enter__(self): return self
 def __exit__(self,*args): self.flush()
 def _persist(self):
  with self.path.open("w",encoding="utf-8-sig",newline="") as handle:
   writer=csv.DictWriter(handle,fieldnames=self.fieldnames); writer.writeheader(); writer.writerows(self.rows)
 def remove_pairs(self,pairs):
  pairs=set(pairs)
  self.rows=[row for row in self.rows if (row.get("state_id"),int(row.get("rep",0))) not in pairs]
  self._persist()
 def begin_pair(self,state_id,rep):
  self.active=(state_id,int(rep)); self.active_rows=[]
  self.rows=[row for row in self.rows if (row.get("state_id"),int(row.get("rep",0)))!=self.active]
  self._persist()
 def writerow(self,row):
  if self.active is None: raise RuntimeError("Debe iniciarse un par antes de escribir sus filas.")
  if (row.get("state_id"),int(row.get("rep",0)))!=self.active:
   raise RuntimeError("La fila no corresponde al par activo.")
  self.active_rows.append(dict(row))
  self.rows=[existing for existing in self.rows if (existing.get("state_id"),int(existing.get("rep",0)))!=self.active]
  self.rows.extend(self.active_rows)
  self._persist()
 def flush(self): self._persist()

def _safe_summary(exc,password):
 cause=exc.cause if isinstance(exc,StepFailure) else exc
 message=str(cause).replace("\r"," ").replace("\n"," ").strip() or type(cause).__name__
 if password: message=message.replace(password,"[REDACTADO]")
 return message[:500]

def _failure_row(writer,handle,s,n,step,cause,started,started_utc,password,clock,*,retry_note=""):
 elapsed=max(0,clock()-started); summary=_safe_summary(cause,password)
 notes=f"paso={step}; estado={s['id']}; repetición={n}; transcurrido={elapsed:.1f} s; causa={summary}{retry_note}"
 writer.writerow(dict(state_id=s["id"],rep=n,control_code=s["control"],scenario_expected=s["expected"],truth_source=s["truth"],verify_ok="",
  engine_sudo_status="",engine_sudo_observed="",engine_unpriv_status="",engine_unpriv_observed="",oscap_rule=s["rule"],oscap_result="",
  started_utc=started_utc,finished_utc=datetime.now(timezone.utc).isoformat(),notes=notes)); handle.flush()
 print(f"Error: paso={step}; estado={s['id']}; repetición={n}; causa={summary}",file=sys.stderr)

def run(args, *, password=None, vbox=subprocess.run, sleep=time.sleep, connector=ssh_connect,
        clock=time.monotonic, verbose=None, fail_fast=None, engine_runner=subprocess.run, _retry_attempt=0, _rep_offset=0):
 if args.reps<1: raise ValueError("--reps debe ser positivo")
 if args.boot_timeout<1: raise ValueError("--boot-timeout debe ser positivo")
 verbose=args.verbose if verbose is None else verbose; fail_fast=args.fail_fast if fail_fast is None else fail_fast
 selected=[s for s in STATES if not args.states or s["id"] in args.states]
 unknown=set(args.states or [])-{s["id"] for s in STATES}
 if unknown: raise ValueError("Estado desconocido")
 plan=[(s,n+_rep_offset) for n in range(1,args.reps+1) for s in selected]
 if args.only_missing:
  valid=valid_pairs(DAY2/"corridas.csv")
  plan=[(s,n) for s,n in plan if (s["id"],n) not in valid]
 if args.dry_run:
  for s,n in plan: print(f"rep={n} estado={s['id']} escenario={s['script'] or 'baseline'}")
  return 0
 if password is None: password=os.environ.get("CIS_SSH_PASSWORD") or getpass.getpass("Contraseña SSH: ")
 completed=completed_pairs(DAY2/"corridas.csv")
 DAY2.mkdir(parents=True,exist_ok=True); path=DAY2/"corridas.csv"
 with PairCsvWriter(path) as f:
  if args.overwrite: f.remove_pairs((item["id"],rep) for item,rep in plan)
  writer=f
  failures=0
  for s,n in plan:
   if not args.only_missing and not args.overwrite and (s["id"],n) in completed: continue
   writer.begin_pair(s["id"],n)
   started=clock(); started_utc=datetime.fromtimestamp(time.time(),timezone.utc).isoformat(); step="restore"; client=None; verify="ok"
   try:
    try: vbox([args.vboxmanage,"controlvm",args.vm,"poweroff"],capture_output=True,text=True,check=False)
    except Exception: pass  # La VM puede estar ya detenida.
    restore=vbox([args.vboxmanage,"snapshot",args.vm,"restore",args.snapshot],capture_output=True,text=True,check=False)
    if restore.returncode: raise RuntimeError(f"VBoxManage restore devolvió {restore.returncode}: {(restore.stderr or '').strip()[:300]}")
    step="startvm"
    start=vbox([args.vboxmanage,"startvm",args.vm,"--type","headless"],capture_output=True,text=True,check=False)
    if start.returncode: raise RuntimeError(f"VBoxManage startvm devolvió {start.returncode}: {(start.stderr or '').strip()[:300]}")
    step="espera de SSH"
    client=connector(args,password)
    if s["script"]:
     local=SCENARIOS/s["script"]; remote="/tmp/"+local.name
     step="subida del escenario"
     with client.open_sftp() as ftp: ftp.put(str(local),remote)
     step="ejecución"
     exec_remote(client,"sudo -S -p '' bash "+shlex.quote(remote),password,check=True)
     step="verificación"
     verify_state(s,client,password)
    for mode,suffix,stage in (("sudo","sudo","motor sudo"),("unprivileged","unpriv","motor sin privilegios")):
     step=stage; label=f"d2-{s['id']}-r{n}-{suffix}"
     cmd=[sys.executable,str(RUNNER),"--host",args.host,"--port",str(args.port),"--user",args.user,"--fingerprint",args.fingerprint,"--mode",mode,"--label",label,"--overwrite"]
     result=engine_runner(cmd,cwd=ROOT,env={**os.environ,"CIS_SSH_PASSWORD":password},capture_output=True,text=True)
     if result.returncode:
      detail=(result.stderr or result.stdout or f"código {result.returncode}").strip().replace("\r"," ").replace("\n"," ")
      if password: detail=detail.replace(password,"[REDACTADO]")
      raise RuntimeError(detail[:500])
    rulelist=BASELINE_RULES if s["id"]=="baseline" else (s["rule"],)
    controls=mapped_controls()
    for rule in rulelist:
     step="OpenSCAP"
     xml=f"/tmp/res-{s['id']}-r{n}-{rule}.xml"; command=f"sudo oscap xccdf eval --profile {PROFILE} --rule xccdf_org.ssgproject.content_rule_{rule} --results {xml} {DATASTREAM}"
     output=exec_remote(client,command)
     if password: output=output.replace(password,"[REDACTADO]")
     result=parse_oscap(output,rule)
     text_dir=DAY2/"oscap_text"; text_dir.mkdir(parents=True,exist_ok=True)
     (text_dir/f"oscap-{s['id']}-r{n}-{rule}.txt").write_text(output,encoding="utf-8")
     DAY2.joinpath("oscap_xml").mkdir(parents=True,exist_ok=True)
     step="copia de XML"
     try:
      with client.open_sftp() as ftp: ftp.get(xml,str(DAY2/"oscap_xml"/Path(xml).name))
     except FileNotFoundError as exc:
      if result!="error": raise StepFailure(step,exc) from exc
     except paramiko.SFTPError as exc:
      if result!="error": raise StepFailure(step,exc) from exc
     except OSError as exc:
      if exc.errno==2 and result=="error": result="error"
      else: raise StepFailure(step,exc) from exc
     codes=[s["control"]] if s["control"] else [RULE_CONTROL[rule]]
     for code in codes:
      key=next((k for k,v in controls.items() if v==code),""); engine=engine_values(f"d2-{s['id']}-r{n}",code)
      a=engine.get("sudo",{}); b=engine.get("unprivileged",{})
      writer.writerow(dict(state_id=s["id"],rep=n,control_code=code,scenario_expected=s["expected"],truth_source=s["truth"],verify_ok=verify,
       engine_sudo_status=a.get("status",""),engine_sudo_observed=a.get("observed_value",""),engine_unpriv_status=b.get("status",""),engine_unpriv_observed=b.get("observed_value",""),oscap_rule=rule,oscap_result=result,started_utc=started_utc,finished_utc=datetime.now(timezone.utc).isoformat(),notes="")); f.flush()
   except Exception as exc:
    failure_step=exc.step if isinstance(exc,StepFailure) else step
    cause=exc.cause if isinstance(exc,StepFailure) else exc
    detail=str(cause).casefold()
    retryable=(failure_step=="espera de SSH" and (isinstance(cause,TimeoutError) or "timeout esperando ssh" in detail)) or (failure_step=="OpenSCAP" and "timeout opening channel" in detail)
    if retryable and _retry_attempt==0:
     if client is not None:
      try: client.close()
      except Exception: pass
      client=None
     retry_args=argparse.Namespace(**vars(args)); retry_args.states=[s["id"]]; retry_args.reps=1
     retry_args.only_missing=False; retry_args.overwrite=True
     retry_status=run(retry_args,password=password,vbox=vbox,sleep=sleep,connector=connector,clock=clock,
                      verbose=verbose,fail_fast=fail_fast,engine_runner=engine_runner,_retry_attempt=1,_rep_offset=n-1)
     with path.open(encoding="utf-8-sig",newline="") as handle: writer.rows=list(csv.DictReader(handle))
     writer.active=None; writer.active_rows=[]
     if retry_status: failures+=1
     if retry_status and fail_fast: break
     continue
    failures+=1
    _failure_row(writer,f,s,n,failure_step,cause,started,started_utc,password,clock,
                 retry_note="; reintento=1" if retryable and _retry_attempt==1 else "")
    if verbose:
     rendered=traceback.format_exc()
     if password: rendered=rendered.replace(password,"[REDACTADO]")
     print(rendered,file=sys.stderr,end="")
    if fail_fast: break
   finally:
    if client is not None:
     try: client.close()
     except Exception: pass
 write_hashes(); return 1 if failures else 0

def main(argv=None):
 args=None
 try:
  args=parse_args(argv)
  return run(args)
 except Exception as exc:
  message=str(exc)
  secret=os.environ.get("CIS_SSH_PASSWORD","")
  print("Error: " + (message.replace(secret,"[REDACTADO]") if secret else message),file=sys.stderr)
  if args is not None and args.verbose:
   rendered=traceback.format_exc()
   if secret: rendered=rendered.replace(secret,"[REDACTADO]")
   print(rendered,file=sys.stderr,end="")
  return 2

if __name__=="__main__": raise SystemExit(main())
