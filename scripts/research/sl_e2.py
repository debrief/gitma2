"""Spec 040 E2: the split scan's null on held-course targets, from tma2-scannull's shards.

    uv run python scripts/research/sl_e2.py <dir of scannull-*.json> <out dir>

Writes summary.json and tables.md: for each condition, window and variant (plain, wild bearings
edited, rows in ownship's turns dropped, both) the quantiles of the scan maximum, the share of
engagements over each threshold, and the threshold with a 5% and a 1% false-split rate, each
with an engagement-bootstrap interval. Engagements with a target change are left out and counted.
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np

THRESHOLDS = (9.2, 16.0, 25.0, 40.0, 60.0, 100.0, 115.0, 150.0, 200.0, 250.0, 400.0)
BOOT = 2000


def _interval(x: np.ndarray, f, rng: np.random.Generator) -> list[float]:  # type: ignore[no-untyped-def]
    n = x.size
    v = [f(x[rng.integers(0, n, n)]) for _ in range(BOOT)]
    return [float(np.quantile(v, 0.025)), float(np.quantile(v, 0.975))]


def main() -> int:
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    by: dict[str, dict[str, list[float]]] = {}
    counts: dict[str, dict[str, int]] = {}
    commits = set()
    for path in sorted(glob.glob(str(src / "scannull-*.json"))):
        doc = json.loads(Path(path).read_text())
        cond = doc["header"]["condition"]
        commits.add(doc["header"]["git_commit"])
        c = counts.setdefault(cond, {"engagements": 0, "with_target_change": 0})
        for e in doc["engagements"]:
            c["engagements"] += 1
            if e["target_changes"]:
                c["with_target_change"] += 1
                continue
            for key, v in e["max"].items():
                if v is not None:
                    by.setdefault(cond, {}).setdefault(key, []).append(float(v))
    rng = np.random.default_rng(40)
    summary: dict[str, object] = {"counts": counts, "commits": sorted(commits), "null": {}}
    lines = ["# E2: the split scan's null on held-course targets", ""]
    for cond, keys in by.items():
        lines += [f"## {cond}", "", f"Engagements {counts[cond]['engagements']}, left out for a "
                  f"target change {counts[cond]['with_target_change']}.", "",
                  "| window / variant | n | median | 95th | 99th | over 25 | threshold at 5% | at 1% |",
                  "|---|---|---|---|---|---|---|---|"]  # fmt: skip
        for key in sorted(keys, key=lambda k: (k.split("/")[0] != "whole", k)):
            x = np.asarray(keys[key])
            row = {
                "n": int(x.size),
                "median": float(np.median(x)),
                "q95": float(np.quantile(x, 0.95)),
                "q95_ci": _interval(x, lambda a: np.quantile(a, 0.95), rng),
                "q99": float(np.quantile(x, 0.99)),
                "over": {str(t): float((x > t).mean()) for t in THRESHOLDS},
                "over25_ci": _interval(x, lambda a: (a > 25.0).mean(), rng),
                "over_ci": {
                    str(t): _interval(x, lambda a, t=t: (a > t).mean(), rng) for t in THRESHOLDS
                },
            }
            summary["null"].setdefault(cond, {})[key] = row  # type: ignore[union-attr]
            lines.append(
                f"| {key} | {row['n']} | {row['median']:.1f} | {row['q95']:.1f} | "
                f"{row['q99']:.1f} | {row['over']['25.0']:.3f} "
                f"[{row['over25_ci'][0]:.3f}, {row['over25_ci'][1]:.3f}] | {row['q95']:.1f} "
                f"[{row['q95_ci'][0]:.1f}, {row['q95_ci'][1]:.1f}] | {row['q99']:.1f} |"
            )
        lines.append("")
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (out / "tables.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
