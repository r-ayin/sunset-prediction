#!/usr/bin/env python3
"""Evaluate sunset-prediction CSV observation logs (pure Python stdlib).

Usage:
    python3 benchmarks/eval.py benchmarks/sample_observations.csv
"""

from __future__ import annotations

import csv
import math
import sys
from pathlib import Path
from typing import List, Tuple


def _ranks(vals: List[float]) -> List[float]:
    indexed = sorted(enumerate(vals), key=lambda p: p[1])
    ranks = [0.0] * len(vals)
    i = 0
    while i < len(indexed):
        j = i
        while j + 1 < len(indexed) and indexed[j + 1][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_rank
        i = j + 1
    return ranks


def _pearson(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    if n < 2:
        return float("nan")
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return float("nan")
    return num / (dx * dy)


def _metrics(preds: List[float], obs: List[float], threshold: float = 0.60) -> Tuple[float, float, float, float, float]:
    n = len(preds)
    mae = sum(abs(p - o) for p, o in zip(preds, obs)) / n
    rmse = math.sqrt(sum((p - o) ** 2 for p, o in zip(preds, obs)) / n)
    hits = sum(1 for p, o in zip(preds, obs) if (p >= threshold) == (o >= threshold)) / n
    r = _pearson(preds, obs)
    rho = _pearson(_ranks(preds), _ranks(obs))
    return mae, rmse, hits, r, rho


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 benchmarks/eval.py <observations.csv>", file=sys.stderr)
        sys.exit(2)

    path = Path(sys.argv[1])
    preds, obs = [], []
    sh_preds, sh_obs = [], []
    template_rows = 0

    with path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if "EXAMPLE_TEMPLATE" in (row.get("notes") or ""):
                template_rows += 1
            p = float(row["predicted_score"])
            o = float(row["observed_score"])
            preds.append(p)
            obs.append(o)
            sh = (row.get("sunsethue_score") or "").strip()
            if sh:
                sh_preds.append(float(sh))
                sh_obs.append(o)

    if not preds:
        print("No valid rows found.", file=sys.stderr)
        sys.exit(1)

    if template_rows:
        print(f"NOTE: {template_rows}/{len(preds)} rows are marked EXAMPLE_TEMPLATE (format demo only, not a real benchmark).\n")

    mae, rmse, hits, r, rho = _metrics(preds, obs)
    print(f"Model: sunset-prediction (n={len(preds)})")
    print(f"  MAE              : {mae:.3f}")
    print(f"  RMSE             : {rmse:.3f}")
    print(f"  Hit rate (>=0.60): {hits:.1%}")
    print(f"  Pearson r        : {r:.3f}")
    print(f"  Spearman rho     : {rho:.3f}")

    if sh_preds:
        s_mae, s_rmse, s_hits, s_r, s_rho = _metrics(sh_preds, sh_obs)
        print(f"\nBaseline: Sunsethue (n={len(sh_preds)})")
        print(f"  MAE              : {s_mae:.3f}")
        print(f"  RMSE             : {s_rmse:.3f}")
        print(f"  Hit rate (>=0.60): {s_hits:.1%}")
        print(f"  Pearson r        : {s_r:.3f}")
        print(f"  Spearman rho     : {s_rho:.3f}")


if __name__ == "__main__":
    main()
