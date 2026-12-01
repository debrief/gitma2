"""Table from ``ghost_arc.py`` (research note 16, follow-on A1).

uv run python scripts/research/ghost_arc_summary.py <arc.json> > tables.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np


def med(x: list[float]) -> str:
    a = np.percentile(np.array(x, dtype=float), [25, 50, 75])
    return f"{a[1]:.1f} [{a[0]:.1f}, {a[2]:.1f}]"


def main() -> None:
    d = [r for r in json.loads(Path(sys.argv[1]).read_text()) if r["own_turns"] > 0]
    lams = list(d[0]["by_lambda"])
    print(f"{len(d)} periods with at least one ownship turn. Median [quartiles] over periods.\n")
    print(
        "| Range scale λ | Ghost on noise-free bearings: cost | Ghost: bearings' cost − truth's |"
        " Ghost: log prior − truth's | Ghost: log posterior − truth's |"
        " Same manoeuvres: cost − truth's | Same manoeuvres: log posterior − truth's |"
        " Same manoeuvres: range factor reached |"
    )
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for lam in lams:
        g = [r["by_lambda"][lam]["ghost"] for r in d]
        s = [r["by_lambda"][lam]["same"] for r in d]
        tr = [r["truth"] for r in d]

        def pr(x: dict) -> float:  # type: ignore[type-arg]
            return float(x["legs"] + x["changes"] + x["state"])

        print(
            f"| {lam} | {med([r['by_lambda'][lam]['free0']['cost'] for r in d])} |"
            f" {med([a['cost'] - b['cost'] for a, b in zip(g, tr, strict=True)])} |"
            f" {med([pr(a) - pr(b) for a, b in zip(g, tr, strict=True)])} |"
            f" {med([a['post'] - b['post'] for a, b in zip(g, tr, strict=True)])} |"
            f" {med([a['cost'] - b['cost'] for a, b in zip(s, tr, strict=True)])} |"
            f" {med([a['post'] - b['post'] for a, b in zip(s, tr, strict=True)])} |"
            f" {float(np.exp(np.median([a['log_range_ratio_median'] for a in s]))):.2f} |"
        )
    per = [
        (r["by_lambda"]["0.7"]["ghost"]["post"] - r["truth"]["post"])
        / max(r["ghost_manoeuvres"] - r["true_manoeuvres"], 1)
        for r in d
        if r["ghost_manoeuvres"] > r["true_manoeuvres"]
    ]
    print(f"\nLog posterior per extra manoeuvre at λ = 0.7: {med(per)} ({len(per)} periods).")


if __name__ == "__main__":
    main()
