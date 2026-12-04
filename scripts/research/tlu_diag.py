# ruff: noqa
"""Spec 046 development diagnostics (exploratory, kept as the record of the readings in
experiments/20261201-tlu-dev/diag.txt): quantile factors, factors by stated sd and by history
probability, coverage by declared history right or wrong and by time to the nearest declared
manoeuvre.

    uv run python scripts/research/tlu_diag.py <fit record dir> <check record dir>
"""

import sys

import numpy as np

sys.path.insert(0, "scripts/research")
from tlu_fit import load, pooled

from tma2.timelate.study14 import (
    UNDETERMINED,
    Z90,
    fit_scales,
    fit_temperature,
    history_rows,
    stated,
)

F, C = load(__import__("pathlib").Path(sys.argv[1])), load(__import__("pathlib").Path(sys.argv[2]))
t = fit_temperature([h for _a, r in F.values() for h in history_rows(r)])["temperature"]
xf, sf, _ = pooled(F, t)
xc, sc, _ = pooled(C, t)
sc_ = fit_scales(xf)
for k, n in enumerate(("range", "course", "speed")):
    a, b = sc_[n]["a"], sc_[n]["b"]

    def z(x):
        s = stated(x["sd0"][:, k], x["sb"][:, k], a, b)
        e = x["err"][:, k]
        ok = np.isfinite(e) & np.isfinite(s)
        if n == "course":
            ok &= Z90 * s <= UNDETERMINED
        return np.abs(e[ok] / s[ok]), ok

    zf, _ = z(xf)
    zc, okc = z(xc)
    q = np.quantile(zf, 0.9)
    print(
        n,
        "in-sample cov",
        round(np.mean(zf <= Z90), 3),
        "q90 factor",
        round(q / Z90, 2),
        "check cov with q90",
        round(np.mean(zc <= q), 3),
    )
    for s in np.unique(sc):
        m = (sc == s)[okc]
        print("   ", s, round(np.mean(zc[m] <= q), 3))
print("--- factor by stated-sd tertile (fit seed), read on check")
for k, n in enumerate(("range", "course", "speed")):
    a, b = sc_[n]["a"], sc_[n]["b"]

    def zz(x):
        s = stated(x["sd0"][:, k], x["sb"][:, k], a, b)
        e = x["err"][:, k]
        ok = np.isfinite(e) & np.isfinite(s)
        return np.abs(e / s), s, ok

    zf, sf_, okf = zz(xf)
    zc, scc, okc = zz(xc)
    cuts = np.quantile(sf_[okf], [1 / 3, 2 / 3])
    qs = [np.quantile(zf[okf & (np.digitize(sf_, cuts) == j)], 0.9) for j in range(3)]
    qc = np.array(qs)[np.digitize(scc, cuts)]
    det = okc & ((qc * scc <= UNDETERMINED) if n == "course" else True)
    print(
        n,
        "factors",
        np.round(np.array(qs) / Z90, 2),
        "undetermined",
        round(1 - det.sum() / okc.sum(), 3),
        "cov",
        round(np.mean(zc[det] <= qc[det]), 3),
        {
            s: round(float(np.mean(zc[det & (sc == s)] <= qc[det & (sc == s)])), 3)
            for s in np.unique(sc)
        },
    )
print("--- by declared right/wrong, man2 + shift, q90 factor")
for split in ("man2", "shift"):
    arr, recs = C[split]
    from tma2.timelate.study14 import period_inputs

    x = period_inputs(arr, recs, t)
    right = {h["ordinal"]: h["right"] for h in history_rows(recs)}
    rr = np.array([right.get(int(o), False) for o in x["period"]])
    for k, n in enumerate(("range", "course", "speed")):
        a, b = sc_[n]["a"], sc_[n]["b"]
        s = stated(x["sd0"][:, k], x["sb"][:, k], a, b)
        e = x["err"][:, k]
        sfit = stated(xf["sd0"][:, k], xf["sb"][:, k], a, b)
        ef = xf["err"][:, k]
        okf = np.isfinite(ef) & np.isfinite(sfit)
        q = np.quantile(np.abs(ef[okf] / sfit[okf]), 0.9)
        ok = np.isfinite(e) & np.isfinite(s)
        if n == "course":
            ok &= q * s <= UNDETERMINED
        cv = np.abs(e) <= q * s
        print(
            split,
            n,
            "right",
            round(cv[ok & rr].mean(), 3),
            int((ok & rr).sum()),
            "wrong",
            round(cv[ok & ~rr].mean(), 3),
            int((ok & ~rr).sum()),
        )
