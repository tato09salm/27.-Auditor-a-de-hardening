#!/usr/bin/env python3
"""IC percentiles mediante bootstrap por perfil sintético (cluster host_id).

Lee experimento/check_results.csv y conserva juntas las seis rondas y los
14 controles de cada host al remuestrear. Excluye filas con fallas inyectadas.
"""
from __future__ import annotations
import csv, json, random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "experimento" / "check_results.csv"
OUTPUT = ROOT / "docs" / "tablas" / "metricas_bootstrap_por_host.json"
REPS = 10_000
SEED = 42

with SOURCE.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
clean = [r for r in rows if not r["injected_fault"]]
by_host: dict[str, list[dict]] = defaultdict(list)
for row in clean:
    by_host[row["host_id"]].append(row)
hosts = sorted(by_host)

def metricas(sample_rows: list[dict]) -> dict[str, float]:
    exact = sum(r["status"] == r["ground_truth"] for r in sample_rows) / len(sample_rows)
    binary = [r for r in sample_rows if r["status"] in ("passed", "failed") and r["ground_truth"] in ("passed", "failed")]
    tp = sum(r["status"] == "failed" and r["ground_truth"] == "failed" for r in binary)
    fp = sum(r["status"] == "failed" and r["ground_truth"] == "passed" for r in binary)
    fn = sum(r["status"] == "passed" and r["ground_truth"] == "failed" for r in binary)
    tn = sum(r["status"] == "passed" and r["ground_truth"] == "passed" for r in binary)
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    f1 = 2 * precision * recall / (precision + recall)
    accuracy = (tp + tn) / len(binary)
    return {"exact_agreement": exact, "binary_accuracy": accuracy, "precision_failed": precision, "recall_failed": recall, "f1_failed": f1}

def confusion(sample_rows: list[dict]) -> tuple[int, int, int, int]:
    b = [r for r in sample_rows if r["status"] in ("passed", "failed") and r["ground_truth"] in ("passed", "failed")]
    return (
        sum(r["status"] == "failed" and r["ground_truth"] == "failed" for r in b),
        sum(r["status"] == "failed" and r["ground_truth"] == "passed" for r in b),
        sum(r["status"] == "passed" and r["ground_truth"] == "failed" for r in b),
        sum(r["status"] == "passed" and r["ground_truth"] == "passed" for r in b),
    )

def ci(values: list[float]) -> list[float]:
    values.sort()
    return [values[int(0.025 * REPS)], values[int(0.975 * REPS)]]

point = metricas(clean)
tp, fp, fn, tn = confusion(clean)
accuracy = (tp + tn) / (tp + fp + fn + tn)
pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (tp + fp + fn + tn) ** 2
kappa = (accuracy - pe) / (1 - pe)
rng = random.Random(SEED)
boot = {key: [] for key in point}
for _ in range(REPS):
    sampled = [rng.choice(hosts) for _ in hosts]
    sample_rows = [row for host in sampled for row in by_host[host]]
    for key, value in metricas(sample_rows).items():
        boot[key].append(value)
result = {
    "description": "Bootstrap percentil por host_id; cada perfil conserva sus rondas y controles; filas con fault injection excluidas.",
    "synthetic_host_profiles": len(hosts),
    "fault_free_rows": len(clean),
    "binary_rows": tp + fp + fn + tn,
    "replicates": REPS,
    "seed": SEED,
    "confusion_failed_positive": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
    "point_estimates": point,
    "ci95": {key: ci(vals) for key, vals in boot.items()},
    "cohen_kappa_engine_vs_synthetic_oracle": kappa,
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
