"""Note 20, design A step 2: the judge chooses among ctl's own histories (development only).

    python scripts/research/s20_altread.py --alt <dir with <split>.<k>.npz> --record <dir with
        <split>.errors.npz> --weights judge.pt --config record.json --splits real-val cal-val \
        --out read.json

Per period: every history ``s20_alt.py`` stored (pooled candidates and the declared one's
elimination path). Choices: ``declared`` (ctl, as run in the same job), ``judge`` (the judge's
best energy), ``judge+ev`` (evidence + energy), and ``best`` (the lowest median range error:
an oracle, the headroom). Paired per period on determined rows (the bound from the time-late
record, same periods and rows): declared ÷ choice in range, course and speed, by thirds.
"""

from __future__ import annotations

import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rf_stage1 import reading  # noqa: E402

from tma2.s20.apply import T, _pad  # noqa: E402
from tma2.s20.judge import Judge, JudgeConfig, features  # noqa: E402
from tma2.timelate.score import row_errors  # noqa: E402


@torch.no_grad()
def energies(model: Judge, own: np.ndarray, tracks: list[np.ndarray]) -> np.ndarray:
    o, n = _pad(own)
    cs = np.stack([_pad(t)[0] for t in tracks])
    O = torch.from_numpy(o).float()[None]  # noqa: E741
    mask = (torch.arange(T) < n)[None]
    return model(features(O, torch.from_numpy(cs).float()[None], mask), mask[:, 1:])[0].numpy()


def one(split: str, alt: Path, rec: Path, model: Judge) -> dict:
    parts = [np.load(f) for f in sorted(glob.glob(str(alt / f"{split}.*.npz")))]
    z = np.load(rec / f"{split}.errors.npz")
    choice: dict[str, list] = {k: [] for k in ("declared", "judge", "judge+ev", "best")}
    per_all, bound_all, picks = [], [], {"same": 0, "n": 0}
    for a in parts:
        for p in np.unique(a["period"]):
            i = np.flatnonzero(a["period"] == p)
            n = int(a["rows"][i[0]])
            tr = a["truth"][i[0]][:n].astype(np.float64)
            tk = [a["track"][k][:n, :2].astype(np.float64) for k in i]
            if not all(np.all(np.isfinite(t)) for t in tk):
                continue
            zr = z["period"] == p
            if zr.sum() != n:
                continue
            err = [row_errors(a["track"][k][:n].astype(np.float64), tr) for k in i]
            e = energies(model, tr[:, 4:6], tk)
            ev = a["evidence"][i]
            d = int(np.flatnonzero(a["declared"][i])[0])
            med = [np.nanmedian(x[:, 0]) for x in err]
            sel = {"declared": d, "judge": int(np.argmax(e)),
                   "judge+ev": int(np.argmax(e + ev)), "best": int(np.argmin(med))}  # fmt: skip
            picks["same"] += int(sel["judge"] == d)
            picks["n"] += 1
            for k, j in sel.items():
                choice[k].append(err[j])
            per_all.append(np.full(n, p))
            bound_all.append(z["bound"][zr])
    per = np.concatenate(per_all)
    bound = np.concatenate(bound_all)
    det = np.isfinite(bound[:, 0]) & (bound[:, 0] < 0.5)
    base = np.concatenate(choice["declared"])
    out = {"periods": picks["n"], "judge_keeps_declared": picks["same"] / max(picks["n"], 1)}
    for k in ("judge", "judge+ev", "best"):
        out[k] = reading(np.concatenate(choice[k]), base, per, bound, det)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--alt", required=True)
    ap.add_argument("--record", required=True)
    ap.add_argument("--weights", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--splits", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = JudgeConfig(**json.loads(Path(a.config).read_text())["config"])
    model = Judge(cfg)
    model.load_state_dict(torch.load(a.weights, map_location="cpu"))
    model.eval()
    res = {s: one(s, Path(a.alt), Path(a.record), model) for s in a.splits}
    Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    for s, r in res.items():
        print(
            f"{s}: {r['periods']} periods, judge keeps ctl's choice in {r['judge_keeps_declared']:.2f}"
        )
        for k in ("judge", "judge+ev", "best"):
            c = r[k]["control_over_model"]
            print(f"  ctl ÷ {k:9s} range {c['ratio']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}] med "
                  f"{c['median']:.3f}  course {r[k]['control_over_model_course']['ratio']:.3f}  "
                  f"speed {r[k]['control_over_model_speed']['ratio']:.3f}  thirds "
                  + " ".join(f"{t['ratio']:.2f}" for t in r[k]["thirds"]))  # fmt: skip


if __name__ == "__main__":
    main()
