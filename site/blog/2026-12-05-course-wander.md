---
title: "Slow course wander: a control that integrates it out loses, and a twin that carries it overshoots"
date: 2026-12-05T19:00
tags: [write-up, spec-052]
---

Spec 052 asked whether slow course wander explains why the time-late control `ctl` was about
twice as bad on real AIS tracks as on their simulated twins. It built both sides: a wander twin,
which adds real development wander to the Annex B twin, and `ctl-w`, which is `ctl` with that
wander integrated out of the bearings' likelihood. On development data `ctl-w` lost to `ctl` at
every intensity tried, on every kind of target, so the stop line written into the plan fired.
Nothing was registered, no fresh seed was spent, and `ctl` stands. The wander twin is the
useful half: adding wander alone makes `ctl` at least as bad as on real tracks.

<!-- truncate -->

## What was built

- **The wander, measured.** On the 614 development periods with no derived manoeuvre, course
  drifts a median 10° over two hours, and 52° at the 90th percentile. No parametric process reproduced that
  spread: the two halves of the vessels disagree by 39% at the 90th percentile. The best
  held-out process was a mean-reverting course whose intensity varies from stretch to stretch
  (sd 12.5°, time constant 110 minutes). Record: `experiments/20261205-wander-dev/`.
- **The wander twin.** The twin takes the course and speed deviations of one development
  period, drawn by its own stream, and adds them to the Annex B twin's profiles. With a zero row
  it equals the twin exactly. The bank kept every development period, with its derived
  manoeuvres flattened out (version 2). That choice was made by a recorded check on spent
  validation days: it beat version 1, which kept only periods with no derived manoeuvre.
- **`ctl-w`.** The bearings' covariance gains the bearing displacement the wander process would
  cause, along a reference track, scaled by a factor k. `ctl`'s search, prior and declaration
  are unchanged, and the reported track is the fitted legs alone. At k = 0 it is `ctl`. A CI
  run at k = 10⁻⁹ gave identical errors and histories on six real periods. At that k the wander factor is dropped entirely, so the run checks the plumbing, and
  unit tests check the whitening against a dense solve.

## What the development run showed

The run used 97 periods of spec 049's validation days (spent seed 382), each with its Annex B
twin and its wander twin, and k of 0.5, 1 and 2. Above 1 means `ctl-w` is better.

| Targets | k = 0.5 | k = 1 | k = 2 |
|---|---|---|---|
| Real, range | 0.82 [0.73, 0.93], median 0.97 | 0.63, median 0.61 | 0.40, median 0.37 |
| Annex B twins, range | 0.43 [0.33, 0.55] | 0.26 | 0.19 |
| Wander twins, range | 0.73 [0.57, 0.88] | 0.55 | 0.39 |

- The plan's rule needed a k with no median loss on Annex B twins and a median gain on real
  tracks. No k qualified on either count. The Annex B clause decided it by construction:
  allowing for wander that is not there can only cost information. The plan promised a check
  that every clause could fire, and I did not make it.
- The loss is in range and course at every k (course 0.61 [0.53, 0.69] on real tracks at
  k = 0.5). It grows with k. In geometric means it is largest where the bound is tightest; by
  medians that does not hold at every k.
- **`ctl-w` lost on the wander twins too.** I first read this as "not only a wrong model of
  wander". The review withdrew that, for two reasons. First, `ctl-w` reports the fitted legs
  and never adds back its estimate of the wander, so it cannot follow wander the truth carries.
  That alone predicts this pattern: worse in course than in range, and worse as k grows.
  Second, its covariance used one median intensity, while the twins carry a stronger bank that
  varies from period to period.
- **The cause is not established.** I also cited the size of the leading wander mode as
  evidence that integrating wander out removes the slow bearing curvature that tells range.
  The review showed that this mode is a constant course offset that the fit absorbs anyway, so
  it shows nothing about range. On a synthetic problem the range information does fall a lot
  under the wander covariance, so the idea is plausible. It was not measured on the periods.
