# Spec 054 re-test decision record: the gated AIS model on unseen AIS days

**Binding** from the commit that adds this line (2026-12-10). Owner's card, 2026-12-10 07:48 UTC:
"Fix Annex B cost, then re-test". Nothing on the re-test's periods (spec 052's AIS pool test days
with engagement seed 405, Annex B on seed 405) had been read by any model before it bound.

## The system

`ais-ctl-sK-gate` stands for ctl unless spec 050's arc read-out is refused:

1. The arc model with Annex B's prior is fitted at the AIS model's manoeuvre spans (probability
   above 0.3), starting from the model's track, on ctl's edited problem.
2. If that fit is accepted (`run3.refit_acceptable`), the system reports **ctl's own track**.
3. If the fit fails or is refused, it reports **the AIS model's own track** (pass 4).

The gate is a classical test of whether the model's track fits Annex B's motion model. Nothing
learned decides it. Models: the small arm (6 × 256 warm-started from stage 1b on the thirds mix),
three training seeds:

| Seed | Config | Checkpoint sha256 |
|---|---|---|
| s1 | `configs/regress/ais-ctl.json` | 968a963f... |
| s2 | `ais-ctl-s2.json`, stream 403 | 7716714a... |
| s3 | `ais-ctl-s3.json`, stream 404 | 364ec8ab... |

The large models (`ais-big-s1..3`) with the same gate are reported beside.

The gate was found on validation seed 402 after the arc read-out alone left a course cost on
Annex B (`experiments/20261210-ais054-arc-dev/`). Both the design and the 0.3 threshold were
selected on those days, and this test exists to check them.

## What is decided

- **G1 to G3** (real-test, 180 periods planned; spec 052's pool test days, which were excluded
  from the sprint pool, so no model saw these days): `ctl` ÷ ais-ctl-sK-gate in range, period
  bootstrap. Gain for a seed if the lower limit is above 1.
- **N1 to N3, NC1 to NC3, NS1 to NS3** (Annex B, seed 405, 320 periods planned): `ctl` ÷
  ais-ctl-sK-gate in range, course and speed. Each is non-inferior if the lower limit is above
  0.90, the owner's 10% materiality line (Gate H).
- **Outcome.** The fix is shown if all 12 clauses hold. If G holds and any N fails, the result
  is "gain on real, Annex B cost not excluded", stated per quantity.

Periods whose arc fit is accepted equal ctl by construction: on Annex B this was 57 to 60 of 60 on
validation. They are counted, because the system's cost on Annex B targets is what is decided.
The count of refused periods and the ratio on them alone are reported beside.

Reported beside, with no rule: on real, wander twins and Annex B, `ctl` ÷ the arc read-out alone,
`ctl` ÷ the model's own track, `ctl` ÷ ais-big-sK-gate, `ctl` ÷ ais-smooth, and C″ ÷
ais-ctl-s1-gate. Course, speed and thirds of the bound are reported beside every ratio.

**Validation** (seed 402; the forecasts restate it):

| | s1 | s2 | s3 |
|---|---|---|---|
| Real, range / course / speed | 1.28 / 1.26 / 1.29 | 1.29 / 1.27 / 1.29 | 1.27 / 1.26 / 1.29 |
| Wander twins, range | 1.14 | 1.15 | 1.13 |
| Annex B, range | 1.00 | 0.97 [0.91, 1.00] | 0.97 [0.91, 1.00] |
| Annex B, course | 1.00 | 0.97 | 0.97 |
| Annex B, speed | 1.00 | 0.95 [0.87, 1.00] | 0.95 [0.86, 1.00] |

At 320 periods, speed's lower limit is forecast near 0.91, so NS2 and NS3 are the likeliest
clauses to miss.

## How it runs

1. `timelate.yml` on `configs/timelate/runs/ais054-retest.json` (identical to
   `run-ais054-retest.json` here): `ctl` and the stored systems on every period.
2. Once, on that record:
   - `scripts/research/ais054_arc.py` for the six models (arc and gate at 0.3, 0.5 and 0.7; only
     0.3 is decided);
   - `scripts/research/ais054_read.py` (own tracks);
   - `scripts/research/ais054_smooth.py`.

## Limits stated now

- **The network track is still reported.** On real targets about half the periods report the
  network's own track. Under the constitution that is not a reported estimate, so a pass supports
  an owner amendment and does not carry the model.
- **What the models have and have not seen.** Spec 052's calibration study read `ctl` on these
  test days at another seed (397) and another ownship. The models never saw them. Vessels can
  recur across days (ferries, for example).
- **One engagement layout.** The training ownship never keeps range. Real targets enter only
  through simulated ownship and bearings.
- **The reference is not a ceiling.** The true-history reference uses manoeuvres derived from
  smoothed AIS.

## Binds

- plan `configs/timelate/tl-054-retest.json` sha256: 5d377414d37c3008abb9480bb14f6d550c2596b65c14ecd4f2fd7d552079c80f
- run `configs/timelate/runs/ais054-retest.json` sha256: 0ca85f7c3586ed459a2e35c7f7ddd391d9acbdf40f81d4f37e2760841b991423
- engagements `configs/real/engage-054-retest.json` sha256: 944e0964a9a859b0024a2e6b35c92e8a0a17e5bb4aa5e86180cdcac51877a589
- read-out `scripts/research/ais054_arc.py` sha256: 8c767fdddf01a431c32034f6dc45b77c40266056dc2df06bc678e4b354fd21bb; reader `scripts/research/ais054_read.py` sha256: 17ee6f0f0eb370d83a1ea264bf67caad505522cbd970507433050acda78430ee
- checkpoints as above; large models as in `experiments/20261209-ais054-decision/`
