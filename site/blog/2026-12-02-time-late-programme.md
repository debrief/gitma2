---
title: "The time-late programme as a whole: four ways to improve the control, and why it stands unchanged"
date: 2026-12-02T15:00
tags: [write-up, spec-048]
---

On 2026-11-30 the owner set a four-step programme to improve `ctl`, the standing time-late system:
(a) repair its evidence, (b) make it robust to bearing errors its model does not hold, (c) give it
an uncertainty an operator could be shown, and (d) add an ambiguity report and ownship advice.
Research note 16 ran beside it, with two development studies. **After all four steps, `ctl` stands
exactly as it was, and nothing new is fit to show an operator.** One step was registered and
scored on a fresh seed: (c), which passed its rule for course and the history probability, but
whose intervals have the wrong shape and whose probability fails the spec's own criterion. The
other three, and both note-16 studies, stopped at development on spent seeds. They point to one
place. Where `ctl` is wrong, it is limited by what the bearings and the manoeuvre prior can
separate, and by the ownship's geometry. Its search, its bearing likelihood and how it reports
itself are not the limits.

Every figure here comes from `experiments/20261202-tl-programme/tables.md`, generated from the
committed records by `scripts/research/tl_programme_synthesis.py`, unless the text names another
record.

<!-- truncate -->

## How to read the figures

- **Test**: registered on a fresh seed and scored once. Only step (c) is a test result.
- **Development**: spent seed 341 (spec 016's test seed), 42 to 48 periods a split. Settings were
  chosen on it or on spent seed 340. A development run rules out large effects, not small ones;
  most of its intervals span a factor of 1.5.
- Ratios are standing ÷ challenger in range error: above 1, the challenger is better. Each is a
  geometric mean of per-period ratios with a period bootstrap. The median per-period ratio is
  1.00 for almost every comparison in steps (a) and (b), so whatever moves the mean is carried by
  a minority of periods.

## What stands

- **`ctl`** (spec 016, adopted 2026-11-14): wild bearings edited, an effective sd where the
  correlated share is at least 0.2, the evidence search under Annex B's and a broadened prior,
  declared at evidence margin 1 with a quiet probability of 0.01. Its known faults are unchanged:
  - it misses about three manoeuvres for every one it invents;
  - under the shifted prior it is 1.7 to 2.1 times the true-history reference;
  - on held course it invents a manoeuvre in 0.15 of these development periods (spec 016's test:
    0.08);
  - under all four bearing errors together nothing tried gets its false rate under 0.19.
- **No uncertainty is shown.** Spec 046's statement passed its registered rule for course, but
  it is not calibrated in shape (see below).
- **No advice is given.**

## What each step found

### (a) Repairing the evidence (spec 044, development)

The prior's evidence was integrated properly ("quad") and five smaller errors were fixed, each
behind its own switch. With the declaration left at margin 1, the repaired control declares
*worse*:

- on held course it invents more manoeuvres (0.146 → 0.208, 7 → 10 of 48);
- it is shown worse in course on held course (0.64 [0.42, 0.90]) and with wild bearings
  (0.58 [0.34, 0.85]);
- it leans better in range on Annex B and busier targets (1.11, 1.18), not separated.

Version 3's errors had been acting as a penalty on invented manoeuvres, and the declaration was
tuned on top of them. The repair is not wrong, but it cannot be judged without re-tuning the
declaration at a matched false rate, and that was not done.

### (b) Bearing-error likelihoods inside `ctl` (spec 045, development)

Each variant was tuned on spent seed 340 and read on seed 341 at its own declaration. The plan's
rule chose none:

- **Whitening** (a first-order correlated error) is `ctl` wherever `ctl` widens its sd.
  Correlated split: 0.94 [0.70, 1.22]. Pooled gain under mismatch: 0.998, against the 1.05 the
  rule asked for.
- **Huber** is no better than editing wild bearings: 1.16 [0.96, 1.42] with 2% outliers. It
  costs on clean Annex B data (0.86 [0.73, 1.01]).
- **A slow bias term** harms: 0.56 [0.40, 0.76] on held course. A period-long bias looks
  almost like the geometry that carries range.

Beside it, the model trained in spec 016 was tried as a third start of the search. Adding it
found histories with more evidence in 2 to 5 periods of 48, and they were not more accurate
(Annex B 0.96 [0.91, 0.99], slightly worse). Alone it was about as accurate and 2 to 5 times
faster. The owner held the GPU spending.

### (c) A showable uncertainty (spec 046, test, seed 381)

Each row was stated with an sd and a 90% interval, and each period with a recalibrated
probability that the declared history is right. By the registered rule:

- **course: shown.** Coverage 0.911 [0.891, 0.930], on the 85% of rows where course was
  determined;
- **history probability: shown;**
- **range and speed: not shown.** Both over-covered, with upper limits 0.953.

The panel narrowed this:

- **Wrong shape.** The intervals are too wide on typical rows and short in the tail. Median
  normalised squared error was 0.20 / 0.10 / 0.19, against 0.45 for a calibrated statement.
- **Nothing from the candidates.** The candidates' spread added nothing over a scaled Laplace
  sd.
- **The probability.** It fails the spec's own ±0.05 criterion (+0.061 [0.016, 0.101]). It is
  flat across manoeuvre counts, while the rate right falls from 0.79 with one manoeuvre to 0.55
  with three or more.
- **Other splits.** Under the shifted prior coverage was 0.85 to 0.87, and the probability was
  0.26 too high.

### (d) Ambiguity report and ownship advice (spec 047, development)

**The ambiguity report.** It was read on spec 046's own records, with lines chosen on seed 340.
The "ambiguous" flag does pick out periods where the declared history is often wrong: on seed
381's 400 periods it is right in 0.46 of flagged periods against 0.80 of unflagged ones. But at
the same share flagged, the evidence gap alone does about as well (within 0.03 on the three runs
after the one the lines were chosen on), and spec 046's probability does as well or better on
every run. The alternatives also do not bracket the truth: on flagged periods
the truth lies inside them on 0.31 to 0.37 of rows.

**The ownship advice.** Each leg in a menu was scored by Box and Hill's discrimination between
the candidates, plus the declared track's range ghosts. Every policy was then simulated with the
same bearing noise, and `ctl` was run again after it. The advice beat no control on any split.
On Annex B, range error at the end of the 20-minute leg was 0.083 for the advice, 0.034 for
holding course and 0.037 for lead-lag. Two failures stand out:

- **It turns the wrong way.** The score always prefers the largest turn, and it picked
  lead-lag's side in 5% of periods. At the advice's own turn size, lead-lag's side was better
  (0.69 [0.55, 0.84]).
- **Turning costs the declaration.** After the advised turn, `ctl` declared the right history in
  0.64 of periods; holding course, 0.81.

The second point fits note 16's ghosts, which manoeuvre at every ownship turn. But note 16's own
audit found invented manoeuvres at ownship turns only barely above chance on Annex B (0.24 against
0.18). The cause is untested.

### Beside the programme: research note 16 (development)

- **Ghosts (option A).** They exist in the arc model, and Annex B's prior prices them out at
  about 22 nats per extra manoeuvre. They are a small share of `ctl`'s errors. The number of
  ownship turns in a period decides range: median log-range error 0.55 with none, 0.17 with one,
  0.035 with two (`experiments/20261201-ghost-dev/`).
- **A null-calibrated declaration (option B)** sits on the same trade-off of invented against
  missed manoeuvres as `ctl`'s evidence margin. A margin near 3 holds the owner's 5% false rate
  on quiet targets under clean, untold-sd and correlated errors, at 3 to 5 more misses in 187.
  Under all four errors nothing does (`experiments/20261201-nullscan-dev/`).

## What the programme supports, in one paragraph

On this simulator, `ctl`'s errors are not mainly from its search (specs 013, 015 and the proposer
check all found histories of higher evidence that were no more accurate). They are not mainly
from its bearing likelihood either: its classical patches already take what the exact models
offer on spec 016's error family. They come from what the bearings and the manoeuvre prior can
separate, and from the ownship's turns, which decide range. Correcting the evidence, and saying
more about the uncertainty, each moved the trade-off of invented against missed manoeuvres
rather than escaping it. Steering the ownship by a bearing-only criterion made it worse. Each
step's study is small, and only (c) is a test. "Not shown" here means not shown at 42 to 48
periods a split, not "no effect".

