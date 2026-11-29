# Spec 040 E2: the split scan's null on held-course targets (seed 374, scored once)

**Question (H2).** A threshold of 25 σ² is conservative on white noise and far too low under
mismatch; a short window removes the bias-wander part.

**Data.** Fresh seed 374, `configs/regress/held-course-ranges.json`, 300 engagements per
condition (1 left out for a target change), six conditions. Run `sl/e2-test` (46205810351,
commit 7f4ee928); records in [scan/](scan/). Tables by `scripts/research/sl_e2.py`:
[tables.md](tables.md). Systems' false declarations on the first 150 engagements: run
`headroom/sl-e2held-test` (46205812443), [held-tables.md](held-tables.md).

**Comparison written beforehand.** The stand-alone figures: 95th percentile 10.6 white, 58
correlated only, 171 primary (whole window); bias inflation × 4.8 whole, × 1.2 at 20 minutes.

**Result** (95th percentile of the scan maximum; wild bearings edited out except where said):

| Condition | whole | 40 min | 20 min | 12 min | share over 25, whole |
|---|---|---|---|---|---|
| clean | 10.3 | 8.9 | 9.8 | 6.5 | 0.000 |
| σ untold | 15.2 | 13.3 | 12.5 | 9.8 | 0.000 |
| outliers, unedited | 53.3 | | | | 0.214 |
| outliers | 12.4 | 11.5 | 10.7 | 7.4 | 0.013 |
| correlated | 57.3 | 47.9 | 33.8 | 21.3 | 0.431 |
| bias | 60.0 | 17.3 | 11.4 | 8.1 | 0.274 |
| primary, unedited | 128.6 | | | | 0.786 |
| primary | 113.1 | 69.3 | 46.9 | 30.5 | 0.679 |

- H2 **confirmed**: 25 is conservative on white noise and far too low under mismatch. The
  stand-alone figures hold: 10.3 against 10.6; 57 against 58; 129 unedited against 171.
- A short window removes the bias part (60 → 8 at 12 minutes; inflation × 5.8 whole, × 1.2 at
  20 minutes against the clean window) and about two thirds of the correlated part (57 → 21).
- Dropping the rows in ownship's turns changes little (primary, edited: 95 against 113).

**Rule.** T* = the median omission cost of E1's changes under the primary condition = 180. The
edited scan's share over T* under the primary condition is 0.010 [0.000, 0.023] on the whole
history and at most 0.004 on shorter windows: **achievable** on every window. Forecast: achievable.
As the decision record said, T* matches the whole-history window strictly, and this rule was easy.

**The scored systems on the same engagements** (share with at least one false transition):

| | clean | primary |
|---|---|---|
| C″ | 0.007 [0.000, 0.020] | 0.940 [0.899, 0.973] |
| C, edited bearings | 0.007 | 0.846 [0.785, 0.899] |
| cut control | 0.154 [0.101, 0.215] | 0.617 [0.537, 0.691] |

**What it does not support.** The scan is linearised at a one-leg fit on a held-course target:
its null says nothing about power, or about the null of a second split once one is accepted.
The threshold table is this generator's error family at these severities. The ownship-turn mask
(2° a row) also flags scattered rows of course wander.
