# Note 20: free kill tests for designs B and C

Development only, on spent seed 341 (spec 016's record, `results/timelate-tl-e-test-43563825793`).
Nothing trained, no money spent. 6 December 2026.

## B, range-hypothesis cost volume: stops

Kill line (note 20): a hand-costed path through the time × log-range lattice, without learning,
within 1.2 of `ctl` on rows where the bound is tight (control ÷ lattice at least 0.83).

| Form (first 20 Annex B periods) | Control ÷ lattice in range | Median lattice range error | `ctl` |
| --- | --- | --- | --- |
| 1: velocity-continuity DP (`s20_lattice.py`, first node fit) | 0.09 [0.05, 0.18] | about 0.31 | 0.031 |
| 2: second-order DP on positions, polished (`s20_lattice2.py`, sa 0.02, cap 20) | 0.16 [0.08, 0.31], tight third 0.12 | 0.196 | 0.031 |

**Diagnosis.** Within a window of 20 minutes the target's range rate is fixed only by the
bearings' curvature, so a node's velocity is wide along the line of sight (at the true range,
fitted velocities of 8 to 17 m/s against a true 5 m/s on a held-course period). The volume's
range information is therefore not local: it lives in whole legs either side of an ownship turn.
A reader of the volume must aggregate over legs, which is the token-to-state problem the design
was meant to avoid. Caveat: these are two quick hand-tuned forms, not a careful construction; a
better lattice could do better, but nothing here suggests it reaches 0.83. Stopped by the
note's rule; no GPU money spent.

## C, amortised posterior with importance weights: passes the idealised check, held

Kill line: under 0.1% of samples effective with an idealised proposal (the true history, a
Gaussian k times the Laplace sd around the mode). For a Gaussian posterior in d dimensions the
effective share is ((2k² − 1)^½ / k²)^d; d = 4 + 4m for m manoeuvres in the period
(`s20_ess.py`).

| Split | Manoeuvres (median, p90) | d (median, p90) | k = 1.5 | k = 2 | k = 2.5 |
| --- | --- | --- | --- | --- | --- |
| Annex B (400) | 2, 3 | 12, 16 | 0.11 | 0.0070 | 0.00065 |
| Shifted (400) | 3, 5 | 16, 24 | 0.052 | 0.0013 | 0.000056 |

At k = 2 the median is above the line on both splits (0.7% and 0.13%); a third of shifted
periods fall under it. So C is not stopped by its free check, but the check is idealised (right
structure, centred, Gaussian): it says a learned proposal must be within about twice the
posterior's width in every direction and unbiased, where published amortised flows are two to
three times too broad (SlotFlow). Its only escape is to polish each sample by a local fit,
which turns it into `ctl` with a learned proposer, already measured (spec 045's proposer check:
equal accuracy, faster). Held behind A: it inherits `ctl`'s prior and cannot help on real
tracks, where the largest gap is.

## A, a learned judge of bearing-equivalent tracks: pilot trained, first development read

Reshaped from the trawl's diffusion prior to a cheaper judge with the same job: every track
O + r(t) e^{g(t)} u(t) on a track's own bearing lines reproduces its bearings, so a network that
ranks such tracks by plausibility can re-rank `ctl`'s track without any bearing model. Trained
contrastively (`src/tma2/s20/`): the truth against 15 deformations of it (constant λ, trends,
smooth bumps), on 39,025 periods (generator Annex B, quiet, held course, shifted 2; real AIS
targets of the sprint pool's 51 training days; their calibrated wander twins). No range
features (the real-engagement ownship is steered on the true target). Pilot on Modal
(`configs/s20/a-pilot.json`, run 47711195825, T4, stopped by its 50-minute limit at 11,283
updates, $0.73): validation picks the truth first among 16 in 0.87 (0.80 to 0.89 on real
sources).

First read, on spec 016's stored tracks (spent seed 341, 20 periods a split; `tma2.s20.apply`):
the judge returns `ctl`'s own track in all 60 periods (best constant λ = 1 every time; ctl ÷
judge 1.00 in range, course and speed). Asked directly, it prefers the truth to `ctl`'s track in
0.50 of Annex B periods, 0.05 of shifted periods and 0.55 of quiet ones. It has learned to spot
artificial deformations (ghost kinks at ownship turns, added wiggles), which `ctl`'s prior
already rules out; `ctl`'s errors are other smooth, plausible histories, which it does not
separate from the truth. Real-track read pending (`timelate/s20-dev`).
