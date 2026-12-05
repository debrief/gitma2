# Spec 049: first look at the development split (2026-12-04)

Development work; no registered result. `scripts/research/real_dev_tables.py` on the 12
development days of the committed raw subset (`real/ais/`), with the track builder and
segmentation settings chosen by the FR-003 check (`experiments/20261204-real-fr003/`).
Table: `development-tables.json`.

- 616,285 reports, 4,293 rejected by the 40-knot rule, 1,096 two-hour periods (spec's SC-001
  asks 1,000 a split). Median fit residual about 4 m.
- Derived manoeuvres per 2-hour period: cargo 0.58, tanker 1.04, fishing 1.04, passenger 1.78,
  other 2.01; with none in 38% (other) to 67% (cargo) of periods. Annex B's legs (mean 25 min)
  give about four in two hours.
- Course changes are smaller than Annex B allows: medians 23° to 33°, lower quartiles 6° to 17°
  (Annex B: 30° to 120°).

These are counts from a rule tuned on Annex B targets (US-4 compares densities properly); they
say real targets are quieter, with smaller turns, than the prior `ctl` carries.
