#!/usr/bin/env python3
"""Extrae las métricas numéricas del DOCX y las contrasta con JSON generado."""
import argparse,json,re,sys
from pathlib import Path
from docx import Document
if hasattr(sys.stdout,"reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("docx",type=Path)
p.add_argument("--metrics",type=Path,default=ROOT/"docs"/"tablas"/"metricas.json")
p.add_argument("--bootstrap",type=Path,default=ROOT/"docs"/"tablas"/"metricas_bootstrap_por_host.json")
a=p.parse_args()
doc=Document(a.docx)
text="\n".join([p.text for p in doc.paragraphs]+[c.text for t in doc.tables for row in t.rows for c in row.cells])
metrics=json.loads(a.metrics.read_text(encoding="utf-8")) if a.metrics.exists() else None
bootstrap=json.loads(a.bootstrap.read_text(encoding="utf-8")) if a.bootstrap.exists() else None
issues=[]
if metrics:
    expected={"80 discrepancies":80,"baseline clean rows":metrics["clean_rows"],
      "baseline exact matches":metrics["exact_matches"],"FP":metrics["confusion"]["FP"],"FN":metrics["confusion"]["FN"]}
    def count_in_text(n):
        return str(n) in text or f"{n//1000}.{n%1000:03d}" in text
    checks={"80 discrepancies":re.search(r"\b80\b",text) is not None,
      "baseline clean rows":count_in_text(metrics["clean_rows"]),
      "baseline exact matches":count_in_text(metrics["exact_matches"]),
      "FP":str(metrics["confusion"]["FP"]) in text,
      "FN":str(metrics["confusion"]["FN"]) in text}
    for name,ok in checks.items():
        if not ok: issues.append(f"No se encontró en el DOCX la cifra {name}={expected[name]} del JSON.")
    if bootstrap:
        kappa=bootstrap["point_estimates"]["cohen_kappa"]
        ci=bootstrap["ci95"]["cohen_kappa"]
        for val in (f"{kappa:.4f}",f"{ci[0]:.4f}",f"{ci[1]:.4f}"):
            if val not in text: issues.append(f"No se encontró κ/IC de bootstrap {val} en el DOCX.")
v2_files=[ROOT/"experimento"/"resultados_v0.2"/"check_results.csv",ROOT/"docs"/"tablas"/"metricas_bootstrap_v0.2.json"]
pending=any(not f.exists() for f in v2_files)
if pending and "TODO-VERIFICAR" not in text: issues.append("La ejecución v0.2 no existe y el DOCX no marca el resultado pendiente.")
print("Cifras extraídas del DOCX:")
for line in text.splitlines():
    if re.search(r"\d+(?:[.,]\d+)?\s*%|80\s+discrepancias|κ\s*=|TODO-VERIFICAR",line): print("-",line[:220])
print("\nDiscrepancias:",len(issues))
for issue in issues: print("-",issue)
print("Estado v0.2:","pendiente de ejecución en Linux" if pending else "ejecución disponible")
sys.exit(1 if issues else 0)
