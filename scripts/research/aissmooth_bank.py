"""Per-day banks of real target tracks from every Kth vessel of the sprint pool (resumable; never the test split).

Usage (from a checkout of the AIS training branch with the raw days in real/ais-sprint/):
  aissmooth_bank.py SPLIT DAYSTEP VSTEP PART NPARTS   -> /tmp/rep/bank/<split>_<day>.npz
"""

import os
import sys
import time

import numpy as np

from tma2.real import segment, tbank, track
from tma2.real.split import MAX_DERIVED, days

assert sys.argv[1] in ("train", "validation"), "never the test split"
split, dstep, vstep, part, nparts = (
    sys.argv[1],
    int(sys.argv[2]),
    int(sys.argv[3]),
    int(sys.argv[4]),
    int(sys.argv[5]),
)
fs = days(split, source="sprint")[::dstep][part::nparts]
for f in fs:
    d = f.name[:10]
    out = f"/tmp/rep/bank/{split}_{d}.npz"
    if os.path.exists(out):
        continue
    t0 = time.time()
    tg, sp = [], []
    for i, r in enumerate(track.read_day(f)):
        if i % vstep:
            continue
        st = track.starts(r)
        if not st:
            continue
        ps, _ = track.periods(r, only=set(st))
        for p in ps:
            if p.tgt.shape[0] != tbank.ROWS:
                continue
            dd = segment.derive(p.tgt)
            if len(dd) > MAX_DERIVED:
                continue
            k = len(tg)
            t = p.tgt[:, 1:5].astype(np.float64)
            t[:, 0:2] -= t[0, 0:2]
            tg.append(t.astype(np.float32))
            sp += [[k, m["start_index"], m["end_index"]] for m in dd]
    np.savez_compressed(
        out + ".tmp.npz",
        tgt=np.stack(tg) if tg else np.zeros((0, 1441, 4), np.float32),
        spans=np.array(sp, np.int32).reshape(-1, 3),
    )
    os.rename(out + ".tmp.npz", out)
    print(d, len(tg), f"{time.time() - t0:.0f}s", flush=True)
