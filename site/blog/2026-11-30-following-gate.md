---
title: "A gate that follows the errors: stopped at development, because the control cannot tell which errors it has"
date: 2026-11-30T09:00
tags: [write-up, spec-042]
---

Spec 042 tried the two things spec 041's review said were untried: a gate on the cut control's
declarations whose threshold follows the row's own estimate of the bearing errors, and a last
comparison with "no manoeuvre". On two spent seeds no setting met the line I had set for going
to a fresh seed, so the study stops at development and no fresh seed was used. The reason is
specific and, I think, more useful than a pass would have been: a gate told which error
condition it is in would work; the estimates the control has do not tell it.

<!-- truncate -->

:::caution Under correction (2026-11-30)

Two reviewers have checked this draft. Its numbers reproduce. Its explanation of why the gate
fails under the two mixes is wrong: it is the untold bearing sd in those mixes, not their slow
bias. A second development step with an estimate of the error's size is in progress, and this
post will be rewritten when it is read. The corrected record is
`experiments/20261129-gc-dev/README.md`.

:::

## What was built

The cut control searches for the target's manoeuvre history on the bearings up to now and
declares one. Spec 041 made that declaration stricter and halved the false manoeuvres on quiet
targets under the primary bearing-error condition, to 0.32 of engagements, for about 5% in
range on manoeuvring targets.

Spec 042 added, without touching the search:

- **A gate.** No manoeuvre is declared unless a split scan over the whole history reaches a
  threshold. The threshold has two levels; the higher applies where the row's own estimates say
  the errors are not white: a wild bearing was edited out, or the estimated share of the error
  that is correlated in time is high.
- **A last look.** The declared history must beat the history with no manoeuvre by a margin.
  The declaration's walk compares each history only with the next, and can stop before that
  comparison is ever made.

Every setting is read from one stored search per estimate, so all 216 settings and both earlier
controls are compared on identical searches.

## What I had seen, and what I added before looking further

In exploration on clean and primary data, a gate at 15, raised to 115 wherever a wild bearing
had been edited, left 4% of quiet targets with a false manoeuvre under the primary condition for
a cost of 1 to 4%. That looked like the answer.

It could not be trusted, and the kickoff said why before the runs that would test it were read:
the flags see outliers and minute-scale correlation, the primary condition contains a slow bias
they cannot see, and so a gate that works there may be keying on that condition's outliers. I
added four conditions: each error kind alone, and the primary mix without its outliers. The
selection rule required a cost within 3% on every manoeuvring condition and took the worse of
the two mixes. The stop rule: no fresh seed unless some setting brings that rate under half the
hardened control's.

## What the development data said

Seeds 321 and 375, both spent: 300 to 800 manoeuvring and 297 to 594 held-course engagements a
condition.

**The stop rule fires.** Seventeen settings stay within the cost line. The best is a gate at 15,
raised to 115 where the correlated share is at least 0.2:

| Quiet targets given a false manoeuvre | cut control | hardened | selected gate |
|---|---|---|---|
| clean | 0.187 | 0.005 | 0.010 |
| outliers | 0.214 | 0.030 | 0.042 |
| correlated | 0.301 | 0.010 | 0.000 |
| slow bias | 0.542 | 0.111 | 0.290 |
| primary | 0.608 | 0.301 | 0.247 |
| primary without outliers | 0.630 | 0.286 | 0.229 |

Its cost is 2 to 3% in every condition, where the hardened control's is 2 to 7%. It is a little
better than the hardened control under the two mixes and 18 points worse under slow bias alone.
The line was 0.15.

**The wild-bearing flag was keying on outliers.**

| gate 15 / 115 where | false, primary | false, primary without outliers | cost with outliers alone |
|---|---|---|---|
| a wild bearing was edited | 0.061 | 0.522 | 1.128 |
| correlated share ≥ 0.2 | 0.247 | 0.229 | 1.028 |

Once wild bearings are edited out they leave the scan's null where clean data has it (95th
percentile 12 against 10). Raising the threshold there buys nothing and costs 13% on manoeuvring
targets. Take the outliers out of the mix and the flag stops firing while the errors that
matter are still there.

**The correlation flag works for correlation and is noisy.** With correlated errors alone the
gate leaves no false manoeuvre for 2%. But the estimate also reads "correlated" on 22% of clean
moments, which is where most of the clean-data cost comes from, and misses 22% of primary ones.

**Nothing the control estimates sees the slow bias.** A drift of 0.5° with a 30-minute
correlation time lifts the scan's null to 34 on its own and leaves no trace at lags up to a
minute. I tried normalising the statistic three ways before settling on flags; none separated a
slow drift from a manoeuvre without losing the manoeuvres.

## What following would be worth

The same data say what a gate could do if it were told the condition. One threshold, chosen per
condition:

| | threshold | false | cost |
|---|---|---|---|
| clean | 15 | 0.010 | 1.003 |
| outliers | 25 | 0.020 | 1.026 |
| correlated | 90 | 0.000 | 1.004 |
| slow bias | 60 | 0.013 | 1.041 |
| primary | 115 | 0.034 | 1.025 |
| primary without outliers | 115 | 0.024 | 1.019 |

Every condition at about 3% false or under, for about 4% or less. A high threshold is cheap where the errors
are large and dear where they are not (11 to 15% on clean data and with outliers alone), which is
why one threshold for everything fails. So the gate is not the limit. Telling the conditions
apart from 5 to 20 minutes of bearings is. These thresholds were picked on the data they are
scored on, so the table is an upper reference and not a forecast.

## What the grid does offer

Descriptions of the grid, chosen after looking; none is a result.

- A setting no worse than the hardened control in any condition and better under the mixes
  (0.22 and 0.21 against 0.30 and 0.29), at 2 to 5% against 2 to 7%: last look 3 with a gate at
  25, raised to 115 on the correlation flag.
- The last look alone reaches roughly the hardened control's false rates on clean data, outliers
  and correlation for 1% instead of 3 to 6%, without assuming that half of targets never
  manoeuvre. It is a few points behind under slow bias and the mixes.
- A plain trade: a gate at 115 everywhere leaves 3% under the primary condition and nothing
  under slow bias, and costs 11% on clean data.

## Review

Two reviewers are checking the record (reproduction, and method). Their findings will be added
here and in `experiments/20261129-gc-dev/review.md`.

## What was not done

- No fresh seed, so nothing here is a test result. The selected setting is the best of 216 on
  these engagements and its figures are optimistic; the stop rule's verdict runs against that
  optimism.
- Slow bias and the no-outlier mix rest on one seed.
- No estimate of slow drift was built, no correlation estimate with fewer false flags, and no
  continuous threshold.
- One error family at central severities, one generator, and a control developed on it.
- The cost of an estimate is unchanged at about 20 seconds.

## What next

For the owner to decide. Nothing is carried and C″ stands.

1. Stop the real-time segmenter track here and write specs 039 to 042 up as a whole
   (recommended). The cut control with a stricter declaration is the best real-time segmenter
   measured, its faults are known, and what would fix the main one is now named: knowing the
   error condition.
2. Give the control the condition from outside. On a real sensor the error budget is a
   calibration fact, not something to estimate in twenty minutes. A study of the gate with a
   declared error budget, including a wrong one, would say what that is worth.
3. Take the grid's best trade points to a fresh seed as an operating table.

Record: `experiments/20261129-gc-dev/`. The illustrated companion is the
[slides post](/blog/2026/11/30/following-gate-slides); the plan was in the
[kickoff](/blog/2026/11/29/following-gate-kickoff).
