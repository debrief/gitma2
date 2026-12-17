"""Check C (2026-12-17 recommendations deck): is the AIS model's stated range spread calibrated?

    python scripts/research/ais054_calib.py --record <timelate results dir> --run <run file> \\
        --data <work dir> --model <name>=<ckpt>,<config> --splits real-test --out <dir>

Spec 054's models state, per token, a Gaussian in ln(range ÷ 10 km) and in the two rotated
velocity components (``logvar``, last pass). Nothing has read those spreads against the truth.
Here each of the record's periods is rebuilt as ``ais054_read.py`` builds it, run through the
model on CPU, and at the record's rows (every sixth, rows the bound determines) the true ln range
is placed in the stated distribution: the model's own track range as its centre (the track
interpolates the token means in ln range, as ``direct_track`` does) and the token sd interpolated
the same way. Course and speed are read by sampling the two velocity Gaussians (diagonal, as
stated). Readings: PIT histogram, central 50% and 90% coverage with period-bootstrap intervals,
median normalised squared error (nominal 0.455), the in-sample temperature that would make the
median |z| right, the sign balance of the range error, all by thirds of the bound (periods ranked
by their median range bound, as ``rf_stage1.reading``), and the mean log score in ln range against
a constant-width control fitted in sample (labelled: it flatters the control).

Development only, on spent seed 401 (the sealed test is scored and decided). Nothing registered.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ais054_read import EVERY, split_periods  # noqa: E402
from rf_stage1 import UNDETERMINED  # noqa: E402

from tma2.regress.frame import L_UNIT, V_UNIT  # noqa: E402
from tma2.regress.model import RegressorConfig  # noqa: E402
from tma2.regress.period_data import inputs_of  # noqa: E402
from tma2.regress.predict import load_model  # noqa: E402
from tma2.timelate.learned import direct_track, first_bearing, token_rows  # noqa: E402
from tma2.timelate.score import truth_rows  # noqa: E402

Z50, Z90 = 0.6744897501960817, 1.6448536269514722
SAMPLES = 400


def _phi(z: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))


def read_period(model: torch.nn.Module, p, rng: np.random.Generator) -> dict[str, np.ndarray]:
    """Per row of ``p`` (every row): truth and the stated distribution's quantities."""
    import dataclasses

    cfg = model.cfg
    q = dataclasses.replace(p, rows=min(p.rows, cfg.max_rows))
    f, mask, _ = inputs_of([q], cfg.max_rows)
    with torch.no_grad():
        ft, mt = torch.from_numpy(f), torch.from_numpy(mask)
        passes = model.forward_passes(ft, mt) if cfg.passes > 1 else [model.forward_all(ft, 0, mt)]
    mean, logvar = passes[-1][0][0].numpy().astype(np.float64), passes[-1][1][0].numpy()
    _s, last = token_rows(q.rows, cfg.patch_rows)
    t = last.shape[0]
    mean, logvar = mean[:t], logvar[:t].astype(np.float64)
    trk = direct_track(mean, q, cfg.patch_rows)
    k = np.arange(p.rows, dtype=np.float64)
    sd = np.exp(0.5 * np.stack([np.interp(k, last, logvar[:, c]) for c in range(3)], axis=1))
    vm = np.stack([np.interp(k, last, mean[:, c]) for c in (1, 2)], axis=1)
    while trk.shape[0] < p.rows:
        nxt = trk[-1].copy()
        nxt[:2] += nxt[2:] * p.dt
        trk = np.vstack([trk, nxt])
    tr = truth_rows(p)
    tx, ty, tc, ts, ox, oy = tr.T
    ln_true = np.log(np.hypot(tx - ox, ty - oy) / L_UNIT)
    ln_est = np.log(np.hypot(trk[:, 0] - ox, trk[:, 1] - oy) / L_UNIT)
    z = (ln_true - ln_est) / sd[:, 0]
    # course and speed: sample the rotated velocity Gaussians, rotate back as direct_track does
    a, b = p.first, p.first + p.rows
    zb, valid = p.obs[a:b, 1].astype(np.float64), p.obs[a:b, 2] != 0
    th = float(first_bearing(zb[None, :], valid[None, :])[0])
    c, s = math.cos(th), math.sin(th)
    rows = np.arange(0, p.rows, EVERY)
    e = rng.standard_normal((rows.size, SAMPLES, 2))
    v = vm[rows, None, :] + e * sd[rows, None, 1:]
    vx = V_UNIT * (v[..., 0] * c + v[..., 1] * s)
    vy = V_UNIT * (v[..., 1] * c - v[..., 0] * s)
    crs, spd = np.arctan2(vx, vy), np.hypot(vx, vy)
    est_c = np.arctan2(trk[rows, 2], trk[rows, 3])

    def wrap(x: np.ndarray) -> np.ndarray:
        return np.abs((x + np.pi) % (2 * np.pi) - np.pi)

    d_true_c = wrap(tc[rows] - est_c)
    d_samp_c = wrap(crs - est_c[:, None])
    course_q = (d_samp_c <= d_true_c[:, None]).mean(axis=1)  # share of the stated spread inside
    speed_pit = (spd <= ts[rows, None]).mean(axis=1)
    return {
        "z": z[rows],
        "sd": sd[rows, 0],
        "lnerr": (ln_true - ln_est)[rows],
        "course_q": course_q,
        "speed_pit": speed_pit,
        "course_sd_deg": np.degrees(np.std(np.unwrap(crs - est_c[:, None], axis=1), axis=1)),
    }


