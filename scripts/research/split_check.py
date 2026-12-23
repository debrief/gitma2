"""Spec 055: the stop rule for the retrained networks (configs/split/train-check.json, written
before their launch), read from a development run's summary.

    python scripts/research/split_check.py --summary <summary.json> --out <check.json>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

RULE = Path("configs/split/train-check.json")
SEEDS = ("split-s1", "split-s2")
F1_LEAST, STEADY_MOST = 0.79, 0.05  # the rule's own lines, on man2L and quietL


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    S = json.loads(Path(a.summary).read_text())["splits"]
    rule = json.loads(RULE.read_text())
    tol = f"{float(rule['match_tolerance_s'])}"
    res: dict = {"rule": str(RULE), "networks": {}}
    for net in SEEDS:
        rows = []
        for q in rule["thresholds"]:
            on, off = (S[s][f"{net} alone, {q:g}"]["turns"][tol] for s in ("man2L", "quietL"))
            f1, steady = on["f1"], off["periods_given_a_turn"]
            rows.append({"threshold": q, "f1_man2L": f1, "steady_given_a_turn_quietL": steady,
                         "meets": f1 >= F1_LEAST and steady <= STEADY_MOST})  # fmt: skip
        ok = [r for r in rows if r["meets"]]
        res["networks"][net] = {"passes": bool(ok), "rows": rows,
                                "best": max(ok, key=lambda r: r["f1_man2L"]) if ok else None}  # fmt: skip
    nets = res["networks"]
    res["passes"] = all(n["passes"] for n in nets.values())
    res["enters_the_fresh_check"] = (
        max(SEEDS, key=lambda k: nets[k]["best"]["f1_man2L"]) if res["passes"] else None
    )
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    for k, n in nets.items():
        for r in n["rows"]:
            print(f"{k} {r['threshold']:g}: F1 {r['f1_man2L']:.3f}, steady"
                  f" {r['steady_given_a_turn_quietL']:.2f}, {'meets' if r['meets'] else 'no'}")  # fmt: skip
    print("passes:", res["passes"], "| enters:", res["enters_the_fresh_check"])


if __name__ == "__main__":
    main()
