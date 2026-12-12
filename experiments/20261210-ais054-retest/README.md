# Spec 054 re-test record: the gated AIS model on unseen AIS days

Registration: `experiments/20261210-ais054-retest-decision/` (bound a8daf427). Scored once.

- **ctl run:** `timelate.yml` run 48617525548, scored through `tlmerge.yml` run 48663421975.
  Soundness passed (reference efficiency 1.02). 180 real periods, 180 wander-twin periods and
  181 Annex B periods were scored.
- **Read-outs:** `ais054read.yml` run 48674164480 (one job per model and split; files in
  `readouts/`). Checkpoint digests match the registration.

## Rule outputs (ctl ÷ ais-ctl-sK-gate, gate at 0.3)

| Clause | Seed 1 | Seed 2 | Seed 3 | Line |
|---|---|---|---|---|
| G real-test, range | 1.179 [1.063, 1.304] gain | 1.173 [1.059, 1.298] gain | 1.213 [1.093, 1.348] gain | lower > 1 |
| N Annex B, range | 0.939 [0.882, 0.990] **fail** | 0.957 [0.909, 0.997] pass | 0.936 [0.877, 0.990] **fail** | lower > 0.90 |
| NC Annex B, course | 0.928 [0.870, 0.981] **fail** | 0.934 [0.873, 0.985] **fail** | 0.912 [0.846, 0.972] **fail** | lower > 0.90 |
| NS Annex B, speed | 0.932 [0.873, 0.985] **fail** | 0.961 [0.919, 0.995] pass | 0.929 [0.869, 0.984] **fail** | lower > 0.90 |

**Outcome by the registered rule: gain on real, Annex B cost not excluded.** The cost is in all
three quantities for seeds 1 and 3, and in course for seed 2. Every Annex B upper limit is below
1, so a cost of about 4 to 9% is shown. The fix is not shown.

## Reported beside

| | Real, range / course / speed | Annex B, range / course / speed | Wander, range |
|---|---|---|---|
| Model's own track, seeds 1–3 | 1.40–1.43 / 1.25 / 1.66 | 0.86–0.87 / 0.62–0.63 / 0.64–0.65 | 1.40–1.43 |
| Arc read-out alone (0.3), seed 1 | 1.16 / 1.15 / 1.41 | 0.86 / 0.87 / 0.84 | 1.15 |
| ais-big-sK-gate | 1.13–1.19 (lower 1.01–1.04) | 0.95–0.98 / 0.92–0.96 / 0.91–0.96 | 1.20–1.23 |
| ais-smooth | 1.01 [0.90, 1.13] / 1.01 / 1.25 | 0.26 | 1.06 |
| C″ | 0.78 | 0.48 | 0.69 |

Refused arc fits:
- Annex B: 6 to 10 of 181 (about 4%); on validation it was 1 to 3 of 60.
- Real: 91 to 97 of 180.

## What it says

1. **Validation was optimistic.** The gate was chosen on validation, where it read 1.27 to 1.29
   on real and 0.97 to 1.00 on Annex B. On fresh data it reads 1.17 to 1.21 and 0.94 to 0.96.
2. **The gain is the model's track on the refused half.** Every median is 1.00, because accepted
   periods are ctl by construction.
3. **The Annex B cost sits in the few refused periods.** About 4% of Annex B periods cost about
   6% overall, so on those periods the model's own track is several times worse than ctl. The
   gate falls back to the model exactly where it should not.
4. **The trade is between gain and cost.** The model's own track gives the largest real gain
   (1.40) at the largest Annex B cost (course 0.62). The gate keeps about half the real gain and
   removes most of the cost, but not all of it.
5. **On these days ais-smooth is level with ctl in range** (1.01). On the sprint test days it
   read 1.31, so the classical control's gain depends on the pool.
6. **Large and small models gate alike.** Size still buys nothing.

## Deviations

- **Annex B scored 181 periods, not 320.** The generated pool at count 4000 holds 204 periods
  with σ = 1°, so the shards from ordinal 204 found nothing and failed. The record was scored
  through `tlmerge.yml`. This was found from the run's failures, before any model was read.
- **The read-outs were scored on CI.** A first local run died with the container after one
  split; its partial output was not used.
