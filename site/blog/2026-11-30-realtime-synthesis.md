---
title: "The real-time segmenter track as a whole: a better control than C″, and what keeps it from being a candidate"
date: 2026-11-30T18:00
tags: [write-up, spec-043]
---

Specs 039 to 042 built a classical real-time system, the cut control, to stand beside C″, our
standing real-time segmenter, and tested it. The cut control searches for the target's manoeuvre
history on the bearings so far and declares one. It and its hardened form are better than C″ with
the robust solve in range on the three registered seeds. That lead is mostly C″'s failures
repaired, and under the primary bearing errors about half of it is wild-bearing editing. The fine-tuned
regressor is ahead of it in range on clean data and further ahead under the primary errors. It is
not a candidate to replace C″. Under the primary errors it still declares a manoeuvre on a third
of targets that never manoeuvred, and an estimate takes about 13 seconds or more. Development data
on spent seeds place most of those false manoeuvres where the true bearing error is larger than
the stated one. C″ stands.

Every figure here comes from `experiments/20261130-rt-synthesis/tables.md`, generated from the
committed records by `scripts/research/rt_synthesis.py`, unless the text names another record.

<!-- truncate -->

## How to read the figures

- **Test**: registered on a fresh seed and scored once.
  - Seeds 373 (spec 039), 374 (spec 040) and 375 (spec 041).
  - 500 manoeuvring engagements a seed.
  - On quiet (held-course) targets, 149 engagements a condition on seed 374 and 297 on seed 375.
- **Post hoc**: computed after a panel on a seed already spent.
- **Development**: spec 042, on spent seeds 321 and 375 (297 to 594 engagements a condition), with
  the settings chosen on them. Not results.
- **T0** is the robust solve told the true manoeuvre times. It is an oracle, not a bound.
- **Ratios** are geometric means over engagements of the ratio of per-engagement median errors;
  above 1 is worse than the comparator. Seed 373's ratios over T0 are a quotient of two such
  means, with no interval.
- **C″** on manoeuvring targets means C″ with the robust final solve (C″-robust). On quiet targets
  it means C″ as it stands.
- **Primary** is the mixed bearing-error condition: correlated error, a slow bias, a true sd drawn
  between 1/1.5 and 1.5 times the stated one, and 2% outliers.

## What stands

**C″** for real-time estimates.
- On manoeuvring targets, C″-robust is 1.65 to 1.72 times T0 in range on clean data and 1.89 to
  2.07 under the primary errors (seeds 373 to 375).
- On quiet targets C″ invents a manoeuvre on 0.3 to 0.7% with clean bearings and on 94% (seed 374)
  and 95% (seed 375) under the primary errors.

**The hardened cut control** (`cut-hard`, spec 041) as the preferred cut control: a control, not
a candidate.
- Gains, seed 375, test:
  - 1.18 times T0 in range on clean data and 1.39 under the primary errors.
  - C″-robust ÷ `cut-hard`: 1.464 [1.354, 1.588] clean, 1.496 [1.372, 1.634] primary.
  - On quiet targets it invents a manoeuvre on 0.3% with clean bearings, 2% with outliers, 3%
    with correlated errors and 32% under the primary errors.
- Known faults:
  - **Against the fine-tuned regressor** (seed 375, scored beside): `cut-hard` ÷ regressor is
    1.142 [1.054, 1.240] in range on clean data and 1.482 [1.368, 1.605] under the primary errors.
  - **Against the unhardened cut control:** about 5% in range (1.049 and 1.064) and 8% in course
    on clean data. The cost is a tail: about one engagement in 25 is twice as bad. Its setting was
    chosen at the edge of a 5% line, and the spent seed's post-hoc grid re-reads it at 1.061.
  - **Its quiet probability of 0.5** says half of targets never manoeuvre: knowledge of this
    evaluation's design, not of Annex B.
  - **Two thirds of its remaining false moments** under the primary errors carry two or more
    manoeuvres, from a greedy walk down the history.
  - **Under slow bias alone** it gives a false manoeuvre on 11% of quiet targets (development).
  - **Its lead over C″-robust depends on the seed and the conditions:**
    - 1.27 and 1.29 in spec 041's check on spent seed 374, against 1.46 and 1.50 on test seed
      375.
    - Under the primary errors about half of it is wild-bearing editing: C with edited bearings ÷
      `cut-hard` is 1.218 [1.115, 1.325], post hoc.
    - It is 1.1 to 1.2 where C″'s own segmentation holds.
  - **Cost of an estimate:** about 13 seconds was measured for the unhardened cut control in spec
    039's development and 14 to 22 seconds in spec 042's. No test run measured it.
  - **It was built on this generator family,** and no scored split lies outside its prior.

**C** stays frozen.

