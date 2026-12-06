# Spec 052 calibration: test record (seed 397, fresh pool, scored once)

This record covers 577 periods on 21 test days of spec 052's fresh AIS pool. Three periods (ordinals 33, 337 and 530) were left out upstream by addendum 1's rule
(more than ten derived manoeuvres), on both splits alike; none was unpaired. One period has no
finite IMM or EKF median, so those rows count 576. The decision record is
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
median. Below 1 means the real error is smaller: the twin is harder than the real track.

| | Range | Course | Speed |
|---|---|---|---|
| T1 `ctl` | **0.973 [0.842, 1.138]**, 0.88 | 0.93 [0.79, 1.10], 0.81 | 0.97 [0.83, 1.14], 0.91 |
| T2 C″ | **0.933 [0.773, 1.143]**, 0.93 | 0.89 [0.73, 1.10] | 0.91 [0.76, 1.11] |
| T3 IMM | **1.005 [0.926, 1.083]**, 1.02 | 0.92 [0.87, 0.98] | 1.01 [0.95, 1.06] |
| T4 EKF | **0.757 [0.637, 0.922]**, 0.70 | 0.65 [0.54, 0.79] | 0.75 [0.63, 0.90] |

- **Shares (range):** the real period is worse than its twin in 47% (`ctl`), 49%, 51% and 42%
  of periods. For `ctl` it is twice as good in 0.33 and twice as bad in 0.36: **69% of periods
  differ by more than a factor of 2** (C″ 70%, EKF 75%, IMM 30%). The twin matches the real
  tracks in distribution, not period by period.
- **Thirds of the bound (range):** `ctl` reads 0.85 [0.69, 1.04] tight, 0.86 [0.68, 1.12] middle and
  1.26 [0.99, 1.57] loose: within a third the band would not be met. C″ reads 0.82, 0.79 and 1.24. EKF reads 0.59, 0.62 and 1.20. IMM is level everywhere.
  Where the bound is tight or middling, the twin is somewhat harder than real. Where it is
  loose, the twin is somewhat easier. Pooled, these cancel for `ctl` and C″.
- **For comparison (spec 049's test days, a different pool):** `ctl` real ÷ Annex B twin read
  2.14 [1.81, 2.51].

## Cautions

- The validation reading (5 days) had every point above 1 (1.22, 1.32, 1.01, 1.17). The test has
  every point at or below 1. The direction is not stable between pools, so the twin is
  unbiased only within about ±15% for `ctl`, on this pool. Per-day `ctl` ratios run from 0.52
  to 2.81; leaving one day out keeps the pooled figure at 0.94 to 1.00. Validation's `ctl` speed
  ratio was 1.56 [1.27, 1.73].
- The EKF's interval misses the band by 0.03, but its point is 0.76, its median 0.70 and course
  0.65: the twin is materially harder for the EKF. At a band of 1/1.6 to 1.6 all four would pass
  (a sensitivity, not a mitigation; the band was fixed first).
- In course and speed, the twin is harder than the real tracks for the EKF (0.65 and 0.75) and
  for the IMM in course (0.92 [0.87, 0.98]).
- About two thirds of periods differ by more than a factor of 2, one way or the other. A twin period says nothing
  about its own real period.
- The design was chosen on development data, with spec 049's validation days seen (decision
  record). The fresh pool's vessels were used for nothing before this run.
- `ctl` runs with Annex B's prior on both kinds. A twin that stands in does not say which prior
  `ctl` should use.

## What it licenses (critical review)

Review: `review.md`. "Stands in" licenses scoring `ctl` on the calibrated twin beside real
tracks for pooled readings on this pool. It does not license period-by-period substitution,
readings within thirds of the bound, EKF readings or course for the EKF and IMM, a choice of
prior, other pools or seasons, or testing a system tuned to the twin's own generator.
