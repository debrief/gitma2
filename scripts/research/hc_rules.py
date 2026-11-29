"""Spec 041: the registered trade rule (FR-031), from the quoted run's summaries.

    uv run python scripts/research/hc_rules.py <record with held.json and man/summary.json>

(a) cut-hard − cut-ctl, the paired difference in the share of held-course engagements with a
    false manoeuvre under all-central, lies wholly below 0;
(b) on off and on all-central, cut-hard ÷ cut-ctl in range (paired per engagement) is not wholly
    above 1.05.
Both: "hardened preferred". (a) without (b): "unhardened kept". Otherwise: "undecided".
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

LINE = 1.05


def main() -> int:
    rec = Path(sys.argv[1])
    held = json.loads((rec / "held.json").read_text())["all-central"]["pairs"]["cut-hard,cut-ctl"]
    man = json.loads((rec / "man" / "summary.json").read_text())
    a = held["ci"][1] < 0.0
    ratios = {}
    for c in ("off", "all-central"):
        d = json.loads((rec / "man" / "runs" / c / "decomp.json").read_text())
        r = d["pairs"]["all"]["cut-hard/cut-ctl"]["range"]
        ratios[c] = {"ratio": r["ratio"], "lo": r["lo"], "hi": r["hi"]}
    b = all(v["lo"] <= LINE for v in ratios.values())
    outcome = "hardened preferred" if a and b else "unhardened kept" if a else "undecided"
    out = {"held_primary_paired_difference": held, "range_hardened_over_unhardened": ratios,
           "a_false_rate_wholly_lower": a, "b_not_wholly_above_line": b, "line": LINE,
           "outcome": outcome, "systems_scored": sorted(man.get("off", {}))}  # fmt: skip
    (rec / "rules.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
