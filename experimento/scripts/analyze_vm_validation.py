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
REPORT=ROOT/"experimento/real_vm/dia2/concordancia_vistas.csv"
DISCREPANCIES=ROOT/"experimento/real_vm/dia2/discrepancias.csv"
FIELDS=("state_id","control_code","n_repeticiones","n_validas","n_invalidas","sudo_identico","unprivileged_identico","oscap_identico","concordancia_sudo","concordancia_unprivileged","concordancia_oscap","clasificacion_desacuerdo")
EVALUATORS=(("sudo","engine_sudo_status"),("unprivileged","engine_unpriv_status"),("oscap","oscap_result"))

def agrees(expected,value):
    if expected not in ("pass","fail"): return ""
    observed=(value or "").strip().lower()
    if observed in ("passed","pass"): result="pass"
    elif observed in ("failed","fail"): result="fail"
    else: return ""
    return str(result==expected).lower()

def analyze(rows, fwdefault_scope="exclude"):
    if fwdefault_scope not in ("exclude", "relabel"):
        raise ValueError("fwdefault_scope debe ser exclude o relabel")
    eligible=[r for r in rows if (r.get("verify_ok") or "").strip().lower()=="ok"]
    groups=defaultdict(list)
    for r in eligible: groups[(r["state_id"],r["control_code"])].append(r)

    matrix_evaluators=(("sudo","engine_sudo_status"),("unprivileged","engine_unpriv_status"),("oscap","oscap_result"))
    matrices=[]
    for source in ("cac","own"):
      source_rows=[r for r in eligible if r.get("truth_source")==source and r.get("scenario_expected") in ("pass","fail")]
      for evaluator,column in matrix_evaluators:
        counts={"true_pass":0,"false_pass":0,"true_fail":0,"false_fail":0}
        for r in source_rows:
          expected=r["scenario_expected"]; actual=(r.get(column) or "").strip().lower()
          if actual not in ("pass","passed","fail","failed"): continue
          actual="pass" if actual in ("pass","passed") else "fail"
          counts[("true_" if expected==actual else "false_")+actual]+=1
        matrix_name={"sudo":"engine_sudo","unprivileged":"engine_unprivileged","oscap":"oscap"}[evaluator]
        matrices.append(dict(truth_source=source,evaluator=matrix_name,**counts))

    # The original totals are deliberately derived from the confusion matrix.
    matrix_totals={evaluator:{key:sum(row[key] for row in matrices if row["evaluator"]=={"sudo":"engine_sudo","unprivileged":"engine_unprivileged","oscap":"oscap"}[evaluator])
                              for key in ("true_pass","false_pass","true_fail","false_fail")}
                   for evaluator,_ in matrix_evaluators}
    views=[]; details=[]
    for view in ("original","alcance_corregido"):
      for evaluator,column in matrix_evaluators:
        totals=dict(matrix_totals[evaluator])
        if view=="alcance_corregido":
          relabeled_expected="fail"
          scope_rows=[r for r in eligible if r.get("state_id")=="fwdefault-deny" and r.get("truth_source") in ("cac","own") and r.get("scenario_expected") in ("pass","fail")]
          for r in scope_rows:
            observed=(r.get(column) or "").strip().lower()
            if observed not in ("pass","passed","fail","failed"): continue
            actual="pass" if observed in ("pass","passed") else "fail"
            original_expected=r.get("scenario_expected")
            bucket=("true_" if original_expected==actual else "false_")+actual
            totals[bucket]-=1
            if fwdefault_scope=="relabel":
              relabeled_bucket=("true_" if relabeled_expected==actual else "false_")+actual
              totals[relabeled_bucket]+=1
        denominator=sum(totals.values())
        numerator=totals["true_pass"]+totals["true_fail"]
        view_expected=None if view=="original" else ("pass" if fwdefault_scope=="exclude" else "fail")
        scoped=[r for r in eligible if r.get("scenario_expected") in ("pass","fail") and r.get("truth_source") in ("cac","own")]
        if view=="alcance_corregido" and fwdefault_scope=="exclude":
          scoped=[r for r in scoped if r.get("state_id")!="fwdefault-deny"]
        for r in scoped:
          expected=r.get("scenario_expected") if view=="original" or r.get("state_id")!="fwdefault-deny" else view_expected
          match=agrees(expected,r.get(column))
          if match=="false":
            details.append(dict(view=view,state_id=r.get("state_id"),rep=r.get("rep"),evaluator=evaluator,
                                expected=expected,observed=r.get(column),clasificacion_desacuerdo=classify(r,evaluator)))
        discrepant=[]
        for r in scoped:
          expected=r.get("scenario_expected") if view=="original" or r.get("state_id")!="fwdefault-deny" else view_expected
          if agrees(expected,r.get(column))=="false": discrepant.append(f"{r.get('state_id')}:{r.get('rep')}")
        views.append(dict(view=view,fwdefault_scope=fwdefault_scope if view=="alcance_corregido" else "original",
                          evaluator=evaluator,numerador=numerator,denominador=denominator,filas_discrepantes=";".join(discrepant)))

    summary=[]
    chosen_view="alcance_corregido" if fwdefault_scope=="relabel" else "original"
    classified={(d["state_id"],d["rep"],d["evaluator"]):d["clasificacion_desacuerdo"] for d in details if d["view"]==chosen_view}
    for (sid,code),items in sorted(groups.items()):
        all_items=[r for r in rows if (r.get("state_id"),r.get("control_code"))==(sid,code)]
        labels=[]
        for r in items:
          for evaluator,_ in matrix_evaluators:
            label=classified.get((sid,r.get("rep"),evaluator))
            if label: labels.append(f"{evaluator}:{r.get('rep')}:{label}")
        summary.append(dict(state_id=sid,control_code=code,n_repeticiones=len(all_items),n_validas=len(items),n_invalidas=len(all_items)-len(items),
          sudo_identico=str(len({r.get("engine_sudo_status","") for r in items})<=1).lower(),
          unprivileged_identico=str(len({r.get("engine_unpriv_status","") for r in items})<=1).lower(),
          oscap_identico=str(len({r.get("oscap_result","") for r in items})<=1).lower(),
          concordancia_sudo=";".join(filter(None,(agrees(items[0].get("scenario_expected",""),r.get("engine_sudo_status")) for r in items))),
          concordancia_unprivileged=";".join(filter(None,(agrees(items[0].get("scenario_expected",""),r.get("engine_unpriv_status")) for r in items))),
          concordancia_oscap=";".join(filter(None,(agrees(items[0].get("scenario_expected",""),r.get("oscap_result")) for r in items))),
          clasificacion_desacuerdo=";".join(labels)))
    return summary,matrices,views,details

