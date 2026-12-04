#!/usr/bin/env python3
"""Resume consistencia y concordancia de las corridas de validación Día 2."""
from __future__ import annotations
import argparse, csv
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"experimento/real_vm/dia2/corridas.csv"
SUMMARY=ROOT/"experimento/real_vm/dia2/resumen.csv"
MATRIX=ROOT/"experimento/real_vm/dia2/matriz_concordancia.csv"
FIELDS=("state_id","control_code","n_repeticiones","sudo_identico","unprivileged_identico","oscap_identico","concordancia_sudo","concordancia_unprivileged","concordancia_oscap","clasificacion_desacuerdo")

def agrees(expected,value):
    if expected not in ("pass","fail"): return ""
    observed=(value or "").strip().lower()
    if observed in ("passed","pass"): result="pass"
    elif observed in ("failed","fail"): result="fail"
    else: return ""
    return str(result==expected).lower()

def analyze(rows):
    eligible=[r for r in rows if r.get("verify_ok")!="verify_failed"]
    groups=defaultdict(list)
    for r in eligible: groups[(r["state_id"],r["control_code"])].append(r)
    summary=[]
    for (sid,code),items in sorted(groups.items()):
        exp=items[0].get("scenario_expected","")
        summary.append(dict(state_id=sid,control_code=code,n_repeticiones=len(items),
          sudo_identico=str(len({r.get("engine_sudo_status","") for r in items})==1).lower(),
          unprivileged_identico=str(len({r.get("engine_unpriv_status","") for r in items})==1).lower(),
          oscap_identico=str(len({r.get("oscap_result","") for r in items})==1).lower(),
          concordancia_sudo=";".join(filter(None,(agrees(exp,r.get("engine_sudo_status")) for r in items))),
          concordancia_unprivileged=";".join(filter(None,(agrees(exp,r.get("engine_unpriv_status")) for r in items))),
          concordancia_oscap=";".join(filter(None,(agrees(exp,r.get("oscap_result")) for r in items))),clasificacion_desacuerdo=""))
    # Confusion counts by truth source and by source x evaluator.
    matrices=[]
    for source in ("cac","own"):
      source_rows=[r for r in eligible if r.get("truth_source")==source and r.get("scenario_expected") in ("pass","fail")]
      for evaluator,column in (("engine_sudo","engine_sudo_status"),("engine_unprivileged","engine_unpriv_status"),("oscap","oscap_result")):
        counts={"true_pass":0,"false_pass":0,"true_fail":0,"false_fail":0}
        for r in source_rows:
          expected=r["scenario_expected"]; actual=(r.get(column) or "").lower()
          if actual not in ("pass","passed","fail","failed"): continue
          actual="pass" if actual in ("pass","passed") else "fail"
          bucket=("true_" if expected==actual else "false_")+actual
          counts[bucket]+=1
        matrices.append(dict(truth_source=source,evaluator=evaluator,**counts))
    return summary,matrices

def main(argv=None):
 p=argparse.ArgumentParser(); p.add_argument("--input",type=Path,default=SOURCE); p.add_argument("--summary",type=Path,default=SUMMARY); p.add_argument("--matrix",type=Path,default=MATRIX); a=p.parse_args(argv)
 with a.input.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
 summary,matrix=analyze(rows); a.summary.parent.mkdir(parents=True,exist_ok=True)
 for path,items,fields in ((a.summary,summary,FIELDS),(a.matrix,matrix,("truth_source","evaluator","true_pass","false_pass","true_fail","false_fail"))):
  with path.open("w",encoding="utf-8",newline="") as f: w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(items)
 return 0
if __name__=="__main__": raise SystemExit(main())
