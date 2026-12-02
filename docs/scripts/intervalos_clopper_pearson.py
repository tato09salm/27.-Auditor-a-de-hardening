#!/usr/bin/env python3
"""Exact two-sided 95% Clopper–Pearson intervals for observed disagreement rates."""

import argparse
import csv
import json
from pathlib import Path

from scipy.stats import beta


def read_counts(path: Path) -> dict:
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    eligible = [row for row in rows if not row["injected_fault"]]
    binary = [row for row in eligible if row["status"] in {"passed", "failed"}
              and row["ground_truth"] in {"passed", "failed"}]
    return {
        "rows_evaluable": len(eligible),
        "row_disagreements": sum(row["status"] != row["ground_truth"] for row in eligible),
        "rows_binary": len(binary),
        "binary_disagreements": sum(row["status"] != row["ground_truth"] for row in binary),
    }


def clopper_pearson(successes: int, trials: int, confidence: float = 0.95) -> tuple[float, float]:
    """Return the exact equal-tailed interval for a binomial proportion."""
    if trials <= 0 or not 0 <= successes <= trials:
        raise ValueError(f"conteos binomiales inválidos: {successes}/{trials}")
    alpha = 1 - confidence
    lower = 0.0 if successes == 0 else float(beta.ppf(alpha / 2, successes, trials - successes + 1))
    upper = 1.0 if successes == trials else float(beta.ppf(1 - alpha / 2, successes + 1, trials - successes))
    return lower, upper


def interval_record(label: str, successes: int, trials: int) -> dict:
    low, high = clopper_pearson(successes, trials)
    return {"label": label, "disagreements": successes, "trials": trials,
            "rate": successes / trials, "ci95": [low, high],
            "agreement_ci95": [1 - high, 1 - low]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--v02", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--markdown", type=Path, required=True)
    args = parser.parse_args()

    v01 = read_counts(args.baseline)
    v02 = read_counts(args.v02)
    records = [
        interval_record("v0.1 discrepancias en filas evaluables", v01["row_disagreements"], v01["rows_evaluable"]),
        interval_record("v0.1 discrepancias binarias", v01["binary_disagreements"], v01["rows_binary"]),
        interval_record("v0.2 discrepancias en filas evaluables", v02["row_disagreements"], v02["rows_evaluable"]),
        interval_record("v0.2 discrepancias binarias", v02["binary_disagreements"], v02["rows_binary"]),
    ]
    result = {"method": "Clopper-Pearson exacto, bilateral, 95 %",
              "source_files": {"v0.1": str(args.baseline), "v0.2": str(args.v02)},
              "counts": {"v0.1": v01, "v0.2": v02}, "intervals": records,
              "note": "El intervalo de concordancia es el complemento del intervalo de discrepancia.",
              "bootstrap_note": "Con 0 discrepancias en todas las remuestras por host, el bootstrap percentil para concordancia degenera en [1, 1]; el IC exacto binomial informa la incertidumbre por fila bajo el supuesto binomial."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def percent(value: float) -> str:
        return f"{100 * value:.4f} %"

    lines = ["# Intervalos exactos de Clopper–Pearson para discrepancias", "",
             "Intervalos bilaterales exactos al 95 %, calculados desde las filas sin fallas inyectadas de los CSV fuente.", "",
             "| Versión y base | Discrepancias | Tasa de discrepancia | IC exacto 95 % de discrepancia | IC complementario de concordancia |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for record in records:
        lo, hi = record["ci95"]
        alo, ahi = record["agreement_ci95"]
        lines.append(f"| {record['label']} | {record['disagreements']}/{record['trials']} | {percent(record['rate'])} | {percent(lo)}–{percent(hi)} | {percent(alo)}–{percent(ahi)} |")
    lines += ["", result["bootstrap_note"], ""]
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.write_text("\n".join(lines), encoding="utf-8")
    print(f"Intervalos guardados: {args.output} y {args.markdown}")


if __name__ == "__main__":
    main()