## What was withdrawn or narrowed

- (c): "history probability shown" stands only as the registered rule's output. Against the
  spec's criterion it fails. The record's cross-seed sentence was corrected, since the spread is
  consistent with the bootstrap.
- (d): the spec's success criterion expected the advice to beat lead-lag at a matched turn count. It did not, and
  turn size and side turned out to be separate choices.
- (a): the expectation that a more correct evidence makes a better declared track is withdrawn.
  It does not, while the declaration stays tuned to the old errors.

## What was never tested

- The repaired evidence (a) with its declaration re-tuned at a matched false rate.
- Margin 3 in `ctl` (note 16 B's suggestion), registered against margin 1.
- A bound-conditioned scale or quantile map for the uncertainty, with per-third coverage and
  median NSE as clauses (spec 046's panel).
- Advice scored by `ctl`'s own outcome on simulated continuations (a roll-out), with the cost of
  a turn included and with bearings lost in the turn.
- Any of it on real data, or on a second simulator.

## What would justify reopening

- Real data, or a measured error budget.
- An operating requirement for a false-manoeuvre rate.
- A need to show an uncertainty, with a criterion for shape as well as coverage.
- A cheap roll-out advisor, which is the only form of advice the records leave open.

Nothing here argues for GPU spending.

## What next

The owner's choice. The cheapest open item is margin 3 against margin 1 on spent seeds. It
needs no new code; note 16 B found it holds a 5% false rate on quiet targets for 3 to 5 more
misses in 187. Otherwise the time-late track can rest with `ctl` standing.
