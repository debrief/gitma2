# The AIS model trained to join periods across long gaps: read against its pass mark

Owner 2027-01-02 07:28 UTC, decision card "Yes, on Modal, cap $4". Development on used data: the
126 real engagements each of splits `real` and `realL` of `configs/split/fresh-413.json` (spec
052's validation days), scored on the last 30 minutes. One training seed. Nothing registered.

- Pass mark: `configs/split/gap-check.json`, committed (db5fd8e) before training started.
- Training: Modal run 53267048344, plan `configs/regress/ais-gap-s1.json` (mix
  `configs/regress/ais-gap-mix.json`, stream seed 419), all 16,000 updates, checkpoint `734072b2…`
  on `results/gputrain-ais-gap-s1-53267048344`. 12,529 s of training in two segments (the first
  was interrupted and resumed): about $2.70 at the ledger's rate. The ledger itself counts the
  last segment only ($1.54).
- Rows: `rows/new/` (the new model; `hist_curve.py run` without `--search`, plain, `GAP=1`,
  `GAP=2`); today's model and the search are the rows of `experiments/20270101-history-curve/`,
  and `rows/today/*.gap3.json` for the three-period layout (54 and 59 engagements only: the
  session's container restarted twice during the search).
- Tables: `tables.md` and `judge.json`, by `scripts/research/gap_judge.py`.

## Verdict: fails the pass mark. The model is not used, and by the pass mark no more is spent.

Two half-hour periods with an hour between them, 252 engagement rows pooled, bootstrap over
engagements:

| line | needs | reading | holds |
|---|---|---|---|
| G1 joined search ÷ new model, range | ≥ 1.10, lower limit > 1 | 1.05 [0.87, 1.27] | no |
| G2 today's model on the last period alone ÷ new model with the gap | ≥ 1.10, lower limit > 1 | 1.02 [0.87, 1.20] | no |
| G3 new model's 90% range band with the gap | ≥ 0.85 | 0.94 | yes |
| G4 every bearing: today's ÷ new; band | ≥ 0.95; ≥ 0.85 | 1.01 [0.96, 1.06]; 0.90 | yes |

Median range error, pooled: search joined 5.8%, today's model on the last period alone 5.3%,
today's model with the gap 8.8%, new model with the gap 5.3%, new model on the last period alone
5.3%, new model with every bearing 2.3%.

## What it shows

- Training repaired the fault the free check found. With the gap the new model is 1.61
  [1.34, 1.94] better than today's model (8.8% to 5.3%), its band holds, and it costs nothing
  with every bearing present.
- It did not learn to use the earlier period for range. New model on the last period alone ÷ new
  model with the gap is 1.05 [0.90, 1.23]: the first half hour, an hour back, adds nothing shown.
  The search gains 1.51 [1.26, 1.81] from the same joining, but starts from a worse single-period
  answer, so joined it only draws level with the model.
- It does use the earlier period for speed: with the gap, speed error is 1.48 [1.24, 1.78]
  better than today's model on the last period alone and 1.45 [1.15, 1.80] better than the joined
  search. Course: 1.11 and 1.10, not separated. The pass mark is on range, so this changes no
  verdict.
- A spread, not a level result: against the joined search the median engagement is 1.21 better
  but a quarter are twice as bad and a quarter twice as good.
- The 90% band with the gap holds 0.94: wider than it needs to be.
- Three periods of 25 minutes, on the engagements that finished: search ÷ new 1.57 [1.14, 2.20]
  on `real` (54) and 0.96 [0.72, 1.29] on `realL` (59). Mixed, partial, and decides nothing.
- With every bearing the model is still twice as good as with the gap (2.0 and 2.3), and the
  history curve is unchanged (0.96 to 1.06 against today's model at 30 to 120 minutes).

## Limits

One seed; used engagements that also shaped the free check; one gap layout decided; the ownship
turns of these engagements were not split out (the search's joining gain in spec 025 came mostly
from periods without their own ownship turn, and that split was not read here). Simulated targets
were not re-read. Whether more training, a different target for the gap, or a model told which
period is which would do better is not tested.
