---
title: "A calibrated twin stands in for real targets for the time-late control"
date: 2026-12-07T12:00
tags: [write-up, spec-052]
---

Spec 049 found the time-late control `ctl` 2.14 times worse on real AIS tracks than on their
Annex B twins. Spec 052 then found that real wander alone overshoots the gap. The owner chose to
calibrate the twin and register whether it stands in for real targets. It does for `ctl`: on 577
fresh test periods, real ÷ calibrated twin in range is 0.97 [0.84, 1.14] (the registered band is
[0.67, 1.5]). C″ and the IMM are also inside the band. The EKF misses it by 0.03, so the
registered outcome is "stands in for `ctl`, not shown for all four". It matches in distribution
only: about two thirds of periods differ from their twin by more than a factor of 2.

<!-- truncate -->

## What was calibrated

Two changes to spec 049's twin, both chosen on development data (spec 049's spent validation
days, seed 382, 97 periods):

- **Wander bank version 3.** Version 2 flattened each development period's derived manoeuvres
  and kept the rest. Windows that crossed a flattened manoeuvre carried its residue, and the
  bank overshot real wander from the median up. Version 3 splices only each period's quiet
  stretches (at least 15 minutes). On held-out validation days its 15-minute course ranges match
  real ones within about 20% at the upper quartile. Version 2 was more than twice as far off.
- **A fitted manoeuvre plan.** The twin draws its manoeuvres from spec 049's statistics fitted
  to development tracks, not from Annex B's. That is about 0.7 manoeuvres a period against 4.1.
  The real engagement, the ownship and the bearing noise are unchanged.

Each change alone moves the twin too far (see the chart in the slides). The fitted plan without
wander makes real ÷ twin 8.5 for `ctl`. Together they bring all four systems to within 0.98 to
1.16 on development periods.

## The registered test

The decision record is `experiments/20261206-wander-calib-decision/`. It was written before
seeds 396 and 397 were generated, on spec 052's fresh AIS pool: 26 days, with vessels from spec
049's test bucket only, never solved before. The rule: a system's twin stands in if its range
interval lies inside [1/1.5, 1.5], the band spec 052 fixed before any result. Test record
`experiments/20261207-wander-calib-test/` (seed 397, 21 days, 577 periods, scored once):

| Real ÷ calibrated twin | Range | Course | Speed |
|---|---|---|---|
| `ctl` | **0.973 [0.842, 1.138]**, median 0.88 | 0.93 [0.79, 1.10] | 0.97 [0.83, 1.14] |
| C″ | **0.933 [0.773, 1.143]**, median 0.93 | 0.89 [0.73, 1.10] | 0.91 [0.76, 1.11] |
| IMM | **1.005 [0.926, 1.083]**, median 1.02 | 0.92 [0.87, 0.98] | 1.01 [0.95, 1.06] |
| EKF | **0.757 [0.637, 0.922]**, median 0.70 | 0.65 [0.54, 0.79] | 0.75 [0.63, 0.90] |

Below 1 means the twin is harder than the real track for that system.

## What it does not show

- **Not unbiased, only bounded, and for this pool.** Validation (5 days, 130 periods) put every point above 1
  (`ctl` 1.22, C″ 1.32, IMM 1.01, EKF 1.17). The test puts every point at or below 1. The bias
  changes sign between pools, so the honest claim is "within about ±15% for `ctl`", not "equal".
- **Not period by period.** In range, about a third of periods are twice as bad one way and a
  third the other (IMM 15% each way): 69% differ by more than 2× for `ctl`. A twin period says nothing about its own real period.
- **Not uniform over geometry.** By thirds of the bound, `ctl` reads 0.85, 0.86 and 1.26
  [0.99, 1.57]; within a third the band would not hold. The
  twin is harder where range is well determined and easier where it is loose, and these cancel
  in the pooled figure. C″ and the EKF show the same pattern.
- **Not for the EKF.** Its interval misses the band by 0.03, but the point is 0.76 and the
  median 0.70, with course 0.65: the twin is materially harder for it. A band of 1.6 would
  pass it; that is a sensitivity, not a mitigation.
- **Not a prior.** `ctl` used Annex B's prior on both kinds. That the twin stands in says
  nothing about which manoeuvre prior `ctl` should use on real tracks.
- **The design saw spec 049's validation days twice** (bank choice and plan choice). The test
  pool was untouched, which is why the test decides.

## What follows

A critical review reproduced every ratio and approved with findings, all taken in
(`review.md` in the test record). The registered outcome allows later time-late simulation studies to score `ctl` on the
calibrated twin beside Annex B. The point of doing so is a simulated split whose difficulty
matches real targets. Seeds 396 and 397 are used, and the next fresh seed is 398. What follows
is the owner's choice.

Slides: [the illustrated companion](/blog/2026/12/07/wander-calibration-slides).
