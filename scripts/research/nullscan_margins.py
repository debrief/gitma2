"""The trade-off curve of two declaration rules on the fresh-search development runs (research
note 16, follow-on B; spent seed 341, nothing registered).

For each error condition: the share of quiet periods given a manoeuvre, and the manoeuvres
invented and missed on Annex B periods, for the control's evidence margin (1 to 10 nats) and for
the null-calibrated rule at each level. The owner's line is 5% of quiet periods.

    python scripts/research/nullscan_margins.py experiments/20261201-nullscan-dev > margins.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

MARGINS = (1.0, 2.0, 3.0, 4.0, 5.0, 7.0, 10.0)
ALPHAS = (0.2, 0.1, 0.05, 0.02, 0.01)
CONDITIONS = (
    ("clean", "fresh-quiet", "fresh-man2"),
    ("bearing sd not told", "fresh-quiet-sigma", "fresh-man2-sigma"),
    ("all four errors", "fresh-quiet-all", "fresh-man2-all"),
    ("correlated", "fresh-quiet-corr", None),
)


def by_margin(r: dict, margin: float) -> dict:  # type: ignore[type-arg]
    ev = [x["evidence_quiet"] for x in r["path"]]
    i = 0
    while i + 1 < len(ev) and ev[i] - ev[i + 1] < margin:
        i += 1
    out: dict = r["path"][i]  # type: ignore[type-arg]
    return out


def by_alpha(r: dict, alpha: float) -> dict:  # type: ignore[type-arg]
    out: dict = r["path"][r["declared"][f"null-{alpha:g}"]]  # type: ignore[type-arg]
    return out


def main() -> None:
    root = Path(sys.argv[1])
    for name, quiet, man in CONDITIONS:
        q = json.loads((root / f"{quiet}.json").read_text())
        m = json.loads((root / f"{man}.json").read_text()) if man else []
        true = sum(r["true"] for r in m)
        print(f"### {name} ({len(q)} quiet periods, {len(m)} Annex B periods, {true} manoeuvres)\n")
        print("| Rule | Quiet periods given a manoeuvre | Invented | Missed |")
        print("| --- | --- | --- | --- |")
        rules = [(f"control, margin {g:g}", by_margin, g) for g in MARGINS]
        rules += [(f"null rule, level {a:g}", by_alpha, a) for a in ALPHAS]
        for label, pick, arg in rules:
            false = sum(pick(r, arg)["manoeuvres"] > 0 for r in q) / len(q)
            inv = sum(pick(r, arg)["invented"] for r in m) if m else "-"
            mis = sum(pick(r, arg)["missed"] for r in m) if m else "-"
            print(f"| {label} | {false:.3f} | {inv} | {mis} |")
        print()


if __name__ == "__main__":
    main()
