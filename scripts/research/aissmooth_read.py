"""Read aissmooth_val.py output: ctl ÷ smoother per engagement, quiet and manoeuvring.

Usage: aissmooth_read.py DIR
"""

import glob
import json
import sys

import numpy as np

Q = ("range", "course", "speed")
recs = [json.load(open(f)) for f in glob.glob(f"{sys.argv[1]}/*.json")]
recs = [r for r in recs if r.get("ctl")]
keys = sorted(k for k in recs[0] if k.startswith("sm") and not k.endswith("_note"))
print(
    f"{len(recs)} engagements; quiet (no derived manoeuvre) {sum(r['derived'] == 0 for r in recs)}"
)


def med(r, k, q):
    return float(np.nanmedian(np.array(r[k], float)[:, q]))


def line(a, b):
    r = a / b
    lr = np.log(r)
    rng = np.random.default_rng(0)
    bs = np.exp([rng.choice(lr, lr.size).mean() for _ in range(4000)])
    return (
        f"n {r.size:3d} gm {np.exp(lr.mean()):.3f} [{np.percentile(bs, 2.5):.3f}, "
        f"{np.percentile(bs, 97.5):.3f}] med {np.median(r):.3f} better {np.mean(r > 1):.2f} "
        f"2x+ {np.mean(r > 2):.2f} 2x- {np.mean(r < 0.5):.2f}"
    )


for qi, qn in enumerate(Q):
    a = np.array([med(r, "ctl", qi) for r in recs])
    print(f"-- ctl ÷ smoother, {qn} (ctl median {np.median(a):.4f})")
    for k in keys:
        b = np.array([med(r, k, qi) for r in recs])
        print(f"  {k:8s} all   {line(a, b)}  (median {np.median(b):.4f})")
        for lab, sel in (
            ("quiet", lambda r: r["derived"] == 0),
            ("manv", lambda r: r["derived"] > 0),
        ):
            m = np.array([sel(r) for r in recs])
            print(f"  {k:8s} {lab:5s} {line(a[m], b[m])}")
