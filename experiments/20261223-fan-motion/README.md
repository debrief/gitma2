# Real ship motion in the fan display's bands: a drift on the drawn tracks, or the AIS model's own spread? (development)

Owner 2026-12-23: "what about the real motion model, is there an existing one we can reuse?",
then "Try both, compare". Development only: used real periods, nothing registered, nothing
trained, nothing spent, no seed. `tables.md` holds every table; `rows/` the per-period rows;
`rule.md` the rule for the drift's strength, written before the settings above 2 were read.

**The problem.** The display's bands are 400 tracks drawn from the turn search. Each track is
straight legs joined by turns. Real ships also drift in course and speed between their turns, so
on real AIS targets the 90% range band held the truth only 0.72 of the time
(`experiments/20261223-fan-bands/`).

**Two things already in the repository.**

1. *Drift.* Spec 052 fitted an Ornstein-Uhlenbeck process to the course and speed of real ships
   between their manoeuvres (`real/wander/bank-v3.json`: course sd 12.5°, speed sd 8%, time
   constants about 1.7 h, strength varying from ship to ship). `evidence.wanderWarp` moves each
   drawn track along the bearing lines, range × e^g(t), which leaves every bearing as it was,
   with g drawn so that the course and speed changes it implies (linearised at the track) follow
   that process, times a gain.
2. *The AIS-trained model.* Spec 054's `ais-ctl` (seed 1, checkpoint `968a963f…`) states a
   Gaussian in ln range at every token; check C (`experiments/20261217-ais054-calib/`) found it
   calibrated on real tracks with every bearing present. `scripts/research/fan_model.py` reads
   that spread on the display's periods, blocks of lost bearings filled first as for the
   splitter's network.

**Periods.** Real AIS targets of spec 052's validation days, as the splits `real` (every bearing)
and `realL` (bearings lost in ownship's turns and for 120 s after, the display's default) of
`configs/split/fresh-413.json`: ordinals 0 to 59 choose the drift's gain (120 periods), ordinals
60 and above check it (132). The drift's parameters come from other vessels (spec 049's
development bucket; this pool holds its test bucket only). The AIS model trained on other days
(the sprint pool skips these), though the same ship on another day is possible. Simulated cost on
used seed 413.

## Readings (share of display rows where the 90% range band held the truth)

| | Choosing periods, 120 | Check periods, 132 | half-width × ÷ |
|---|---|---|---|
| Bands today (legs and turns) | 0.72 [0.67, 0.77] | 0.63 [0.58, 0.69] | 1.04 |
| Drift at the fitted strength | 0.81 [0.77, 0.86] | 0.71 | 1.06 |
| **Drift × 3 (chosen by the rule)** | **0.905 [0.87, 0.94]** | **0.82 [0.77, 0.86]** | 1.12 |
| Drift × 6 | 0.945 | 0.90 [0.87, 0.93] | 1.20 |
| AIS model, every bearing present | 0.90 [0.84, 0.95] | 0.90 [0.85, 0.94] | 1.04 to 1.06 |
| AIS model, bearings lost | 0.74 [0.65, 0.82] | 0.72 [0.64, 0.80] | 1.12 to 1.15 |

On the check periods the drift × 3 lifts the course band from 0.53 to 0.82 and the speed band
from 0.60 to 0.86.

Simulated targets of seed 413 (no drift in the truth), bands today → drift × 3:

| | 90% range band | half-width × ÷ | AIS model's band |
|---|---|---|---|
| Turning, bearings lost (40) | 0.95 → 0.97 | 1.20 → 1.23 | 0.68, error 17% against 6% |
| Steady, bearings lost (30) | 0.97 → 1.00 | 1.14 → 1.20 | 0.77, error 9% against 2% |
| Turning, all four bearing errors (40; every bearing present) | 0.87 → 0.90 | 1.33 → 1.36 | 0.92 |

## What this supports

- **The drift is built into the display** as "Target motion: real ship (drifts)"
  (`evidence.wanderWarp`, `fan.drawBands(model, draws, { drift })`; off by default). It works
  with and without lost bearings, needs no download, and costs little where the target does keep
  to legs: bands 2 to 5% wider on simulated targets.
- **The AIS model is the better band when every bearing is present**: 0.90 on both sets of
  periods at about half the drift's width, and a smaller error (1.5 to 2.5% against 2.0 to
  3.6%). **It is not usable with bearings lost in ownship's turns**: its range error rises about
  three times (1.5 to 5.3% and 2.4 to 6.6%) and its band does not widen to match, on real and simulated targets alike.
  Filling the gaps, which rescues the splitter's network, does not rescue it (left unfilled it
  reads no better: 0.73 against 0.71 on 16 periods). It was never trained with gaps. It exports to ONNX
  (29 MB, within 2e-4 of PyTorch; `scripts/research/fan_model_export.py`) but is not in the page.

## Critical reading

- **The chosen strength did not hold up.** By the rule the gain is 3 (0.905 on the periods that
  chose it); on the periods that did not, 0.82 [0.77, 0.86]. The check periods are harder (the
  search's median range error is 3.6% there against 2.0%), and the bands today read 0.63 on them,
  not 0.72. "90%" is still not 90% on real ships: about 82%. A gain of 6 reads 0.90 on the check
  periods, but that is now a number chosen with both sets in view.
- **A gain of 3 says the model is wrong, not that ships drift three times as much.** The drift
  was fitted to real tracks at strength 1. What the factor absorbs is not established: the
  linearisation, the derived manoeuvres missing slow turns (spec 049), the search's own error on
  real tracks, or correlation between drift and the legs the fit already absorbed.
- **The band's shape is off.** At gain 3 the 50% band holds 0.50 to 0.64: about right on the check
  periods, too wide on the choosing ones. Spreads this heavy-tailed are not well described by one
  factor.
- **Truth on real tracks is smoothed AIS**, and the two splits are the same 126 engagements with
  and without lost bearings: not independent samples. Intervals are a period bootstrap and too
  narrow for that reason.
- **Not a fresh test.** Used days, one pool, nothing registered. The earlier coverage figures on
  the seed that shaped a design flattered by up to 0.1; this one flattered by 0.08.
- **The AIS model's failure with lost bearings is a training gap, not a limit**: the classical
  search is about as accurate with the same bearings lost (2.1 to 3.1% against 2.0 to 3.5%). A fine-tune with
  bearings lost in ownship's turns (the mix key `ownship` of spec 055) is the obvious test;
  it needs Modal and the owner's word.
- Course and speed from the AIS model are read without conditioning on a range, unlike the
  display's strips; they are not like for like with the drift's.

## Reproduce

```
PYTHONPATH=src:scripts/research python scripts/research/fan_cases.py configs/split/fresh-413.json real 0 10 <work> c.json
PYTHONPATH=src:scripts/research python scripts/research/fan_model.py configs/split/fresh-413.json real 0 10 <work> <checkpoint> configs/regress/ais-ctl.json m.json
FAN_WANDER=1,2,3,4,6 FAN_MODEL=m.json node scripts/research/fan_bands.mjs run c.json r.json
node scripts/research/fan_bands.mjs read r.json
```

The checkpoint is `experiments/gputrain-runs/ais-ctl-48182447552/checkpoint.safetensors` on
branch `results/gputrain-ais-ctl-48182447552`. Run in the session container (one CPU family).
