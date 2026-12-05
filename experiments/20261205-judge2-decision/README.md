# Spec 051, the trained judge: decision record (2026-12-05)

Registered before any training, and before seeds 394 and 395 were generated anywhere. The
protocol is `configs/judge/protocol-2.json`; `registration.json` states it in the linter's form
(`tma2-reglint`: no errors, three warnings answered below).

## A departure, and whose

The first registration (`../20261204-judge-decision/`) said: if the free check does not hold,
option 1 stops and nothing is spent. Its test (`../20261204-judge/`) read **harm** by the rule.
On 2026-12-05 the owner chose "Train a judge for the job (about $5)" on a decision card that
said so. This registration is that departure. It does not re-read seed 392.

## What is trained

One run, `configs/regress/judge-ft.json`: the stage 1b refining model, fine-tuned from its
weights with the manoeuvre output's loss weighted ten times as heavily, on stage 1b's mix plus
the two errors it had never met (an untold bearing sd, a slow bias;
`configs/regress/judge-mix.json`). At most 4 h 30 min on a T4 with four cores: at most $4.06 by
the ledger, taking December to at most $16.75 of the $18 now approved.

## The rule

For a model at the threshold chosen for it on validation seed 394 (highest threshold whose cost
has its lower limit at or above 0.95 under clean, untold-sd and all-four errors):

- **holds**: under all four errors the control at matched misses, by its evidence margin and by
  the null rule, gives a manoeuvre to more quiet periods (E1) and invents more manoeuvres (E2),
  each wholly above 1; and the capped control's range error is within 5% of the control at
  margin 1 under each of the three conditions (C1 wholly above 0.95).
- **harm**: range error against the control at the *matched* margin wholly below 1 anywhere.
- **training shown**: the trained judge holds, and the untrained model either does not or is
  beaten directly on invented manoeuvres at no more misses.

Otherwise not shown, and the learned judge stops.

## What changed from the first registration, and why

- **The harm clause** read C1 against margin 1 wholly below 1. Post hoc on seed 392
  (`../20261204-judge/posthoc/curve.md`) that fires for nearly any cap: removing one real
  manoeuvre and no false one reads below 1 by construction. Harm is now read against the
  control at matched misses; the cost against margin 1 is still bounded by the 0.95 line. The
  old clause is reported beside. This loosens the rule and is said so here, before any result.
- **The threshold** is chosen by rule on a validation seed, not read off a development seed.
- **A second classical comparator**, the null rule at matched misses, must also be beaten.
- **The untrained model** is scored beside at its own threshold, so the $4 has a control.
- 600 Annex B test periods (400 before).

## Development readings entered as tuning (spent seed 392, untrained model, cap at 0.1)

E1 1.49 [1.25, 1.82], E2 1.105 [1.03, 1.19], against the null rule 1.91 and 1.21; C1 0.966
[0.939, 0.990] clean, 0.971 [0.947, 0.993] sd not told, 1.019 [0.992, 1.051] all four;
C1 matched 0.981 [0.943, 1.022] clean. No threshold of the old grid passed the cost line on
that seed for either model.

## Linter warnings answered

- L7 on C1: the cost line is about a coin's toss at this size (forecast in the protocol). It is
  kept because it is the line promised to the owner; the test was enlarged to 600 periods; if
  the rule returns "not shown" by a hair the outcome is reported as the rule's.
- L7 on C1_matched and L6: the harm clause only declares harm it can prove; the cost is bounded
  by C1's cost clause, not by this one.
- L12: forecasts are restatements of the post-hoc curve, and labelled so.

## Limits known beforehand

As the protocol lists. The largest: the test's error conditions lie inside the trained judge's
training ranges, so nothing here is a mismatch test for it; one training run; the model knows
how often targets are quiet (15%) and the control assumes 1% (E2 does not depend on it; no
control told the share is run); real tracks are not read (spec 049's finding that simulation
flatters the control applies to this study too, in an unknown direction).

## Digests

| File | SHA-256 |
| --- | --- |
| `configs/judge/protocol-2.json` | `d3baac646d3deb0c7392406e932026a2880352f2f8261fcc1c1f16b827775cbd` |
| `configs/regress/judge-ft.json` | `8b6388f4e9bfb150d3585af55f4df7fdced05424aa93db4dc8c29ae331e753f8` |
| `configs/regress/judge-mix.json` | `2b42491ef26dd91e90d0a24fc1e477bd8091aed503138486c187938550598b82` |
| `scripts/research/judge2.py` | `a8d47a9b7baf605730b01c18e0d04eb46689a500413f3e8c1180b0d36b4a4040` |
| `scripts/research/judge_fresh.py` | `283c3f915a72ccc4b0fa9c9f43319397dbb9ae77156d315d02a5839b9a23d825` |
| `scripts/research/judge_step0.py` | `37bdd1d251717a48dce9694861bd96aa1715940a8191953a35e3f3621c8eccb1` |
| `scripts/research/nullscan_fresh.py` | `bece6861e8a826fc4028f0055919bdbe336b6795dc92c72fb1981555db3833d1` |
| `scripts/research/nullscan_margins.py` | `78c71829e665abb5ec0dce0bb395da73b630d2e67c6f07db460ea37b674d444e` |
| `scripts/research/rf_readout.py` | `9f8263bc8609440ce3e9914ed7a93da1089f07c2468966ce39eef99af1dfdfa6` |
| `src/tma2/regress/period_data.py` | `47ad134cc4672c14315d14991a867490967ee5c92a44fabb89bef2c2d08037fb` |
| `.github/workflows/judge.yml` | `b65b6c877ec331b0449dab78d5b242674b4371f8bdff5c6ee40d48066e8d6125` |

The run files `configs/judge/runs/validation.json` and `test2.json` name the splits now and the
trained weights (branch, directory, SHA-256) once the run exists; nothing else in them changes.
Starting weights: `9e875ff73a72eea0c62868446b358efd93983a616c5d9558ed26120d6ee0bb09`.
