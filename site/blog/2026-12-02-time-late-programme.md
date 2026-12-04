---
title: "The time-late programme as a whole: four ways to improve the control, and why it stands unchanged"
date: 2026-12-02T15:00
tags: [write-up, spec-048]
---

On 2026-11-30 the owner set a four-step programme to improve `ctl`, the standing time-late
system:

- (a) repair its evidence;
- (b) make it robust to bearing errors its model does not hold;
- (c) give it an uncertainty an operator could be shown;
- (d) add an ambiguity report and ownship advice.

Research note 16 ran beside it, with two development studies.

**After all four steps, `ctl` stands exactly as it was, and nothing new is fit to show an
operator.**

- Only step (c) was registered and scored on a fresh seed. It passed its rule for course and for
  the history probability. But its intervals have the wrong shape, and the probability fails the
  spec's own criterion.
- The other three steps, and both note-16 studies, stopped at development on one spent seed, at
  42 to 48 periods a split.

What that supports is narrow:

- **Search.** Better search did not buy accuracy where `ctl` is wrong; this is the best-supported
  finding.
- **Likelihoods.** The bearing likelihoods tried showed no gain larger than about 1.3 to 1.5,
  which is the reach of their intervals, and some cost.
- **Ownship advice.** A bearing-discrimination advisor was not shown better than lead-lag or the
  scripted leg.

Every figure here comes from `experiments/20261202-tl-programme/tables.md`, generated from the
committed records by `scripts/research/tl_programme_synthesis.py`, unless the text names another
record.

<!-- truncate -->

## How to read the figures

