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

Reading (corrected by review): the null is by construction. Every training negative kinks at
the ownship's turns and the features include the ownship's velocity change, so the judge learned
that shortcut and λ = 1 wins for any base track; the 0.87 measures it. The class around `ctl`
does hold g = log(r_true / r_ctl), but 57 constants and 255 random draws do not search for it.
The preference figures are weak: 0.59 of 130 is about two standard errors from 0.5, and 0.77 is
conditioned on a quantity defined from the truth. Development data only.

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

The judge alone is a constant rule: it picks the no-manoeuvre history in 130 of 130 real and
128 of 130 twin periods (it keeps `ctl`'s choice in about 5%); it cannot see the bearings, and
the truth never outscores every candidate (0 of 130). Added to the evidence it is not
separated from `ctl` on real tracks and harms on the twin; no weight rescues it (over 0.01 to 3,
real peaks at 1.063 [0.96, 1.17], twin at most 0.99; restricted to the declared count 1.09
[0.97, 1.22] and 0.92). By the owner's rule (retrain only
if the pick helps on real tracks with no loss on the twin) nothing more is spent. The best-in-hindsight 2.4 is an upper limit that picks among about 14 refits by the error it is
scored on (it is about 4 times better than the record's true-history reference); the best of
`ctl`'s top three by evidence is 1.19 [1.10, 1.29] real and 1.18 twin, a random pick 0.83 and
0.76: about 1.2 is the usable figure. Review: `review.md`.
