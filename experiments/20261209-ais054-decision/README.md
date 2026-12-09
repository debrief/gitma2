# Spec 054 decision record: the overnight AIS models on the sealed test days

**DRAFT, not binding.** It binds when seed 3's validation read is in, the owner has answered
how Annex B harm counts, and the digests below are filled and committed. Nothing on the sprint
pool's test days has been read.

## What is decided

Whether the large AIS-trained refining model (8 x 384, configs/regress/ais-big-s{1,2,3}.json,
three training seeds) beats `ctl` (`ctl-d1-q0.01`, the standing time-late system) in median
range error on real AIS target tracks of the sprint pool's 14 sealed test days (engagement seed
401, the training layout: ownship plans its legs on the bearing alone).

- **G1 to G3** (real-test, 180 periods planned): `ctl` ÷ ais-big-sK, period bootstrap. Gain for
  a seed if the lower limit is above 1. **The configuration shows a gain if all three seeds do.**
- **H1 to H3** (Annex B, seed 401, 200 periods planned): `ctl` ÷ ais-big-sK. Harm for a seed if
  the upper limit is below 1. How harm counts is the owner's (card of 2026-12-09); recommended:
  reported beside, not blocking.
- Reported beside, no rule: on real-test, wander-test and Annex B, `ctl` ÷ ais-ctl (stage 1b's
  size warm-started, one seed), `ctl` ÷ s1b (simulation only), `ctl` ÷ ais-smooth (classical
  AIS-fitted smoother, `src/tma2/timelate/aissmooth.py` sha256 0a464fc3...,
  `configs/timelate/aissmooth.json` sha256 8b684858...), and ais-smooth, C″ and the true-history
  reference (`history-fixed`) each ÷ ais-big-s1. Course and speed and thirds of the bound beside
  every ratio.

Validation (seed 402, `experiments/20261209-ais054-val/`): G 1.46 / 1.47 (seed 3 pending),
H 0.72 / 0.80. The forecasts are restatements of that read.

## How it runs

1. `timelate.yml` on `configs/timelate/runs/ais054-test.json` (copied from
   `run-ais054-test.json` here when this binds): `ctl` and the stored systems on every period.
   Real and wander splits ask for 180 periods; if the test days hold fewer, the empty shards
   fail and the record is scored through `tlmerge.yml`, as on validation.
2. `scripts/research/ais054_smooth.py` (ais-smooth from `ctl`'s stored track) and
   `scripts/research/ais054_read.py` (models on CPU, pass 4 read) on the record, once.

## Binds (to fill)

- plan `configs/timelate/tl-054-test.json` sha256: TBD
- checkpoints: ais-big-s1 d2347915..., ais-big-s2 891f0179..., ais-big-s3 TBD, ais-ctl
  968a963f..., s1b 9e875ff7...
- reader and smoother scripts at commit: TBD

## Limits stated now

- One engagement layout (no range keeping); real targets only through simulated ownship and
  bearings.
- A network track is not a reported estimate under the constitution; a gain here supports an
  owner amendment, it does not carry the model.
- The true-history reference uses manoeuvres derived from smoothed AIS (blind to slow turns), so
  it is not a ceiling on real tracks.
