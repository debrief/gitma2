"""Research note 21: the control and the network with an arc fit on the demonstrator's presets
(anecdotes: six noise draws of each).

python scripts/research/split_presets.py <presets.json from split_presets.mjs> <out.md>
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import split_fast
from ghost_common import P
from split_dev import PRIORS, Net, net_spans, record, refit, search
from split_read import chord, declare, errors, match, vetoed


def main() -> None:
    split_fast.patch()
    net, rows = Net(), {}  # type: ignore[var-annotated]
    for d in json.loads(Path(sys.argv[1]).read_text()):
        t = np.array(d["t_s"], float)
        own = np.stack([d["own_x_m"], d["own_y_m"], 0 * t, 0 * t], axis=1).astype(float)
        true = np.array([[k["start_s"], k["end_s"]] for k in d["knots"]]).reshape(-1, 2)
        kinds = np.zeros((len(true), 2), bool)
        p = P(0, {}, t, own, np.array(d["truth"]), np.array(d["bearing_rad"], float),
              np.array(d["bearing_valid"]) > 0, d["sigma_rad"], true, kinds, np.zeros((0, 2)))  # fmt: skip
        j = d["joined"]
        res = {"joined": (j["spans"], chord(np.array(j["theta"]), j["knots"], t), j["took"])}
        t0 = time.perf_counter()
        prob, track = net(p)
        h = refit(p.pb, net_spans(prob, 0.3, len(t)), track, PRIORS["v3"])
        res["network 0.3 + arc fit"] = (h.fit.spans, h.fit.states, time.perf_counter() - t0)
        t0 = time.perf_counter()
        path = [record(q) for q in search(p.pb, "control")[1]]
        took = time.perf_counter() - t0
        for name, x in (
            ("control, margin 1", declare(path, 1.0)),
            ("control, margin 3", declare(path, 3.0)),
            ("control, network veto 0.1", vetoed(path, prob, 0.1)),
        ):
            res[name] = (x["spans"], x["states"], took)
        for name, (sp, st, took) in res.items():
            inv, miss = match(sp, true)
            rows.setdefault((d["preset"], name), []).append(
                [len(true) - miss, len(true), inv, *errors(st, p), took]
            )
    out = ["| preset | system | found | false | range error % | course ° | speed m/s | s |",
           "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for (preset, name), r in rows.items():
        v = np.array(r)
        m = np.median(v, axis=0)
        out.append(
            f"| {preset} | {name} | {v[:, 0].sum():.0f} of {v[:, 1].sum():.0f} |"
            f" {v[:, 2].sum():.0f} | {100 * m[3]:.1f} | {m[4]:.1f} | {m[5]:.2f} | {m[6]:.1f} |"
        )
    Path(sys.argv[2]).write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
