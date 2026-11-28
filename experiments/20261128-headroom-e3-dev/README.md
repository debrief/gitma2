# Spec 040 E3, development: altered structure against the told-truth solve

Spent seed 321, 300 engagements per condition, run `headroom/sl-e3-dev` (46190849039, commit
113bdacf). Development figures, not results. Tables: [tables.md](tables.md), by
`scripts/research/sl_e3.py` from each run's `decomp.json` (system ÷ T0 per engagement).

- Timing: ±60 s costs about 1.10 to 1.13 in range; ±120 s 1.45 to 1.53 clean (1.32 to 1.34
  primary); +240 s 2.50 (1.84).
- Length: a transition of 60 or 120 s in place of the true one costs nothing (0.92, 1.00 clean);
  240 s costs 1.27.
- Jitter of 30 s 1.05, 60 s 1.15.
- C″-robust is 1.70 × T0 clean and 2.02 primary; the cut control 1.16 and 1.41.
- **T-bounds is worse than T0** (1.39 clean; median 1.00, twice as bad in 16%). The truth
  satisfies every limit, and a soft penalty (tolerance 0.5) changes nothing, so the stiff
  one-sided penalty traps the damped solve: a fault of the implementation, under investigation.
  The figure says nothing about what limits are worth.
