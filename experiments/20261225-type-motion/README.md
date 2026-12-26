# Motion model chosen by ship type (development, 2026-12-25)

Owner 2026-12-25: choose the target's motion settings by ship type (merchant, fisherman, tanker,
major warship, minor warship, submarine); a sonar operator's label is right about 70% of the
time. Nothing trained, nothing registered, no fresh seed, no money. Used real AIS days only, so
every figure here is a development reading.

## What was done

1. **Statistics by type** (`scripts/research/type_prior_fit.py`, CI `typefit.yml`; `types.md`,
   `types-fit.md`): derived manoeuvres on 2-hour underway periods of the sprint pool's training
   days, plus military (AIS type 35) and law-enforcement (55) vessels fetched for those days
   (`configs/real/selection-warship.json`). Manoeuvres per 2 h / quiet share / median turn:
   cargo 0.86 / 0.67 / 33°, tanker 1.07 / 0.62 / 34°, fishing 1.26 / 0.55 / 35°, minor warship
   (under 100 m) 2.26 / 0.41 / 49°, major warship 2.50 / 0.22 / 72°. Two groups, not six.
2. **Settings per type**: `configs/real/types/<type>.json`, fitted on two thirds of the warship
   vessels (by hash of MMSI) and on training days for commercial types.
3. **Test** (`scripts/research/type_dev.py`, CI `typedev.yml`, run 51769858455; `dev.md`,
   `dev.json`): the display's splitter (evidence search plus spec 016's network, weight 0.2,
   margin 1) on real target tracks with simulated ownship and bearings, under today's settings
   (`today`), the type's own settings (`own`), each wrong type's (`told <k>`), and a label used
   as evidence over the pooled candidates of every type's search (`label <k>`, P(right) 0.7).

## Result: not shown to be worth building

today ÷ system, range error (geometric mean over periods, period bootstrap; above 1 = better):

| target | periods | own type | label right | told cargo (wrong) | label cargo (wrong) |
|---|---|---|---|---|---|
| major warship | 79 | 1.16 [0.98, 1.36] | 1.18 [1.01, 1.38] | 0.98 [0.80, 1.21] | 1.16 [0.99, 1.36] |
| minor warship | 77 | 0.92 [0.84, 1.01] | 1.00 [0.90, 1.09] | 0.96 [0.84, 1.09] | 0.98 [0.88, 1.08] |
| cargo | 12 | 0.98 | 1.06 | (own) | (own) |
| tanker | 10 | 0.88 | 0.87 | 0.91 | 0.86 |
| fishing | 13 | 1.16 | 1.00 | 1.09 | 1.00 |

- The typical period does not change: every median per-period ratio is between 0.93 and 1.08,
  most 1.00. The one separated figure (major warship, label right) is a tail and its lower limit
  is 1.01.
- **The label does not matter.** On major warships a label saying cargo, tanker, fishing or
  minor warship gives 1.16 to 1.18, the same as the right label. What helps there is pooling the
  candidates of five searches, not knowing the type. That is a wider search, and could be had
  without any label.
- Trusting the type outright (`own`) is not shown to help and reads as a cost on minor warships
  (0.92 [0.84, 1.01]).
- Invented turns fall with any of the type-pooled systems (major 174 to about 145, minor 141 to
  about 110) with turns found level; the splitter still gives nearly every real period a turn.

## Cautions

- Major warships in the test: 8 vessels (79 periods); intervals are over periods, so they are too
  narrow. Minor warships about 20 vessels.
- Commercial types have 10 to 13 periods each (spec 052's validation days at this stride): no
  conclusion for them.
- The "truth" manoeuvres are derived from smoothed tracks and miss slow or small turns (spec 049).
- AIS shows warships in transit and harbour approaches, transmitting by choice. Nothing here
  describes a warship on task, and there is no dived submarine at all (17 vessel-days of surfaced
  boats, 3 boats): submarine settings would be assumptions.
- The 70% is modelled as right 70%, each other type equally likely; the confusion pattern is
  an assumption.

## A wider search for every target, no label (follow-up, same day)

Started on the coordinator's go-ahead. CI run 51774774011 (`wide/tables.md`, `wide/summary.json`):
the same test with more commercial periods (49 to 60 a type), four splits of used seed 413
(`sim:<split>`, 60 periods each: Annex B and steady targets, with and without bearings lost in
ownship's turns), and two label-free systems:

- `pool all`: today's candidates and every type's, pooled with equal weight;
- `wide`: the control, today's priors searched from three starts each instead of one (more
  search, no new prior), pooled with today's.

today ÷ system, range error:

| periods | pool all | wide (control) |
|---|---|---|
| cargo (60) | 1.01 [0.83, 1.25] | 0.98 [0.94, 1.01] |
| tanker (58) | 0.99 [0.84, 1.16] | 1.02 [0.90, 1.13] |
| fishing (49) | 1.22 [0.92, 1.63] | 1.13 [1.03, 1.26] |
| major warship (79) | 1.17 [1.01, 1.38] | 1.08 [1.01, 1.19] |
| minor warship (77) | 0.95 [0.89, 1.02] | 1.00 [0.91, 1.08] |
| Annex B (60) | 0.95 [0.83, 1.06] | 1.09 [1.01, 1.19] |
| Annex B, bearings lost (60) | 1.02 [0.95, 1.12] | 1.04 [1.00, 1.10] |
| steady (60) | 1.01 [0.99, 1.05] | 1.00 [0.98, 1.04] |
| steady, bearings lost (60) | 0.98 [0.92, 1.05] | 1.01 [0.97, 1.07] |

- **Pooling the type priors is not a gain for every target.** One of nine is separated (major
  warships, the group already seen), minor warships and Annex B lean the other way, and the types'
  priors alone (`pool types`) harm Annex B targets (0.85 and 0.79). One real-ship prior beside
  today's (`today + <type>`) does nothing.
- **The plain control does as well or better**: three starts instead of one reads 1.04 to 1.13 on
  four of nine groups with lower limits at 1.00 to 1.03, level on the rest, and twice as bad in at
  most 3% of periods. Every median per-period ratio is 1.00: it rescues the occasional period
  whose single start landed in the wrong basin (better in 12 to 27% of periods). It costs about
  three times the search time.
- No system gave a steady simulated target a turn (0 of 60, both splits), so nothing here costs
  false turns; real periods are still given a turn in 74 to 99% of cases by every system.
- With the first run this says the same thing twice: knowing or guessing the ship type adds
  nothing that a slightly longer search under today's settings does not.

Cautions as above, and: these lower limits sit on the line, the periods are used ones, the
groups were read after the first run, and three starts (`split_dev.search(..., "starts3")`)
was never run for note 21's record. A development lead, not a result.

## The owner on labels (2026-12-25, 17:52 UTC)

"not sure. some labels may be wrong, or operators may not be able to classify a contact." Both
cases are covered by the runs above: a wrong label is `label <k>` for each wrong type, and a
contact with no label is `pool types` / `pool all` (every type equally likely) or simply `today`.
None of them differs from the right label by more than noise, so no further label test is run.

The lead on three search starts goes to a registered check on fresh seed 415
(`../20261225-splitter-decision3/`).
