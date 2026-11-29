"""Spec 042: the registered rule (FR-021), from gc_eval.py's summary of the quoted run.

    uv run python scripts/research/gc_rules.py <record with summary.json>

Gain: cut-gate − cut-hard, the paired difference in the share of held-course engagements with a
false manoeuvre under the primary condition, lies wholly below 0.
Cost bounded: on clean and on primary manoeuvring data the interval of cut-gate ÷ cut-ctl in
range lies wholly below the line.
Both: "gated preferred". Gain only: "gain, cost not bounded". No gain: "hardened kept".
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    rec = Path(sys.argv[1])
    s = json.loads((rec / "summary.json").read_text())
    proto = s["protocol"]
    line, prim = float(proto["decision"]["cost_line"]), proto["primary"]
    diff = s["systems"]["held"][prim]["gate_minus_cut-hard"]
    gain = diff["ci"][1] < 0.0
    costs = {c: s["systems"]["man"][c]["gate_over_ctl"][0] for c in ("off", prim)}
    bounded = all(v["ci"][1] < line for v in costs.values())
    outcome = ("gated preferred" if gain and bounded
               else "gain, cost not bounded" if gain else "hardened kept")  # fmt: skip
    held = {c: {k: v[k]["rate"] for k in ("cut-ctl", "cut-hard", "cut-gate")}
            for c, v in s["systems"]["held"].items()}  # fmt: skip
    man = {c: v["gate_over_ctl"][0]["ratio"] for c, v in s["systems"]["man"].items()}
    out = {
        "setting": s["chosen"], "line": line,
        "held_primary_gate_minus_hard": diff, "gain": gain,
        "range_gate_over_ctl": {c: {"ratio": v["ratio"], "ci": v["ci"]} for c, v in costs.items()},
        "cost_bounded": bounded, "outcome": outcome,
        "beside_not_decided": {
            "held_false_rates": held, "range_cost_by_condition": man,
            "worst_held_condition": max(held, key=lambda c: held[c]["cut-gate"]),
            "worst_cost_condition": max(man, key=lambda c: man[c]),
        },
    }  # fmt: skip
    (rec / "rules.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