- **Test** means registered on a fresh seed and scored once. Only step (c) is a test result.
- **Development** means spent seed 341 (spec 016's test seed), 42 to 48 periods a split, with
  settings chosen on it or on spent seed 340.
  - The splits named "Annex B", "correlated" and "outliers" are the same engagements under
    different bearing errors, so they are not independent samples.
  - Most development intervals span a factor of 1.3 to 2. A null there means "not shown at this
    size", and the half-width says how large an effect would have been seen.
- **Ratios** are standing ÷ challenger in the quantity named: above 1, the challenger is better.
  Each is a geometric mean of per-period ratios with a period bootstrap; the median per-period
  ratio is in brackets in the tables.
  - In step (a), and for whitening, Huber and the proposer in (b), the medians are 1.00. Whatever
    moves the mean there is carried by a minority of periods.
  - The bias and combined variants in (b) have medians of 0.72 to 0.91: their harm is typical,
    not a tail.

## What stands

**`ctl`** (spec 016, adopted 2026-11-14) works in five stages:

- wild bearings are edited out;
- an effective sd is used where the correlated share is at least 0.2;
- the evidence search runs under Annex B's prior and a broadened prior;
- the history is declared at evidence margin 1;
- with a quiet probability of 0.01.

Its known faults, none changed by the programme:

- **Misses.** It misses more manoeuvres than it invents: about 3 to 1 on Annex B (239 against
  80) and 3.6 to 1 on busier targets (note 16 A, `experiments/20261201-ghost-dev/`).
- **The shifted prior.** There it is 2.27 times a full true-history reference, and 1.43 times one
  told only the detectable manoeuvres (spec 017). The figure of 1.7 to 2.1 is spec 016's, by its
  convention.
- **False manoeuvres on held course.** It invents one in 0.08 of periods on spec 016's test. On
  seed 341's 48-period slices it read 0.146, 0.062 and 0.021.
- **Several errors together.** Under all four bearing errors at once, nothing tried got the false
  rate on quiet targets below 0.187. That is note 16 B's development run on 150 quiet periods
  (`experiments/20261201-nullscan-dev/`).
- **Correlated errors.** It calls one-manoeuvre targets quiet in 0.29 of periods (spec 016's
  panel).
- **Bias.** It does nothing under slow bias, and its patches know the simulator's error family.

**No uncertainty is shown, and no advice is given.**

## What each step found

### (a) Repairing the evidence (spec 044, development)

Five evidence repairs were made, each behind its own switch:

- the prior's evidence integrated properly ("quad");
- three smaller errors fixed: combined manoeuvres, the sign of a speed change, short legs;
- a closed-form tail, which never fired on these periods.

A new search start was added beside them. With the declaration left at margin 1, the repaired
control declared worse:

- **False manoeuvres.** On held course it invented more of them (0.146 → 0.208, 7 → 10 of 48).
- **Course and speed.** It was shown worse in course on held course (0.64 [0.42, 0.90]) and with
  wild bearings (0.58 [0.34, 0.85]), and in speed with wild bearings (0.67 [0.44, 0.97]).
- **Range.** It leaned better on Annex B and busier targets (1.11, 1.18), not separated.

The likely reading is that version 3's errors acted as a penalty on invented manoeuvres, and the
declaration was tuned on top of them. This is untested: the fitted sizes were not stored. The
repair cannot be judged without re-tuning the declaration at a matched false rate, and that was
not done.

### (b) Bearing-error likelihoods inside `ctl` (spec 045, development)

Each variant was tuned on spent seed 340 and read on seed 341 at its own declaration. The plan's
rule chose none.

- **Whitening** (a first-order correlated error) is `ctl` wherever `ctl` widens its sd.
  - Correlated split: 0.94 [0.70, 1.22], which would have seen a gain of about 1.3.
  - Pooled gain under mismatch: 0.998, against the 1.05 the rule asked for.
- **Huber** was not shown better than editing wild bearings: 1.16 [0.96, 1.42] with 2% outliers.
  - It leaned worse on clean Annex B data, 0.86 [0.73, 1.01]. That is not separated, but it was
    enough to fail the harm screen.
- **A slow bias term** harmed: 0.56 [0.40, 0.76] on held course, with a median of 0.72.
  - One untested reading is that a period-long bias is nearly the same signal as the geometry
    that carries range.

These variants were compared only on spec 016's error family, the one `ctl`'s patches were built
for. That they add nothing there says little about errors outside it.

**Beside (b): the trained model as a search start.** Spec 016's model was tried as a third start
of the search.

- Adding it found histories with more evidence in 2 to 5 periods of 48. They were not more
  accurate: on Annex B the union was 0.96 [0.91, 0.99], slightly worse.
- Alone, the model's start was not separated from `ctl` and was 2 to 5 times faster.
  - It leaned worse under correlated errors (0.86 [0.71, 1.02]).
  - It was a worse start outside its training statistics: under the shifted prior its evidence
    fell short of `ctl`'s by over 1 in 13 of 48 periods.
- The owner held the GPU spending.

### (c) A showable uncertainty (spec 046, test, seed 381)

The statement gave each row an sd and a 90% interval, and each period a recalibrated probability
that the declared history is right. By the registered rule:

- **Course: shown.** Coverage 0.911 [0.891, 0.930], on the 85% of rows where course was
  determined. Counting the undetermined rows as misses, it is 0.776.
- **History probability: shown.**
- **Range and speed: not shown.** Both over-covered, with upper limits of 0.953.

The panel narrowed this:

- **Shape.** The intervals are too wide on typical rows and short in the tail. Median normalised
  squared error was 0.20 / 0.10 / 0.19, against 0.45 for a calibrated statement.
- **Where coverage falls.** Course coverage falls to 0.845 where the bound is loose. Coverage is
  0.83 to 0.89 where the declared history is wrong.
- **The candidates' spread.** It added nothing over the Laplace sd scaled by one factor: level in
  range and course, worse in speed (0.915).
- **The probability.** It misses the spec's ±0.05 criterion on the point estimate: right − stated
  is +0.061. The summary's bootstrap gives [0.016, 0.101]; the panel's own gives [0.021, 0.102].
  - It is flat across manoeuvre counts, while the rate right falls from 0.79 with one manoeuvre to
    0.55 with three or more.
  - On held course it is far too low (+0.45).
- **Other splits.**
  - Under the shifted prior, coverage was 0.85 to 0.87 and the probability was 0.26 too high.
  - Under correlated errors, the range interval scored no better than a constant width
    (1.04 [0.89, 1.22]).
  - Off Annex B, course was undetermined on 27 to 36% of rows on the shifted and correlated splits.

### (d) Ambiguity report and ownship advice (spec 047, development)

**The ambiguity report** was read on spec 046's own records, with lines chosen on seed 340.

- The "ambiguous" flag picks out periods where the declared history is often wrong. On seed 381's
  400 periods it is right in 0.46 of flagged periods, against 0.80 of unflagged ones.
- At the same share flagged, the evidence gap alone does about as well: within 0.03 on the three
  runs after the one the lines were chosen on. Spec 046's probability does as well or better on
  every run.
- The alternatives do not bracket the truth. On flagged periods the truth lies inside them on
  0.31 to 0.37 of rows.
- The union of their intervals covers less than spec 046's interval (0.84 to 0.92, against 0.92
  to 0.98).

**The ownship advice.** Each leg in a menu was scored by Box and Hill's discrimination between the
candidates, plus the declared track's range ghosts. Every policy's 20-minute leg was simulated
with the same bearing noise, and `ctl` was run again after it.

- **At the leg's end:** the advice was not shown better than any control on any split.
  - On Annex B the point estimates favour every control. Range error was 0.083 for the advice,
    0.034 holding course and 0.037 for lead-lag; hold ÷ advice was 0.80 [0.48, 1.43].
- **Over the leg's rows:** the advice beat holding course on two splits.
  - Shifted prior: 1.39 [1.002, 1.96].
  - Correlated: 1.41 [1.04, 2.02].
  - Under those conditions any turn helped, and it was not shown better than lead-lag or the
    scripted leg there. Neither measure was registered.
- **Turn size.** The score has no cost for turning, so it prefers large turns (±120° in half the
  periods).
- **Turn side.** It chose lead-lag's side in about half the periods, as chance would. Where the
  sides differed, lead-lag's side was better on Annex B: 0.69 [0.55, 0.84] at the advice's own
  size. It was not separated on the other splits (0.76 with outliers, 0.93 shifted, 1.06
  correlated).
