import json
import sys

import numpy as np
import torch

from tma2.s20.apply import T, _pad
from tma2.s20.judge import Judge, JudgeConfig, features

cfg = JudgeConfig(**json.load(open("/tmp/apilot/record.json"))["config"])
m = Judge(cfg)
m.load_state_dict(torch.load("/tmp/apilot/judge.pt", map_location="cpu"))
m.eval()
for s in sys.argv[1:]:
    z = np.load(f"/tmp/s20dev/{s}.errors.npz")
    per = z["trk_period"]
    tr = z["trk_truth"].astype(float)
    b = z["trk_ctl-d1-q0.01"].astype(float)
    d = []
    for p in np.unique(per):
        r = per == p
        if not np.all(np.isfinite(b[r][:, :2])):
            continue
        own, n = _pad(tr[r][:, 4:6])
        t, _ = _pad(tr[r][:, :2])
        c, _ = _pad(b[r][:, :2])
        O = torch.tensor(own)[None].float()  # noqa: E741
        mask = (torch.arange(T) < n)[None]
        with torch.no_grad():
            e = m(features(O, torch.tensor(np.stack([t, c]))[None].float(), mask), mask[:, 1:])[0]
        d.append(
            (float(e[0] - e[1]), np.median(np.hypot(*(c - t)[:n].T) / np.hypot(*(t - own)[:n].T)))
        )
    d = np.array(d)
    big = d[:, 1] > np.median(d[:, 1])
    print(
        s,
        len(d),
        "truth preferred",
        round(np.mean(d[:, 0] > 0), 2),
        "| where ctl worse than its median",
        round(np.mean(d[big, 0] > 0), 2),
    )
