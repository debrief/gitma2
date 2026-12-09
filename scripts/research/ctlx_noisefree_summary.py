# ruff: noqa
"""Summarise /tmp/nf/res against the stored CI run. Usage: python nf_summary.py STORED_DIR"""

import glob
import json
import sys
from pathlib import Path

import numpy as np

st = Path(sys.argv[1])
R = {}
for f in glob.glob("/tmp/nf/res/*.json"):
    r = json.loads(Path(f).read_text())
    R[(r["kind"], r["ordinal"])] = r
kinds = ["real", "realnf-w", "realnf", "twin"]
stored = {}
pj = {}
for s in ["real", "twin"]:
    d = np.load(st / f"{s}-val.errors.npz")
    p = d["period"]
    e = d["err_ctl-d1-q0.01"][:, 0]
    stored[s] = {int(k): e[p == k] for k in np.unique(p)}
    pj[s] = {r["ordinal"]: r for r in json.loads((st / f"{s}-val.periods.json").read_text())}
med = lambda a: float(np.nanmedian(np.array(a, dtype=float)))
ords = sorted({o for (k, o) in R if k == "real"})
print(
    "ord derived | real(stored) real realnf-w realnf twin(stored) twin | n_decl real/nf-w/nf/twin(stored real decl)"
)
rows = []
for o in ords:
    g = {k: R.get((k, o)) for k in kinds}
    m = {k: (med(g[k]["err_range"]) if g[k] else np.nan) for k in kinds}
    nd = {k: (g[k]["n_declared"] if g[k] else None) for k in kinds}
    sr = med(stored["real"][o]) if o in stored["real"] else np.nan
    stw = med(stored["twin"][o]) if o in stored["twin"] else np.nan
    sd = len(pj["real"][o]["histories"]["ctl-d1-q0.01"]["spans"]) if o in pj["real"] else None
    sdt = len(pj["twin"][o]["histories"]["ctl-d1-q0.01"]["spans"]) if o in pj["twin"] else None
    der = g["real"]["derived"]
    tw_true = len(pj["twin"][o]["true"]) if o in pj["twin"] else None
    rows.append((o, der, sr, m, stw, nd, sd, sdt, tw_true))
    print(
        f"{o:3d} {der:2d} | {sr:.4f} {m['real']:.4f} {m['realnf-w']:.4f} {m['realnf']:.4f} {stw:.4f} {m['twin']:.4f} | {nd['real']}/{nd['realnf-w']}/{nd['realnf']}/{nd['twin']} (stored {sd}, twin stored {sdt}, twin true {tw_true})"
    )


def block(name, a_key, b_key, sel=None):
    pairs = [
        (r[3][a_key], r[3][b_key])
        for r in rows
        if np.isfinite(r[3][a_key])
        and np.isfinite(r[3][b_key])
        and r[3][a_key] > 0
        and r[3][b_key] > 0
    ]
    a = np.array([p[0] for p in pairs])
    b = np.array([p[1] for p in pairs])
    ratio = b / a
    print(
        f"\n{name}: n={len(a)}  median over periods {a_key}={np.median(a):.4f} {b_key}={np.median(b):.4f}"
    )
    print(
        f"  {b_key}/{a_key}: geomean {np.exp(np.mean(np.log(ratio))):.3f}  median {np.median(ratio):.3f}  "
        f"share >0.5 {np.mean(ratio > 0.5):.2f}  share >1 {np.mean(ratio > 1):.2f}  share <0.25 {np.mean(ratio < 0.25):.2f}"
    )
    lr = np.log(ratio)
    rng = np.random.default_rng(0)
    bs = [np.exp(np.mean(rng.choice(lr, lr.size))) for _ in range(4000)]
    print(
        f"  geomean 95% period bootstrap [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]"
    )
    return ratio


for k in kinds:
    v = [r[3][k] for r in rows if np.isfinite(r[3][k])]
    print(
        f"{k}: periods {len(v)}, median of per-period medians {np.median(v) if v else np.nan:.4f}"
    )
v = [r[2] for r in rows if np.isfinite(r[2])]
print(f"stored real (same periods): {np.median(v):.4f}")
v = [r[4] for r in rows if np.isfinite(r[4])]
print(f"stored twin (same periods): {np.median(v):.4f}")
# reproduction
d = [(r[2], r[3]["real"]) for r in rows if np.isfinite(r[2]) and np.isfinite(r[3]["real"])]
x = np.array(d)
rel = x[:, 1] / x[:, 0]
print(
    f"\nreproduction real local/stored per-period median: median {np.median(rel):.3f}, within 5% {np.mean(np.abs(rel - 1) < 0.05):.2f}, n {len(rel)}; max dev {np.max(np.abs(np.log(rel))):.2f} (log)"
)
d = [(r[4], r[3]["twin"]) for r in rows if np.isfinite(r[4]) and np.isfinite(r[3]["twin"])]
if d:
    x = np.array(d)
    rel = x[:, 1] / x[:, 0]
    print(
        f"reproduction twin local/stored: median {np.median(rel):.3f}, within 5% {np.mean(np.abs(rel - 1) < 0.05):.2f}, n {len(rel)}"
    )
block("noise-free (corr as noisy) vs noisy, real", "real", "realnf-w")
if any(np.isfinite(r[3]["realnf"]) for r in rows):
    block("noise-free (ctl as is) vs noisy, real", "real", "realnf")
block("twin vs real (noisy)", "real", "twin")
block("twin vs noise-free real", "realnf-w", "twin")
# manoeuvre counts
for k in kinds:
    nd = [r[5][k] for r in rows if r[5][k] is not None]
    der = [r[1] for r in rows if r[5][k] is not None]
    if nd:
        print(
            f"declared {k}: total {sum(nd)} over {len(nd)} periods (derived total {sum(der)}); periods with 0 declared {sum(1 for u in nd if u == 0)}, 0 derived {sum(1 for u in der if u == 0)}"
        )
both = [
    (r[5]["real"], r[5]["realnf-w"], r[1])
    for r in rows
    if r[5]["real"] is not None and r[5]["realnf-w"] is not None
]
if both:
    b = np.array(both)
    print(
        f"paired real vs realnf-w declared: nf-w more {np.sum(b[:, 1] > b[:, 0])}, fewer {np.sum(b[:, 1] < b[:, 0])}, same {np.sum(b[:, 1] == b[:, 0])}"
    )
    print(
        f"  corr(n_declared - derived) noisy {np.mean(b[:, 0] - b[:, 2]):.2f}, noise-free {np.mean(b[:, 1] - b[:, 2]):.2f} (mean difference)"
    )
