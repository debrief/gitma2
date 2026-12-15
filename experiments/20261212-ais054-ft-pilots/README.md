# Spec 054: retraining pilots against the Annex B cost (development, not registered)

Owner's card 2026-12-12 08:36 UTC, "Retrain against the Annex B cost". The plan was a short pilot
of each candidate change, then three seeds of the best one (streams 407 to 409, about $8). Seeds
406 to 409 were claimed. Only 406 (the pilots' stream) was used.

## What ran

Three fine-tunes of ais-ctl seed 1 (checkpoint 968a963f…). Each ran 6,000 updates on a T4-4C
at learning rate 5e-5 on stream 406. Each cost about $1 by the ledger rate, about $3 in all.

| pilot | change | run | checkpoint |
|---|---|---|---|
| ft-mse | `beta` 1.0 (β-NLL weights the loss by var^β; 0.5 before, so large errors count more) | 48953424853 | c2c10ab0… |
| ft-msevel | as ft-mse, `velocity_weight` 3.0 | 48953538964 | b712fcd1… |
| ft-simhalf | the original loss; mix half simulated (`configs/regress/ais-mix-simhalf.json`: AIS 0.25, wander 0.25) | 48953648964 | 31ecf099… |

All four models (with ais-ctl s1 beside, on the same runners) were read on the spec 054
validation record (seed 402, sprint validation days). That record is spent development data.
The read ran in `ais054read.yml` run 48964969857 with config `configs/ais054/ft-pilots-val.json`.
The read-outs are in `readouts/`. `tables.md` and `summary.json` come from
`scripts/research/ais054_pilot_tables.py`.

## Reading (ctl ÷ system; above 1 is better than ctl)

| | real-val range, own | Annex B range / course / speed, own | Annex B gate (range / course / speed) |
|---|---|---|---|
| ais-ctl s1 | 1.51 | 0.81 / 0.63 / 0.66 | 1.00 / 1.00 / 1.00 |
| ft-mse | 1.48 | 0.81 / 0.62 / 0.64 | 1.00 / 0.99 / 0.99 |
| ft-msevel | 1.47 | 0.81 / 0.62 / 0.64 | 1.03 / 0.91 / 1.01 |
| ft-simhalf | 1.52 | 0.81 / 0.63 / 0.67 | 1.00 / 1.00 / 1.00 |

- **No change.** Every pilot leaves the model's own track on Annex B where it was, to within
  0.02 in every quantity. Real AIS and the wander twins are also level.
- **Probably not a matter of length.** 6,000 updates is a sixth of the original training. A
  longer run could still move. But the own-track figures do not move at all, which is not the
  pattern of a change too short to finish.
- **A weak test.** The Annex B validation split has only 60 periods (intervals ±25%). A shift
  of about 10% could hide there. The gate is no guide either: on these 60 periods it falls back
  to the model in at most a few periods, so it reads 1.00 by construction. On the re-test's 181
  fresh periods it read 0.94.
- **Two readings, untested.** The Annex B cost may sit in what the model is given rather than
  in how it is weighted: one 2-hour period of bearings is not enough to rule out a manoeuvre
  that ctl's prior forbids. Or it may be a capacity limit shared by every arm (the large models
  read the same).

## Outcome

The three-seed fine-tune was not run. The owner chose (card 2026-12-14 16:43 UTC) "Stop and write
up spec 054". Seeds 407 to 409 stay claimed and unused.
