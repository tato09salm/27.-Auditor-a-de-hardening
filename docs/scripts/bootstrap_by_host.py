#!/usr/bin/env python3
"""IC percentiles mediante bootstrap por perfil sintético (cluster host_id).

Lee experimento/check_results.csv y conserva juntas las seis rondas y los
14 controles de cada host al remuestrear. Excluye filas con fallas inyectadas.
"""
from __future__ import annotations
import argparse, csv, json, random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", type=Path, default=ROOT / "experimento" / "check_results.csv")
parser.add_argument("--output", type=Path, default=ROOT / "docs" / "tablas" / "metricas_bootstrap_por_host.json")
ARGS = parser.parse_args()
SOURCE, OUTPUT = ARGS.source.resolve(), ARGS.output.resolve()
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
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(binary) if binary else 0.0
    total = tp + fp + fn + tn
    if total:
        pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / total**2
        kappa = (accuracy - pe) / (1 - pe) if pe < 1 else (1.0 if accuracy == 1 else 0.0)
    else:
        kappa = 0.0
    return {"exact_agreement": exact, "binary_accuracy": accuracy, "precision_failed": precision,
            "recall_failed": recall, "f1_failed": f1, "cohen_kappa": kappa}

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
    "cohen_kappa_engine_vs_synthetic_oracle": point["cohen_kappa"],
    "undefined_metric_convention": "precision/F1=0 when their denominators are zero; kappa=1 for perfect agreement with pe=1, otherwise 0; empty binary sample kappa=0.",
}
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
