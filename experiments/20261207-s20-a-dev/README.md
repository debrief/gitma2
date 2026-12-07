# Note 20, design A: development read on real and simulated periods

Judge: the pilot (`results/gputrain-s20-a-pilot-47711195825`, $0.73). Base: `ctl-d1-q0.01`
tracks stored by `timelate/s20-dev` (spent seed 396; merged by `tlmerge/s20-dev`, results
`results/timelate-s20-dev-47724893328`). Read by `scripts/research/s20_read.py`
(`s20-read.json`); preference by `scripts/research/s20_pref.py`.

**Re-ranking ctl's bearing-equivalent class gains nothing.** The best constant λ is 1 in every
period of every split; ctl ÷ judge in range 1.000 real (130 periods), 1.000 calibrated twin
(130), 1.012 [1.000, 1.031] Annex B (58), 1.002 shifted (59); medians 1.00; course and speed
within 0.95 to 1.003.

**But on real tracks the judge prefers the truth to ctl's track** (both scored as candidates):

| Split | Periods | Truth preferred | Where ctl's error is above its median |
| --- | --- | --- | --- |
| Real (val days) | 130 | 0.59 | 0.77 |
| Calibrated twin | 130 | 0.43 | 0.54 |
| Annex B | 60 | 0.43 | 0.43 |
| Shifted | 62 | 0.16 | 0.13 |

Reading: scaling ctl's track along its own bearing lines puts kinks at the ownship's turns,
which the judge rightly rejects, so the class around ctl never holds a truth-like candidate.
The signal on real tracks would need other smooth candidates (ctl's alternative histories,
refitted) to act on. Development data only; the preference is computed with the truth.

## Step 2: the judge chooses among ctl's own histories (owner 2026-12-07)

`s20alt/dev` (run 47889562287; `scripts/research/s20_alt.py`, results
`results/s20alt-dev-47889562287`) stored, for 130 real and 130 calibrated-twin validation
periods, every history `ctl` weighs: its pooled candidates (up to 10) and the declared one's
elimination path, with `ctl`'s own declaration re-run in the same job (it differs from the
stored run by up to about 0.8 km on another CPU family, so it is the base here). Read by
`scripts/research/s20_altread.py` (`alt-read.json`); ctl ÷ choice in range, paired per period.

| Choice | Real (130) | Calibrated twin (130) |
| --- | --- | --- |
| Judge alone | 0.456 [0.368, 0.562], median 0.51 | 0.365 [0.282, 0.471] |
| Judge + evidence (equal weight, not tuned) | 1.069 [0.944, 1.206], median 1.00 | 0.887 [0.788, 0.997] |
| Best in hindsight (oracle) | 2.376 [2.102, 2.708], median 1.94 | 2.164 [1.934, 2.424] |

The judge alone leaves `ctl`'s choice in 95% of periods and is twice as bad: it cannot see the
bearings, so it prefers smooth histories that fit them badly. Added to the evidence it is not
separated from `ctl` on real tracks and harms on the twin. By the owner's rule (retrain only
if the pick helps on real tracks with no loss on the twin) nothing more is spent. The headroom
among `ctl`'s own histories is large (about 2.4 in range), so choosing is the limit, as specs
013 to 016 found for the evidence; a judge trained on deformations does not supply it.
