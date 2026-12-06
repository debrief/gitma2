# A learned proposer inside `ctl`'s search: the free check (development, 2026-12-01)

**Not a registered result.** Owner 2026-12-01 chose to start Modal training of a proposer for
`ctl`'s search now, beside spec 045. Before any GPU spending, this checks what a proposer can
do with the model already trained (spec 016, seed 1, `results/gputrain-tlm-s1-43507401545`,
unchanged).

- **Runner** `run13` (`src/tma2/timelate/run13.py`, tests `tests/unit/test_run13.py`): per
  period `ctl` (C″'s start and a start from nothing, Annex B and broadened priors, declared at
  margin 1, quiet 0.01; equal to `carry.solve_ctl`), `u-s1` (the model's start added: its
  direct track with the spans read from its manoeuvre probability at 0.5, fitted and searched
  exactly as C″'s start), and `m-s1` (the model's start alone). The evidence judges every
  candidate in all three.
- **Data:** spent seed 341 (spec 016's test seed), periods 96 to 143 of five of spec 016's
  splits (specs 044 and 045 read 0 to 95), 48 a split. CI run 46601291019, plan
  `configs/timelate/tl-p-dev.json`, run `configs/timelate/runs/tl-p-dev.json`.
- **Tables:** `tables.md` (`scripts/research/tlp_tables.py`, from `summary.json` and the periods
  files).

## Reading

1. **No accuracy gain from adding the model's start.** `ctl` ÷ union in range: 0.957
   [0.914, 0.991] on Annex B (the union slightly *worse*), 1.047 correlated, 1.061 outliers,
   0.945 shifted, 1.000 quiet; every median per-period ratio 1.00. The union's first candidate
   comes from the model's start in 12 to 22 of 48 periods, but it finds more evidence than `ctl`
   by over 1 nat in only 2 to 5, and where it does the error does not fall: the evidence, not
   the search, is the limit (as specs 013 and 015 found).
2. **The model's start alone is about as accurate and 2 to 5 times faster.** `ctl` ÷ `m-s1` in
   range 0.86 to 1.04 with intervals containing 1 (correlated 0.861 [0.707, 1.025]: the widest
   loss), median ratio 1.00 everywhere; median speed-up 2.1 (quiet) to 4.7 (correlated). It
   falls short of `ctl`'s evidence by over 1 nat in 2 to 5 periods of 48, and in **13 of 48
   under the shifted prior**: outside its training statistics the model's spans are a worse
   start. This repeats spec 016's panel reading (a cheaper equal, not a better system) on fresh
   periods and under bearing errors.
3. **Held-course false manoeuvres unchanged** (1 of 48 for all three); one-manoeuvre targets
   called quiet unchanged or 1 to 2 fewer.

## What it means for GPU spending

A better-trained proposer cannot buy accuracy inside this search: the union already reaches
histories of higher evidence and they are not more accurate. What a proposer buys is time
(2 to 5 times here), and the case for training a new one is speed under conditions the
current model was not trained for (the shifted prior), not accuracy. Small samples: 48 periods
a split, one model seed; development only.
