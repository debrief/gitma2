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

Panel review: `review.md` (to follow).
