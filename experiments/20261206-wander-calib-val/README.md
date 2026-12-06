# Spec 052 calibration: validation (seed 396, fresh pool)

130 periods on the fresh pool's 5 validation days. Solved by run 47655250391. Scored by tlmerge run 47664350852 (`configs/timelate/merges/wcal-val.json`).
The run file asked for 140 periods at stride 3, and the pool holds 402. So the last shard of each
split was empty and failed, but every existing period was solved. Read by
`scripts/research/wander_calib_score.py --suffix val`. All figures are in `summary.json`.

Validation does not decide (decision record). It reads real ÷ calibrated twin in range:

| | Range | Course | Speed |
|---|---|---|---|
| T1 `ctl` | 1.22 [0.93, 1.76], median 1.04 | 1.04 | 1.56 [1.27, 1.73] |
| T2 C″ | 1.32 [0.93, 2.16], median 1.36 | 1.14 | 1.35 |
| T3 IMM | 1.01 [0.84, 1.29] | 0.89 | 1.10 |
| T4 EKF | 1.17 [0.91, 1.44] | 0.89 | 1.32 |

By the registered logic this would read "not shown to stand in". T3 and T4 fall inside the band.
T1 and T2 do not, because their upper limits pass 1.5 with only 5 day clusters.

Every range point is above 1, so the twin is a little easier than the real tracks. In speed,
`ctl` is separated from 1 at 1.56: on real tracks speed is harder than on the twin.
