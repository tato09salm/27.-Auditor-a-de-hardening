#!/usr/bin/env python3
"""Orquesta validaciones Día 2 en una VM Ubuntu restaurada desde snapshot."""
from __future__ import annotations

import argparse
import csv
import getpass
import hashlib
import os
import re
import shlex
import subprocess
import sys
import time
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
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--vm",default="ubuntu-fugas"); p.add_argument("--snapshot",default="dia2-base")
 p.add_argument("--vboxmanage",default=r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=2222)
 p.add_argument("--user",default="usuario"); p.add_argument("--fingerprint",required=True); p.add_argument("--reps",type=int,default=3); p.add_argument("--states",nargs="*"); p.add_argument("--dry-run",action="store_true"); p.add_argument("--overwrite",action="store_true"); return p.parse_args(argv)

class PinnedEd25519Policy(PinnedFingerprintPolicy):
 def missing_host_key(self,client,hostname,key):
  if key.get_name()!="ssh-ed25519": raise RuntimeError("La VM no presentó una clave ED25519.")
  super().missing_host_key(client,hostname,key)

def ssh_connect(args, password, *, client_factory=paramiko.SSHClient, clock=time.monotonic, sleep=time.sleep, timeout=240):
 deadline=clock()+timeout; last=None
 while clock()<deadline:
  client=client_factory(); client.set_missing_host_key_policy(PinnedEd25519Policy(args.fingerprint))
  try:
   client.connect(args.host,port=args.port,username=args.user,password=password,timeout=min(10,max(1,deadline-clock())),look_for_keys=False,allow_agent=False)
   key=client.get_transport().get_remote_server_key(); actual=key_fingerprint(key)
   if key.get_name()!="ssh-ed25519" or canonical_fingerprint(actual)!=canonical_fingerprint(args.fingerprint): client.close(); raise RuntimeError("La huella SSH no coincide.")
   _,out,_=client.exec_command("systemctl is-system-running",timeout=10); status=out.read().decode(errors="replace").strip()
   if status in ("running","degraded"): sleep(10); return client
   client.close(); last="systemd aún no está listo"
  except (paramiko.SSHException, OSError, EOFError) as exc:
   client.close(); last=str(exc)
  if clock()<deadline: sleep(5)
 raise RuntimeError("SSH o systemd no quedó listo dentro de 240 s.") from None

def exec_remote(client, command, password=None):
 _,out,err=client.exec_command(command,timeout=180)
 if password is not None:
  channel=out.channel; channel.send(password+"\n"); channel.shutdown_write()
 stdout=out.read().decode(errors="replace").replace("\r",""); stderr=err.read().decode(errors="replace").replace("\r","")
 return stdout+stderr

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
  with path.open(encoding="utf-8",newline="") as f:
   for row in csv.DictReader(f):
    if row.get("verify_ok")!="verify_failed" and row.get("engine_sudo_status") and row.get("engine_unpriv_status") and row.get("oscap_result"):
     completed.add((row["state_id"],int(row["rep"])))
 return completed

