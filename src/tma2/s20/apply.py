"""Apply the range-function judge to another system's stored tracks (note 20, design A).

For each period of a time-late record (``trk_period``, ``trk_truth``, ``trk_<base>`` at the
scorer's rows, every 30 s), the class of tracks on the base track's own bearing lines is
O + r e^g u. Stage 1 scores constant g (λ from 0.5 to 2); stage 2 scores ``draws`` smooth
deformations around the best constant. The judged track is the best candidate (``-max``) or
the energy-weighted mean of g at temperature 1 (``-mean``). Errors are the scorer's
(``row_errors``) against ``trk_truth``.

    python -m tma2.s20.apply --record <dir>/<split>.errors.npz --weights judge.pt \
        --config cfg.json \
        --base ctl-d1-q0.01 --out <dir>/<split>.judge.npz
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from tma2.timelate.score import row_errors

from .judge import Judge, JudgeConfig, deformations, features

T = 241


def _pad(a: np.ndarray) -> tuple[np.ndarray, int]:
    n = min(len(a), T)
    out = np.repeat(a[n - 1 : n], T, 0).copy()
    out[:n] = a[:n]
    return out, n


@torch.no_grad()
def judge_period(model: Judge, own: np.ndarray, base: np.ndarray, draws: int, gen: torch.Generator,
                 device: str) -> dict[str, np.ndarray]:  # fmt: skip
    """own, base [n, 2] positions -> judged positions [n, 2] (max and mean) and stage-1 curve."""
    o, n = _pad(own)
    b, _ = _pad(base)
    O = torch.from_numpy(o).double()[None].to(device)  # noqa: E741
    B = torch.from_numpy(b).double()[None].to(device)
    mask = (torch.arange(T, device=device) < n)[None]
    rel = B - O

    def score(g: torch.Tensor) -> torch.Tensor:  # g [K, T]
        cand = (O[:, None] + rel[:, None] * torch.exp(g)[None, ..., None]).float()
        e: torch.Tensor = model(features(O.float(), cand, mask), mask[:, 1:])[0].double()
        return e

    consts = torch.linspace(-0.7, 0.7, 57, device=device, dtype=torch.float64)
    g1 = consts[:, None].expand(-1, T)
    e1 = score(g1)
    c0 = consts[int(e1.argmax())]
    g2 = deformations(1, draws + 1, T, gen, 0.5, device)[0].double() * 0.5 + c0
    g2[0] = c0
    g = torch.cat([g1, g2])
    e = torch.cat([e1, score(g2)])
    w = torch.softmax(e, 0)
    gmax = g[int(e.argmax())]
    gmean = (w[:, None] * g).sum(0)
    out = {}
    for name, gg in (("max", gmax), ("mean", gmean)):
        out[name] = (O + rel * torch.exp(gg)[None, :, None])[0, :n].cpu().numpy()
    out["const_energy"] = e1.cpu().numpy()
    out["c_best"] = np.array(float(c0))
    return out


def states(pos: np.ndarray) -> np.ndarray:
    """(x, y, vx, vy) at 30-s points, velocity by central differences."""
    v = np.gradient(pos, 30.0, axis=0) if len(pos) > 1 else np.zeros_like(pos)
    return np.concatenate([pos, v], 1)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="tma2.s20.apply", description=__doc__)
    ap.add_argument("--record", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--config", required=True, help="record.json of the training run")
    ap.add_argument("--base", default="ctl-d1-q0.01")
    ap.add_argument("--draws", type=int, default=255)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args(argv)
    cfg = JudgeConfig(**json.loads(Path(a.config).read_text())["config"])
    model = Judge(cfg).to(a.device)
    model.load_state_dict(torch.load(a.weights, map_location=a.device))
    model.eval()
    z = np.load(a.record)
    per, truth, base = z["trk_period"], z["trk_truth"].astype(np.float64), z[f"trk_{a.base}"]
    gen = torch.Generator(device=a.device).manual_seed(cfg.seed + 11)
    err = {k: np.full((len(per), 4), np.nan, np.float32) for k in ("max", "mean", "base_fd")}
    cbest = []
    for p in np.unique(per):
        rows = np.flatnonzero(per == p)
        own = truth[rows][:, 4:6]
        bt = base[rows].astype(np.float64)
        if not np.all(np.isfinite(bt[:, :2])):
            continue
        res = judge_period(model, own, bt[:, :2], a.draws, gen, a.device)
        for k in ("max", "mean"):
            err[k][rows] = row_errors(states(res[k]), truth[rows])
        # the base track's positions read out the same way (velocity by differences): the fair
        # control for course and speed
        err["base_fd"][rows] = row_errors(states(bt[:, :2]), truth[rows])
        cbest.append(float(res["c_best"]))
    np.savez(a.out, period=per, err_max=err["max"], err_mean=err["mean"],
             err_base=row_errors(base.astype(np.float64), truth).astype(np.float32),
             err_base_fd=err["base_fd"],
             c_best=np.array(cbest))  # fmt: skip
    print(f"{a.out}: {len(np.unique(per))} periods")


if __name__ == "__main__":
    main()
