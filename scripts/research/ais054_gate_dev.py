"""Spec 054 follow-on (development, seed 402): the gate read off stored arc and own errors (ctl where the arc fit is accepted, the model where refused). Superseded by gate-pT in ais054_arc.py."""

import sys

import numpy as np

sys.path.insert(0, "scripts/research")
sys.path.insert(0, "src")
import ais054_arc as a054  # noqa: E402

R = "/tmp/val/experiments/timelate-runs/ais054-val-48266664376"
for split in ["real-val", "wander-val", "man2"]:
    z = np.load(f"{R}/{split}.errors.npz")
    period = z["period"]
    bound = z["bound"].astype(float)
    det = np.isfinite(bound[:, 0]) & (bound[:, 0] < a054.UNDETERMINED)
    ctl = z[f"err_{a054.CONTROL}"].astype(float)
    for m in ["ctl-arm", "ctl-arm-s2", "ctl-arm-s3"]:
        own = np.load(f"/tmp/arc/{split}.{m}.own.npy").astype(float)
        arc = np.load(f"/tmp/arc/{split}.{m}.arc-p0.3.npy").astype(float)
        h = arc.copy()
        for p in np.unique(period):
            s = period == p
            fell = np.allclose(np.nan_to_num(arc[s]), np.nan_to_num(own[s]))
            h[s] = own[s] if fell else ctl[s]
        rd = a054.reading(h, ctl, period, bound, det)
        print(
            split,
            m,
            "gate(accepted->ctl,fell->own)",
            *[
                (round(rd[k]["ratio"], 3), round(rd[k]["lo"], 2), round(rd[k]["hi"], 2))
                for k in (
                    "control_over_model",
                    "control_over_model_course",
                    "control_over_model_speed",
                )
            ],
        )
