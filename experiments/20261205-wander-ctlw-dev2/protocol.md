# Spec 052, development step 2: protocol (written before the run)

Development only, on spent data. The first step stopped (`experiments/20261205-wander-ctlw-dev/`),
and its review found that `ctl-w`'s reported track left out the wander's posterior mean. Step 2
asks whether the idea failed or only the read-out did.

## Run

- Plan `configs/timelate/tl-w-dev2.json`, runs file `configs/timelate/runs/w-dev2.json`.
- The same periods as step 1: spec 049's validation days, spent seed 382, stride 12; real
  targets, Annex B twins and wander twins. Periods over 10 derived manoeuvres are left out.
- k ∈ {0.25, 0.5, 1}. Each `ctl-w-k<K>` is read out two ways from one solve:
  - `ctl-w-k<K>`: the fitted legs alone, as in step 1;
  - `ctl-w-k<K>-m`: the same legs plus the wander's posterior mean,
    û = (σ² I + Bᵀ B)⁻¹ Bᵀ r on the fitted track's residuals, mapped to positions and
    velocities along the reference track (`timelate.wander.wander_mean`).
- Read by `scripts/research/wander_dev_read.py`.

## Rule

The ratio is `ctl` ÷ system in range, per period. `ctl` is the declared `ctl-d1-q0.01`.

- **Eligible:** a `-m` system whose median ratio on Annex B twins is at least 0.95. Step 1's
  clause, "no median loss" on twins that carry no wander, could not pass for any k above 0 by
  construction. The 0.95 line states the cost accepted on wander-free targets.
- **Choose** the eligible system with the largest median ratio on real tracks.
- **Go on to registration** only if the chosen system's median ratio is above 1.00 on real
  tracks *and* on wander twins. Otherwise stop, and report.

Can each clause fire? Step 1 at k = 0.5 read 0.47 on twins, 0.97 on real tracks and 0.80 on
wander twins. The posterior mean leaves the legs unchanged, so a twin's median can only move
through the mean's own error. With no wander present, that mean is small, so the twin clause
can pass at small k. Whether it can at 0.25 is not known. The real-track and wander-twin clauses
can fire either way.

## Also reported, no line

- Course and speed; thirds of the bound; declarations on quiet real periods; run time.
- The mean's size (`max_shift_m`, the course deviation's sd).

## If it goes on

Registration would follow spec 052's plan section 7 on the fresh pool (`real/ais-052/`), with
seeds from 396. It would first redefine the soundness check, because the true-history
reference's efficiency on wander twins reads 7.1. A confirming read on spec 049's test days
(spent seed 383) would come before that.
