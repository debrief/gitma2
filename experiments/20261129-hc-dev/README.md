# Spec 041, development: the cut control's declaration, a grid of 168 settings

Spent seed 321. Paths from runs `sl/hc-dev-man` (46243329858: 300 manoeuvring engagements,
clean and `all-central`; searches full, warm, warm with one prior) and `sl/hc-dev-held`
(46243323389: 297 held-course engagements under four conditions), commit a4b68624. Development
figures, not results. The grid and the selection rule were committed before these runs were
read (`configs/hc/protocol.json`, commit 2ff8e702). Tables: [tables.md](tables.md), by
`scripts/research/hc_eval.py` (ownship's positions from the same seed regenerated locally: the
first records did not carry them).

**The rule's choice: margin 5, quiet probability 0.5, no gate.** 13 of 168 settings are within
the 5% accuracy line; none with a gate.

| Share of held-course engagements with a false manoeuvre | unhardened (1, 0.01) | chosen (5, 0.5) |
|---|---|---|
| clean | 0.202 [0.155, 0.246] | 0.010 [0.000, 0.024] |
| outliers | 0.215 [0.168, 0.263] | 0.040 [0.020, 0.064] |
| correlated | 0.293 [0.239, 0.347] | 0.003 [0.000, 0.010] |
| primary | 0.596 [0.542, 0.650] | 0.269 [0.222, 0.323] |

On manoeuvring engagements the chosen setting ÷ unhardened in range is 1.042 [1.010, 1.080]
clean and 1.049 [0.993, 1.108] primary; the median engagement is unchanged (1.00) and 3% (clean)
and 6% (primary) are twice as bad. Course and speed: 0.98 and 1.01 under the primary condition, 1.05 [1.02, 1.09]
and 1.07 [1.04, 1.12] on clean data (the rule reads range only).

Each measure alone:

- **Margin**: the main lever. 1 → 5 takes the primary false rate from 0.60 to 0.31 at a cost of
  1 to 1.5% in range; 8 and beyond cost over 5%.
- **Quiet probability**: 0.01 → 0.1 does most of what it can (0.60 → 0.43 primary) for 1 to 2%.
- **A gate on the split scan**: short windows (12 or 20 minutes) remove most false declarations
  and wreck accuracy (range 2.6 to 6 times worse: a target's change more than 20 minutes old is
  no longer in the window). On the whole history a threshold of 115 gives the lowest false rate
  of all (0.04 primary) at 1.6% in range under the primary condition but 9% on clean data, so
  the rule excludes it. A gate whose threshold followed the estimated error would be the next
  thing to try; not in this grid.

Cheaper searches against the full search (same declaration):

| | range ratio | same declared history | seconds an estimate (full) |
|---|---|---|---|
| warm start, clean | 0.99 [0.91, 1.07] | 0.52 | 11.9 (19.5) |
| warm start, primary | 0.98 [0.91, 1.05] | 0.54 | 16.6 (22.2) |
| warm start, one prior, clean | 1.07 [0.97, 1.17] | 0.29 | 6.3 (19.5) |
| warm start, one prior, primary | 1.08 [1.00, 1.16] | 0.37 | 8.5 (22.2) |

A warm start is level in accuracy and a quarter to two fifths cheaper, though it declares the
same history as the full search only about half the time. One prior is 2.6 to 3.1 times cheaper and
about 7% worse. Timings are from shared CI runners with four engagements in parallel.

Limits: the setting was chosen at the edge of the accuracy line on this seed, so it may cross it
on another; the warm variants here were chained on the unhardened declaration, not the chosen
one; one-to-one matching is not yet done.
