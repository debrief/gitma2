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
