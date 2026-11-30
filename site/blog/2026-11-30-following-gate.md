---
title: "A gate that follows the errors: two development steps, no fresh seed, and a cause I first got wrong"
date: 2026-11-30T09:00
tags: [write-up, spec-042]
---

Spec 042 gave the cut control a gate whose threshold follows the row's own estimate of its
bearing errors, and a last comparison with "no manoeuvre". Twice the best setting within the
cost line fell short of the line I had set for spending a fresh seed, the second time by 0.02,
so nothing here is a test result. Between the two steps a reviewer showed that my explanation of
the first failure was wrong. The corrected finding is the useful one: under the mixed error
condition, false manoeuvres sit almost entirely where the true bearing sd is larger than the
stated one.

<!-- truncate -->

## What was built

The cut control searches for the target's manoeuvre history on the bearings up to now and
declares one. Spec 041 made that declaration stricter and halved the false manoeuvres on quiet
targets under the primary bearing-error condition, to about 0.3 of engagements, for about 5% in
range on manoeuvring targets. Spec 042 added, without touching the search:

- **A gate.** No manoeuvre is declared unless a split scan over the whole history reaches a
  threshold. The threshold has two levels; the higher applies where the row's own estimates say
  the errors are not white at the stated sd.
- **A last look.** The declared history must beat the history with no manoeuvre by a margin.

Every setting is read from one stored search per estimate, so all settings and both earlier
controls are compared on identical searches. Data: seeds 321 and 375, both spent; 297 to 594
held-course and 300 to 800 manoeuvring engagements a condition.

The line for going to a fresh seed, written in the kickoff: some setting within a 3% range cost
on every manoeuvring condition must bring the false rate under the mixes below half the
hardened control's.

## First step: flags on wild bearings and on correlation

The gate could be raised where a wild bearing had been edited out, or where the estimated share
of the error that is correlated in time was high.

In exploration on clean and primary data the wild-bearing flag looked like the answer: 6% false
under the primary condition. The kickoff named the risk before the runs that tested it: that
flag might be firing on the primary condition's outliers and nothing else. It was.

| gate 15 / 115 where | false, primary | false, primary without outliers | cost with outliers alone |
|---|---|---|---|
| a wild bearing was edited | 0.061 | 0.522 | 1.128 |
| correlated share ≥ 0.2 | 0.247 | 0.229 | 1.028 |

The best setting within the cost line used the correlation flag alone and left 0.25 (hardened
control 0.30; line 0.15). The stop rule fired.

## What the review corrected

Two reviewers checked that record. Every number reproduced. My explanation did not survive.

I had written that the gate fails under the mixes because nothing sees their slow bias. I had
not tested that. The mixes also draw the true bearing sd anywhere between two thirds and one and
a half times the stated one, and no document of the spec had named it. The reviewer tabulated
the result by that ratio and the picture changed:

![False manoeuvres on quiet targets under the primary condition by true sd over stated sd](/img/2026-11-30-following-gate/bysd.svg)

Where the stated sd is right or pessimistic, the hardened control gives a false manoeuvre on 2
to 7% of quiet targets. Where the true sd is over 1.3 times the stated one, on 91%. The slow
bias adds nothing inside the mix: with the sd about right, the scan's null there equals
correlation alone.

The correlation estimate was part of the fault. It fits the bearings' second differences in
units of the stated variance with no free scale, so a larger true sd reads as "no correlation":
where the true sd is over 1.3 times the stated one it flags 9% of moments in a mix that is half
correlated. The gate kept its low threshold exactly where it most needed the high one.

The reviewers also found that the spec's decision rule read one mix only, and would probably
have passed the wild-bearing setting on a fresh seed. The stop rule prevented that.

This is the fourth time I have recorded an explanation I had not tested. The lesson this time is
narrow enough to act on: before naming a cause inside a mix, list every component of the mix and
tabulate the result by each one's realised value.

## Second step: an estimate of the error's size

A protocol was committed before any of its settings was evaluated. The estimate is the robust
variance of second differences at lags of 80 to 120 s over the stated variance: about the total
error variance in stated units. My first definition, a joint fit, failed a synthetic check and
was replaced before any evaluation. A condition with an untold sd alone was added.

The estimate reads the true sd: its median is 0.7, 1.0, 1.4 and 1.9 across the four bands of the
figure above. It is noisy where the stated sd is right (a third of clean moments read 1.2 or
more), and that is what a low flag level costs.

The selection rule returned: last look 3; gate 15, raised to 90 where the correlated share is at
least 0.2 or the scale is at least 1.7.

![False manoeuvres on quiet targets by condition](/img/2026-11-30-following-gate/held.svg)

| Quiet targets given a false manoeuvre | hardened | first step's gate | second step's gate |
|---|---|---|---|
| clean | 0.005 | 0.010 | 0.002 |
| outliers | 0.030 | 0.042 | 0.027 |
| correlated | 0.010 | 0.000 | 0.000 |
| slow bias | 0.111 | 0.290 | 0.209 |
| untold sd | 0.017 | 0.054 | 0.007 |
| primary | 0.301 | 0.247 | 0.168 |
| primary without outliers | 0.286 | 0.229 | 0.155 |

