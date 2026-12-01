"""Spec 046: freeze the uncertainty statement from the development records (spent seeds 340
and 341, all splits pooled: FR-004) into ``configs/timelate/tl-u-statement.json``, which the
decision record binds by digest. Also prints the in-sample readings the registration's tuning
fields quote.

    uv run python scripts/research/tlu_freeze.py <record dir> [<record dir> ...]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from tma2.timelate.study14 import (
    fit_recalibration,
    fit_scales,
    fit_temperature,
    history_rows,
    period_inputs,
    study_split14,
)

OUT = Path("configs/timelate/tl-u-statement.json")


def main() -> None:
    dirs = [Path(d) for d in sys.argv[1:]]
    recs = []
    for d in dirs:
        s = json.loads((d / "summary.json").read_text())
        for split in s["splits"]:
            z = np.load(d / f"{split}.errors.npz")
            recs.append(
                (
                    d.name,
                    split,
                    {k: z[k] for k in z.files},
                    json.loads((d / f"{split}.periods.json").read_text()),
                )
            )
    hs = [h for _d, _s, _a, r in recs for h in history_rows(r)]
    temp = fit_temperature(hs)["temperature"]
    xs = []
    for i, (_d, _s, a, r) in enumerate(recs):
        x = period_inputs(a, r, temp)
        x["period"] = x["period"] + 10_000_000 * i
        x["bound"] = a["bound"][:, 0].astype(np.float64)
        xs.append(x)
    cat = {k: np.concatenate([x[k] for x in xs]) for k in xs[0]}
    frozen = {
        "what": "spec 046's uncertainty statement, fitted on spent seeds 340 and 341 "
        "(development records), all splits pooled",
        "records": [str(d) for d in dirs],
        "temperature": temp,
        "scales": fit_scales(cat),
        "recalibration": fit_recalibration(hs, temp),
        "bound_cuts": np.nanquantile(cat["bound"], [1 / 3, 2 / 3]).tolist(),
        "periods": len(hs),
    }
    OUT.write_text(json.dumps(frozen, indent=1) + "\n")
    print(json.dumps(frozen, indent=1))
    for d, split, a, r in recs:
        if split != "man2":
            continue
        rd = study_split14(a, r, frozen)
        print(d, split)
        for q, v in rd["intervals"].items():
            c = v["constant_over_statement"]
            print(
                f"  {q}: cov {v['coverage']:.3f} {np.round(v['coverage_ci'], 3)} "
                f"nse {v['median_nse']:.2f} undet {v['undetermined']:.2f} "
                f"const/stmt {c['geometric_mean']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}] "
                f"median {c['median_period_ratio']:.3f} periods {c['periods']}"
            )
        h = rd["history"]
        print(
            f"  history stated {h['stated_mean']:.3f} right {h['right_mean']:.3f} "
            f"diff {h['difference']:+.3f} {np.round(h['difference_ci'], 3)} slope {h['slope']:.2f}"
        )


if __name__ == "__main__":
    main()