print("--- factor by history probability tertile (fit), read on check")
_, _, pf = pooled(F, t)
_, _, pc = pooled(C, t)
pcuts = np.nanquantile(pf, [1 / 3, 2 / 3])
print("P cuts", np.round(pcuts, 2))
for k, n in enumerate(("range", "course", "speed")):
    a, b = sc_[n]["a"], sc_[n]["b"]

    def zz(x, p):
        s = stated(x["sd0"][:, k], x["sb"][:, k], a, b)
        e = x["err"][:, k]
        return np.abs(e / s), s, np.isfinite(e) & np.isfinite(s) & np.isfinite(p)

    zf, sf_, okf = zz(xf, pf)
    zc, scc, okc = zz(xc, pc)
    bf, bc = np.digitize(pf, pcuts), np.digitize(pc, pcuts)
    qs = np.array([np.quantile(zf[okf & (bf == j)], 0.9) for j in range(3)])
    qc = qs[np.minimum(bc, 2)]
    det = okc & ((qc * scc <= UNDETERMINED) if n == "course" else True)
    print(
        n,
        "factors",
        np.round(qs / Z90, 2),
        "undet",
        round(1 - det.sum() / okc.sum(), 3),
        "cov",
        round(np.mean(zc[det] <= qc[det]), 3),
        {
            str(s): round(float(np.mean(zc[det & (sc == s)] <= qc[det & (sc == s)])), 3)
            for s in np.unique(sc)
        },
        "by P third",
        [round(float(np.mean(zc[det & (bc == j)] <= qc[det & (bc == j)])), 3) for j in range(3)],
    )
print("--- course coverage by time to nearest declared manoeuvre (check, q90 pooled factor)")
k = 1
a, b = sc_["course"]["a"], sc_["course"]["b"]
sfit = stated(xf["sd0"][:, k], xf["sb"][:, k], a, b)
ef = xf["err"][:, k]
okf = np.isfinite(ef) & np.isfinite(sfit)
q = np.quantile(np.abs(ef[okf] / sfit[okf]), 0.9)
every = 6
dt = 5.0
for split in ("man2", "shift", "quiet"):
    arr, recs = C[split]
    from tma2.timelate.study14 import period_inputs

    x = period_inputs(arr, recs, t)
    by = {r["ordinal"]: r for r in recs}
    dist = np.full(x["period"].size, np.inf)
    for o in np.unique(x["period"]):
        rows = np.flatnonzero(x["period"] == o)
        tt = np.arange(rows.size) * every * dt
        sp = np.asarray(by[int(o)]["ctl"].get("spans", []), dtype=float).reshape(-1, 2)
        for s0, s1 in sp:
            d = np.where(tt < s0, s0 - tt, np.where(tt > s1, tt - s1, 0.0))
            dist[rows] = np.minimum(dist[rows], d)
    s = stated(x["sd0"][:, k], x["sb"][:, k], a, b)
    e = x["err"][:, k]
    ok = np.isfinite(e) & np.isfinite(s) & (q * s <= UNDETERMINED)
    cv = np.abs(e) <= q * s
    for lo, hi in ((0, 1), (1, 120), (120, 300), (300, 900), (900, np.inf)):
        m = ok & (dist >= lo) & (dist < hi)
        print(
            split, f"[{lo},{hi})", int(m.sum()), round(float(cv[m].mean()), 3) if m.any() else None
        )