- **The declaration.** After the advised turn, `ctl` declared the right history in 0.64 of
  periods, against 0.81 holding course.
  - That fits ghosts at ownship turns. Note 16 A found invented manoeuvres at ownship turns above
    chance on busier targets (0.27 against 0.18, z 3.3), but not separated from chance on Annex B
    (0.24 against 0.18).
  - There is also a mechanical candidate. C″, which seeds `ctl`'s search, vetoes a target
    transition only at the first ownship turn in the period, so a later advised turn gets no
    veto.
  - Neither cause was tested.

The design limits the study:

- The decision falls after the whole history. Most Annex B periods already hold an ownship turn,
  so the error at the decision was 0.02 to 0.03 whatever the policy, which leaves little to gain.
- The leg's bearings carry white noise only, even on the correlated and outlier splits.
- Candidates were carried on at constant velocity for 20 minutes, against target legs of 10 to 40
  minutes.
- No bearings were lost in turns, which favours turning.

### Beside the programme: research note 16 (development)

**Ghosts (option A).** They exist in the arc model, and Annex B's prior prices them out at about
22 nats per extra manoeuvre. They are a small share of `ctl`'s errors.

Median log-range error falls with the number of ownship turns in the period:

| ownship turns in the period | 0 | 1 | 2 |
|---|---|---|---|
| median log-range error | 0.55 | 0.17 | 0.035 |

This is observational, and not stratified by period length (`experiments/20261201-ghost-dev/`).

**A null-calibrated declaration (option B)** sits on the same trade-off of invented against missed
manoeuvres as `ctl`'s evidence margin. The owner's line is a 5% false rate on quiet targets
(`experiments/20261201-nullscan-dev/margins.md`, read after the runs):

| Errors | Margin that holds 5% | Cost |
|---|---|---|
| Clean | 2 or 3 | 2 or 3 more misses in 187 (margin 1 is already 0.073) |
| Correlated | 3 | Miss cost not measured |
| Bearing sd not told | 4 (margin 3 gives 0.067) | 8 more misses |
| All four errors | None | — |

## What the programme supports, in one paragraph

On this simulator, `ctl`'s errors are not mainly from its search. Specs 013 and 015, and the
proposer check, all found histories of higher evidence that were no more accurate. For the
bearing likelihood, the advice and the report, the programme shows no gain at its size. It does
not show there is none to have.

- The likelihoods were tried only on the error family `ctl`'s patches already address.
- The advice was scored on one measure at the leg's end, with a score that cannot see the cost of
  a turn.
- The reporting work (c, d) changes what is said about the track, not its accuracy. It showed the
  statement's shape and the report's alternatives are not yet right.

Repairing the evidence (a), and the null rule (note 16 B), each moved `ctl` along its trade-off
of invented against missed manoeuvres rather than off it. The ownship's turns matter for range,
but the one study that steered the ownship found no gain from an extra turn on Annex B, and that
has not been reconciled.

## What was withdrawn or narrowed

- **(c):** "History probability shown" stands only as the registered rule's output; against the
  spec's criterion it fails. The record's sentence comparing seeds was corrected: the spread is
  consistent with the bootstrap.
- **(d):** The spec's criterion expected the advice to beat lead-lag at a matched turn count. It
  was not shown to. Turn size and side turned out to be separate choices.
  - The development record's "picks lead-lag's side in 5% of periods" is corrected. That 5%
    counted identical legs (same side and 60°); the side agreed in about half.
- **(a):** The expectation that a more correct evidence makes a better declared track is not
  shown while the declaration stays tuned to the old errors.

## What was never tested

- The repaired evidence (a) with its declaration re-tuned at a matched false rate.
- A margin above 1 in `ctl`, scored on range, course and speed as well as false and missed
  manoeuvres.
- A bound-conditioned scale or quantile map for the uncertainty, with per-third coverage and
  median NSE as clauses (spec 046's panel).
- Advice scored by `ctl`'s own outcome on simulated continuations (a roll-out), with these
  changes:
  - the cost of a turn included;
  - bearings lost in the turn;
  - the split's errors on the leg;
  - a decision placed before the history's first turn;
  - results split by the number of turns already made.
- C″'s veto at every ownship turn, as a check on the declaration's drop after a turn.
- Any of it on real data, or on a second simulator.

## What would justify reopening

- Real data, or a measured error budget.
- An operating requirement for a false-manoeuvre rate.
- A need to show an uncertainty, with a criterion for shape as well as coverage.
- A roll-out advisor, the only form of advice the records leave open.

Nothing here argues for GPU spending.

## What next

The owner's choice. The cheapest candidate is a margin above 1 for `ctl`, run on spent seeds and
needing no new code. It is a candidate, not a free fix:

- Its accuracy cost was never measured.
- Clean data at 150 quiet periods cannot separate 0.073 from 0.040.
- The untold sd needs margin 4.

If it is pursued, register it with "wholly below the line" in both false rate and range error
(spec 041's lesson), read under each error kind separately (spec 042's lesson).

Otherwise the time-late track can rest with `ctl` standing.
