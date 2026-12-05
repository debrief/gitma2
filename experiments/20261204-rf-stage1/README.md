# Spec 050 stage 1: geometry in the loop against its twin

A development reading on spent seed 341 under the protocol `configs/rf/stage1.json`, fixed
before either model was trained. Not a registered result: one training seed an arm, a seed
whose periods have been looked at many times, and a stop rule on a point value.

**Outcome: the refining model reaches 0.88 [0.77, 0.99] of the control on held-course periods
against a stop line of 0.80, so stage 1 passes. It is still behind the control.**

## Runs

| Arm | Plan | Actions run | Updates | Periods | T4 seconds | Weights (SHA-256) |
| --- | --- | --- | --- | --- | --- | --- |
| geometry | `configs/regress/rf-s1-geo.json` | 47197336861 | 14,000 | 3.58 million | 11,216 | `5e71736aff74…` |
| twin | `configs/regress/rf-s1-twin.json` | 47197603731 | 14,000 | 3.58 million | 13,392 | `c6dd74bcb458…` |

Both at commit 260fdf1, results on `results/gputrain-rf-s1-geo-47197336861` and
`results/gputrain-rf-s1-twin-47197603731`; `run-geo.json` and `run-twin.json` here are their
records. Money: 6.16 dollars by the ledger with the pilot (`experiments/20261203-rf-pilot/`),
at its rate for a T4 with four cores including overhead. Corrected on 4 December: the first
version of this record said 5.53, from the bare rate. The geometry arm's container was replaced
once (a first segment of 930 s, to update 1,030, is not in its `gpu_seconds`), so the true
figure is about 0.2 dollars more.

## Reading (`tables.md`, `summary.json`; control ÷ model in range, paired per period)

| | Held course (263 periods) | Annex B (374) |
| --- | --- | --- |
| Spec 016's model, 12.5 million periods, wider mix | 0.62 [0.54, 0.71] | 0.71 [0.63, 0.80] |
| Twin, last pass | 0.41 [0.34, 0.49] | 0.43 [0.38, 0.50] |
| Refining model, pass 1 | 0.46 | 0.46 |
| pass 2 | 0.75 | 0.67 |
| pass 3 | 0.85 | 0.76 |
| pass 4 | 0.88 [0.77, 0.99] | 0.79 [0.71, 0.89] |
| Twin ÷ refining model | 2.14 [1.89, 2.40] | 1.82 [1.67, 1.99] |

- The gain is the geometry's. The twin has the same passes, size, stream and updates, and its
  four passes are identical to two figures: without the residuals a further pass does nothing.
- Range efficiency against the bound on held course: 1.07 (1.16 on tight rows; the control
  0.95 and 0.97; spec 016's model 1.45 and 1.62). Course 1.24 and speed 1.10 against the
  control's 1.01 and 0.84.
- The check holds: spec 016's model run through this path equals its stored errors to 5e-6
  and reproduces 0.62 and 0.71.

## What it does not show

- **It does not match the control.** Both intervals lie below 1. On held course the model is
  over twice as bad as the control in 17% of periods (median ratio 0.94); on Annex B in 33%
  (median 0.89). Stage 2's first criterion (wholly above 0.95 in range, course and speed) would
  fail today on both splits.
- **The stop rule read a point value.** The interval's lower limit, 0.77, is under the line.
- **One training seed an arm**, and no fresh periods: seed 341 is spent.
- **Passes are running out.** Pass 3 to pass 4 moves 0.85 to 0.88; a fifth pass would not close
  the rest. What might: more data (the twin at 3.6 million periods against spec 016's model at
  12.5 million is the old data exponent, about −0.33; the refining model's own exponent is
  unknown, and its validation curve was still falling slowly at the end of a decayed schedule),
  or better features on manoeuvring targets (Annex B course efficiency 2.81 against 1.98).
- **The models met only held course and Annex B in training**, the two families scored. Spec
  016's 0.62 came from a wider mix and three and a half times the periods: a reference, not a
  control. Whether the gain survives the full mix, bearing errors and the shifted split, where
  the case for this model rests, is untested.
- The twin controls for passes and size, not for mixed precision (note 17's float32 arm was
  not run).