def run(args, *, password=None, vbox=subprocess.run, sleep=time.sleep, connector=ssh_connect):
 if args.reps<1: raise ValueError("--reps debe ser positivo")
 selected=[s for s in STATES if not args.states or s["id"] in args.states]
 unknown=set(args.states or [])-{s["id"] for s in STATES}
 if unknown: raise ValueError("Estado desconocido")
 plan=[(s,n) for n in range(1,args.reps+1) for s in selected]
 if args.dry_run:
  for s,n in plan: print(f"rep={n} estado={s['id']} escenario={s['script'] or 'baseline'}")
  return 0
 if password is None: password=os.environ.get("CIS_SSH_PASSWORD") or getpass.getpass("Contraseña SSH: ")
 completed=completed_pairs(DAY2/"corridas.csv")
 DAY2.mkdir(parents=True,exist_ok=True); path=DAY2/"corridas.csv"; fresh=not path.exists() or args.overwrite
 if args.overwrite and path.exists():
  selected_pairs={(item["id"],rep) for item,rep in plan}
  with path.open(encoding="utf-8",newline="") as existing: old_rows=list(csv.DictReader(existing))
  retained=[row for row in old_rows if (row.get("state_id"),int(row.get("rep",0))) not in selected_pairs]
  with path.open("w",encoding="utf-8",newline="") as existing:
   old_writer=csv.DictWriter(existing,fieldnames=COLUMNS); old_writer.writeheader(); old_writer.writerows(retained)
  fresh=False
 with path.open("w" if args.overwrite else "a",encoding="utf-8",newline="") as f:
  writer=csv.DictWriter(f,fieldnames=COLUMNS)
  if fresh: writer.writeheader()
  for s,n in plan:
   if not args.overwrite and (s["id"],n) in completed: continue
   started=datetime.now(timezone.utc).isoformat(); notes=""; verify="ok"
   try:
    vbox([args.vboxmanage,"controlvm",args.vm,"poweroff"],capture_output=True,text=True,check=False)
    restore=vbox([args.vboxmanage,"snapshot",args.vm,"restore",args.snapshot],capture_output=True,text=True,check=False)
    if restore.returncode: raise RuntimeError("No se pudo restaurar el snapshot.")
    start=vbox([args.vboxmanage,"startvm",args.vm,"--type","headless"],capture_output=True,text=True,check=False)
    if start.returncode: raise RuntimeError("No se pudo iniciar la VM.")
    client=connector(args,password)
    if s["script"]:
     local=SCENARIOS/s["script"]; remote="/tmp/"+local.name
     with client.open_sftp() as ftp: ftp.put(str(local),remote)
     exec_remote(client,"sudo -S -p '' bash "+shlex.quote(remote),password)
     outputs=[exec_remote(client,c) for c in s["verify"]]
     if not all(expected in output for expected,output in zip(s["verify"],outputs)):
      verify="verify_failed"; notes="La verificación no contenía el valor esperado."
    if verify!="verify_failed":
     for mode,suffix in (("sudo","sudo"),("unprivileged","unpriv")):
      label=f"d2-{s['id']}-r{n}-{suffix}"
      cmd=[sys.executable,str(RUNNER),"--host",args.host,"--port",str(args.port),"--user",args.user,"--fingerprint",args.fingerprint,"--mode",mode,"--label",label,"--overwrite"]
      result=subprocess.run(cmd,cwd=ROOT,env={**os.environ,"CIS_SSH_PASSWORD":password},capture_output=True,text=True)
      if result.returncode: raise RuntimeError("El motor de auditoría no completó la corrida.")
     rulelist=BASELINE_RULES if s["id"]=="baseline" else (s["rule"],)
     controls=mapped_controls()
     for rule in rulelist:
      xml=f"/tmp/res-{s['id']}-r{n}-{rule}.xml"; command=f"sudo oscap xccdf eval --profile {PROFILE} --rule xccdf_org.ssgproject.content_rule_{rule} --results {xml} {DATASTREAM}"
      output=exec_remote(client,command)
      if password: output=output.replace(password,"[REDACTADO]")
      result=parse_oscap(output,rule)
      text_dir=DAY2/"oscap_text"; text_dir.mkdir(parents=True,exist_ok=True)
      (text_dir/f"oscap-{s['id']}-r{n}-{rule}.txt").write_text(output,encoding="utf-8")
      DAY2.joinpath("oscap_xml").mkdir(parents=True,exist_ok=True)
      try:
       with client.open_sftp() as ftp: ftp.get(xml,str(DAY2/"oscap_xml"/Path(xml).name))
      except (OSError,paramiko.SFTPError):
       result="error"
      codes=[s["control"]] if s["control"] else [RULE_CONTROL[rule]]
      for code in codes:
       key=next((k for k,v in controls.items() if v==code),""); engine=engine_values(f"d2-{s['id']}-r{n}",code)
       a=engine.get("sudo",{}); b=engine.get("unprivileged",{})
       writer.writerow(dict(state_id=s["id"],rep=n,control_code=code,scenario_expected=s["expected"],truth_source=s["truth"],verify_ok=verify,
        engine_sudo_status=a.get("status",""),engine_sudo_observed=a.get("observed_value",""),engine_unpriv_status=b.get("status",""),engine_unpriv_observed=b.get("observed_value",""),oscap_rule=rule,oscap_result=result,started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),notes=notes)); f.flush()
    else:
     writer.writerow(dict(state_id=s["id"],rep=n,control_code=s["control"],scenario_expected=s["expected"],truth_source=s["truth"],verify_ok=verify,
      engine_sudo_status="",engine_sudo_observed="",engine_unpriv_status="",engine_unpriv_observed="",oscap_rule=s["rule"],oscap_result="",started_utc=started,finished_utc=datetime.now(timezone.utc).isoformat(),notes=notes)); f.flush()
    client.close()
   except Exception:
    # No incluir mensajes de biblioteca ni resultados remotos: evita fugas de credenciales.
    raise RuntimeError(f"Falló la ejecución del estado {s['id']} repetición {n}.") from None
 write_hashes(); return 0

def main(argv=None):
 try: return run(parse_args(argv))
 except Exception as exc:
  message=str(exc)
  secret=os.environ.get("CIS_SSH_PASSWORD","")
  print("Error: " + (message.replace(secret,"[REDACTADO]") if secret else message),file=sys.stderr)
  return 2

if __name__=="__main__": raise SystemExit(main())
