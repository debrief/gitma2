# ruff: noqa
"""Spec 046 development round 2 (c3; exploratory). Usage: <fit record dir> <check record dir>."""

import sys, json, numpy as np
from pathlib import Path

sys.path.insert(0, "scripts/research")
from tlu_fit import load
from tma2.timelate.study14 import stated, Z90, UNDETERMINED, period_inputs, history_rows

F, C = load(Path(sys.argv[1])), load(Path(sys.argv[2]))
fj = json.load(open("experiments/20261201-tlu-dev/fit.json"))
t = fj["temperature"]["temperature"]


def feats(rec, k):
    out = []
    for split, (arr, recs) in rec.items():
        x = period_inputs(arr, recs, t)
        by = {r["ordinal"]: r for r in recs}
        right = {h["ordinal"]: h["right"] for h in history_rows(recs)}
        cls = np.zeros(x["period"].size, int)
        ndec = np.zeros_like(cls)
        dd = np.full(cls.size, np.inf)
        for o in np.unique(x["period"]):
            idx = np.flatnonzero(x["period"] == o)
            tt = np.arange(idx.size) * 30.0
            sp = np.asarray(by[int(o)]["ctl"].get("spans", []), float).reshape(-1, 2)
            ndec[idx] = len(sp)
            for s0, s1 in sp:
                dd[idx] = np.minimum(
                    dd[idx], np.where(tt < s0, s0 - tt, np.where(tt > s1, tt - s1, 0.0))
                )
        cls = np.where(
            np.isinf(dd), 0, np.where(dd < 120, 1, np.where(dd < 600, 2, 3))
        )  # none / near / mid / far
        out.append(
            dict(
                split=np.array([split] * cls.size),
                e=x["err"][:, k],
                s0=x["sd0"][:, k],
                sb=x["sb"][:, k],
                cls=cls,
                right=np.array([right.get(int(o), False) for o in x["period"]]),
            )
        )
    return {kk: np.concatenate([o[kk] for o in out]) for kk in out[0]}


for k, n in enumerate(("range", "course", "speed")):
    sc = fj["scales"][n]
    Xf, Xc = feats(F, k), feats(C, k)
    sf = stated(Xf["s0"], Xf["sb"], sc["a"], sc["b"])
    scc = stated(Xc["s0"], Xc["sb"], sc["a"], sc["b"])
    zf = np.abs(Xf["e"] / sf)
    zc = np.abs(Xc["e"] / scc)
    okf = np.isfinite(zf)
    okc = np.isfinite(zc)
    fac = np.array([np.quantile(zf[okf & (Xf["cls"] == c)], 0.9) / Z90 for c in range(4)])
    qc = Z90 * fac[Xc["cls"]]
    det = okc & ((qc * scc <= UNDETERMINED) if n == "course" else True)
    cv = zc <= qc
    print(
        n,
        "factors none/near/mid/far",
        np.round(fac, 2),
        "undet",
        round(1 - det.sum() / okc.sum(), 3),
        "cov",
        round(cv[det].mean(), 3),
    )
    print(
        "   by split",
        {s: round(float(cv[det & (Xc["split"] == s)].mean()), 3) for s in np.unique(Xc["split"])},
    )
    print(
        "   by class",
        [round(float(cv[det & (Xc["cls"] == c)].mean()), 3) for c in range(4)],
        "right/wrong",
        round(float(cv[det & Xc["right"]].mean()), 3),
        round(float(cv[det & ~Xc["right"]].mean()), 3),
    )
