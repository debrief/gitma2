# Spec 051: decision record (2026-12-04)

Registered before seed 392 was generated anywhere. The protocol is
`configs/judge/protocol.json`; `registration.json` states it in the linter's form
(`tma2-reglint`: no errors).

**The candidate**: the standing control's declaration at margin 1, capped by the number of runs
of spec 050's stage 1b model's manoeuvre probability above 0.3. **The rule**: it holds if, under
all four bearing errors, the control at the matched margin gives a manoeuvre to more quiet
periods than the candidate (E1, interval wholly above 1) and invents more manoeuvres on Annex B
periods (E2, wholly above 1), and the candidate's range error is within 5% of the control's
under clean, untold-sd and all-four errors (C1, wholly above 0.95). Otherwise not shown; nothing
is trained or spent unless it holds.

## Why these settings

From step 0 on spent seed 341 (`experiments/20261204-judge-step0/`): the threshold 0.3 is the
one that moved misses least (104 against 101 under all four errors, 61 against 57 clean) while
taking quiet false manoeuvres from 0.387 to 0.093. It was read on those periods, so the test's
figure is expected to be smaller. Tuning readings in the registration: E1 3.0 (0.280 ÷ 0.093,
150 quiet periods), E2 2.1 (54 ÷ 26, 100 periods), C1 1.003 clean, 1.057 sd not told, 1.104 all
four (sd of the log ratio 0.35 to 0.51).

## Linter warnings answered

- L12 (three forecasts written the day of their source run): they are restatements of step 0,
  shrunk for the threshold's selection, and are labelled so here.
- C1 on clean data: the tuning point (1.003) is 0.054 above the line in logs against a planned
  half-width of 0.035 to 0.050 at 400 periods. It should pass, not by much.

## Limits known beforehand

As the protocol lists: the conditions share periods; part of a quiet-target gain is the model's
prior on how often targets are quiet (E2 does not depend on it); two detectors that must agree
have fewer false alarms by construction (hence the matched margin); the control here starts
from nothing, without C″'s start; one model. The sd entered for E1 and E2 in the registration
is a binomial approximation scaled to a per-period sd; their intervals come from the period
bootstrap.

## Digests

| File | SHA-256 |
| --- | --- |
| `configs/judge/protocol.json` | `a0a9b48fb6c383ad9f4ad7a74c5b4584364207b4d079ffc9b11f627b0fe84f76` |
| `configs/judge/runs/test.json` | `dfb6b20b6962741ca7f83f5a0a9f1a5025ea9b4aad057fcb3a90c5a1df7f6725` |
| `scripts/research/judge_fresh.py` | `283c3f915a72ccc4b0fa9c9f43319397dbb9ae77156d315d02a5839b9a23d825` |
| `scripts/research/judge_step0.py` | `37bdd1d251717a48dce9694861bd96aa1715940a8191953a35e3f3621c8eccb1` |
| `scripts/research/nullscan_fresh.py` | `bece6861e8a826fc4028f0055919bdbe336b6795dc92c72fb1981555db3833d1` |
| `scripts/research/nullscan_margins.py` | `78c71829e665abb5ec0dce0bb395da73b630d2e67c6f07db460ea37b674d444e` |
| `scripts/research/nullscan_dev.py` | `e2f488b7e9e3534a4febc688d10f3d81cfae52cabdad78780903c91712dbea2e` |
| `scripts/research/ghost_audit.py` | `928ac607197a25d832aa889a4291b6b8e8c1f17cde3ac32870c0959af0493513` |
| `scripts/research/ghost_common.py` | `82dd0a8751e44413d43771c381a96ca577b94c064004054c248abb728e16cbde` |
| `scripts/research/rf_readout.py` | `9f8263bc8609440ce3e9914ed7a93da1089f07c2468966ce39eef99af1dfdfa6` |
| `scripts/research/rf_stage1.py` | `4a15f74b96661125b4677111278111941cdafb3b007497247195cefe9d7c7125` |
| `.github/workflows/judge.yml` | `ead40b7c8daec03c5d9f1c07eb5b1e128d4187bd061d63218b00221247c6900f` |

Model weights: `s1b` `9e875ff73a72eea0c62868446b358efd93983a616c5d9558ed26120d6ee0bb09` (checked by the workflow); `tlm-s1` from `results/gputrain-tlm-s1-43507401545`.
