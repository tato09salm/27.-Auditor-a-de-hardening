#!/usr/bin/env python3
"""Descompone exclusiones y contrasta tasas observadas con el modelo binomial."""
import argparse, csv, json, math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--source", type=Path, default=ROOT / "experimento" / "baseline_v0.1" / "check_results.csv")
p.add_argument("--output", type=Path, default=ROOT / "docs" / "tablas" / "exclusiones.json")
p.add_argument("--csv", type=Path, default=ROOT / "docs" / "tablas" / "exclusiones.csv")
p.add_argument("--md", type=Path, default=ROOT / "docs" / "tablas" / "exclusiones.md")
a = p.parse_args()
with a.source.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
by_run = defaultdict(list)
for r in rows:
    by_run[r["run_id"]].append(r)
offline_runs = {run for run, rr in by_run.items() if any(r["injected_fault"] == "host_offline" for r in rr)}
offline_rows = sum(r["injected_fault"] == "host_offline" for r in rows)
timeout_rows = sum(r["injected_fault"] == "command_timeout" for r in rows)
available_runs = len(by_run) - len(offline_runs)

def binom_cdf(k, n, prob):
    return sum(math.comb(n, i) * prob**i * (1-prob)**(n-i) for i in range(k+1))

def two_sided(n, k, prob):
    left, right = binom_cdf(k, n, prob), 1 - binom_cdf(k-1, n, prob)
    return min(1.0, 2 * min(left, right))

# El generador sortea 14 eventos independientes por cada host-ronda disponible.
source = (ROOT / "experimento" / "scripts" / "build_dataset.py").read_text(encoding="utf-8")
draws_per_round = "timeouts = {c[\"check_key\"] for c in CONTROLS if hrng.random() < P_TIMEOUT}" in source
result = {
    "rows_total": len(rows), "controls_per_host_round": len(rows) // len(by_run),
    "host_rounds_total": len(by_run), "host_offline_host_rounds": len(offline_runs),
    "host_offline_rows": offline_rows, "host_offline_expected_host_rounds": 240 * .03,
    "host_offline_two_sided_binomial_p": two_sided(240, len(offline_runs), .03),
    "available_host_rounds": available_runs, "command_timeout_rows": timeout_rows,
    "command_timeout_expected_rows": available_runs * 14 * .005,
    "command_timeout_two_sided_binomial_p": two_sided(available_runs * 14, timeout_rows, .005),
    "timeout_draw_applied_per_control_per_available_host_round": draws_per_round,
    "note": "La semilla puede producir una realización distinta de la esperanza; timeout se sortea por control y host-ronda disponible.",
}
a.output.parent.mkdir(parents=True, exist_ok=True)
a.output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
table=[("Tipo", "Observado", "Esperanza", "p bilateral", "Descomposición"),
 ("host_offline filas",offline_rows,f"{240*.03:.2f} host-rondas; {240*.03*14:.2f} filas","—",f"{len(offline_runs)} × 14"),
 ("command_timeout filas",timeout_rows,f"{available_runs} × 14 × 0,005 = {available_runs*14*.005:.2f}",f"{result['command_timeout_two_sided_binomial_p']:.4f}","timeout sorteado por cada control disponible")]
a.csv.parent.mkdir(parents=True,exist_ok=True)
with a.csv.open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f);w.writerows(table)
a.md.write_text("| "+" | ".join(table[0])+" |\n|---|---:|---:|---:|---|\n"+"\n".join("| "+" | ".join(map(str,row))+" |" for row in table[1:])+"\n",encoding="utf-8")
print(json.dumps(result, indent=2, ensure_ascii=False))
