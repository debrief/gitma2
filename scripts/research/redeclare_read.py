"""Read redeclare.py job files: ``ctl``'s declaration at other margins and quiet probabilities.

Usage: redeclare_read.py DIR [DIR ...]   (job files of one split each)
Declarations use the stored path evidences (``ctl``'s own), shifted for the quiet probability
by the refit's ``with_quiet`` adjustment; each step's error is its refit track's. The base is the
standing declaration (margin 1, quiet 0.01) read the same way, so both sides share the refits.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

Q = ("range", "course", "speed")


def declared(ev: list[float], margin: float) -> int:
    i = 0
    while i + 1 < len(ev) and ev[i] - ev[i + 1] < margin:
        i += 1
    return i


def evs(p: dict, q: float) -> list[float]:
    out = []
    for s in p["steps"]:
        adj = s["quiet"][f"{q:g}"] - s["evidence"]
        out.append(s["evidence_stored"] + adj)
    return out


def line(a: np.ndarray, b: np.ndarray) -> str:
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    r = a[ok] / b[ok]
    lr = np.log(r)
    rng = np.random.default_rng(0)
    bs = np.exp([rng.choice(lr, lr.size).mean() for _ in range(4000)])
    return (
        f"gm {np.exp(lr.mean()):.3f} [{np.percentile(bs, 2.5):.3f}, "
        f"{np.percentile(bs, 97.5):.3f}] med {np.median(r):.3f} "
        f"better {np.mean(r > 1.0001):.2f} worse {np.mean(r < 0.9999):.2f} "
        f"2x+ {np.mean(r > 2):.2f} 2x- {np.mean(r < 0.5):.2f}"
    )


def main() -> None:
    for d in sys.argv[1:]:
        ps = []
        for f in sorted(Path(d).glob("*.json")):
            ps += json.loads(f.read_text())["periods"]
        steps = [s for p in ps for s in p["steps"]]
        repro = np.mean([abs(s["evidence"] - s["evidence_stored"]) <= 2 for s in steps])
        base_i = [declared(evs(p, 0.01), 1.0) for p in ps]
        agree = np.mean(
            [
                bi == p["declared_stored"].get("d1-q0.01", -1)
                for bi, p in zip(base_i, ps, strict=True)
            ]
        )
        rep_base = np.mean(
            [
                abs(p["steps"][i]["evidence"] - p["steps"][i]["evidence_stored"]) <= 2
                for i, p in zip(base_i, ps, strict=True)
            ]
        )
        print(
            f"\n=== {d}: {len(ps)} periods; steps reproduced within 2 nats {repro:.2f} "
            f"(declared step {rep_base:.2f}); base declaration = stored {agree:.2f}"
        )
        quiet_ps = [p["derived"] == 0 for p in ps]
        for qi, qn in enumerate(Q):
            base = np.array([p["steps"][i]["err_med"][qi] for i, p in zip(base_i, ps, strict=True)])
            print(f"-- {qn}: base median {np.median(base):.4f}")
            for q in (0.01, 0.1, 0.5):
                for m in (1.0, 2.0, 3.0, 5.0, 8.0):
                    if q == 0.01 and m == 1.0:
                        continue
                    idx = [declared(evs(p, q), m) for p in ps]
                    x = np.array(
                        [p["steps"][i]["err_med"][qi] for i, p in zip(idx, ps, strict=True)]
                    )
                    nm = sum(p["steps"][i]["m"] for i, p in zip(idx, ps, strict=True))
                    s = f"   q {q:<4g} m {m:<3g} declared {nm:4d}  {line(base, x)}"
                    if qi == 0:
                        qp = np.array(quiet_ps)
                        s += f" | quiet-derived {line(base[qp], x[qp])[:24]} other {line(base[~qp], x[~qp])[:24]}"
                    print(s)
        nb = sum(p["steps"][i]["m"] for i, p in zip(base_i, ps, strict=True))
        print(f"   base declared {nb}; derived {sum(p['derived'] for p in ps)}")


if __name__ == "__main__":
    main()
