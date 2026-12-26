# The drift's strength: the rule, written before the settings above 2 were read

Written 2026-12-23 16:55 UTC. Read so far: gains 0.25, 0.5, 1 and 2 on the first 63 of the 120
choosing periods (real AIS targets of spec 052's validation days, ordinals 0 to 59 of the splits
`real` and `realL` of `configs/split/fresh-413.json`; used days). Not read: gains 3, 4 and 6, and
any period of ordinal 60 or more.

- **Choice.** Among gains 0.25, 0.5, 1, 2, 3, 4 and 6, the smallest whose 90% range band holds
  the truth in at least 0.90 of display rows, averaged over the 120 choosing periods (clean and
  bearings lost pooled). If none reaches 0.90, the one with the highest coverage.
- **Check.** The chosen gain on the periods of ordinal 60 and above of the same two splits, which
  did not choose it: coverage of range, course and speed with period-bootstrap intervals, and the
  band's half-width. No line to pass: the figure is reported as it comes.
- **Cost.** The same gain on simulated targets of used seed 413 (turning with bearings lost,
  steady with bearings lost, all four bearing errors), where there is no drift: coverage and
  half-width beside the bands without drift.
- **The other candidate.** Spec 054's AIS-trained model (`ais-ctl`, seed 1), its own stated
  spread, on the same periods.

## Outcome (added after the runs)

Pooled over the 120 choosing periods: gain 2 0.866, gain 3 0.905, gain 4 0.924, gain 6 0.945.
The rule chooses **3**. On the 132 check periods it reads 0.82 [0.77, 0.86]: see `README.md`.
