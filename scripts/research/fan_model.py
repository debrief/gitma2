"""Spec 055: the AIS-trained model's own stated spread (spec 054) as a band for the fan display.

    PYTHONPATH=src:scripts/research python scripts/research/fan_model.py <plan> <split> <start> \\
        <n> <work> <checkpoint> <config.json> <out.json>

For each period of a used split (the cases ``fan_cases.py`` writes, same ids): the model reads the
bearings (blocks lost in ownship's turns filled first, as for the splitter's network) and states,
per row, a Gaussian in ln range and in the two velocity components. Written per row: the 5, 25,
50, 75 and 95% points of range (log-normal about the model's own track), and of course and speed
(sampled from the velocity Gaussians; not conditional on a range). ``fan_bands.mjs`` reads the
file through ``FAN_MODEL`` and scores it on the display's rows beside the page's bands.
"""

from __future__ import annotations

import dataclasses
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import split_dev as sd
import split_fresh as sf
import torch

from tma2.regress.frame import L_UNIT, V_UNIT
from tma2.regress.model import RegressorConfig
from tma2.regress.period_data import inputs_of
from tma2.regress.predict import load_model
from tma2.timelate.learned import direct_track, first_bearing, token_rows

Z = np.array(
    [-1.6448536269514722, -0.6744897501960817, 0.0, 0.6744897501960817, 1.6448536269514722]
)
SAMPLES = 400


def stated(model: torch.nn.Module, p):  # type: ignore[no-untyped-def]
    """Per row of a script period (``ghost_common.P``; only its bearings, ownship and stated sd):
    the model's own track, ln(range / 10 km), the sds of ln range and of the two velocity
    components, and the velocity means (model frame, units of 10 m/s)."""
    cfg = model.cfg
    q = SimpleNamespace(
        ordinal=p.ordinal, first=0, rows=len(p.t), dt=5.0,
        own=np.column_stack([p.t, p.own[:, 0], p.own[:, 1]]),
        obs=np.column_stack([p.t, p.z, p.valid.astype(float)]),
        meta={"parameters": {"noise_sigma_rad": p.sigma}},
    )  # fmt: skip
    f, mask, _ = inputs_of([q], cfg.max_rows)
    with torch.no_grad():
        ft, mt = torch.from_numpy(f), torch.from_numpy(mask)
        out = model.forward_passes(ft, mt)[-1]
    mean, logvar = out[0][0].numpy().astype(np.float64), out[1][0].numpy().astype(np.float64)
    _s, last = token_rows(q.rows, cfg.patch_rows)
    mean, logvar = mean[: last.shape[0]], logvar[: last.shape[0]]
    trk = direct_track(mean, q, cfg.patch_rows)
    k = np.arange(q.rows, dtype=np.float64)
    s = np.exp(0.5 * np.stack([np.interp(k, last, logvar[:, c]) for c in range(3)], axis=1))
    vm = np.stack([np.interp(k, last, mean[:, c]) for c in (1, 2)], axis=1)
    n = min(trk.shape[0], q.rows)
    ln = np.log(np.hypot(trk[:n, 0] - q.own[:n, 1], trk[:n, 1] - q.own[:n, 2]) / L_UNIT)
    return trk, ln, s, vm, n


def read(model: torch.nn.Module, p) -> dict[str, list]:  # type: ignore[no-untyped-def]
    trk, ln, s, vm, n = stated(model, p)
    th = float(first_bearing(p.z[None, :], p.valid[None, :])[0])
    c, sn = np.cos(th), np.sin(th)
    e = np.random.default_rng(p.ordinal).standard_normal((n, SAMPLES, 2))
    v = vm[:n, None, :] + e * s[:n, None, 1:]
    vx, vy = V_UNIT * (v[..., 0] * c + v[..., 1] * sn), V_UNIT * (v[..., 1] * c - v[..., 0] * sn)
    centre = np.arctan2(trk[:n, 2], trk[:n, 3])
    dc = (np.arctan2(vx, vy) - centre[:, None] + np.pi) % (2 * np.pi) - np.pi
    pts = [5, 25, 50, 75, 95]
    return {
        "range": (L_UNIT * np.exp(ln[:, None] + Z[None, :] * s[:n, :1])).tolist(),
        "course": (centre[:, None] + np.percentile(dc, pts, axis=1).T).tolist(),
        "speed": np.percentile(np.hypot(vx, vy), pts, axis=1).T.tolist(),
    }


def main(
    plan_file: str, split: str, start: str, n: str, work: str, ckpt: str, config: str, out: str
) -> None:
    plan = json.loads(Path(plan_file).read_text())
    sp = plan["splits"][split]
    lost = bool(sp["bearing_loss"])
    raw = json.loads(Path(config).read_text())
    known = {f.name for f in dataclasses.fields(RegressorConfig)}
    cfg = RegressorConfig(**{k: v for k, v in raw.get("config", raw).items() if k in known})
    model = load_model(cfg, Path(ckpt))
    res = {}
    if "real" in sp:
        ps = [p for p, _ in sf.real_periods(sp["real"], sp["ranges"], int(start), int(n), lost)]
    else:
        pk = sf.pack(Path(work), sp["ranges"], sp.get("condition"), plan["count"], plan["seed"])
        name = pk.parent.name + ("L" if lost else "")
        ps = [p for p in sd.periods(work, name, int(start) + int(n)) if p.ordinal >= int(start)]
    for p in ps:
        if len(p.t) > 1440:
            continue
        # FAN_MODEL_RAW=1: lost bearings are given as lost (a model trained with gaps), not filled
        fill = lost and not os.environ.get("FAN_MODEL_RAW")
        res[f"{split}-{p.ordinal}"] = read(model, sd.filled(p) if fill else p)
        Path(out).write_text(json.dumps(res))


if __name__ == "__main__":
    main(*sys.argv[1:])
