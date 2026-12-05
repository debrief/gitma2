# Spec 051, the trained judge: training run and validation (threshold choice)

Registered in `experiments/20261205-judge2-decision/` (`configs/judge/protocol-2.json`). This
record fixes each model's threshold before test seed 395 is generated. It is not a result.

## Training

Run 47506111751 (`gputrain/judge-ft`, branch `results/gputrain-judge-ft-47506111751`): a
fine-tune of the stage 1b model, 16,000 updates, 4,096,000 periods, 14,184 GPU seconds on a
T4, stopped "complete". Checkpoint SHA-256
`535cc9721965604c54fda5239b232f67457a7ecdffd50f115b05763e2e828225`. Cost by the ledger about
3.43 dollars; December's Modal total 16.12 of the 18 approved. Nothing more is to be spent.

The training monitor's manoeuvre loss fell from 0.170 (update 1,000) to 0.161 (update 16,000):
a small fall. The fine-tune did not change the manoeuvre head much, and the tables here agree.

## Validation

CI run 47532121002 (`judge/validation`, results branch `results/judge-validation-47532121002`),
seed 394, 150 quiet and 300 Annex B periods under three conditions, 27 shards, none failed.
`scripts/research/judge2.py validate` wrote `chosen.json`, `summary.json` and `tables.md`.

By the registered rule (the highest threshold whose C1 lower limit is at least 0.95 under every
Annex B condition):

| Model | Threshold | Passed the line |
| --- | --- | --- |
| `ft` (trained judge) | 0.15 | yes |
| `s1b` (untrained) | 0.1 | yes |

## Read critically

- The two models are nearly the same judge. At equal thresholds their rows differ by a few
  manoeuvres (all four errors, cap at 0.15: invented 160 against 175, missed 331 against 328;
  cap at 0.3: 104 against 115, 346 against 352). Nothing here separates them.
- The different thresholds come from one clean-data cell: at 0.15 the untrained model's C1
  lower limit is 0.945 and the trained model's 0.988, either side of 0.95. That is inside
  bootstrap noise. If "training shown" fires on the test, it may be this step in the threshold
  and not the training; the test record must give both models at both thresholds beside the
  registered pair.
- The clean-data cost that stopped the first registration (cap at 0.3: C1 0.929 [0.872, 0.983]
  here for `ft`) is avoided by lowering the threshold, not by training. At 0.15 the cap removes
  fewer false manoeuvres (all four errors: quiet periods given a manoeuvre 0.160 against 0.040
  at 0.3).
- On clean data the cap gives nothing at any threshold (E2 at or below 1); the gain is under
  bearing errors only.
- 150 quiet periods: E1's intervals are wide and several are ratios of small counts.

## Side effect to record

Merging main into this branch (spec 049) re-triggered another session's `ais-fetch` workflow on
this branch, which pushed a redundant `results/ais-*` orphan branch. Harmless; not deleted
(deleting result branches is the owner's).
