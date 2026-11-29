"""tma2-scannull: spec 040 E2, the split scan's maximum on engagements of one split.

For each engagement (bearing sd 1 degree) and each window ending at the last row (the whole
history, 40, 20 and 12 minutes), the scan's maximum is recorded plain, with wild-bearing
editing, and with the bearings during and for two minutes after ownship's turns dropped. Run it
on held-course engagements for the null distribution.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

WINDOWS_MIN: tuple[int | None, ...] = (None, 40, 20, 12)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="tma2-scannull", description=__doc__)
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    import numpy as np

    from tma2.data.f32pack import read_pack_header
    from tma2.data.provenance import read_git_provenance
    from tma2.detect.scan import ownship_turn_mask, scan, window
    from tma2.references.classical import bearing_data_from_arrays
    from tma2.segment.gate import sha256_file
    from tma2.segment.score import iter_selected

    t0 = time.time()
    gp = read_git_provenance()  # before any output
    hdr = read_pack_header(a.inp)
    recs: list[dict[str, Any]] = []
    for j, m, own, _tgt, obs in iter_selected(a.inp, a.start, a.count):
        d = bearing_data_from_arrays(m, own, obs)
        dt = float(d.t[1] - d.t[0])
        lost = ownship_turn_mask(own[:, 3], dt)
        rec: dict[str, Any] = {
            "ordinal": j,
            "scenario_index": int(m["index"]),
            "samples": d.n,
            "target_changes": len(m.get("manoeuvres") or []),
            "max": {},
        }
        for w in WINDOWS_MIN:
            rows = None if w is None else int(round(w * 60 / dt))
            a0 = 0 if rows is None else max(0, d.n - rows)
            dw = window(d, d.n - 1, rows)
            for name, edit, drop in (
                ("plain", False, None),
                ("edit", True, None),
                ("drop", False, lost[a0:]),
                ("edit+drop", True, lost[a0:]),
            ):
                s = scan(dw, edit, drop)
                key = f"{'whole' if w is None else w}/{name}"
                rec["max"][key] = None if s is None or not np.isfinite(s.maximum) else s.maximum
        recs.append(rec)
    head = {
        "record": "scan-null",
        "condition": hdr.mismatch.id if hdr.mismatch is not None else "off",
        "dataset_digest": sha256_file(a.inp),
        "windows_min": ["whole" if w is None else w for w in WINDOWS_MIN],
        "ordinal_start": a.start,
        "ordinal_count": a.count,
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
