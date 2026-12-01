"""tma2-hcut: spec 041, the cut control's elimination path at every scored row.

For each engagement (bearing sd 1 degree, as the scorer selects) and each scored row, and for
each named search variant, writes the path ``headroom.hard.cut_path`` returns (every history's
manoeuvre spans, evidence and state at the row), the split scan's statistics and the seconds
taken. A declaration is chosen afterwards by ``headroom.hard.declare``, so one run serves every
margin, quiet probability and gate. The truth at the row is written beside for scoring only;
the solver does not see it. A warm variant starts each row from the history its own default
declaration (margin 1, quiet 0.01) chose at the previous scored row.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any


def _task(args: tuple[str, int, int, dict[str, dict[str, Any]]]) -> list[dict[str, Any]]:
    import numpy as np
    import torch

    from tma2.headroom import follow, hard
    from tma2.references.classical import bearing_data_from_arrays
    from tma2.segment.score import g5_rows, iter_selected

    path, start, count, variants = args
    torch.set_num_threads(1)
    out = []
    for j, m, own, tgt, obs in iter_selected(path, start, count):
        d = bearing_data_from_arrays(m, own, obs)
        ks = g5_rows(m, d.n)
        rec: dict[str, Any] = {
            "ordinal": j,
            "scenario_index": int(m["index"]),
            "samples": d.n,
            "zig_index": int(m["zig_index"]),
            "manoeuvres": m.get("manoeuvres") or [],
            "rows": ks,
            "own": [[float(own[k, 1]), float(own[k, 2])] for k in ks],
            # truth, for scoring only: range (m), course (rad), speed (m/s) at each scored row
            "truth": [
                [float(np.hypot(tgt[k, 1] - own[k, 1], tgt[k, 2] - own[k, 2])),
                 float(tgt[k, 3]), float(tgt[k, 4])] for k in ks
            ],
            "variants": {},
        }  # fmt: skip
        for name, cfg in variants.items():
            s = hard.Search(
                steps=cfg.get("steps"), candidates=cfg.get("candidates"),
                priors=tuple(cfg.get("priors", ("v3", "broad"))), warm=bool(cfg.get("warm")),
            )  # fmt: skip
            warm = None
            rows = []
            for k in ks:
                t0 = time.perf_counter()
                r = hard.cut_path(d, k, s, warm)
                sec = time.perf_counter() - t0
                if r is None:
                    rows.append({"k": k, "seconds": sec, "path": None})
                    warm = None
                    continue
                hs = r.pop("warm")
                warm = hs[hard.declare(r)]
                # spec 042: the row's estimate of the size of its errors, for the following gate
                rows.append({"k": k, "seconds": sec, **r, **follow.error_state(d, k)})
            rec["variants"][name] = rows
        out.append(rec)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tma2-hcut", description=__doc__)
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--variants", default='{"full": {}}', help="JSON: name -> Search settings")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk", type=int, default=2)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from tma2.data.f32pack import read_pack_header
    from tma2.data.provenance import read_git_provenance
    from tma2.segment.gate import sha256_file

    t0 = time.time()
    gp = read_git_provenance()  # before any output
    hdr = read_pack_header(a.inp)
    variants = json.loads(a.variants)
    chunks = [
        (a.inp, s, min(a.chunk, a.start + a.count - s), variants)
        for s in range(a.start, a.start + a.count, a.chunk)
    ]
    recs: list[dict[str, Any]] = []
    if a.workers <= 1:
        for ch in chunks:
            recs += _task(ch)
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            for part in ex.map(_task, chunks):
                recs += part
    head = {
        "record": "cut-paths",
        "condition": hdr.mismatch.id if hdr.mismatch is not None else "off",
        "dataset_digest": sha256_file(a.inp),
        "variants": variants,
        "ordinal_start": a.start,
        "ordinal_count": a.count,
        "workers": a.workers,
        "git_commit": gp.commit,
        "git_dirty": gp.dirty,
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"header": head, "engagements": recs}) + "\n")
    print(f"wrote {out}: {len(recs)} engagements [{time.time() - t0:.0f} s]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
