# Spec 049 test record (seed 383): `ctl` on real AIS target tracks

Scored once, 2026-12-05, by `python -m tma2.real.study <run> --suffix test` at cf23864d (the
run's commit) into `summary.json`. Decision record `experiments/20261204-real-decision/`
(addendum 1). CI run 47440102736 (`configs/timelate/runs/r-a-test2.json`, shards of five, AMD
EPYC 7763), results branch `results/timelate-r-a-test2-47440102736`. 395 paired periods on 29
test days (every 9th of 3,663; 5 left out by addendum 1 for more than 10 derived manoeuvres).

**S1 passes**: the twins' told-history reference reads 1.11 (band 0.8 to 1.6); on real periods
14.0 (reported only).

## Registered readings (range; geometric mean [day-bootstrap 95%], median per-period ratio)

| | range | median | course | speed |
|---|---|---|---|---|
| R1 `ctl` real ÷ twin (line 1.5) | **2.14 [1.81, 2.51]** | 2.13 | 2.08 [1.77, 2.45] | 4.34 [3.58, 5.28] |
| R2 C″ ÷ `ctl`, real (line 1) | **1.17 [1.05, 1.31]** | 1.05 | 1.27 [1.16, 1.39] | 1.10 [0.98, 1.24] |
| R3 `ctl` ÷ re-fitted-prior search, real (line 1) | **1.16 [1.08, 1.25]** | 1.00 | 1.05 [1.00, 1.11] | 1.21 [1.12, 1.31] |

Shares (better / twice as good / twice as bad) and 10% two-sided trims: R1 0.70 / 0.52 / 0.16,
trim 2.20; R2 0.55 / 0.25 / 0.14, trim 1.14; R3 0.55 / 0.19 / 0.10, trim 1.13.

By thirds of the real period's range bound (tight, middle, loose): R1 2.22, 1.41, 3.10; R2 1.31,
1.12, 1.09; R3 1.10, 1.09, 1.31.

## By the registered logic

- R1: lower limit 1.81 above 1.5. **The simulation does not stand in for real targets: stop the
  identification line on Annex B simulation alone; judge further time-late design on
  real-track periods.**
- R2: lower limit 1.05 above 1. **`ctl` stays the standing system on real targets.**
- R3: lower limit 1.08 above 1. **Adopt the prior fitted to real development tracks for real
  targets.**

Forecasts (restatements): R1 right; R2 right; R3 wrong (forecast "not shown").

## R4 and beside (reading only)

Against the derived tables (start within 120 s, one to one): on real periods `ctl` finds 152
of 446 derived manoeuvres (misses 0.66), declares 2.38 false a period, and declares a
manoeuvre on 0.82 of the 234 real periods with none derived; C″ 0.75, 1.81, 0.77; the
re-fitted-prior search 0.65, 1.80, 0.77. On the twins `ctl` misses 0.15 and declares 0.42
false a period.

Median per-period range error, real (twin): `ctl` 0.027 (0.011); re-fitted-prior search 0.022
(0.012); C″ 0.030 (0.060); EKF 0.051 (0.33); one leg 0.048 (0.33); IMM 0.17 (0.24); reference
told the history 0.040 (0.006). On real periods `ctl` ÷ that reference is 0.71: real tracks are
not arcs between legs, and the reference is no yardstick there. IMM ÷ `ctl` 6.4 (18); EKF ÷
`ctl` 2.1 (24); one leg ÷ `ctl` 2.1 (99).

## After the panel (round 1, `review.md`: three approve with findings)

Every figure reproduced (lower limits stable over five bootstrap seeds: R1 ≥ 1.81, R2 ≥ 1.050,
R3 ≥ 1.077); no bug changes a decided figure. The rule's outputs stand as the rule's outputs.
What they support is narrower:

- **R1 says Annex B simulation overstates `ctl`'s accuracy, not that real targets are harder.**
  The twin is matched in start, ownship stream and noise draws, not in difficulty: twins carry
  about 4 manoeuvres against 1.1 derived, the real period's range bound is about half its
  twin's, real periods sit farther out (median range 18.5 km against 14.8), and every other
  system does better on the real tracks (C″ real ÷ twin 0.47, one leg 0.05, EKF 0.19, IMM 0.77).
  `ctl`'s excess sits where it declares manoeuvres: on real periods with none derived R1 is 1.32
  [1.11, 1.57] (would not pass 1.5); with one or more 4.31 [3.50, 5.31]; on quiet real periods
  where `ctl` declares nothing it is better than on the twin (0.44). The cause is not separated.
  The leading candidate is slow, persistent course curvature that Annex B lacks: on real periods
  with no derived manoeuvre the course moves a median 19° over two hours and a constant-velocity
  fit to the noise-free bearings leaves a median χ² of 756 (a smoothed straight line: 0.9).
- **The derived table is blind to slow and small turns** (synthetic turns through the pipeline:
  0 of 15 found at 0.05–0.12 °/s, 0 of 15 at 20–25° and 0.3 °/s). So R4's "false" manoeuvres are
  not false, "quiet" real periods are not quiet, the bound on real periods is optimistic and its
  thirds are mis-sorted (read them as told the derived table), and the reference has no meaning
  on real data. The development finding that real targets manoeuvre "a quarter as often" partly
  measures the detector.
- **R2 is a small average shift, not a typical lead**: median 1.05, `ctl` better in 55% of
  periods, mostly in the tight third (1.31; middle and loose medians 1.01); course median 1.02;
  speed not shown. It clears the line by 0.05. `ctl`'s lead over C″ falls from about 5 on the
  twins to this.
- **R3 changes the typical period by nothing** (median 1.00). The gain sits where the fitted
  prior declares fewer manoeuvres than `ctl` (191 periods: 1.34) and on loose-bound quiet periods;
  where both declare the same number it is 1.01. It is a manoeuvre-rate correction fitted to a
  censored table in Annex B's form, not real manoeuvre statistics. The comparison is also not
  prior-only: `ctl` pools Annex B's and a broadened prior, the challenger is one search under one
  prior. "Adopt" means provisionally, as a rate correction: `ctl` with the fitted prior in its
  pool is unscored.
- Not shown: R1 by vessel class (not in the scored arrays) and by range band; the selection
  favours steady, well-covered coastal transits (every report at 3 kn or more), and the class
  sample is balanced by vessel, not by period. Sensor, association and ownship tactics are
  simulated or certain; one region and year.

What follows (owner's choice): model slow course wander (in the simulator, and as a motion
model `ctl` can fit) before fitting any further prior; score `ctl` with the fitted prior in its
pool; a derived table that sees slow turns.
