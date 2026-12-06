# Spec 042 development record: each repair of `ctl`'s evidence, alone and together

Spec 042 here is `specs/044-ctl-v2/` (renumbered at merge: another session's spec 042 merged first).

Development, not a registered result. Spent seed 341 (spec 016's test seed); the first 48
periods of five of spec 016's splits; eight systems on the same periods in one job. CI run
46503891303 at commit `097bd217` (AMD EPYC 9V74); results branch
`results/timelate-tl-r-dev-46503891303`. Plan `configs/timelate/tl-r-dev.json`, run
`configs/timelate/runs/tl-r-dev.json`. Tables: `tables.md`, generated from `summary.json` by
`scripts/research/tl11_tables.py`.

Systems: `ctl` (version 3); `quad` (each manoeuvre's factor and the first leg integrated);
`quad+both`, `quad+speed`; `tail`, `short`, `start` alone; `ctl-v2` (all six). Ratios are
`ctl` ÷ system (above 1: the system is better), geometric mean over periods with a period
bootstrap; every median per-period ratio is 1.00, so every effect is carried by a minority of
periods.

## Readings

| split | `ctl-v2` range | course | speed | false on held course | one-manoeuvre quiet |
|---|---|---|---|---|---|
| Annex B | 1.11 [0.84, 1.40] | 0.96 [0.77, 1.20] | 1.10 [0.78, 1.50] | – | 0.133 → 0.133 |
| busier | 1.18 [0.93, 1.53] | 0.83 [0.56, 1.23] | 1.20 [0.94, 1.53] | – | 0.143 → 0.000 (7) |
| held course | 0.80 [0.61, 1.01] | **0.64 [0.42, 0.90]** | 0.92 [0.73, 1.15] | 0.146 → 0.208 | – |
| wild bearings | 0.79 [0.57, 1.04] | **0.58 [0.34, 0.85]** | **0.67 [0.44, 0.97]** | – | 0.200 → 0.200 |
| correlated | 0.91 [0.75, 1.12] | 0.88 [0.68, 1.14] | 0.87 [0.60, 1.28] | – | 0.400 → 0.267 |

1. **The repair is not neutral and it is not the direction spec 015's panel expected.** The
   integrated evidence ("quad") makes `ctl` declare more manoeuvres on held course (false rate
   0.146 → 0.208, 7 → 10 of 48) and its first candidate is more often a manoeuvre history
   (first right 0.52 → 0.40). It is shown worse in course on held course and with wild bearings,
   and in speed with wild bearings. On Annex B and busier targets it leans better in range
   (1.05 to 1.18) and is not separated.
2. **Why, as far as the records say:** version 3's pairing was wrong both ways. It over-credited
   a manoeuvre at the duration floor, but under-credited one whose size sits outside a support
   edge (density × volume 0.08 against about 1). Invented manoeuvres mostly sit at or beyond an
   edge (179 of 212 in spec 015), so the error was acting as a penalty on them; correcting it
   lifts them. This is consistent with spec 015's other finding that Annex B's prior, integrated
   correctly, favours "some manoeuvre" on a quiet target (spec (d)'s question). Not tested here:
   the records do not keep the fitted sizes, so "invented manoeuvres beyond the edge" is spec
   015's figure, not this run's.
3. **"quad" is almost all of the effect.** `quad+both` and `quad+speed` move the readings by a
   few hundredths, inside noise. `short` is small and mixed (held course false rate 0.104; course
   on wild bearings 0.81 [0.59, 1.00]); `start` changes 1 to 2 periods per split (on Annex B it calls one
   more one-manoeuvre target quiet: 0.133 → 0.200); `tail` changes nothing (no period here is
   long enough to reach it; the spec's 2-hour edge case is not exercised by these splits).
4. **Small sample.** 48 periods a split; one-manoeuvre counts are 7 to 15. Nothing in range is
   separated on any split; the harms in course and speed are.

## Consequence for the registration

Registered as planned (`ctl-v2` ÷ `ctl`, harm in any quantity on any split = keep `ctl`), the
forecast from this record is "keep ctl", decided by held course and wild bearings in course.
A more correct evidence with an unchanged declaration (margin 1, quiet probability 0.01,
chosen for version 3 in spec 016) does not make a better declared track; the declaration was
tuned against version 3's errors. The choice of what to register is the owner's.

Note (2026-12-06, merging main): main's spec 052 and spec 049 had since taken the runner name
`run11` and the plan name `configs/timelate/tl-r-dev.json`. This study's runner is now
`timelate/run16.py` (runner key `run16`) and its plan `configs/timelate/tl-v2-dev.json`, same
content apart from the runner key; `run.json` and `summary.json` here keep the names they were
run under.
