#!/usr/bin/env python3
"""Compara el dataset preservado v0.1 con una ejecución v0.2 real."""
import argparse, csv, math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--v01", type=Path, default=ROOT/"experimento"/"baseline_v0.1"/"check_results.csv")
p.add_argument("--v02", type=Path, default=ROOT/"experimento"/"resultados_v0.2"/"check_results.csv")
p.add_argument("--csv", type=Path, default=ROOT/"docs"/"tablas"/"regresion_v01_v02.csv")
p.add_argument("--md", type=Path, default=ROOT/"docs"/"tablas"/"regresion_v01_v02.md")
a=p.parse_args()
if not a.v02.exists():
    raise SystemExit(f"Falta {a.v02}; genere resultados v0.2 en Linux antes de comparar.")

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
def binary_metrics(rows):
    clean=[r for r in rows if not r.get("injected_fault")]
    b=[r for r in clean if r["status"] in ("passed","failed") and r["ground_truth"] in ("passed","failed")]
    tp=sum(r["status"]==r["ground_truth"]=="failed" for r in b)
    fp=sum(r["status"]=="failed" and r["ground_truth"]=="passed" for r in b)
    fn=sum(r["status"]=="passed" and r["ground_truth"]=="failed" for r in b)
    tn=sum(r["status"]==r["ground_truth"]=="passed" for r in b)
    n=len(b); acc=(tp+tn)/n if n else 0
    pe=((tp+fp)*(tp+fn)+(fn+tn)*(fp+tn))/n**2 if n else 0
    k=(acc-pe)/(1-pe) if pe<1 else (1.0 if acc==1 else 0.0)
    return {"exact_agreement":sum(r["status"]==r["ground_truth"] for r in clean)/len(clean) if clean else 0,
      "binary_accuracy":acc,"precision_failed":tp/(tp+fp) if tp+fp else 0,
      "sensitivity_failed":tp/(tp+fn) if tp+fn else 0,
      "f1_failed":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0,
      "cohen_kappa":k,"FP":fp,"FN":fn,"TP":tp,"TN":tn,
      "disagreements":sum(r["status"]!=r["ground_truth"] for r in clean)}

r1,r2=read(a.v01),read(a.v02)
key=lambda r:(r["host_id"],r["round"],r["control_code"])
m1={key(r):r for r in r1}; m2={key(r):r for r in r2}
changed=[(m1[k],m2[k]) for k in sorted(m1.keys()&m2.keys()) if m1[k]["status"]!=m2[k]["status"]]
allowed={"SHADOW-PERMS","AUTH-PWQUALITY","AUTH-FAILLOCK"}
regressions=[(x,y) for x,y in changed if y["control_code"] not in allowed]
remaining=[r for r in r2 if not r.get("injected_fault") and r["status"]!=r["ground_truth"]]
out=[]
codes=sorted({r["control_code"] for r in r1}|{r["control_code"] for r in r2})
for code in codes:
    x=[r for r in r1 if r["control_code"]==code]; y=[r for r in r2 if r["control_code"]==code]
    xmet,ymet=binary_metrics(x),binary_metrics(y)
    for name in ("exact_agreement","binary_accuracy","precision_failed","sensitivity_failed","f1_failed","cohen_kappa","FP","FN"):
        out.append({"control":code,"metric":name,"v0.1":xmet[name],"v0.2":ymet[name]})
out += [{"control":"ALL","metric":name,"v0.1":binary_metrics(r1)[name],"v0.2":binary_metrics(r2)[name]} for name in ("exact_agreement","binary_accuracy","precision_failed","sensitivity_failed","f1_failed","cohen_kappa","FP","FN")]
a.csv.parent.mkdir(parents=True,exist_ok=True)
with a.csv.open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["control","metric","v0.1","v0.2"]);w.writeheader();w.writerows(out)
lines=["# Regresión v0.1 frente a v0.2","",f"Estados distintos: **{len(changed)}**; fuera de los tres controles corregidos: **{len(regressions)}**.",f"Discrepancias exactas: **{binary_metrics(r1)['disagreements']} → {binary_metrics(r2)['disagreements']}**.","", "| Control | Métrica | v0.1 | v0.2 |","|---|---|---:|---:|"]
for q in out: lines.append(f"| {q['control']} | {q['metric']} | {q['v0.1']:.6f} | {q['v0.2']:.6f} |" if isinstance(q['v0.1'],float) else f"| {q['control']} | {q['metric']} | {q['v0.1']} | {q['v0.2']} |")
if regressions:
    lines += ["", "## Cambios fuera de alcance", ""]
    lines += [f"- {x['host_id']} R{x['round']} {x['control_code']}: {x['status']} → {y['status']}" for x,y in regressions]
if remaining:
    lines += ["", "## Discrepancias v0.2 pendientes", ""]
    lines += [f"- {r['host_id']} R{r['round']} {r['control_code']}: {r['status']} vs {r['ground_truth']} — TODO-INVESTIGAR (observado: {r['observed_value']})" for r in remaining]
a.md.write_text("\n".join(lines)+"\n",encoding="utf-8")
print(f"v0.1 discrepancies={binary_metrics(r1)['disagreements']}; v0.2 discrepancies={binary_metrics(r2)['disagreements']}; changed={len(changed)}; out-of-scope={len(regressions)}; remaining_rows={len(remaining)}")
