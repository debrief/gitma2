# Tasks: spec 049

- [x] T001 Probe NOAA hosts from CI (`ais-probe.yml`, PR 72).
- [x] T002 `configs/real/selection.json` (days, classes, per-class counts, hash rules) and its digest.
- [x] T003 `src/tma2/real/ais.py`: streaming filter of one day (class, underway share, draw by hash); unit tests on a small fixture.
- [x] T004 `.github/workflows/ais-fetch.yml`: per day, fetch, record SHA-256, filter, gzip; collect and push `real/ais/` to a branch `data/ais-<run id>`; manifest.
- [x] T005 Merge the raw subset into the PR branch; check size and the manifest.
- [x] T006 `src/tma2/real/track.py`: frame, cleaning, spline, 2-hour periods; tests (a straight track reproduces within 1 m; a gap splits).
- [x] T007 FR-003 check: Annex B targets sampled at one a minute and rebuilt; `experiments/<date>-real-fr003/`.
- [x] T008 `src/tma2/real/segment.py`: derived table; r₀, a₀ on development; tests.
- [x] T009 `src/tma2/real/engage.py`: ownship, bearings, twin; development seed claim; tests.
- [x] T010 `tma2-tlsolve` split key `real`; plan `configs/timelate/tl-r-dev.json`; workflow `realtl.yml` (in the end `timelate.yml` takes the split key; no new workflow).
- [x] T011 Development run; `src/tma2/real/study.py`; Annex B densities against real (US-4).
- [x] T012 Re-fitted prior from development tracks.
- [x] T013 Decision record, digests, `registration.json`, `tma2-reglint`; seeds claimed.
- [x] T014 Validation (soundness), then test, scored once.
- [x] T015 Panel review, write-up, slides post, AGENTS.md entry.
