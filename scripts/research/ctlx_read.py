"""Read ctl-x development results (scripts/research/ctlx_dev.py job files).

Usage: ctlx_read.py DIR [DIR ...]   (each holding <job>.json files from one kind)
Paired per-period ratio ctl ÷ system of the median error over a period's scored rows, by
quantity, with a period-bootstrap 95% interval on the geometric mean, the median ratio and the
shares better / twice as good / twice as bad; also by ordinal halves and declared counts.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

Q = ("range", "course", "speed")


def load(dirs: list[str]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for d in dirs:
        for f in sorted(Path(d).glob("*.json")):
            j = json.loads(f.read_text())
            if "periods" not in j:
                continue
            out.setdefault(j["kind"], []).extend(j["periods"])
    return out


def med(e: list | None, q: int) -> float:
    if e is None:
        return np.nan
    a = np.array(e, dtype=float)[:, q]
    return float(np.nanmedian(a)) if np.isfinite(a).any() else np.nan


def ratio_line(a: np.ndarray, b: np.ndarray, seed: int = 0) -> str:
    ok = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    r = a[ok] / b[ok]
    if r.size < 3:
        return f"n={r.size}"
    lr = np.log(r)
    rng = np.random.default_rng(seed)
    bs = np.exp([rng.choice(lr, lr.size).mean() for _ in range(4000)])
    return (
        f"n={r.size:3d} gm {np.exp(lr.mean()):.3f} [{np.percentile(bs, 2.5):.3f}, "
        f"{np.percentile(bs, 97.5):.3f}] med {np.median(r):.3f} better {np.mean(r > 1):.2f} "
        f"2x+ {np.mean(r > 2):.2f} 2x- {np.mean(r < 0.5):.2f}"
    )


def main() -> None:
    data = load(sys.argv[1:])
    for kind, ps in data.items():
        systems = list(ps[0]["systems"])
        print(f"\n=== {kind}: {len(ps)} periods")
        for s in systems:
            e = np.array([med(p["systems"][s]["err"], 0) for p in ps])
            nd = [len(p["systems"][s].get("spans", [])) for p in ps]
            secs = np.median([p["systems"][s]["seconds"] for p in ps])
            print(
                f"{s:14s} median range err {np.nanmedian(e):.4f}  declared {sum(nd)} "
                f"(zero in {sum(1 for u in nd if u == 0)})  median s {secs:.0f}"
            )
        print(f"derived manoeuvres {sum(p['derived'] for p in ps)}")
        variants = []
        for s in systems:
            if s == "ctl":
                for k in ps[0]["systems"]["ctl"]:
                    if k.startswith("err_mean_"):
                        variants.append((f"ctl+mean({k[9:]})", "ctl", k))
            else:
                variants.append((s, s, "err"))
                variants.append((f"{s}+mean", s, "err_mean"))
        for q, qn in enumerate(Q):
            print(f"-- ctl ÷ system, {qn}")
            base = np.array([med(p["systems"]["ctl"]["err"], q) for p in ps])
            for label, s, key in variants:
                x = np.array([med(p["systems"][s].get(key), q) for p in ps])
                print(f"  {label:20s} {ratio_line(base, x)}")
                if q == 0:
                    for h, sel in (("ord<20", lambda o: o < 20), ("ord>=20", lambda o: o >= 20)):
                        m = np.array([sel(p["ordinal"]) for p in ps])
                        if m.sum() and (~m).sum():
                            print(f"     {h:8s} {ratio_line(base[m], x[m])}")


if __name__ == "__main__":
    main()
