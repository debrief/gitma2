# The AIS model on Danish ship tracks (2027-01-01)

**Outcome, by the rule written before any Danish day was fetched
(`configs/split/dk-check.json`): holds up.** Development reading, one checkpoint, nothing
trained, nothing spent. CI run 53122845832 (`results/dkcheck-53122845832`); the files here are
that run's, unchanged. `tables.md` and `summary.json` are written by
`scripts/research/dk_judge.py`.

## Question

The AIS model behind the fan display (spec 054's `ais-ctl` retrained with lost bearings,
checkpoint `605cb175…`) met ships in US waters only. Does it do clearly worse on ships elsewhere?
If so, tracks from elsewhere are worth adding to training; if not, they are unlikely to be the
best next step.

## What was run

- 13 days of 2025 from the Danish Maritime Authority's AIS archive
  (`configs/real/selection-dk.json`), reshaped to NOAA's columns and thinned to a report a minute
  (`src/tma2/real/aisdk.py`), built into 2-hour engagements as spec 052's (seed 418): a pool of
  2,812 periods, every 11th taken, 256 engagements.
- Beside them, in the same job, the 126 used US engagements of
  `experiments/20261230-ais-loss-check/` (they reproduce: band 0.888, search ÷ model 1.22 with
  bearings lost).
- Model and evidence search scored on the same display rows, with every bearing and with
  bearings lost in ownship's turns.

## Result

| | US, bearings lost | Danish, bearings lost | US, every bearing | Danish, every bearing |
|---|---|---|---|---|
| engagements | 126 | 256 | 126 | 256 |
| model's 90% range band held the truth | 0.888 [0.845, 0.925] | 0.919 [0.898, 0.938] | 0.906 [0.869, 0.938] | 0.912 [0.890, 0.934] |
| model, median range error | 2.2% | 1.9% | 2.0% | 1.7% |
| search, median range error | 2.7% | 2.4% | 2.5% | 2.0% |
| search ÷ model (geometric mean) | 1.22 [1.06, 1.40] | 1.25 [1.14, 1.38] | 1.26 [1.10, 1.46] | 1.30 [1.19, 1.43] |

The model's lead over the search, Danish ÷ US: 1.03 [0.87, 1.21] with bearings lost, 1.03
[0.87, 1.21] with every bearing. Neither "clearly worse" clause fires; both "holds up" clauses
are met in both conditions.

## What it supports, and what it does not

- No deficit is shown on a second region. The relative lead's interval excludes a loss of more
  than about 13%; it does not exclude a smaller one.
- The Danish pool is easier, not equal: fewer derived manoeuvres (mean 0.64 against 1.11), less
  course moved at the upper quartile (116° against 241°), tanker-heavy (105 of 256). Both systems
  have smaller errors there, which is why the rule reads the lead and the band, not the error.
  Within periods that hold a derived manoeuvre the model's band is 0.91 and its lead 1.28 on
  Danish tracks (bearings lost).
- The model is twice as bad as the search in 11% of Danish engagements (US 10%), unflagged.
- Passenger vessels, rare in the US set (3), are the Danish pool's hardest class (model error
  3.2%, 26 engagements) and the model still leads the search there.
- One checkpoint, one stride through 13 days, simulated ownship and bearings, a derived
  manoeuvre table that misses slow turns (spec 049). Danish reports were thinned from about 2 s to
  a minute to match NOAA's spacing; the smoothed truth may still be cleaner than the US one.
- It answers "is the model worse away from US ships?", not "would more tracks improve it?". More
  US-like tracks could still help; nothing here tests that.

## Licence

The Danish archive may be copied, redistributed and adapted with the statement: "Contains data
from the Danish Maritime Authority that is used in accordance with the conditions for the use of
Danish public data". It is not public domain, and the constitution allows raw AIS in the
repository only when public domain, so no raw Danish row is committed: the days are CI artifacts
of the run (30 days). The files here hold derived scores and per-engagement summaries, with no
vessel identity.
