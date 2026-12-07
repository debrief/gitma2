import sys

sys.path.insert(0, "scripts/research")
from pathlib import Path

import numpy as np
import rf_stage1 as rf

from tma2.timelate.periods import iter_periods

for split in ("man2", "shift"):
    ps = list(iter_periods(str(rf.generate(split, Path("/tmp/work"))), 0, rf.SPLITS[split][1]))
    m = np.array([len(p.spans()) for p in ps])
    d = 4 + 4 * m
    print(
        split,
        "periods",
        len(ps),
        "manoeuvres median",
        np.median(m),
        "p90",
        np.percentile(m, 90),
        "dims median",
        np.median(d),
        "p90",
        np.percentile(d, 90),
    )
    for k in (1.1, 1.2, 1.3, 1.5, 2.0, 2.5):
        per = np.sqrt(2 * k * k - 1) / k**2
        ess = per**d
        print(
            f"  k={k}: median ESS share {np.median(ess):.2e}, share of periods with ESS>=0.1%: {np.mean(ess >= 1e-3):.2f}"
        )