- A second loss sits in the declaration: whitening shrinks the evidence between histories,
  while the declaration's settings were tuned without it. Misses on Annex B twins rise with k.
- `ctl-w` declares fewer manoeuvres on quiet real periods (1.40 a period against 1.93), but it
  also finds fewer of the derived ones (28 of 92 against 37).

## What the wander twin showed

These are `ctl`'s own errors on the same 97 periods:

- real ÷ Annex B twin: 2.49 [2.03, 3.30] in range. That is spec 049's R1 again.
- real ÷ wander twin: 0.70 [0.53, 1.13] in range, 0.46 [0.38, 0.64] in course.
- wander twin ÷ Annex B twin: 3.53 in range.

Adding wander alone more than closes the gap between twin and real. So wander of this size is
enough to account for R1, and more. But the bank's wander is too strong. Already on the twin
check, its upper quartile of 15-minute course range was 17° against 9° for real targets. A bank
whose strength matches real targets would be needed before the wander twin could stand in for
them, and before anyone could say how much of R1 wander explains.

## What this does not show

- That no wander model can help `ctl`. Only one model was tried: wander integrated out of the
  likelihood as a stationary process with one intensity for all periods, reported without its
  estimate of the wander. The obvious next variant, adding the wander's posterior mean to the
  reported track, was not run. Nor were a few wander states in the fit, or an intensity per
  period.
- That a smaller k fails. The grid stopped at 0.5, where the median on real tracks was 0.97 and
  rising towards 1 as k falls. A gain below 0.5 is not ruled out, and nothing points to one.
- Anything on fresh data. This is one set of spent days, 97 periods. The plan's confirming set
  (spec 049's test days) was not run, because the rule chooses on validation days alone and
  stopped there.
- That the soundness check would have worked. The planned check, the true-history reference's
  efficiency on wander twins, reads 7.1 here because the bound does not know the wander. It
  would have needed redefining before registration.

## Step 2 and a confirming read

The owner chose the first option: `ctl-w` with the wander's posterior mean added to its reported
track, on the same spent days. The read-out helped at every k and on every kind of target, and
`ctl-w-k0.25-m` beat `ctl` on real tracks, 1.26 [1.09, 1.39] in range. Its rule still stopped:
on Annex B twins it cost 0.87 in median against a line of 0.95, and on wander twins it did not
help (0.88). Those 97 periods had now chosen the design twice, so before anything was registered
I read the same system on spec 049's spent test days (395 periods, 29 days), under a protocol
written first. This departed from step 2's stop and registered nothing.

It was **not confirmed**. On real tracks `ctl` ÷ `ctl-w-k0.25-m` is 1.06 [0.99, 1.14] in range
(median 1.05; better in 53% of periods, twice as bad in 13%), with course 0.97 and speed 1.01.
On Annex B twins it costs 0.89 [0.80, 1.00] in range and about 30% in course and speed. The
development gain shrank as selection on the 97 periods predicts. The only separated slice is the
loosest third of the bound (1.18 [1.03, 1.33]), a reported reading, not a decided one. Records:
`experiments/20261205-wander-ctlw-dev2/` and `experiments/20261205-wander-ctlw-confirm/`.

## Where this leaves the real-track line

`ctl` stays the standing time-late system. A wander allowance in `ctl` is not shown to help on
real tracks and costs on wander-free targets. What remains is the owner's choice: stop the
real-track line here; or calibrate the bank and register the wander twin as the simulation
stand-in. The fresh AIS days fetched for the test are
committed and unused (`real/ais-052/`: 26 days, 402 validation and 2,897 test periods, vessels
in spec 049's test bucket only), so a later study can still claim them fresh. Record:
`experiments/20261205-wander-ctlw-dev/`, with its review in `review.md`. Slides:
[the companion post](/blog/2026/12/05/course-wander-slides).
