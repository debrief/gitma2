# ruff: noqa
"""Spec 046 development round 2 (p2; exploratory). Usage: <fit record dir> <check record dir>."""

import sys, json, numpy as np
from pathlib import Path

sys.path.insert(0, "scripts/research")
from tlu_fit import load
from tma2.timelate.study14 import history_rows, p_declared

F, C = load(Path(sys.argv[1])), load(Path(sys.argv[2]))
t = 2.3784


def table(rec):
    rows = []
    for split, (arr, recs) in rec.items():
        dec = {
            r["ordinal"]: len(r["ctl"].get("spans", [])) for r in recs if not r["ctl"].get("failed")
        }
        for h in history_rows(recs):
            p = p_declared(h, t)
            n = dec[h["ordinal"]]
            rows.append(
                (split, h["right"], np.log(max(p, 1e-6) / max(1 - p, 1e-6)), n, len(h["other"]))
            )
    return rows


def X(rows, kind):
    lp = np.array([r[2] for r in rows])
    n = np.array([r[3] for r in rows], float)
    cols = [np.ones_like(lp), lp]
    if kind >= 1:
        cols.append((n == 0).astype(float))
    if kind >= 2:
        cols.append(n)
    return np.stack(cols, 1)


def fit(Xm, y):
    w = np.zeros(Xm.shape[1])
    w[1] = 1
    for _ in range(100):
        mu = 1 / (1 + np.exp(-Xm @ w))
        g = Xm.T @ (y - mu)
        H = (Xm * (mu * (1 - mu))[:, None]).T @ Xm + 1e-6 * np.eye(len(w))
        st = np.linalg.solve(H, g)
        w += st
        if np.abs(st).max() < 1e-10:
            break
    return w


rf, rc = table(F), table(C)
yf = np.array([r[1] for r in rf], float)
yc = np.array([r[1] for r in rc], float)
print("declared count dist (check) by split:")
for s in sorted({r[0] for r in rc}):
    ns = [r[3] for r in rc if r[0] == s]
    print(
        "  ",
        s,
        np.bincount(ns, minlength=6)[:6],
        "right",
        round(np.mean([r[1] for r in rc if r[0] == s]), 2),
    )
for kind, name in (
    (0, "temperature only (recalibrated)"),
    (1, "+ declared quiet"),
    (2, "+ quiet + count"),
):
    w = fit(X(rf, kind), yf)
    p = 1 / (1 + np.exp(-X(rc, kind) @ w))
    ll = np.mean(yc * np.log(p) + (1 - yc) * np.log(1 - p))
    br = np.mean((p - yc) ** 2)
    print(name, "w", np.round(w, 2), "check logloss", round(-ll, 3), "brier", round(br, 3))
    for s in sorted({r[0] for r in rc}):
        m = np.array([r[0] == s for r in rc])
        print("    ", s, "stated", round(p[m].mean(), 3), "right", round(yc[m].mean(), 3))
    print(
        "     by count",
        [
            (
                c,
                int(np.sum([r[3] == c for r in rc])),
                round(float(p[[r[3] == c for r in rc]].mean()), 2),
                round(float(yc[[r[3] == c for r in rc]].mean()), 2),
            )
            for c in range(5)
            if np.sum([r[3] == c for r in rc])
        ],
    )
