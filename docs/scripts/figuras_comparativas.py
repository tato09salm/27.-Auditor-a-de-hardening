#!/usr/bin/env python3
"""Crea las Figuras 1 y 2 desde datasets reales v0.1/v0.2 instrumentados."""
import argparse,csv,json
from collections import defaultdict,Counter
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--v01",type=Path,default=ROOT/"experimento"/"baseline_v0.1")
p.add_argument("--v02",type=Path,default=ROOT/"experimento"/"resultados_v0.2")
p.add_argument("--figures",type=Path,default=ROOT/"docs"/"figuras")
a=p.parse_args()
for d in (a.v01,a.v02):
    for name in ("check_results.csv","controls.csv"):
        if not (d/name).exists(): raise SystemExit(f"Falta {d/name}; no se generan figuras sin resultados reales.")
def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
sets={"v0.1":read(a.v01/"check_results.csv"),"v0.2":read(a.v02/"check_results.csv")}
controls={r["control_code"]:r["title"] for r in read(a.v02/"controls.csv")}
codes=list(controls)
def rates(rows,field):
    ans=[]
    for c in codes:
        subset=[r for r in rows if r["control_code"]==c and not r["injected_fault"] and r[field] in ("passed","failed")]
        ans.append(sum(r[field]=="passed" for r in subset)/len(subset) if subset else np.nan)
    return ans
fig,a1=plt.subplots(figsize=(12,6))
x=np.arange(len(codes));w=.19
for i,(ver,rows) in enumerate(sets.items()):
    a1.bar(x+(i*2)*w,rates(rows,"status"),w,label=f"Motor {ver}")
    a1.bar(x+(i*2+1)*w,rates(rows,"ground_truth"),w,label=f"Modelo {ver}")
a1.set_ylabel("Tasa de aprobación");a1.set_ylim(0,1.05);a1.set_xticks(x+1.5*w,codes,rotation=35,ha="right")
a1.set_title("Tasa de aprobación por control: motor y modelo sintético")
a1.legend(ncols=2);fig.tight_layout();a.figures.mkdir(parents=True,exist_ok=True);fig.savefig(a.figures/"figura1_aprobacion_por_control.png",dpi=240)

with (a.v02/"shim_invocations.jsonl").open(encoding="utf-8") as f:
    inv=Counter(json.loads(line)["evaluation_id"] for line in f if line.strip())
key={r["control_code"]:r["check_key"] for r in read(a.v02/"controls.csv")}
data=[]
for r in sets["v0.2"]:
    if r["injected_fault"]:continue
    eid=f"{r['host_id']}-R{r['round']}-{key[r['control_code']]}"
    data.append((r["control_code"],inv[eid],int(r["duration_ms"])))
groups=defaultdict(list)
for c,n,ms in data:groups[c].append((n,ms))
means=[sum(ms for _,ms in groups[c])/len(groups[c]) for c in codes]
modes=[Counter(n for n,_ in groups[c]).most_common(1)[0][0] for c in codes]
fig,a2=plt.subplots(figsize=(12,6));a2.bar(codes,means,color="#277da1")
a2.set_ylabel("Latencia media (ms)");a2.set_title("Latencia por control; etiqueta = invocaciones modales del shim")
a2.tick_params(axis="x",rotation=35)
for i,(v,n) in enumerate(zip(means,modes)):a2.text(i,v,f"{n} llamadas",ha="center",va="bottom",fontsize=8)
fig.tight_layout();fig.savefig(a.figures/"figura2_latencia_invocaciones.png",dpi=240)
print("Figuras 1 y 2 generadas desde v0.1 y v0.2 instrumentado.")