def boot(vals: np.ndarray, period: np.ndarray, seed: int = 17) -> list[float]:
    """Period bootstrap 95% interval of a row mean."""
    ids = np.unique(period)
    per = [vals[period == i] for i in ids]
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(1000):
        pick = rng.integers(0, len(per), len(per))
        out.append(float(np.concatenate([per[j] for j in pick]).mean()))
    lo, hi = np.quantile(out, [0.025, 0.975])
    return [float(lo), float(hi)]


def summarise(r: dict[str, np.ndarray], period: np.ndarray) -> dict:
    z, sd, ln = r["z"], r["sd"], r["lnerr"]
    pit = _phi(z)
    in50, in90 = (np.abs(z) <= Z50).astype(float), (np.abs(z) <= Z90).astype(float)
    sdc = float(np.median(np.abs(ln)) / Z50)  # constant width, in sample
    ls_model = float(np.mean(-np.log(sd) - 0.5 * z**2 - 0.5 * math.log(2 * math.pi)))
    ls_const = float(np.mean(-math.log(sdc) - 0.5 * (ln / sdc) ** 2 - 0.5 * math.log(2 * math.pi)))
    cq, sp = r["course_q"], r["speed_pit"]
    return {
        "rows": int(z.size),
        "periods": int(np.unique(period).size),
        "range": {
            "cover50": float(in50.mean()),
            "cover50_ci": boot(in50, period),
            "cover90": float(in90.mean()),
            "cover90_ci": boot(in90, period),
            "median_nse": float(np.median(z**2)),
            "temperature": float(np.median(np.abs(z)) / Z50),
            "pit_hist": np.histogram(pit, bins=10, range=(0, 1))[0].tolist(),
            "truth_beyond_estimate": float(np.mean(ln > 0)),
            "median_stated_sd_ln": float(np.median(sd)),
            "median_abs_lnerr": float(np.median(np.abs(ln))),
            "log_score_model": ls_model,
            "log_score_constant_in_sample": ls_const,
            "constant_sd_ln": sdc,
        },
        "course": {
            "cover50": float(np.mean(cq <= 0.5)),
            "cover90": float(np.mean(cq <= 0.9)),
            "median_stated_sd_deg": float(np.median(r["course_sd_deg"])),
        },
        "speed": {
            "cover50": float(np.mean(np.abs(sp - 0.5) <= 0.25)),
            "cover90": float(np.mean(np.abs(sp - 0.5) <= 0.45)),
            "pit_hist": np.histogram(sp, bins=10, range=(0, 1))[0].tolist(),
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--model", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--splits", default="")
    ap.add_argument("--run", default="")
    ap.add_argument("--jobs", default="1", help="unused (the workflow passes it)")
    a = ap.parse_args()
    torch.set_num_threads(4)
    rec = Path(a.record)
    plan = json.loads((rec / "plan.json").read_text())
    run = json.loads((Path(a.run) if a.run else rec / "run.json").read_text())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict[str, dict] = {}
    for spec in a.model:
        name, rest = spec.split("=", 1)
        weights, config = rest.split(",")
        raw = json.loads(Path(config).read_text())
        model = load_model(RegressorConfig(**raw.get("config", raw)), Path(weights))
        for split in a.splits.split(",") if a.splits else list(run["splits"]):
            zr = np.load(rec / f"{split}.errors.npz")
            period, bound = zr["period"], zr["bound"].astype(np.float64)
            det = np.isfinite(bound[:, 0]) & (bound[:, 0] < UNDETERMINED)
            periods = split_periods(plan, run, split, Path(a.data))
            periods = [p for p in periods if p.ordinal in set(np.unique(period).tolist())]
            owner = np.concatenate(
                [np.full(len(range(0, p.rows, EVERY)), p.ordinal) for p in periods]
            )
            if not np.array_equal(owner, period):
                raise SystemExit(f"{split}: the periods built here are not the record's")
            rng = np.random.default_rng(401)
            parts = [read_period(model, p, rng) for p in periods]
            r = {k: np.concatenate([x[k] for x in parts]) for k in parts[0]}
            keep = det & np.isfinite(r["z"]) & (r["sd"] > 0)
            rk = {k: v[keep] for k, v in r.items()}
            pk, bk = period[keep], bound[keep, 0]
            s = {"all": summarise(rk, pk)}
            ids = np.unique(pk)
            mb = np.array([np.median(bk[pk == i]) for i in ids])
            third = np.digitize(mb, np.quantile(mb, [1 / 3, 2 / 3]))
            for t, label in enumerate(("tight", "middle", "loose")):
                sel = np.isin(pk, ids[third == t])
                s[label] = summarise({k: v[sel] for k, v in rk.items()}, pk[sel])
            res[f"{name}/{split}"] = s
            np.savez_compressed(out / f"{split}.{name}.npz", period=pk, bound=bk,
                                **{k: v.astype(np.float32) for k, v in rk.items()})  # fmt: skip
            a50, a90 = s["all"]["range"]["cover50"], s["all"]["range"]["cover90"]
            print(f"{name} {split}: range cover50 {a50:.3f} cover90 {a90:.3f} "
                  f"T {s['all']['range']['temperature']:.2f}", flush=True)  # fmt: skip
    (out / "summary.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
