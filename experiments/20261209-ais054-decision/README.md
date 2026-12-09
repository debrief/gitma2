# Spec 054 decision record: the overnight AIS models on the sealed test days

**Binding** from the commit that adds this line (2026-12-09 23:00 UTC). Owner's card, 2026-12-09
22:53 UTC: "Real AIS decides, Annex B reported". Nothing on the sprint pool's test days had been
read before it bound.

## What is decided

Whether the large AIS-trained refining model (8 x 384, configs/regress/ais-big-s{1,2,3}.json,
three training seeds) beats `ctl` (`ctl-d1-q0.01`, the standing time-late system) in median
range error on real AIS target tracks of the sprint pool's 14 sealed test days (engagement seed
401, the training layout: ownship plans its legs on the bearing alone).

- **G1 to G3** (real-test, 180 periods planned): `ctl` ÷ ais-big-sK, period bootstrap. Gain for
  a seed if the lower limit is above 1. **The configuration shows a gain if all three seeds do.**
- **H1 to H3** (Annex B, seed 401, 200 periods planned): `ctl` ÷ ais-big-sK. Harm for a seed if
  the upper limit is below 1. By the owner's choice, harm is reported beside the
  decision and does not block it.
- Reported beside, no rule: on real-test, wander-test and Annex B, `ctl` ÷ ais-ctl (stage 1b's
  size warm-started, one seed), `ctl` ÷ s1b (simulation only), `ctl` ÷ ais-smooth (classical
  AIS-fitted smoother, `src/tma2/timelate/aissmooth.py` sha256 0a464fc3...,
  `configs/timelate/aissmooth.json` sha256 8b684858...), and ais-smooth, C″ and the true-history
  reference (`history-fixed`) each ÷ ais-big-s1. Course and speed and thirds of the bound beside
  every ratio.

Validation (seed 402, `experiments/20261209-ais054-val/`): G 1.46 / 1.47 / 1.47,
H 0.72 / 0.80 / 0.73. The forecasts are restatements of that read.

## How it runs

1. `timelate.yml` on `configs/timelate/runs/ais054-test.json` (copied from
   `run-ais054-test.json` here when this binds): `ctl` and the stored systems on every period.
   Real and wander splits ask for 180 periods; if the test days hold fewer, the empty shards
   fail and the record is scored through `tlmerge.yml`, as on validation.
2. `scripts/research/ais054_smooth.py` (ais-smooth from `ctl`'s stored track) and
   `scripts/research/ais054_read.py` (models on CPU, pass 4 read) on the record, once.

## Binds

- plan `configs/timelate/tl-054-test.json` sha256: de23aa54726b83289b22c3e2bd52cd800bab8f270765df5d37e56c95ae25cf0f
- run `configs/timelate/runs/ais054-test.json` sha256: 765f7d9b321dbc3edb96987783b327deda6fe4e0d676ccde77140360f8635804
- checkpoints: ais-big-s1 d2347915..., ais-big-s2 891f0179..., ais-big-s3 d8fd65f6..., ais-ctl
  968a963f..., s1b 9e875ff7...
- reader `scripts/research/ais054_read.py` sha256 17ee6f0f0eb370d83a1ea264bf67caad505522cbd970507433050acda78430ee; smoother runner
  `scripts/research/ais054_smooth.py` sha256 ebbe016762afa3db962d701c3b3b512ca04a79d8e5719deacef227bebd436a25; code at commit cccf5b055b3ea773153707f3ceca04770b049343

## Limits stated now

- One engagement layout (no range keeping); real targets only through simulated ownship and
  bearings.
- A network track is not a reported estimate under the constitution; a gain here supports an
  owner amendment, it does not carry the model.
- The true-history reference uses manoeuvres derived from smoothed AIS (blind to slow turns), so
  it is not a ceiling on real tracks.
