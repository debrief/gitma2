# Spec 052, development step 2: `ctl-w` with the wander in its track

Development only, on the same 97 periods as step 1: spec 049's validation days, spent seed 382.
The protocol (`protocol.md`) was committed before the run. Owner's choice 2026-12-05: "Re-run
ctl-w with wander in its track". Run: workflow run 47539409585 (Intel Xeon 6975P-C), results
branch `results/timelate-w-dev2-47539409585`, plan `configs/timelate/tl-w-dev2.json`. Read by
`scripts/research/wander_dev_read.py`. Every figure is in `summary.json`.

## The rule's outcome: stop, again

No `-m` system is eligible. The best on Annex B twins, `ctl-w-k0.25-m`, has a median ratio of
0.87 against the line of 0.95. So the rule stops before the real-track and wander-twin clauses
are reached.

## `ctl` ÷ system in range, per period

Above 1 means the `ctl-w` read-out is better. Each cell gives the geometric mean [95% day
bootstrap] and the median.

| System | Real | Annex B twins | Wander twins |
|---|---|---|---|
| `ctl-w-k0.25-m` | 1.26 [1.09, 1.39], 1.26 | 0.77 [0.62, 0.95], 0.87 | 0.88 [0.74, 1.01], 0.87 |
| `ctl-w-k0.5-m` | 1.12 [0.97, 1.29], 1.19 | 0.60 [0.47, 0.79], 0.71 | 0.94 [0.76, 1.12], 0.95 |
| `ctl-w-k1-m` | 0.91 [0.77, 1.10], 0.89 | 0.46 [0.38, 0.56], 0.54 | 0.80 [0.67, 0.95], 0.86 |
| `ctl-w-k0.25` | 1.06 [0.91, 1.21], 1.09 | 0.63 [0.50, 0.77], 0.71 | 0.85 [0.68, 0.99], 0.85 |
| `ctl-w-k0.5` | 0.93 [0.81, 1.10], 1.01 | 0.39 [0.30, 0.51], 0.48 | 0.75 [0.61, 0.87], 0.74 |
| `ctl-w-k1` | 0.63 [0.53, 0.75], 0.60 | 0.27 [0.20, 0.34], 0.29 | 0.57 [0.49, 0.66], 0.61 |

## What it shows

- **The posterior mean helps everywhere.** At every k and on every kind of target, the `-m`
  read-out beats the legs alone. The review's point was right: step 1 measured a read-out
  that could not follow wander.
- **On real tracks `ctl-w-k0.25-m` beats `ctl`.** It reads 1.26 [1.09, 1.39] in range, with a
  median of 1.26. It is better in 66% of periods and twice as bad in 12%. Course reads 1.06
  [0.99, 1.15] and speed 1.15 [0.95, 1.33]. In range every third of the bound is above 1:
  1.27 tight, 1.41 middle, 1.12 loose. By the real track's derived manoeuvres it reads 1.40
  on quiet periods, 1.08 on one or two and 1.11 on more.
- **On Annex B twins it costs.** Range reads 0.77 [0.62, 0.95], course 0.71 and speed 0.67.
  These targets have no wander, so any allowance for it costs information. The cost falls with
  k.
- **On wander twins it does not help.** Range reads 0.88 [0.74, 1.01]. This is the puzzle. The
  wander twins carry real development wander, yet `ctl-w-k0.25-m` gains on real tracks and not
  on them. Three explanations fit and none was tested:
  - the bank's wander is stronger than real wander (its upper quartile is about twice real
    targets'), so k = 0.25 is too small for it;
  - the twins' Annex B manoeuvres, which real tracks rarely make, are where `ctl-w` loses (as
    on the plain twins);
  - the real-track gain comes from something other than wander, such as the smoother's own
    structure in the "true" real track.
- Run time is about level: on real tracks the median is 80 s for `ctl` and 92 s for `ctl-w`.

## Cautions

- **The same 97 periods chose the design twice.** Step 1's review shaped step 2 from these
  periods, and the grid was extended down to 0.25 after step 1 showed a trend towards k = 0.
  The k = 0.25 figure is a development figure, not a confirmed one.
- **Run-to-run spread is large.** The legs-only read-out at k = 0.5 on real tracks read 0.82 in
  step 1 and 0.93 here. It is the same code, run on another CPU family. `ctl` itself agrees
  between the runs (median 0.0231 against 0.0233 on real tracks).
- The rule's twin clause (0.95) was set by me before the run. A clause that wander-free
  targets must cost under 5% is a choice, and it is what stopped the step.
