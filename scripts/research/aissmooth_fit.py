"""Fit the AIS-fitted smoother's statistics on training-day banks (aissmooth_bank.py output).

Usage: aissmooth_fit.py OUT.json BANK_DIR   (reads BANK_DIR/train_*.npz only)
"""

import glob
import json
import sys

import numpy as np

from tma2.timelate.aissmooth import fit

out, d = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(f"{d}/train_*.npz"))
tg = np.concatenate([np.load(f)["tgt"] for f in fs]).astype(np.float64)
p = fit(tg, window_s=60.0)
days = ",".join(f[-14:-4] for f in fs)
note = f"sprint pool training days {days} (every 6th vessel), scripts/research/aissmooth_fit.py"
json.dump({**p.to_dict(), "fitted_on": note, "periods": int(tg.shape[0])}, open(out, "w"), indent=1)
