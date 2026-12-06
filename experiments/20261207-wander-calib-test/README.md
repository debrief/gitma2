# Spec 052 calibration: test record (seed 397, fresh pool, scored once)

This record covers 577 periods on 21 test days of spec 052's fresh AIS pool. None was left out
for having more than ten derived manoeuvres, and none was unpaired. The decision record is
`experiments/20261206-wander-calib-decision/`. Solve runs: 47664608907 (real) and 47664738846
(calibrated twins). GitHub refuses a matrix over 256 jobs, so the two splits ran apart. Scoring
was done once, by tlmerge run 47696878516 (`configs/timelate/merges/wcal-test.json`), and read
by `scripts/research/wander_calib_score.py --suffix test`. Every figure is in `summary.json`.

## Outcome, by the registered logic

**The calibrated twin stands in for real targets for `ctl`; not shown for all four.**

T1 to T3 lie inside the band [0.667, 1.5]. T4 (EKF) does not: its lower limit is 0.637, which
is 0.03 below the band.

## Real ÷ calibrated twin

Each figure is the geometric mean, with its 95% day-bootstrap interval in brackets, and then the
median. Below 1 means the twin is easier than the real track.

| | Range | Course | Speed |
|---|---|---|---|
| T1 `ctl` | **0.973 [0.842, 1.138]**, 0.88 | 0.93 [0.79, 1.10], 0.81 | 0.97 [0.83, 1.14], 0.91 |
| T2 C″ | **0.933 [0.773, 1.143]**, 0.93 | 0.89 [0.73, 1.10] | 0.91 [0.76, 1.11] |
| T3 IMM | **1.005 [0.926, 1.083]**, 1.02 | 0.92 [0.87, 0.98] | 1.01 [0.95, 1.06] |
| T4 EKF | **0.757 [0.637, 0.922]**, 0.70 | 0.65 [0.54, 0.79] | 0.75 [0.63, 0.90] |

- **Shares (range):** the real period is better in 47% (`ctl`), 49%, 51% and 42% of periods. It
  is twice as good in about a third of periods and twice as bad in about a third (IMM: 15% each
  way). The twin matches the real tracks in distribution, not period by period.
- **Thirds of the bound (range):** `ctl` reads 0.85 tight, 0.86 middle and 1.26 [0.99, 1.57]
  loose. C″ reads 0.82, 0.79 and 1.24. EKF reads 0.59, 0.62 and 1.20. IMM is level everywhere.
  Where the bound is tight or middling, the twin is somewhat harder than real. Where it is
  loose, the twin is somewhat easier. Pooled, these cancel for `ctl` and C″.
- **For comparison (spec 049's test days, a different pool):** `ctl` real ÷ Annex B twin read
  2.14 [1.81, 2.51].

## Cautions

- The validation reading (5 days) had every point above 1 (1.22, 1.32, 1.01, 1.17). The test has
  every point at or below 1. The direction is not stable between pools, so the twin is
  unbiased only within about ±15% for `ctl`.
- The EKF's failure is narrow (0.03). At a band of 1/1.6 to 1.6 all four would pass. The band
  was fixed before the run.
- In course and speed, the twin is harder than the real tracks for the EKF (0.65 and 0.75) and
  for the IMM in course (0.92 [0.87, 0.98]).
- About a third of periods are twice as bad on one side or the other. A twin period says nothing
  about its own real period.
- The design was chosen on development data, with spec 049's validation days seen (decision
  record). The fresh pool's vessels were used for nothing before this run.
- `ctl` runs with Annex B's prior on both kinds. A twin that stands in does not say which prior
  `ctl` should use.
