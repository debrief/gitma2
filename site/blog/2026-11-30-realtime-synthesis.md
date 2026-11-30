---
title: "The real-time segmenter track as a whole: a better control than C″, and what keeps it from being a candidate"
date: 2026-11-30T18:00
tags: [write-up, spec-043]
---

Specs 039 to 042 asked whether a classical system could replace C″, our standing real-time
segmenter, by estimating the target's manoeuvre history from the bearings so far. The answer the
four studies support: the cut control, and its hardened form, are better than C″ in range on every
seed scored and close much of the gap to a solve told the true manoeuvre times. None of them is a
candidate, because under the primary bearing errors they still declare manoeuvres on quiet
targets, mostly where the true bearing error is larger than the stated one. C″ stands. This post
is the account; every figure in it comes from
`experiments/20261130-rt-synthesis/tables.md`, generated from the committed records.

<!-- truncate -->

## How to read the figures

- **Test**: registered on a fresh seed and scored once: seed 373 (spec 039), 374 (spec 040), 375
  (spec 041). 500 manoeuvring engagements a seed; on quiet (held-course) targets, 149 a condition
  on seed 374 and 297 on seed 375.
- **Post hoc**: computed after a panel on a seed already spent.
- **Development**: spec 042, both seeds spent and the settings chosen on them. Not a result.
- **T0** is the robust solve told the true manoeuvre times: an oracle, not a bound. Ratios are
  geometric means over engagements of the per-engagement median error; above 1 is worse than T0.
- **Primary** is the mixed bearing-error condition: correlated error, a slow bias, an untold
  sd up to 1.5 times the stated one, and 2% outliers.

## What stands

- **C″** for real-time estimates. On clean bearings it rarely invents a manoeuvre (0.3% of quiet
  targets on seed 375), but it is 1.65 to 1.72 times T0 in range on manoeuvring targets, and under
  the primary errors it invents a manoeuvre on 94 to 95% of quiet targets.
- **The hardened cut control** (`cut-hard`, spec 041) as the preferred cut control: a control,
  not a candidate. It is 1.18 times T0 in range on clean data and 1.39 under the primary errors
  (seed 375). It invents a manoeuvre on 0.3% of quiet targets with clean bearings and 32% under
  the primary errors. An estimate costs about 13 to 22 seconds on shared runners.
- **C** stays frozen.

