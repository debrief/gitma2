# The AIS model retrained with lost bearings, against its pass line

Development on used real engagements; nothing registered, no fresh seed, nothing spent.

- Pass line, written 2026-12-23 before any training: `configs/split/ais-loss-check.json`.
- Model: `ais-ctl` (spec 054) trained on with bearings lost in every ownship turn and for 120 s
  after it (`configs/regress/ais-loss-full-ci.json`, stream seed 414), on CI's CPUs in 28 chained
  segments (run 51520667298, branch `results/cputrain-ais-loss-full-ci-51520667298`, checkpoint
  `605cb175…`). The chain ended at 15,421 of the plan's 16,000 updates (3.95 million periods).
- Periods: the 126 real engagements of spec 052's validation days (splits `real` and `realL` of
  `configs/split/fresh-413.json`), all used before.
- Reader: `scripts/research/fan_model.py` with `FAN_MODEL_RAW=1` (lost bearings given to the model
  as lost, not filled), scored on the display's rows by `scripts/research/fan_bands.mjs` with
  `FAN_ONLY_MODEL=1`; lines and intervals by `scripts/research/ais_loss_judge.py` (bootstrap over
  engagements). The search and `ais-ctl` as it was are the stored rows of
  `experiments/20261223-fan-motion/rows/`.

## The pass line: all three hold

| line | reading | needed | holds |
|---|---|---|---|
| P1 bearings lost: 90% range band holds the truth, pooled over rows | 0.888 [0.848, 0.924] | at least 0.85 | yes |
| P2 bearings lost: search's range error ÷ the model's, geometric mean | 1.22 [1.07, 1.41] | at least 1.00 | yes |
| P3 every bearing: 90% range band | 0.906 [0.871, 0.939] | at least 0.85 | yes |
| P3 every bearing: `ais-ctl` ÷ retrained, geometric mean | 1.02 [0.99, 1.06] | at least 0.91 | yes |

## Beside the lines

| | bearings lost | every bearing |
|---|---|---|
| median range error: retrained / `ais-ctl` / search | 2.2% / 6.2% / 2.7% | 2.0% / 2.1% / 2.5% |
| 90% range band held: retrained / `ais-ctl` / search's bands | 0.89 / 0.73 / 0.69 | 0.91 / 0.90 / 0.65 |
| 50% range band held, retrained | 0.52 | 0.52 |
| 90% course band, 90% speed band, retrained | 0.92, 0.93 | 0.92, 0.92 |
| band half-width × ÷: retrained / `ais-ctl` / search | 1.06 / 1.14 / 1.05 | 1.05 / 1.05 / 1.04 |
| search ÷ retrained, median engagement | 1.12 | 1.14 |
| retrained better / twice as good / twice as bad as the search | 0.58 / 0.25 / 0.10 | 0.60 / 0.25 / 0.09 |
| `ais-ctl` ÷ retrained | 2.38 [1.91, 2.92] | 1.02 |
| search + drift × 3 band, on the 66 check periods that hold it | 0.83 | 0.81 |

Simulated targets of used seed 413 (`simulated.json`; 40, 30 and 40 periods, not a pass line):

| split | 90% range band: retrained / `ais-ctl` / search | median range error: retrained / `ais-ctl` / search | search ÷ retrained |
|---|---|---|---|
| Annex B, bearings lost | 0.94 / 0.68 / 0.93 | 7.1% / 16.1% / 6.3% | 0.89 |
| steady targets, bearings lost | 0.97 / 0.77 / 0.97 | 2.6% / 9.0% / 2.0% | 0.88 |
| Annex B, all four errors | 0.89 / 0.92 / 0.87 | 10.3% / 10.5% / 13.7% | 1.19 |

## What it supports, and what it does not

- Training with gaps repaired the fault: with bearings lost the model's error fell from 6.2% to
  2.2% and its 90% band from 0.73 to 0.89, at no cost with every bearing present.
- On these real engagements its range estimate is ahead of the search by about a fifth as a
  geometric mean, about a tenth in the median engagement, and twice as bad in one engagement in ten.
- On simulated leg-and-turn targets the search is still ahead by about 12% where the errors are as
  stated; the model is a real-ship setting, as spec 054 found.
- P1's lower limit is 0.848: the line holds at the point, not with room.
- A development result. The engagements are used ones, drawn from the same NOAA pool family as
  training (other days and vessels); no unopened real days remain. One training seed.
- The early look after an eighth of the training (2.3%, 0.895) was already at these figures: most
  of the repair came early.
- By the pass line's own text, the model may now be exported and offered in the fan display beside
  the drift option, labelled development; whether it replaces the drift option is the owner's
  choice. Not built in this record.

## In the page (2026-12-30, the owner's choice: "Add it beside the drift option")

The fan display's Target motion now offers "real ship (AIS model, development)", off by default,
beside "real ship (drifts)". The graph is `site/static/demo-data/ais-loss.onnx` (29.5 MB, loaded
only when the option is chosen; digests in `ais-loss.json`; largest difference from PyTorch
1.7e-4 on four used real periods). The page's port (`js/aismodel.js`, `fan.modelBands`) agrees
with Python on the leg splitter's six golden periods (`conformance/onnx/aismodel_node.mjs`: range
within 0.2%, sds within 0.5%). The range band's points are the model's log-normal exactly; course
and speed are sampled from its velocity Gaussians and, unlike the search's bands, do not move with
the analyst's range (the model states no link between them). Nothing was re-scored: the figures
above are the model's, and the page's bands are that statement.
