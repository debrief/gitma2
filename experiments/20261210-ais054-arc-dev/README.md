# Spec 054 follow-on: the arc read-out on validation (development)

Owner card 2026-12-10 07:48 UTC: "Fix Annex B cost, then re-test". This record is development work on
spent validation seed 402 (record `experiments/20261209-ais054-val/`), not a registered result.

**Read-out.** This is spec 050's `arc-pT` (`scripts/research/ais054_arc.py`, which reuses `rf_readout.model_outputs` and
`learned.arc_readout`). It fits the arc model with Annex B's prior at the model's manoeuvre spans
(probability above T), starting from the model's own track. Where that fit fails or is not acceptable,
it falls back to the model's own track. Thresholds 0.3, 0.5 and 0.7. Tables in `tables.md`, readings
in `arc-<model>.json`.

**Reading at T = 0.3** (ctl ÷ system, pass 4):

- **Real (160 periods):** range 1.20 to 1.28 for all four models, down from 1.46 to 1.51 for the
  model's own track. Course 1.17 to 1.24 and speed 1.31 to 1.39 are wholly above 1. About half the
  periods (79 to 82) fall back to the model's own track.
- **Annex B (60 periods):** the fit is accepted on all but 1 to 4 periods, and every median is 1.00.
  - ctl-arm: range 1.06 [0.87, 1.28], speed 1.22. Course is still 0.815 [0.65, 1.00], so
    it is not shown to be fixed.
  - Large seeds: range 0.82 to 1.01, course 0.72 to 0.85. Seed 1 is wholly below 1 in range
    and course. Seed 3 is wholly below 1 in course.
- **Wander twins:** 1.18 to 1.23 in range.

**Critical points.**

1. On Annex B the read-out mostly becomes `ctl`'s own model and prior again (median 1.00). What
   remains is a course tail on the periods where the model's manoeuvre spans differ from `ctl`'s.
2. On real tracks, about half the gain comes from the half of periods where the fit is refused and
   the model's own track is kept. The gate is therefore the fit's acceptability, not a learned
   judgement. A network track is still reported there, which would need an owner amendment of the
   constitution to be carried.
3. T = 0.3 was read on these same days, so it is mildly selected. Higher thresholds give slightly
   better real figures and worse Annex B figures.
4. The small arm (ctl-arm) is the only configuration whose Annex B intervals all contain 1. This is
   why seeds 2 and 3 of it are training (runs 48504129478, 48504330793; streams 403 and 404).

Next: validation read of the two new seeds, then a registered re-test on spec 052's AIS pool
(unseen by the models) and fresh Annex B seed 405.
