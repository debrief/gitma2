"""Note 20, design B kill test driver: the second-order lattice track (s20_lattice2) on the first
periods of a split of spent seed 341, read against the stored control in spec 016's record.

    PYTHONPATH=src python scripts/research/s20_lattice2_read.py <split> <periods> '<params json>' \
        <record dir with <split>.errors.npz> <work dir>
"""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import rf_stage1 as rf  # noqa: E402
import s20_lattice2 as lat2  # noqa: E402

from tma2.timelate.periods import iter_periods  # noqa: E402
from tma2.timelate.score import row_errors, truth_rows  # noqa: E402

split, npd = sys.argv[1], int(sys.argv[2])
kw = json.loads(sys.argv[3])
z = np.load(Path(sys.argv[4]) / f"{split}.errors.npz")
period, bound = z["period"], z["bound"].astype(float)
det = np.isfinite(bound[:, 0]) & (bound[:, 0] < rf.UNDETERMINED)
ps = list(iter_periods(str(rf.generate(split, Path(sys.argv[5]))), 0, rf.SPLITS[split][1]))[:npd]
keep = np.isin(period, [p.ordinal for p in ps])
e = np.full((len(period), 4), np.nan)
e[keep] = np.concatenate([row_errors(lat2.track2(p, **kw), truth_rows(p))[:: rf.EVERY] for p in ps])
for name in ("ctl-d1-q0.01", "history-fixed", "learned-s1"):
    v = rf.reading(e, z[f"err_{name}"].astype(float), period, bound, det & keep)
    c = v["control_over_model"]
    print(name, f"{c['ratio']:.2f} [{c['lo']:.2f},{c['hi']:.2f}] median {c['median']:.2f}",
          "thirds", " ".join(f"{x['ratio']:.2f}" for x in v["thirds"]),
          "efficiency", round(v["efficiency"]["range"], 2))  # fmt: skip
print("median range error: lattice", float(np.nanmedian(e[det & keep, 0])),
      "ctl", float(np.nanmedian(z["err_ctl-d1-q0.01"][det & keep, 0])))  # fmt: skip
