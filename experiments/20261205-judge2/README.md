# Spec 051, the trained judge: test record (seed 395, scored once)

Registered in `experiments/20261205-judge2-decision/` (`configs/judge/protocol-2.json`);
thresholds fixed beforehand in `experiments/20261205-judge2-val/chosen.json` (trained `ft` 0.15,
untrained `s1b` 0.1). CI run 47538691125 (`judge/test2`, results branch
`results/judge-test2-47538691125`). `scripts/research/judge2.py test` wrote `summary.json` and
`tables.md`.

## Outcome by the registered rule

- **Trained judge (`ft`, cap at 0.15): not shown.** All four gains hold under all four errors,
  but the clean-data cost line fails: C1 0.974 [0.948, 0.995] against a lower limit of 0.95.
- **Untrained model (`s1b`, cap at 0.1): holds.** Gains under all four errors: E1 1.65
  [1.39, 1.96], E2 1.17 [1.10, 1.25], against the null rule 1.80 [1.53, 2.14] and 1.17
  [1.09, 1.25]; C1 0.987 [0.967, 1.002] clean, 0.998 with an untold sd, 1.033 under all four.
- **Training shown: no.** No harm by the registered reading for either model.

In plain terms, under all four errors the cap at 0.1 takes quiet periods given a manoeuvre from
0.513 (control, margin 1) and 0.413 (control at matched misses, margin 2) to 0.250, and invented
manoeuvres from 455 and 436 to 373, with misses 543 against 534 and 553.

## Read critically

- **The 3.43 dollars of training bought nothing shown.** At equal thresholds the two models are
  the same judge within noise (all four errors, cap at 0.1: quiet false 0.247 against 0.250,
  invented 370 against 373, missed 550 against 543; C1 clean identical to three decimals). The
  "direct" table's untrained ÷ trained ratios above 1 compare different thresholds (0.1 against
  0.15) and say nothing about training.
- **The two verdicts differ only by the threshold step foreseen in the validation record.** Both
  models hold at 0.1 and both miss the clean cost line at 0.15 (0.948 and 0.947 against 0.95).
  The trained model's "not shown" is a miss by 0.002, inside bootstrap noise; so was the
  validation cell that sent it to 0.15. Neither the pass nor the fail separates the models.
- **What holds is a cap from a model nobody trained for the job**, at a threshold lower than the
  first registration's 0.3. It is a modest gain: half the quiet periods given a false manoeuvre
  become a quarter, not few. The larger gains at higher thresholds (0.070 at 0.3) carry the
  clean-data cost that stopped the first registration (C1 0.937 [0.900, 0.974] here).
- **On clean data the cap is worse than the control at matched misses** on quiet periods (0.053
  against 0.023 at margin 3; E1 0.46 [0.20, 0.80]) and level on invented manoeuvres. With an
  untold sd E2 is below 1 (0.85 [0.79, 0.92]). The gain exists under the all-four mix and on
  correlated errors (quiet periods only), not everywhere. A cap would have to be switched on by
  an error condition nobody is told.
- **No classical control for the probability itself was run.** The null rule and the margin are
  controls for the declaration, not for what the model's probability encodes; a classical rule
  on the same inputs (for instance a count of bearing-rate changes) might do as well. Not tested.
- **Shortfall against the registration:** 528 Annex B periods were scored, not 600. The pack
  (count 1,350) holds 528 periods with a bearing sd of 1 degree; three shards at ordinal 550
  had nothing to do and failed. Nothing was regenerated. The quiet split is complete (300).
- The mix is the simulator's own error family, inside both models' training ranges. Range error
  is the only accuracy measure read; course and speed were not.
- One training seed; the stage 1b model's own track is not carried (spec 050).

## What follows (the owner's choice)

By the rule a cap at 0.1 from the stage 1b model is a candidate addition to the control under
messy errors, not an adoption: it needs the classical control for the probability first, and a
way to know when to apply it. Further training of a judge is not supported by this record.
December's Modal spending stands at 16.12 dollars of the 18 approved; nothing more is planned.