![Each system's range error over the solve told the true manoeuvre times, by seed](/img/2026-11-30-realtime-synthesis/vs-t0.svg)

## What each study decided

**Spec 039 (seed 373): the cut control.** The time-late search run on the bearings so far and read
at the last moment. C″-robust ÷ cut control in range: 1.19 to 1.42 on all six split and
condition pairs. Against the fine-tuned regressors it is not separated on clean data (1.083
[0.987, 1.180]), and the regressor is better under the primary errors (1.487 [1.371, 1.616]). Its
panel narrowed this: "level with the regressor" is a win where the bound is tight against a loss
where it is loose; the gain over C″ is C″'s failures being repaired; under the primary errors
about half of it is wild-bearing editing.

**Spec 040 (seed 374): where C″'s gap lies.** C″-robust is 1.71 times T0 clean and 1.98 under the
primary errors.

- On clean data most of the gap is misses: T0 without the changes C″ missed is 1.53 (post hoc).
- Under the primary errors much of it is false transitions: C″ invents a manoeuvre on 94% of quiet
  targets, the cut control on 62%.
- The five hypotheses, by the rules' own outputs:
  - H1, that C″'s misses are mostly undetectable: undecided (0.627 [0.581, 0.670]).
  - H2, on split-scan thresholds: holds. The scan's null is 10 clean and 113 primary, at the 95th
    percentile on edited bearings.
  - H3, that the solve is very sensitive to timing: revised. A minute costs 8%, two minutes 35 to
    50%.
  - H4, that limits on speed and range help: not tested by the quoted run, because of my sign
    error. Corrected, post hoc: 1.02 and 0.98.
  - H5, that weak changes can be left out: rejected on this seed (1.206 [1.151, 1.266]).

**Spec 041 (seed 375): the hardened cut control.** A stricter declaration. By the registered
rule, hardened preferred:

- False manoeuvres on quiet targets under the primary errors fell from 0.623 to 0.320, paired
  −0.303 [−0.350, −0.249].
- Its range cost on manoeuvring targets was 1.049 [1.023, 1.079] clean and 1.064 [1.031, 1.099]
  primary.

The panel narrowed "accuracy kept" to "a cost above 5% is not shown": the cost is real and about
5%, though most engagements are unchanged (76% clean, 56% primary). On quiet targets the hardened
control's estimates are also better (0.87 in range, 0.69 in course under the primary errors).

**Spec 042 (development only): a gate that follows the estimated errors.** Two steps on spent seeds
both stopped short of the line set for spending a fresh seed: half the hardened control's false
rate under the mixes, 0.151, within a 3% cost. Step 1 reached 0.247 and step 2 reached 0.168.
Seed 376 was not generated. The reviews moved the account:

- Under the primary errors the remaining false manoeuvres sit where the true bearing sd is larger
  than the stated one. The hardened control gives a false manoeuvre on 0.07 of quiet targets where
  the true sd is 0.9 to 1.1 times the stated one, and on 0.91 where it is over 1.3 times.
- An estimate of the error's size helped, but not enough. Its own flaw is removable and was not
  removed.

![False manoeuvres on quiet targets: registered figures and development figures apart](/img/2026-11-30-realtime-synthesis/quiet.svg)

## What the track supports, in one paragraph

Within this simulator and its error family, a classical system that searches for the manoeuvre
history and declares it strictly is better than C″ in range on manoeuvring targets by 1.4 to 1.5
on seed 375. Under the primary errors it is behind the fine-tuned regressor in range, by 1.48 to
1.50 for the hardened control. On quiet targets its false-manoeuvre rate is driven by how far the
true bearing error exceeds the stated one. No setting tried brought that rate under the primary
errors below about one in six without either a cost on clean data or a loss under slow bias.
Learning was not tested on this track.

## What was withdrawn or narrowed

Each withdrawal is the panel's or reviewer's, not mine.

- **Spec 039:**
  - "Level with the regressor": a win where the bound is tight cancelling a loss where it is loose.
  - "Prior or bearings" was left open: the cut control behaves as a told-truth solve about 10%
    worse.
- **Spec 040:**
  - H4's first outcome came from a Jacobian sign error, which I had recorded as "a stiff penalty
    traps the solve".
  - "The gap mostly sits in detectable misses", "a detector that declares only what it can prove
    sits at 1.2" and "false alarms need an error model" were all withdrawn.
- **Spec 041:**
  - "Accuracy kept" became "a cost above 5% is not shown".
  - "Gives up weak changes" was withdrawn: the unhardened control found them only at the
    matching's chance rate.
- **Spec 042, three of my explanations or forecasts that I had not computed:**
  - "Nothing sees the slow bias": the cause was the untold sd.
  - "Would probably pass on a fresh seed": the cost clause passes about one time in four at the
    planned size.
  - "The search runs at the stated sd, so give it the estimate": untested. Where the stated sd is
    right, the search alone still gives 0.47 false.
- **Two figures in my project notes that the records do not match:**
  - The hardened control ÷ regressor under the primary errors is 1.482 in the test run's
    decomposition and 1.496 in the supplement. My notes said 1.48 without saying which.
  - Spec 040's quiet-target rates are on 149 engagements a condition, not the 299 I wrote; 299 is
    the scan null's count.

## What was never tested

- A search given the estimated bearing sd, or told the true sd and correlated share (the oracle
  that would size this).
- An error-size estimate taken on residuals, free of the bearing's own curvature.
- An estimate of slow drift.
- The joined-leg splitter (spec 040's E4).
- The cost of an estimate on one machine, with its cheaper variants characterised: the warm start
  changed sign between seeds.
- Bearings lost in ownship's turns, a bearing sd that changes within an engagement, other error
  families and severities.
- A learned component inside the cut control.

## What would justify reopening

- **Real data or a measured error budget.** On a real sensor the bearing sd is a calibration
  fact, and this track's main failure is an untold sd.
- **A requirement that puts a number on false manoeuvres** (for example, at most 5% of quiet
  targets under stated conditions), so a candidate can be judged against it.
- **The cheap oracle above:** if a search told the true sd and correlated share falls far below
  0.47 false on quiet targets, giving the search an estimate is worth a spec.
- **A latency budget** that allows about 15 to 20 seconds an estimate, or a cheaper search that
  is characterised.

## What next

The real-time segmenter track is closed unless the owner reopens it. C″ stands, `cut-hard` is the
preferred cut control, and C stays frozen. Two reviewers will read this account against the
records before it is merged; their findings will be added in
`experiments/20261130-rt-synthesis/review.md`. The illustrated companion is the
[slides post](/blog/2026/11/30/realtime-synthesis-slides).
