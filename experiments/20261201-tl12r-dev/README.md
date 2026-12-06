# Spec 045 development: `ctl` with bearing-error models inside its search (spent seed 341)

**Development data, not a result.** CI run 46594893540 (`configs/timelate/runs/tl-s-dev.json`,
plan `configs/timelate/tl-s-dev.json`): ordinals 48 to 95 of six of spec 016's splits (48
periods a split), `ctl` and five variants (`whiten`, `huber`, `huber-raw`, `bias`, `all`), each
read at the standing declaration and at its own, fixed beforehand on spent seed 340
(`experiments/20261201-tl12r-tune/`). `summary.json` is the CI record re-read at those
declarations by `scripts/research/tlr_rescore.py` (which reproduces `tma2-tlscore` exactly on
the tuning record); `tables.md` by `scripts/research/tlr_tables.py`. Error arrays stay on
`results/timelate-tl-s-dev-46594893540`.

## Outcome by the plan's rule: no `ctl-robust`; step b stops at development

Only `whiten` is eligible (no harm on Annex B or held course), and its pooled mismatch gain in
range is 0.998, against the 1.05 the rule asks for. `huber` and `huber-raw` fail the harm screen on
Annex B range (0.861 and 0.869, intervals reaching 1.008 and 1.017) and held-course course;
`bias` and `all` fail it on nearly every quantity. Nothing is registered; seeds 378 and 379 stay
claimed and unused.

## Reading (critical)

1. **Whitening is `ctl` almost everywhere.** It acts only where the correlated share is at
   least 0.2, the same switch as `ctl`'s widened sd, so on every split but the correlated one
   it gives the same answer (`ctl` better in 2 to 7% of periods, median ratio 1.00). On the
   correlated split it is level: 0.943 [0.704, 1.222], median 0.96, either side better about
   half the time. The exact likelihood buys nothing over `ctl`'s widened sd at this size.
2. **Huber is not better than editing wild bearings.** With outliers `ctl` ÷ `huber` is 1.159
   [0.964, 1.423] (2%) and 0.982 (5%), not separated, and it costs on clean Annex B data (0.861,
   ctl better in 56% of periods, a tail: trimmed 0.88). Without editing (`huber-raw`) it is no
   different: the editing already removes what Huber down-weights.
3. **The slow-bias model is harmful.** On held course `ctl` ÷ `bias` is 0.558 [0.402, 0.757]
   and its false-manoeuvre rate rises from 0.062 to 0.104; it does not help even on the bias
   split (0.813 [0.635, 1.012]). A low-order bias over the period is nearly the same signal as
   the geometry that carries range, so fitting it takes range information away. Untested; the
   bias estimates are stored for a check.
4. **Small numbers.** 48 periods a split, one seed; the held-course false rate rests on 48
   quiet periods (3 against 1 for `whiten`), and the outlier split's "false 0.50" on 2 quiet
   periods.

What it means: `ctl`'s classical patches (wild-bearing editing and a widened sd above a correlated
share of 0.2) already take what these likelihoods offer on spec 016's error family. What remains
under mismatch (spec 016's control ÷ true-history reference) is not in the bearing likelihood.
