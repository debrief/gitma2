# Spec 041 (harden the cut control): what is fixed before fresh seed 375 is generated

Written 2026-11-29 after development on spent seed 321 (`../20261129-hc-dev/`) and a check on
spent seed 374 (`../20261129-hc-check/`), before any data of seed 375 exist. Nothing is trained.
The files in [bound.json](bound.json) are bound by digest and not edited afterwards.

## The registered system

`cut-hard`: the cut control of spec 039 with its declaration at margin 5 and quiet probability
0.5, no gate, the full search (`tma2-hpredict --kind cut --cut '{"margin": 5, "quiet": 0.5,
"gate": null}'`). Chosen on seed 321 by a rule committed before those runs were read. Scored
beside: `cut-ctl` (margin 1, quiet 0.01: unchanged), `cut-hard-warm` (the same declaration, each
scored moment started from the previous one's declared history; secondary), C″, C″-robust, C
with edited bearings, the solve told the true manoeuvre times (T0), the fine-tuned regressors.

## Runs (each once)

| | Data | Run |
|---|---|---|
| Manoeuvring | seed 375, MAN2 ranges, 500 engagements, clean and `all-central` | `headroom/hc-test-man` |
| Held course | seed 375, held-course ranges, 300 engagements, clean, `all-central`, `corr-central`, `out-central` | `headroom/hc-test-held` |
| Omission costs (for detectable changes) | the manoeuvring data | `sl/hc-test-omit` |
| Which held-course engagements have a target change | the held-course data, clean | `sl/hc-test-scan` |

## The trade rule (FR-031), applied by `scripts/research/hc_rules.py`

Intervals are 95% engagement bootstraps.

- (a) `cut-hard` − `cut-ctl`, the paired difference in the share of held-course engagements
  with at least one declared manoeuvre at a scored moment under `all-central`, lies wholly
  below 0.
- (b) On clean and on `all-central` manoeuvring data, `cut-hard` ÷ `cut-ctl` in range (per
  engagement, median absolute log range error over the scored rows; geometric mean) is not
  wholly above 1.05.
- (a) and (b): **hardened preferred**. (a) without (b): **unhardened kept**. Otherwise:
  **undecided**.

"Preferred" means preferred to the unhardened cut control as a real-time candidate. It carries
nothing: C″ stands unless the owner says otherwise.

## Reported beside, not decided

- False-declaration rates for every system under all four conditions, with intervals; declared
  manoeuvres a row.
- Every system ÷ T0 in range, course and speed, with the median per-engagement ratio and the
  shares twice as bad and twice as good, overall and by thirds of the range bound; C″-robust ÷
  `cut-hard`; `cut-hard-warm` ÷ `cut-hard`.
- One-to-one matching: changes missed, among detectable (omission cost at least 25 clean, 115
  primary) and undetectable ones, by time since the change; declared spans matched to no change;
  the chance rate.
- Course and speed for `cut-hard` ÷ `cut-ctl` (the rule reads range only).

## Forecasts (from two spent seeds, so restatements more than predictions)

| Quantity | Seed 321 | Seed 374 | Forecast for 375 |
|---|---|---|---|
| Held course, primary: `cut-ctl` | 0.596 | 0.597 | about 0.60 |
| Held course, primary: `cut-hard` | 0.269 | 0.295 | 0.25 to 0.33 |
| (a) paired difference | −0.33 | −0.302 [−0.376, −0.228] | wholly below 0 |
| Held course, clean: `cut-ctl` → `cut-hard` | 0.20 → 0.01 | 0.15 → 0.02 | 0.15 to 0.20 → under 0.03 |
| `cut-hard` ÷ `cut-ctl`, range, clean | 1.042 [1.010, 1.080] | 1.052 [1.009, 1.096] | about 1.05, interval containing the line |
| the same, primary | 1.049 [0.993, 1.108] | 1.023 [0.976, 1.072] | 1.02 to 1.05 |
| (b) | holds | holds | holds, with a real chance of failing on clean data (the point sits on the line) |
| Outcome | | preferred (rehearsal) | **hardened preferred** |
| C″-robust ÷ `cut-hard`, range | | 1.27 clean, 1.29 primary | 1.2 to 1.35 |
| `cut-hard-warm` ÷ `cut-hard`, primary | | 1.077 [1.013, 1.145] | 1.03 to 1.10 |

## Known limits, stated beforehand

- The setting was chosen at the edge of the 5% line; (b) may fail on clean data by sampling.
- The rule reads range. On seed 321 the hardening cost 5% in course and 7% in speed on clean
  data; on seed 374, 5% and 3%.
- Under the primary condition three in ten held-course engagements still get a false manoeuvre.
  A gate on a whole-history split scan at 115 took this to 0.04 on seed 321 but cost 9% in range
  on clean data; a threshold that follows the estimated error was not tried.
- Matching at ±120 s finds about three in ten changes by chance; miss rates are flattered for
  every system.
- The cut control was built on this generator; no split lies outside its broadened prior.
  Bearings lost in ownship's turns are not simulated.
- An estimate costs about 20 s on a CI runner; the warm start saves a quarter to two fifths and
  costs accuracy under the primary condition.
