"""Spec 055: the AIS model retrained with lost bearings, judged against configs/split/ais-loss-check.json.

    python scripts/research/ais_loss_judge.py <summary.json> <dir of fan_bands.mjs FAN_ONLY_MODEL rows>

The search and the model as trained before come from experiments/20261223-fan-motion/rows.
"""
# ruff: noqa: B023, E731, E501, E741, N806

import glob
import json
import sys

import numpy as np

old = {}
for f in ("check", "choose-low"):
    for r in json.load(open(f"experiments/20261223-fan-motion/rows/{f}.json")):
        old[r["id"]] = r
new = {}
for f in glob.glob(sys.argv[2] + "/*.json"):
    for r in json.load(open(f)):
        new[r["id"]] = r
rng = np.random.default_rng(0)


def boot(fn, n):
    v = [fn(rng.integers(0, n, n)) for _ in range(2000)]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


out = {}
for s in ("realL", "real"):
    ids = sorted(i for i in new if i.startswith(s + "-"))
    assert all(i in old for i in ids)
    N = np.array(
        [
            [
                new[i]["res"]["AIS model"][k]
                for k in ("range", "range50", "err", "width", "course", "speed")
            ]
            for i in ids
        ]
    )
    w = np.array([new[i]["rows"] for i in ids], float)
    O = np.array([[old[i]["res"]["AIS model"][k] for k in ("range", "err", "width")] for i in ids])
    S = np.array([[old[i]["res"]["search"][k] for k in ("range", "err", "width")] for i in ids])
    D = np.array(
        [
            [
                old[i]["res"]["search + drift x3"][k]
                if "search + drift x3" in old[i]["res"]
                else np.nan
                for k in ("range", "width")
            ]
            for i in ids
        ]
    )
    n = len(ids)
    gm = lambda a, b: lambda ix: float(np.exp(np.mean(np.log(a[ix] / b[ix]))))
    pooled = lambda col: lambda ix: float(np.sum(N[ix, col] * w[ix]) / np.sum(w[ix]))
    al = np.arange(n)
    o = {
        "engagements": n,
        "range_90_band_holds_pooled": [pooled(0)(al), boot(pooled(0), n)],
        "range_50_band_holds": [pooled(1)(al), boot(pooled(1), n)],
        "course_90": [pooled(4)(al), boot(pooled(4), n)],
        "speed_90": [pooled(5)(al), boot(pooled(5), n)],
        "median_range_error": {
            "retrained": float(np.median(N[:, 2])),
            "ais-ctl": float(np.median(O[:, 1])),
            "search": float(np.median(S[:, 1])),
        },
        "median_half_width": {
            "retrained": float(np.median(N[:, 3])),
            "ais-ctl": float(np.median(O[:, 2])),
            "search": float(np.median(S[:, 2])),
        },
        "search_over_retrained": [gm(S[:, 1], N[:, 2])(al), boot(gm(S[:, 1], N[:, 2]), n)],
        "ais_ctl_over_retrained": [gm(O[:, 1], N[:, 2])(al), boot(gm(O[:, 1], N[:, 2]), n)],
        "median_ratio_search_over_retrained": float(np.median(S[:, 1] / N[:, 2])),
        "shares_retrained_better_2x_better_2x_worse_than_search": [
            float(np.mean(S[:, 1] > N[:, 2])),
            float(np.mean(S[:, 1] > 2 * N[:, 2])),
            float(np.mean(N[:, 2] > 2 * S[:, 1])),
        ],
        "ais_ctl_band": float(np.mean(O[:, 0])),
        "search_band": float(np.mean(S[:, 0])),
        "drift_x3_band_where_stored": [float(np.nanmean(D[:, 0])), int(np.sum(~np.isnan(D[:, 0])))],
    }
    out[s] = o
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(json.dumps(out, indent=1))
