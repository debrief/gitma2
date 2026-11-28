# Spec 040 E2, development: the split scan's null on held-course targets

Spent seed 321, `configs/regress/held-course-ranges.json`, 300 engagements per condition
(3 left out for a target change). Run `sl/e2-dev` (46193499293, commit 2f7cb5e2). Development
figures, not results. Tables: [tables.md](tables.md), by `scripts/research/sl_e2.py`.

- Clean: 95th percentile of the scan maximum 10.7 on the whole history (stand-alone note: 10.6);
  no engagement over 25.
- Outliers: 48 unedited, 13.6 with wild bearings edited out.
- Correlated errors: 52; editing does nothing.
- Primary condition: 132 unedited, 115 edited; on a 12-minute window, edited, 26.
- Dropping the rows in ownship's turns changes little. The mask (2° a row from recorded course)
  also flags scattered rows of course wander: read that variant with care.
- Short windows scan fewer engagements (a window needs room for a split 300 s inside each end):
  the count is in each row.

## False declarations by the scored systems (FR-022)

Run `headroom/sl-e2held-dev` (46196856571), the first 150 held-course engagements per condition,
at the scored rows; [held-tables.md](held-tables.md) by `scripts/research/sl_e2held.py`.

- Clean: C″ declares a transition on none of 148 held-course engagements; the cut control on 20%.
- Primary condition: C″ on 93% (2.8 transitions a row), C with edited bearings 74%, the cut
  control 61%.

So C's confirmation behaves as a threshold near the clean null and has no protection once the
errors are not white; the cut control pays a fifth of quiet engagements on clean data for its
lower miss rate.
