"""Spec 041: the cut control with its declaration left open."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from tma2.headroom import hard
from tma2.headroom.cut import cut_state
from tma2.references.classical import bearing_data_from_arrays
from tma2.segment.score import g5_rows, iter_selected
from tma2.timelate.hedge import with_quiet
from tma2.timelate.search import History


def _first(pack: Path):  # type: ignore[no-untyped-def]
    for _j, m, own, _tgt, obs in iter_selected(pack, 0, 4):
        d = bearing_data_from_arrays(m, own, obs)
        ks = g5_rows(m, d.n)
        if ks:
            return d, ks
    raise AssertionError("no scored row")


def test_default_declaration_is_the_cut_control(man2_pack: Path) -> None:
    d, ks = _first(man2_pack)
    k = ks[0]
    rec = hard.cut_path(d, k)
    ref = cut_state(d, k)
    assert rec is not None and ref is not None
    h = rec["path"][hard.declare(rec)]
    assert np.allclose(h["state"], ref[0], rtol=0, atol=1e-6)
    assert h["spans"] == ref[2]
    rng, course, speed = hard.read_out(h, d, k)
    assert math.isclose(rng, ref[1][0], rel_tol=1e-9) and math.isclose(
        speed, ref[1][2], rel_tol=1e-9
    )
    # the path ends with no manoeuvre and loses one manoeuvre a step
    counts = [len(p["spans"]) for p in rec["path"]]
    assert counts == sorted(counts, reverse=True) and counts[-1] == 0
    assert set(rec["scan"]) == {"whole", "40", "20", "12"}


def test_margin_quiet_and_gate() -> None:
    path = [
        {"spans": [[10, 12], [40, 44]], "evidence": 5.0, "legs": -3.0, "state": [0, 0, 1, 1]},
        {"spans": [[10, 12]], "evidence": 4.5, "legs": -2.0, "state": [0, 0, 1, 1]},
        {"spans": [], "evidence": 1.0, "legs": -6.0, "state": [0, 0, 1, 1]},
    ]
    rec = {"path": path, "scan": {"whole": 30.0, "12": None}}
    assert hard.declare(rec, 1.0, 0.0) == 1  # dropping the second costs 0.5; the first 3.5
    assert hard.declare(rec, 0.4, 0.0) == 0
    assert hard.declare(rec, 4.0, 0.0) == 2  # nothing costs 4: the last
    assert hard.declare(rec, 1.0, 0.0, ("whole", 50.0)) == 2  # the scan does not reach 50
    assert hard.declare(rec, 1.0, 0.0, ("whole", 25.0)) == 1
    assert hard.declare(rec, 1.0, 0.0, ("12", 50.0)) == 1  # a window too short does not gate


def test_quiet_matches_the_time_late_code() -> None:
    class Fit:
        def __init__(self, m: int) -> None:
            self.spans = np.zeros((m, 2))

    for m, legs in ((0, -6.0), (2, -3.0)):
        h = History(Fit(m), np.zeros((m, 2), dtype=bool), 1.7, {"legs": legs})  # type: ignore[arg-type]
        mine = {"spans": [[1, 2]] * m, "evidence": 1.7, "legs": legs}
        for q in (0.0, 0.01, 0.3):
            assert math.isclose(hard._with_quiet(mine, q), with_quiet(h, q), rel_tol=1e-12)


def test_cheaper_searches_run(man2_pack: Path) -> None:
    d, ks = _first(man2_pack)
    full = hard.cut_path(d, ks[0])
    assert full is not None
    i = hard.declare(full)
    nxt = ks[1] if len(ks) > 1 else ks[0]
    warm = hard.cut_path(
        d, nxt, hard.Search(warm=True, priors=("broad",), steps=4), full["warm"][i]
    )
    assert warm is not None and np.isfinite(warm["path"][0]["state"]).all()
    # causal: bearings after the row do not matter
    from dataclasses import replace

    z = d.z.copy()
    z[ks[0] + 1 :] += 0.3
    again = hard.cut_path(replace(d, z=z), ks[0])
    assert again is not None and again["path"][0]["state"] == full["path"][0]["state"]


def test_scorer_tool_with_default_settings_is_the_cut_control(
    man2_pack: Path, tmp_path: Path
) -> None:
    import json

    from tma2.cli.hpredict import main

    outs = []
    for name, extra in (("a", []), ("b", ["--cut", '{"margin": 1, "quiet": 0.01}'])):
        out = tmp_path / f"{name}.ndjson"
        rc = main(["--in", str(man2_pack), "--kind", "cut", "--start", "0", "--count", "1",
                   "--workers", "1", "--out", str(out), *extra])  # fmt: skip
        assert rc == 0
        recs = [json.loads(ln) for ln in out.read_text().splitlines()]
        outs.append([r["rows"] for r in recs if r.get("record") == "prediction"])
    assert outs[0] and outs[0] == outs[1]
    hard_rows = tmp_path / "c.ndjson"
    rc = main(["--in", str(man2_pack), "--kind", "cut", "--start", "0", "--count", "1",
               "--workers", "1", "--out", str(hard_rows),
               "--cut", '{"margin": 1e9, "quiet": 0.01}'])  # fmt: skip
    assert rc == 0
    rows = [r for ln in hard_rows.read_text().splitlines()
            for r in (json.loads(ln).get("rows") or [])]  # fmt: skip
    assert rows and all(r.get("declared_manoeuvres", 0) == 0 for r in rows)
