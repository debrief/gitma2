# ruff: noqa
"""Spec 046 development round 2 (c2; exploratory). Usage: <fit record dir> <check record dir>."""

import sys, json, numpy as np
from pathlib import Path

sys.path.insert(0, "scripts/research")
from tlu_fit import load
from tma2.timelate.study14 import (
    fit_scales,
    stated,
    Z90,
    UNDETERMINED,
    history_rows,
    fit_temperature,
    period_inputs,
)

F, C = load(Path(sys.argv[1])), load(Path(sys.argv[2]))
fj = json.load(open("experiments/20261201-tlu-dev/fit.json"))
t = fj["temperature"]["temperature"]
sc = fj["scales"]["course"]


def rows(rec):
    out = []
    for split, (arr, recs) in rec.items():
        x = period_inputs(arr, recs, t)
        right = {h["ordinal"]: h["right"] for h in history_rows(recs)}
        by = {r["ordinal"]: r for r in recs}
        rr = np.array([right.get(int(o), False) for o in x["period"]])
        # distances to true and declared manoeuvres (s)
        dt_true = np.full(rr.size, np.inf)
        dt_dec = np.full(rr.size, np.inf)
        for o in np.unique(x["period"]):
            idx = np.flatnonzero(x["period"] == o)
            tt = np.arange(idx.size) * 30.0
            for key, d in (("true", dt_true), ("dec", dt_dec)):
                sp = by[int(o)]["true"] if key == "true" else by[int(o)]["ctl"].get("spans", [])
                for s0, s1 in np.asarray(sp, float).reshape(-1, 2):
                    d[idx] = np.minimum(
                        d[idx], np.where(tt < s0, s0 - tt, np.where(tt > s1, tt - s1, 0.0))
                    )
        spd = arr["q_true"][:, 2].astype(float)
        out.append(
            dict(
                split=np.array([split] * rr.size),
                right=rr,
                e=x["err"][:, 1],
                s0=x["sd0"][:, 1],
                sb=x["sb"][:, 1],
                dtt=dt_true,
                dtd=dt_dec,
                spd=spd,
                qs=arr["q_ctl"][:, 0, 2].astype(float),
            )
        )
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}


X = rows(C)
s = stated(X["s0"], X["sb"], sc["a"], sc["b"])
ok = np.isfinite(X["e"]) & np.isfinite(s) & (Z90 * s <= UNDETERMINED)
cv = np.abs(X["e"]) <= Z90 * s
m0 = ok & X["right"] & (X["split"] == "man2")
print("man2 right rows", m0.sum(), "cov", cv[m0].mean().round(3))
for name, v, edges in (
    ("dist true manoeuvre", X["dtt"], [0, 1, 120, 300, 900, 1e9]),
    ("dist declared", X["dtd"], [0, 1, 120, 300, 900, 1e9]),
    ("true speed m/s", X["spd"], [0, 2, 4, 6, 8, 99]),
    ("sd0 deg", np.degrees(X["s0"]), [0, 1, 3, 10, 30, 999]),
):
    print(
        name,
        [
            (
                lo,
                int((m0 & (v >= lo) & (v < hi)).sum()),
                round(float(cv[m0 & (v >= lo) & (v < hi)].mean()), 3)
                if (m0 & (v >= lo) & (v < hi)).any()
                else None,
            )
            for lo, hi in zip(edges[:-1], edges[1:])
        ],
    )
# all right rows, all splits
m1 = ok & X["right"]
print("all right", m1.sum(), cv[m1].mean().round(3))
for name, v, edges in (
    ("dist true", X["dtt"], [0, 1, 120, 300, 900, 1e9]),
    ("speed", X["spd"], [0, 2, 4, 6, 8, 99]),
):
    print(
        name,
        [
            (
                lo,
                int((m1 & (v >= lo) & (v < hi)).sum()),
                round(float(cv[m1 & (v >= lo) & (v < hi)].mean()), 3)
                if (m1 & (v >= lo) & (v < hi)).any()
                else None,
            )
            for lo, hi in zip(edges[:-1], edges[1:])
        ],
    )
# miss size
mm = m0 & ~cv
print(
    "man2 right misses: |e| deg quantiles",
    np.round(np.degrees(np.quantile(np.abs(X["e"][mm]), [0.25, 0.5, 0.75, 0.9])), 1),
    "half-width deg median",
    np.round(np.degrees(np.median(Z90 * s[mm])), 1),
)
