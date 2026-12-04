# Spec 049 FR-003 (T007): do manoeuvres survive AIS sampling? (2026-12-04)

Development check; no registered result. Script: `scripts/research/real_fr003.py` (summary in
`summary.json`). 200 Annex B targets (the long simulator's target model,
`configs/timelate/tl-ranges.json`; 794 manoeuvres in the 2-hour periods) from spent seed 348's
own stream, sampled at report gaps drawn from the development split's committed reports (gaps up
to 180 s, the run rule: 10th / 50th / 90th / 99th percentiles 62 / 71 / 149 / 180 s), with 10 m
position noise; rebuilt by `tma2.real.track` and segmented by `tma2.real.segment`. The same
targets sampled every 5 s are the control. A true manoeuvre is found when a derived one starts
within 120 s of its start (one to one).

| Sampling | Smoother weight | Thresholds (°/s, m/s²) | True manoeuvres | Found within 120 s | False per period | Start error median (s) | abs 90th pct (s) |
|---|---|---|---|---|---|---|---|
| AIS gaps | 1e+05 | 0.15, 0.01 | 794 | 0.948 | 0.01 | -40 | 65 |
| AIS gaps | 1e+05 | 0.1, 0.01 | 794 | 0.955 | 0.02 | -65 | 85 |
| AIS gaps | 1e+04 | 0.15, 0.01 | 794 | 0.971 | 0.12 | -30 | 55 |
| AIS gaps | 1e+03 | 0.15, 0.01 | 794 | 0.927 | 1.05 | -25 | 75 |
| AIS gaps | 1e+06 | 0.15, 0.01 | 794 | 0.830 | 0.03 | -50 | 85 |
| every 5 s | 1e+05 | 0.15, 0.01 | 794 | 0.992 | 0.01 | -25 | 40 |
| every 5 s | 1e+04 | 0.15, 0.01 | 794 | 0.999 | 0.01 | -15 | 25 |

## Reading

- **The stop rule does not fire.** At the chosen settings (smoother weight 1e5, course rate
  0.15°/s, acceleration 0.01 m/s²) the AIS sampling finds 0.948 of Annex B's manoeuvres, against
  0.992 every 5 s: 5% lost, against the plan's line of a quarter. NOAA's one-minute data stay.
- **Times are early by about 40 s** (90th percentile of the absolute error 65 s): the smoother
  spreads a turn over the gaps around it. Derived manoeuvre times carry about a minute; the
  matching tolerance stays at 120 s, and the reference told the derived table is told times good
  to about a minute, not the truth.
- **The track itself is close:** median position error 14 m (6 m every 5 s; both include the
  period origin's own error) and median course error 0.6° (0.26°).
- Lighter smoothing finds more (0.971 at 1e4) at twelve times the false manoeuvres (0.12 a
  period); 1e5 is chosen for the false rate, since the derived table becomes the reference's
  structure.

## Limits

- Only gaps and Gaussian position noise are simulated: no AIS position jumps beyond the 40-knot
  rule, no time-stamp errors, no gaps over 180 s (they end a run).
- Annex B's manoeuvres are all 30° or more; how the rule treats real 10° to 30° alterations and
  slow drifts is not tested here. The settings were chosen on these same targets.