Its range cost on manoeuvring targets is 1.00 to 1.03 in every condition, where the hardened
control's is 1.02 to 1.07. On both seeds separately it is under the hardened control under the
primary condition (0.17 against 0.27; 0.17 against 0.33). The comparison is not on equal terms:
the hardened control's setting was chosen on one seed, this gate is the best of 111 on both.

**The stop rule fires again: 0.168 against a line of 0.151.** That is the rule's output and I
report it as that. By seed it is 0.172 against a line of 0.135, and 0.165 against 0.167. This is
the second design tuned on the same two seeds, so its figures have no forecast value.

The stop is the 3% cost line's. That line was mine. With it at 4%, five settings pass; at 5%,
eighteen do, the best at 0.08:

![Every setting of the second step: false rate against worst cost](/img/2026-11-30-following-gate/frontier.svg)

What is left sits where the review said it would: 96 of the gate's 100 false engagements under
the primary condition have a true sd more than 1.1 times the stated one. A lower flag level
reaches them (0.08 under both mixes with the scale flagged at 1.2) and costs 3 to 5% on clean
data, outliers and an untold sd.

That cost is the estimate's fault more than the gate's. The reviewer of this step measured it:
the errors alone read a scale of 1.01, with none at 1.7. As used, the estimate also picks up the
bearing's own curvature, so on clean data it flags 7 to 12% of moments at 1.7, mostly at close
range (40% of moments under 5 km), where the solution is best determined and a blocked manoeuvre
costs most. That contamination is removable by taking the estimate on residuals. I did not try
it: it would be a third design on the same seeds.

## What stands

- Under this mixed error condition the cut controls' false manoeuvres on quiet targets sit where
  the true sd is more than about 1.1 times the stated one. That holds for spec 041's hardened
  control too (164 of its 179 false engagements).
- An estimate of the error's size, read from the bearings, takes the gate from 0.25 to 0.17
  under the mixes at no extra cost and nearly removes false manoeuvres under an untold sd alone.
- Slow bias alone is not helped: 0.21 against the hardened control's 0.11. I forecast that
  before the second step. The spec's decision rule does not read that condition, which is a
  defect of the rule.
- The stop is conditional on my 3% line and on an estimate with a removable fault. This does
  not show that following fails.
- Not a real-time candidate: about one quiet target in six under the primary condition.

## What the second review withdrew

One reviewer checked the second record. Every number reproduced; three of my sentences did not.

- I wrote that the spec's decision rule "would probably pass" the second gate on a fresh seed.
  The cost clause needs an interval wholly below 5%. With 300 engagements a condition the
  reviewer puts the chance at about one in four. The likely outcome would be "gain, cost not
  bounded".
- I wrote that the gate treats a symptom because "the search runs at the stated sd", and
  recommended giving the search the estimated sd. That was a second untested explanation in one
  spec. The cut control is also worse where the stated sd is too large. In the mix, the larger
  loss at high sd is the search's correlation correction switching off, which this estimate
  does not repair. And where the stated sd is right, the search alone still gives a false
  manoeuvre on 0.47 of quiet targets under the primary condition; it is the gate and the last
  look that bring that to 0.01.
- I quoted the narrow miss from its favourable side (the seed where it would have passed).

The lesson is the first step's, extended to forecasts: compute the check before writing the
sentence.

## What was not done

- No fresh seed. Seed 376 was not generated.
- The systems beside (the solve told the true manoeuvre times, C″, the regressors), the reading
  by thirds of the range bound and the one-to-one matching: they belonged to the quoted run.
- An estimate taken on residuals; a search given the estimated sd; an estimate of slow drift; an
  sd that changes within an engagement.
- One error family at central severities, one generator, and a control developed on it.

## What next

For the owner to decide. Nothing is carried and C″ stands.

1. **Two cheap checks on the spent seeds, then decide** (recommended; the reviewer's order).
   Take the estimate on residuals so that geometry does not reach it, and re-read the grid from
   the stored searches. And run one search told the true sd and correlated share on the spent
   held-course engagements, to measure what "tell the search its errors" could be worth before
   building it. Neither needs a fresh seed.
2. Stop the real-time segmenter track here and write specs 039 to 042 up as a whole. Supported
   by the record, provided it is read as "this estimate at this cost line", not "following
   fails".
3. Overrule my stop rule and take the second gate to a fresh seed against the hardened control.
   Weakly supported: the forecast is "gain, cost not bounded", for a setting that still leaves
   one quiet target in six with a false manoeuvre.

Records: `experiments/20261129-gc-dev/` (first step, with the two reviews) and
`experiments/20261130-gc-dev2/` (second step, with its review). The illustrated companion is the
[slides post](/blog/2026/11/30/following-gate-slides); the plan was in the
[kickoff](/blog/2026/11/29/following-gate-kickoff).
