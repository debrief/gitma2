# Spec 052 calibration: does the calibrated twin stand in for real targets? (decision record)

Written 2026-12-06, before seed 396 or 397 was generated and before any period of the fresh pool
was solved. Owner's choice 2026-12-06: "Calibrate the wander twin". Development:
`experiments/20261206-wander-calib/`.

## What is registered

The **calibrated twin** of a real 2-hour target period is spec 049's twin with two changes:

- its manoeuvre plan is drawn from spec 049's statistics fitted to development tracks
  (`configs/real/real-ranges.json`) instead of Annex B's. Only `target_*` keys differ, so the
  ownship, the bearings' noise and the real engagement are unchanged (checked on 30 periods);
- the wander is the version 3 bank (`real/wander/bank-v3.npy`, digest `9bdb882c…`): each
  development period's quiet stretches spliced end to end. Version 2's windows that crossed a
  flattened manoeuvre carried its residue and overshot real wander.

Plan `configs/timelate/tl-wcal-a.json` (runner `run11` with no `ctl-w`: `run4`'s systems and the
IMM and EKF). Data: spec 052's fresh AIS pool (`real/ais-052/`, vessels in spec 049's test bucket,
never solved), validation days seed 396 (stride 3, 5 days), test days seed 397 (stride 5).
Runs `configs/timelate/runs/wcal-val.json` and `wcal-test.json`. Scorer
`scripts/research/wander_calib_score.py`.

## Estimands and rule

For each system, real ÷ calibrated twin of its per-period median error, paired by period, with
a day-clustered bootstrap (spec 049's `full_reading`, periods over ten derived manoeuvres left out):

| | System |
|---|---|
| T1 | `ctl` (declared, `ctl-d1-q0.01`), the standing time-late system |
| T2 | C″ read as a track (`c2`) |
| T3 | IMM |
| T4 | EKF |

A system's twin **stands in** if its range interval lies inside [1/1.5, 1.5]: the band spec 052
wrote for W3 before any result, which is spec 049's R1 line. In `registration.json` each band is
two clauses (real ÷ twin and twin ÷ real, each with its lower limit above 1/1.5).

- All four inside: **the calibrated twin stands in for real targets** for these systems, and
  later time-late simulation studies may score on it beside Annex B.
- T1 inside and not all four: it stands in for `ctl` only.
- T1 not inside: not shown to stand in.

Course and speed, thirds of the bound, medians and shares are reported beside; they do not
decide. Validation is a pipeline and size check; only the test decides.

## Development reading (spent validation days of spec 049, seed 382, 97 periods)

| | Annex B twin | v2 wander twin | v3 wander twin | fitted plan, no wander | **calibrated** |
|---|---|---|---|---|---|
| `ctl` | 2.39 | 0.67 | 0.85 | 8.51 | **1.16 [0.88, 1.76]** |
| C″ | 0.71 | 0.29 | 0.35 | 10.60 | **1.06 [0.80, 1.58]** |
| IMM | 0.73 | 0.64 | 0.69 | 1.15 | **1.06 [0.93, 1.26]** |
| EKF | 0.20 | 0.18 | 0.19 | 4.61 | **0.98 [0.70, 1.48]** |

Real ÷ twin in range (runs 47631406944 and 47646737021). Per-period log sd 1.9 to 2.0 (IMM 0.75);
at 550 test periods the half-width is about 0.17 in log against a gap of 0.26 (`ctl`) to 0.38
(EKF) from the dev point to the band's edge. The calibrated twin matches in distribution, not
period by period: about 37% of periods are twice as bad on one side or the other.

## Cautions written now

- The design was chosen on development data with the validation days of spec 049 seen: the v3
  bank was picked after its candidates were read on those days, and the fitted plan after run 1.
  The development figures are restatements, not forecasts.
- The prior inside `ctl` stays Annex B's. A twin that stands in says the simulator can be made to
  look like real tracks to these systems; it says nothing about which prior `ctl` should use.
- The bank and the fitted statistics come from development tracks of other vessels; the fresh
  pool's vessels are in spec 049's test bucket, so neither was fitted to them.
- With 5 validation days the validation interval is a weak check.
