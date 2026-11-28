"""tma2-omit: spec 040 E1, the omission cost of every true target change (an oracle).

Writes one JSON record per engagement (bearing sd 1 degree, as the scorer selects): the true
changes, the cut-off rows, and each change's omission cost at each cut-off in the plain solve's
σ² units, the robust solve's whitened units and, with ``--noise-free``, on noise-free bearings.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

KNOTS = 12


def _task(args: tuple[str, str | None, int, int, dict[str, Any] | None]) -> list[dict[str, Any]]:
    import numpy as np
    import torch

    from tma2.detect.scan import ownship_turn_mask
    from tma2.headroom.estimators import RobustSettings
    from tma2.headroom.gls import WhitenedLayer
    from tma2.headroom.omit import cutoffs, omission_costs
    from tma2.references.classical import bearing_data_from_arrays
    from tma2.segment.score import iter_selected

    path, nf_path, start, count, settings = args
    torch.set_num_threads(1)
    torch.set_default_dtype(torch.float64)
    layer = WhitenedLayer(knots=KNOTS)
    rs = RobustSettings(**settings) if settings is not None else None
    todo = list(iter_selected(path, start, count))
    nf: dict[int, Any] = {}
    if nf_path:  # the noise-free split states a zero sd, so it is read whole and joined by index
        from tma2.data.f32pack import iter_pack_raw

        want = {int(m["index"]) for _j, m, *_ in todo}
        for blk in iter_pack_raw(nf_path):
            if int(blk[1]["index"]) in want:
                nf[int(blk[1]["index"])] = blk[-1][:, 1]
    out = []
    for j, m, own, _tgt, obs in todo:
        d = bearing_data_from_arrays(m, own, obs)
        dt = float(d.t[1] - d.t[0])
        cs = cutoffs(m, d.n)
        rows = sorted({k for v in cs.values() for k in v})
        z_nf = nf.get(int(m["index"]))
        costs = omission_costs(layer, d, m, rows, rs, z_nf)
        out.append(
            {
                "ordinal": j,
                "scenario_index": int(m["index"]),
                "samples": d.n,
                "zig_index": int(m["zig_index"]),
                "manoeuvres": m.get("manoeuvres") or [],
                # for stratifying only (truth): range at each change's start, ownship's course
                "range_at_start_m": [
                    float(np.hypot(_tgt[i, 0] - own[i, 0], _tgt[i, 1] - own[i, 1]))
                    for i in (int(x["start_index"]) for x in (m.get("manoeuvres") or []))
                ],
                "ownship_turn_rows": [
                    int(i) for i in np.flatnonzero(ownship_turn_mask(own[:, 3], dt, after_s=0.0))
                ],
                "cutoffs": cs,
                "costs": {str(k): v for k, v in costs.items()},
            }
        )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tma2-omit", description=__doc__)
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--noise-free", help="the same split generated with --noise-free")
    ap.add_argument(
        "--plan", help="the Gate H plan (robust settings); omit for the plain cost only"
    )
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk", type=int, default=4)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    from dataclasses import asdict

    from tma2.data.f32pack import read_pack_header
    from tma2.data.provenance import read_git_provenance
    from tma2.headroom.estimators import settings_from
    from tma2.segment.gate import sha256_file

    t0 = time.time()
    gp = read_git_provenance()  # before any output
    hdr = read_pack_header(a.inp)
    settings = None
    plan_sha = None
    if a.plan:
        raw = Path(a.plan).read_bytes()
        plan_sha = hashlib.sha256(raw).hexdigest()
        settings = asdict(settings_from(dict(json.loads(raw)["robust"]), None))
    chunks = [
        (a.inp, a.noise_free, s, min(a.chunk, a.start + a.count - s), settings)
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
        "record": "omission-costs",
        "condition": hdr.mismatch.id if hdr.mismatch is not None else "off",
        "dataset_digest": sha256_file(a.inp),
        "noise_free_digest": sha256_file(a.noise_free) if a.noise_free else None,
        "plan_sha256": plan_sha,
        "knots": KNOTS,
        "ordinal_start": a.start,
        "ordinal_count": a.count,
        "git_commit": gp.commit,
        "git_dirty": gp.dirty,
        "oracle": True,
    }
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    recs.sort(key=lambda r: r["ordinal"])
    out.write_text(json.dumps({"header": head, "engagements": recs}) + "\n")
    print(f"wrote {out}: {len(recs)} engagements [{time.time() - t0:.0f} s]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
