#!/usr/bin/env python3
"""Relaciona invocaciones observadas del shim con latencia por control."""
import argparse,csv,json,statistics
from collections import Counter,defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("results",type=Path,help="directorio de resultados de una ejecución instrumentada")
p.add_argument("--table",type=Path,default=ROOT/"docs"/"tablas"/"latencia_por_control.csv")
p.add_argument("--summary",type=Path,default=ROOT/"docs"/"tablas"/"latencia_shim.json")
p.add_argument("--figure",type=Path,default=ROOT/"docs"/"figuras"/"figura2_latencia_invocaciones.png")
a=p.parse_args(); d=a.results
with (d/"check_results.csv").open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
counts=Counter()
with (d/"shim_invocations.jsonl").open(encoding="utf-8") as f:
    for line in f:
        if line.strip(): counts[json.loads(line)["evaluation_id"]]+=1
with (d/"controls.csv").open(encoding="utf-8-sig",newline="") as f: controls={r["control_code"]:r for r in csv.DictReader(f)}
data=[]
for r in rows:
    if r["injected_fault"]: continue
    eid=f"{r['host_id']}-R{r['round']}-{controls[r['control_code']]['check_key']}"
    data.append((r["control_code"],counts[eid],int(r["duration_ms"])))
group=defaultdict(list)
for code,n,ms in data: group[code].append((n,ms))
output=[]
for code,vals in sorted(group.items()):
    distribution=Counter(n for n,_ in vals)
    mode=distribution.most_common(1)[0][0]
    output.append({"control":code,"evaluations":len(vals),"shim_invocations_mode":mode,
      "shim_invocations_mean":sum(n for n,_ in vals)/len(vals),"latency_mean_ms":statistics.mean(ms for _,ms in vals),
      "latency_median_ms":statistics.median(ms for _,ms in vals),"invocation_distribution":json.dumps(dict(sorted(distribution.items())) )})
a.table.parent.mkdir(parents=True,exist_ok=True)
with a.table.open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
xs=[n for _,n,_ in data];ys=[ms for _,_,ms in data]
xbar=sum(xs)/len(xs);ybar=sum(ys)/len(ys)
slope=sum((x-xbar)*(y-ybar) for x,y in zip(xs,ys))/sum((x-xbar)**2 for x in xs) if len(set(xs))>1 else 0.0
intercept=ybar-slope*xbar
summary={"evaluations":len(data),"n_invocation_groups":dict(sorted(Counter(xs).items())),"linear_model_latency_ms":f"{intercept:.3f} + {slope:.3f} * shim_invocations","intercept_base_ms":intercept,"cost_per_shim_invocation_ms":slope,
 "interpretation":"La medición caracteriza el arnés unshare/bash más los procesos shim. No representa latencia propia del evaluador Python del motor."}
a.summary.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
try:
 import matplotlib;matplotlib.use("Agg");import matplotlib.pyplot as plt
 fig,ax=plt.subplots(figsize=(10,5.5));ordered=sorted(group)
 means=[statistics.mean(ms for _,ms in group[c]) for c in ordered]
 modes=[Counter(n for n,_ in group[c]).most_common(1)[0][0] for c in ordered]
 ax.bar(ordered,means,color="#277da1");ax.set_ylabel("Latencia media (ms)");ax.set_xlabel("Control");ax.set_title("Latencia por control; rótulo = invocaciones modales del shim")
 ax.set_xticks(range(len(ordered)),ordered,rotation=35,ha="right")
 for i,(v,n) in enumerate(zip(means,modes)): ax.text(i,v,f"{n} llamadas",ha="center",va="bottom",fontsize=8)
 fig.tight_layout();a.figure.parent.mkdir(parents=True,exist_ok=True);fig.savefig(a.figure,dpi=200)
except ImportError:
 print("matplotlib no disponible; tabla y regresión sí fueron generadas")
print(json.dumps(summary,indent=2,ensure_ascii=False))
