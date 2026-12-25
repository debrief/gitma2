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
