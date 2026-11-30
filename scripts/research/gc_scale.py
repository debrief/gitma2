"""Spec 042, second step: the error-size estimate for stored path records.

    uv run python scripts/research/gc_scale.py <run dir> <pack dir or pack> [<run dir> <pack> ...]

The development records were written before ``tma2-hcut`` stored the estimate, so it is computed
here from the bearings regenerated for the same seed, ranges and condition, and written as
``<run dir>/scale.json``: condition -> ordinal -> row -> [scale, rise], and under
``_sigma_ratio`` the true sd over the stated one per ordinal (the truth; for one reading only). ``<pack>`` is a
directory holding ``<condition>/train.f32pack`` for each condition of the run. The stored share
is recomputed too and must equal the record's (a check that the bearings are the same).
"""

from __future__ import annotations

import glob
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from tma2.headroom.follow import error_state
from tma2.headroom.hard import _problem
from tma2.references.classical import bearing_data_from_arrays
from tma2.segment.score import iter_selected
from tma2.sim.mismatch import E_SIGMA_TRUE
from tma2.timelate.corr import edited, estimate


def main() -> int:
    args = sys.argv[1:]
    for run, packs in zip(args[0::2], args[1::2], strict=True):
        out: dict[str, dict[str, Any]] = {}
        bad = n = 0
        want: dict[str, dict[int, dict[int, float]]] = {}
        for path in sorted(glob.glob(f"{run}/hcut-*.json")):
            doc = json.loads(Path(path).read_text())
            c = doc["header"]["condition"]
            for e in doc["engagements"]:
                want.setdefault(c, {})[e["ordinal"]] = {
                    r["k"]: r.get("share") for r in e["variants"]["full"]
                }
        for c, by in want.items():
            pack = f"{packs}/{c}/train.f32pack"
            side = Path(packs, c, "train.mismatch.npz")
            eng = np.load(side)["eng"] if side.exists() else None
            for j, m, own, _tgt, obs in iter_selected(pack, 0, max(by) + 1):
                if j not in by:
                    continue
                d = bearing_data_from_arrays(m, own, obs)
                # the truth, for the reading by true sd only: true sd over the stated one
                ratio = 1.0 if eng is None else float(eng[int(m["index"]), E_SIGMA_TRUE]) / d.sigma
                out.setdefault(c, {}).setdefault("_sigma_ratio", {})[str(j)] = ratio
                for k, share in by[j].items():
                    st = error_state(d, k)
                    out.setdefault(c, {}).setdefault(str(j), {})[str(k)] = [
                        st["scale"], st["rise"]]  # fmt: skip
                    if share is not None:
                        n += 1
                        pe, _ = edited(_problem(d, k)[0])
                        bad += abs(estimate(pe)[0] - share) > 1e-9
        Path(run, "scale.json").write_text(json.dumps(out) + "\n")
        print(
            run, {c: len(v) for c, v in out.items()}, f"stored share differs on {bad} of {n} rows"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
