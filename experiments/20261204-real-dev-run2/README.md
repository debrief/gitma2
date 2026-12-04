# Spec 049 development run 2: run5, the fitted prior, IMM and EKF

Development only (seed 348, the same 100 development periods and twins as run 1). CI run
47304489964 at 32e153c, plan `configs/timelate/tl-r-dev2.json` (runner `run5`; on real periods
the split's own prior is `configs/real/real-ranges.json`, fitted on all development days, so
this R3 is in sample). Results branch `results/timelate-r-dev2-47304489964`. Readings by
`scripts/research/real_dev_run.py` into `summary.json`. Bounds now carry the manoeuvre tables.

| reading (geometric mean [95%], median ratio) | real | twin |
|---|---|---|
| R1 `ctl` real ÷ twin | 2.26 [1.65, 3.07], 2.48 | |
| R2 C″ ÷ `ctl` | 1.51 [1.23, 1.87], 1.13 | 6.09 [4.74, 7.92], 5.27 |
| R3 `ctl` ÷ search under the split's own prior | 1.13 [0.99, 1.29], 1.02 | 0.89 [0.80, 0.97], 1.00 |
| IMM ÷ `ctl` | 6.64, 7.65 | 19.6, 20.3 |
| EKF ÷ `ctl` | 2.75, 2.60 | 28.4, 33.3 |
| `ctl` ÷ reference told the true history (`ref-full`) | 0.61, 0.64 | 2.31, 2.15 |
| range efficiency of `ref-full` | 14.1 | 1.08 |

By whether the real period has a derived manoeuvre: R3 1.32 [1.11, 1.58] on the 55 quiet
periods, 0.94 [0.76, 1.14] on the 45 manoeuvring ones; R1 1.67 and 3.27.

- R1 and R2 repeat run 1 (2.25, 1.47) on another job.
- The bound fix works: the twins' reference is at efficiency 1.08.
- A prior fitted to real tracks, in sample, buys little: about 13% overall, all of it on quiet
  periods, nothing where the target manoeuvres. It does not stop invented manoeuvres: it
  declares one on 85% of quiet real periods (`ctl` 82%), 2.0 false a period against 2.5
  (`tma2.real.study`'s matching, 120 s). The factor of two
  between real and simulated targets is mostly not the prior's manoeuvre rate.
- The reference told the derived history is no reference on real data (efficiency 14; `ctl` is
  better than it). Real tracks are not legs joined by constant-rate arcs.
- The filters lose far less to `ctl` on real tracks than on the twins (EKF 2.8 against 28).