![Each system's range error over the solve told the true manoeuvre times, by seed](/img/2026-11-30-realtime-synthesis/vs-t0.svg)

## What each study decided

### Spec 039 (seed 373, test): the cut control

The time-late search run on the bearings so far and read at the last moment.

- C″-robust ÷ cut control in range is 1.19 to 1.42 on all six split and condition pairs.
- Against the fine-tuned regressors:
  - not separated on clean data, 1.083 [0.987, 1.180];
  - the regressor better under the primary errors, 1.487 [1.371, 1.616].

The study's question was whether the regressor's gain is prior knowledge or reading the bearings.
That question is still open: the panel found the cut control behaves like a told-truth solve about
10% worse and does not reproduce the regressor's advantage where the bound is loose. Its panel
also narrowed the result:
- "level with the regressor" is a win where the bound is tight cancelling a loss where it is
  loose;
- the gain over C″ is C″'s failures being repaired;
- under the primary errors about half of it is wild-bearing editing.

### Spec 040 (seed 374, test): where C″'s gap lies

C″-robust is 1.71 times T0 in range on clean data and 1.98 under the primary errors.

- **On clean data most of the gap is misses.** T0 without the changes C″ missed is at 1.53 (post
  hoc).
- **Under the primary errors misses explain under half of the gap** (T0 without C″'s misses is at
  1.34; post hoc). The rest was not decomposed.
  - C″ is at 1.9 even where it found every change.
  - On quiet targets, a separate population, it invents a manoeuvre on 94%.
- **The five hypotheses** (rule outputs from `rules.json`; "holds" and "revised" are the README's
  judgements):
  - **H1**, that C″'s misses are mostly undetectable: undecided. The share of misses under the
    threshold is 0.627 [0.581, 0.670].
  - **H2**, a threshold safe on edited bearings: achievable (judged "holds"). The split scan's
    95th percentile on quiet targets is 10 clean and 113 primary.
  - **H3**, sensitivity to timing (judged "revised"):
    - a minute costs 8% on clean data and 4% under the primary errors;
    - two minutes costs 35 to 50% on clean data and 14 to 20% primary;
    - four minutes late costs 2.3 times and 1.55 times.
  - **H4**, that limits on speed and range help: not tested by the quoted run, because of a sign
    error of mine. Corrected, post hoc:
    - hard limits: 1.033 [1.006, 1.063] clean, 0.970 [0.939, 1.008] primary;
    - soft limits, the variant the rule read: 1.017 and 0.981. No gain either way.
  - **H5**, that weak changes can be left out: rejected on this seed, 1.206 [1.151, 1.266].

### Spec 041 (seed 375, test): the hardened cut control

A stricter declaration. By the registered rule, hardened preferred.

- False manoeuvres on quiet targets under the primary errors fell from 0.623 to 0.320, paired
  −0.303 [−0.350, −0.249].
- The range cost on manoeuvring targets was 1.049 [1.023, 1.079] clean and 1.064 [1.031, 1.099]
  primary.

The panel narrowed "accuracy kept" to "a cost above 5% is not shown". Post hoc:
- 76% of engagements are unchanged on clean data and 56% under the primary errors;
- on quiet targets the hardened control's own estimates are better: range 0.870 and course 0.691
  under the primary errors.

### Spec 042 (development only): a gate that follows the estimated errors

Two development steps on spent seeds both stopped short of the line set for spending a fresh
seed: half the hardened control's false rate under the mixes, 0.151, within a 3% range cost on
every manoeuvring condition. Step 1 reached 0.247 and step 2 reached 0.168. Seed 376 was not
generated.

The stop depends on that 3% line and on the error-size estimate used. With a 4% line, 5 of 30
settings pass the stop; with 5%, 18 of 61 pass, the best at 0.079. The estimate has a removable
flaw that was not removed: it reads the bearing's own curvature. These figures come from the step
2 review (`experiments/20261130-gc-dev2/review.md`). So the record does not show that following
the errors fails. It shows that this estimate, at this cost line, was not enough. Step 2's gate
is also worse than the hardened control under slow bias alone: 0.209 against 0.111.

The reviews found where the remaining false manoeuvres sit (quiet targets, primary errors, seeds
321 and 375 pooled, by the true sd over the stated one):

| true ÷ stated sd | engagements | cut control | hardened | step 2 gate |
|---|---|---|---|---|
| under 0.9 | 194 | 0.304 | 0.021 | 0.010 |
| 0.9 to 1.1 | 167 | 0.467 | 0.066 | 0.012 |
| 1.1 to 1.3 | 143 | 0.944 | 0.573 | 0.378 |
| over 1.3 | 90 | 0.989 | 0.911 | 0.467 |

This says where, not why. Its reviewer recorded three things against a simple "untold sd" story:
- above 1.3 times the stated sd the correlation estimate reads "uncorrelated" on 91% of moments,
  a larger loss than the untold factor;
- the cut control is also worse where the stated sd is too large;
- where the stated sd is right, the cut control alone still gives 0.467 and the hardened control
  0.066.

![False manoeuvres on quiet targets: registered figures and development figures apart](/img/2026-11-30-realtime-synthesis/quiet.svg)

## What the track supports, in one paragraph

Within this simulator and its error family, the hardened cut control beats C″-robust in range on
manoeuvring targets: by 1.46 and 1.50 on test seed 375 (1.27 and 1.29 in the check on spent
seed 374). That is mostly by repairing C″'s failures, and under the primary errors about half
of it is wild-bearing editing. The fine-tuned regressor is ahead of it in range on clean data
(1.14) and under the primary errors (1.48). On quiet targets under the primary errors its false
manoeuvres sit mostly where the true bearing error exceeds the stated one (development data). No
setting tried in development brought the rate under the mixes below 0.15 within a 3% cost on every
condition; at a 5% cost several reached about 0.08. None of them helped under slow bias alone.
Nothing was trained on this track. The question spec 039 asked of the regressor, whether its gain
is prior knowledge or reading the bearings, is still open.

## What was withdrawn or narrowed

Panels' and reviewers' corrections:

- **Spec 039:**
  - "Level with the regressor" became a win where the bound is tight cancelling a loss where it
    is loose.
  - "Prior or bearings" was left open.
  - Forecasts written the same day from a development run were found to be restatements.
- **Spec 040:**
  - H4's first outcome came from a Jacobian sign error of mine, which I had recorded as "a stiff
    penalty traps the solve".
  - Withdrawn: "the gap mostly sits in detectable misses", "a detector that declares only what it
    can prove sits at 1.2", "false alarms need an error model", and "leaning yes" on H1.
- **Spec 041:**
  - "Accuracy kept" became "a cost above 5% is not shown".
  - "Gives up weak changes" was withdrawn: the unhardened control found them only at the
    matching's chance rate.
  - The forecast that the hardened control would beat C″-robust by 1.2 to 1.35 was wrong (1.46
    and 1.50).
  - The warm start's lead changed sign between seeds.
- **Spec 042:**
  - Step 1's wild-bearing flag looked like the answer in exploration. It was keyed to the mix's
    outliers.
  - Three of my explanations or forecasts were not computed when written:
    - "nothing sees the slow bias": the result sits where the sd is untold;
    - "would probably pass on a fresh seed": the cost clause passes about one time in four at the
      planned size;
    - "the search runs at the stated sd, so give it the estimate": untested.
  - The narrow miss was first quoted from its favourable seed.

My own notes, corrected while writing this:
- The hardened control ÷ regressor under the primary errors is 1.482 on all rows, 1.475 on
  common rows (spec 041 README) and 1.496 in the supplement. My notes said 1.48 without saying
  which.
- Spec 040's quiet-target rates are on 149 engagements a condition, not the 299 I wrote; 299 is
  the scan null's count.

## What was never tested

- **The search and the error model:**
  - a search given the estimated bearing sd, or told the true sd and correlated share (the oracle
    that would size this);
  - an error-size estimate taken on residuals;
  - an estimate of slow drift;
  - a split scan whose power on short windows is measured;
  - editing and the effective sd switched one at a time;
  - slow bias inside spec 042's decision rule.
- **The comparisons:**
  - spec 039's three separating controls: the cut control's history handed to the chord layer,
    C″'s transitions refitted with arcs, and a flat-prior cut search;
  - C″'s transitions with the true times substituted;
  - one-at-a-time omission of weak changes;
  - a split outside the cut control's prior.
- **Other systems:** the joined-leg splitter as a registered study (spec 036 has anecdotal
  readings in the demonstrator), and a learned component inside the cut control.
- **What spec 042 did not reach:** its readings by thirds of the bound, the systems beside, and
  the one-to-one matching.
- **The operating picture:** the cost of an estimate in a test run, with its cheaper variants
  characterised; bearings lost in ownship's turns; a bearing sd that changes within an engagement;
  other error families and severities.

## What would justify reopening

- **A measured error budget or real data.** It would remove one unknown, though not all: where
  the stated sd is right, the hardened control still gives 7% false under the primary errors, and
  slow bias alone gives 11%.
- **A requirement that puts a number on false manoeuvres and on latency**, so a candidate can be
  judged against it.
- **The cheap oracle above.** If a search told the true sd and correlated share falls far below
  0.47 false on quiet targets, giving the search an estimate is worth a spec.
- **A cheaper search, characterised,** if a latency budget rules out 13 seconds or more an
  estimate.

## What next

The real-time segmenter track is closed unless the owner reopens it. C″ stands, `cut-hard` is the
preferred cut control, and C stays frozen. Two reviewers read a first draft of this account
against the records; their findings are taken in above and listed in
`experiments/20261130-rt-synthesis/review.md`. The illustrated companion is the
[slides post](/blog/2026/11/30/realtime-synthesis-slides).
