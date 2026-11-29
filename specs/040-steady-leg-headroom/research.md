# Research: steady-leg headroom

**R1. What the told-truth solve assumes (E0).** See [e0.md](e0.md). No limits on speed or range
(a `plausible` flag only); a chord between knots at a change's start and end with the bearings
inside at full weight; a speed-continuity prior on course-only changes. C″ hands over its own
transition's start and end (`knot_at_k`).

**R2. Omission cost.** Decision: refit with the change removed and the others held, on the
bearings up to a cut-off row; report the rise in cost. Three cut-offs: each scored row (C″ is
causal and scored there, amendment 2), the last row, and the row before the next change. Two
units: the plain solve's residual sum of squares over σ² and the robust solve's whitened χ² with
the error model and Huber weights fitted on the full structure and held (otherwise reweighting
absorbs the omission). A third column on noise-free bearings is the stand-alone note's quantity.
Alternative rejected: the linearised cost at the truth (the stand-alone script's): cheaper, but
not the cost any repository solve minimises. Negative rises (the reduced fit finds a lower
minimum) are floored at zero and counted.

**R3. The stand-alone threshold of 25.** It is in plain σ² units on clean data. Under mismatch
the same number means something else: the conversion is read from E2's null (the value with the
same false-alarm rate under each condition) and from E1's ratio of whitened to plain cost on the
same changes. Both are reported (amendment 6).

**R4. Scan.** Decision: one-leg fit by `references.lsq.solve_batch` on the scan's rows, linearise
there, project each candidate split's two columns (h·g_x, h·g_y, h = max(t − k, 0)) off the
one-leg Jacobian, and take the squared projection of the residuals over σ²: χ²₂ at a fixed time
under white noise, maximised over candidates every 60 s, 300 s inside each end. Wild-bearing
editing is `timelate.thin.edit_wild`'s rule on the one-leg residuals. Rows in ownship's turns and
120 s after are dropped as a variant (owner 2026-11-22). No truth enters: unit test.
Windows: whole history, last 40, 20, 12 minutes.

**R5. Held-course data.** `configs/regress/held-course-ranges.json` (amendment 3). A few
engagements still carry a target change (3 of 200 on seed 321): the reading filters on
`target_changes == 0` and reports how many were dropped.

**R6. Altered structure (amendment 4).** `alter()`: a shifted or resized transition is clipped
to the window, kept at least `L_MIN` = 30 rows from its neighbours, and counted when clipped. A
transition moved past a scored row is still handed over as begun or not by its altered start,
as a segmenter that late would. Jitter is drawn once per scenario from (seed, scenario index).

**R7. Limits inside the solve (amendment 7).** `BoundedLayer`: one-sided penalty rows on speed
at check times and on range at the first row, zero inside the ranges file's limits, stiff
outside (tolerance 2%). Not a prior: no density inside the limits. Named as told the simulator's
speed and range limits in every table (FR-043).

**R8. Matching a system's transition to a true change.** A true change is found if a declared
transition overlaps [start − 120 s, end + 120 s] by the scored row; reported also at 60 and
240 s (spec 017's lesson: a rate that turns on the tolerance).

**R9. Sample size.** 500 engagements at 2 to 3 changes each give about 1,200 changes; C″ misses
about 30%, so about 350 missed changes: a share near one half has an engagement-bootstrap
interval of about ±0.07, enough to separate two thirds from one third but not to decide a share
near either line. The record says "undecided" then.