def classify(row,evaluator):
    if row.get("state_id")!="fwdefault-deny": return "discrepancia"
    return {"oscap":"alcance_distinto_escenario_regla","unprivileged":"limitacion_privilegios","sudo":"motor_evalua_solo_entrada"}.get(evaluator,"discrepancia")

def main(argv=None):
 p=argparse.ArgumentParser(); p.add_argument("--input",type=Path,default=SOURCE); p.add_argument("--summary",type=Path,default=SUMMARY); p.add_argument("--matrix",type=Path,default=MATRIX); p.add_argument("--report",type=Path,default=REPORT); p.add_argument("--discrepancies",type=Path,default=DISCREPANCIES); p.add_argument("--fwdefault-scope",choices=("exclude","relabel"),default="exclude"); a=p.parse_args(argv)
 with a.input.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
 summary,matrix,views,details=analyze(rows,a.fwdefault_scope); a.summary.parent.mkdir(parents=True,exist_ok=True)
 for path,items,fields in ((a.summary,summary,FIELDS),(a.matrix,matrix,("truth_source","evaluator","true_pass","false_pass","true_fail","false_fail")),(a.report,views,("view","fwdefault_scope","evaluator","numerador","denominador","filas_discrepantes")),(a.discrepancies,details,("view","state_id","rep","evaluator","expected","observed","clasificacion_desacuerdo"))):
  with path.open("w",encoding="utf-8",newline="") as f: w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(items)
 return 0
if __name__=="__main__": raise SystemExit(main())
