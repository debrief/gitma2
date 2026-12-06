# Spec 049 development run: `ctl` on real tracks and their Annex B twins

Development data only (seed 348, development days); no registered result. CI run
47285236368 at 454752d, plan `configs/timelate/tl-r-dev.json`, results branch
`results/timelate-r-dev-47285236368`. 100 real periods and their 100 twins (same ownship,
starting state, bearing noise and dropouts). Readings by
`scripts/research/real_dev_run.py` into `summary.json`; per-period median relative range
error; period bootstrap (the registered study bootstraps over source days).

| reading | geometric mean [95%] | median ratio | ×2 better / worse |
|---|---|---|---|
| R1 `ctl` real ÷ twin | 2.25 [1.65, 3.05] | 2.21 | 0.54 / 0.18 |
| R1, real periods with no derived manoeuvre (55) | 1.56 [1.03, 2.37] | 1.25 | 0.42 / 0.25 |
| R1, real periods with one or more (45) | 3.50 | 4.73 | 0.69 / 0.09 |
| R2 C″ ÷ `ctl`, real | 1.47 [1.21, 1.77] | 1.22 | 0.33 / 0.11 |
| R2 C″ ÷ `ctl`, twin | 5.96 [4.52, 7.93] | 5.48 | 0.74 / 0.01 |
| `ctl` ÷ true-history reference (`history-map`), real | 0.67 | 0.68 | |
| `ctl` ÷ `history-map`, twin | 1.28 | 1.12 | |

Median per-period range error: `ctl` 0.026 real, 0.011 twin; C″ 0.040 real, 0.068 twin.

Manoeuvres: real periods carry 1.19 derived manoeuvres on average; `ctl` declares 3.08 and C″
2.36; on the 55 real periods with none derived, `ctl` declares one or more in 84%. Twins: 4.03
true, `ctl` 3.88, C″ 3.76.

What this says (development, one seed, 100 periods):

- `ctl` is about twice as bad on real tracks as on Annex B targets started from the same
  state, mostly where the real target manoeuvres, and somewhat even where it does not.
- `ctl`'s lead over C″ shrinks from about 6 to about 1.5 on real tracks.
- On real periods `ctl` declares manoeuvres the derived table does not have (the table counts
  only turns of 10° or more and speed changes of 0.5 m/s: some of these are real wander).
- The reference told the derived history is *worse* than `ctl` on real periods: the arc model
  at the derived times does not describe real tracks, so it is no reference there. R3 (a search
  under a re-fitted prior) and any "headroom" reading on real data cannot lean on it.

Fault found and fixed after this run: the engagements put the manoeuvre table at the top of
`meta`, but the whole-period bound reads `parameters.target_manoeuvres`. Both bounds in this run
assumed a target at constant velocity, so the run's efficiencies and bound strata are invalid
(errors are not: no system reads the bound). Fixed in `real/engage.py` (real periods get the
derived table at constant rates; the bound on real periods is approximate) with a test.
