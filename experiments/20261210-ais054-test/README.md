# Spec 054 test record: the overnight AIS models on the sealed test days

Registered in `experiments/20261209-ais054-decision/` (bound at af5b9494, owner's card
2026-12-09: real AIS decides, Annex B reported). Seed 401; `ctl` run timelate 48425174503
(plan and run file byte-identical to the bound ones; soundness passed: reference efficiency
1.03 on tight rows). Models read once on CPU by `scripts/research/ais054_read.py`, ais-smooth by
`scripts/research/ais054_smooth.py` (start check 6e-5 to 4e-4 against the record). Tables:
`tables.md`.

## Rule outputs

| | split | ctl ÷ model | rule | output |
|---|---|---|---|---|
| G1 | real-test, 180 | 1.537 [1.367, 1.733] | gain if lower > 1 | gain |
| G2 | real-test, 180 | 1.540 [1.366, 1.737] | gain if lower > 1 | gain |
| G3 | real-test, 180 | 1.515 [1.345, 1.706] | gain if lower > 1 | gain |
| H1 | Annex B, 182 | 0.852 [0.709, 1.023] | harm if upper < 1 | not shown |
| H2 | Annex B, 182 | 0.846 [0.707, 1.003] | harm if upper < 1 | not shown (by 0.003) |
| H3 | Annex B, 182 | 0.867 [0.722, 1.025] | harm if upper < 1 | not shown |

**By the registered rule the large configuration shows a gain on real AIS target tracks: all
three seeds.** Annex B harm in range is not shown, but see below.

## Reading

- Real tracks: median per-period ratio 1.38 to 1.53; twice as bad in 7 to 8% of periods. The
  gain holds in every third of the bound (1.51 to 1.57 where tight). Course 1.42 to 1.44, speed
  1.66 to 1.70 better than `ctl`. C″ ÷ model 1.69 to 1.71; the true-history reference ÷ model
  about 2.0 (that reference's manoeuvres come from smoothed AIS and miss slow turns: no ceiling).
- The classical AIS-fitted smoother is a real competitor here: `ctl` ÷ ais-smooth 1.31
  [1.18, 1.45] (validation read 1.08). The models beat it by 1.16 to 1.21 [1.04, 1.34]: a
  smaller, still separated, margin. Much of the gain over `ctl` is a motion prior for real
  ships, which a classical smoother also captures.
- Wander twins: 1.26 to 1.31, but none where the bound is tight (0.86 to 0.95).
- Annex B: range not shown worse (H2 by 0.003); course 0.72 to 0.74 and **speed 0.52 to 0.54
  are worse, wholly below 1**, and twice as bad in about 30% of periods. Worst where the bound is
  tight (0.45 to 0.48). Not a system for simulated Annex B targets. ais-smooth is far worse there
  (0.28).
- The large model buys nothing: the warm-started stage-1b-sized arm (one seed) reads 1.59 on
  real, 0.87 on Annex B, course 0.87. Simulation-only stage 1b reads 1.08 [0.95, 1.23] on real:
  the AIS mix is the gain.
- Validation forecast held for real (1.46 to 1.47 → 1.51 to 1.54); Annex B was milder than on
  validation's 60 periods (0.72 to 0.80 → 0.85 to 0.87).

## Limits

- One engagement layout: simulated ownship that never keeps range, simulated bearings at 1°,
  real target tracks only. Real sensors, real ownship and bearing-error mismatch are untested.
- A network track is not the reported estimate under the constitution; carrying it needs an
  owner amendment (and an Annex B speed/course remedy, or a scope limited to real-like targets).
- Bootstrap by period; periods of one vessel and day are not independent (stride 40), so the
  intervals are somewhat narrow.
- The ais-smooth control starts from `ctl`'s stored track interpolated from every sixth row.
