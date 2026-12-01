# Tasks: ctl v2

- [x] T001 Prior version 4's switches (`prior.REPAIRS`, `from_ranges(..., repairs=)`); versions 1–3 unchanged.
- [x] T002 `evidence4.py`: the expansion, per-block quadrature, the joint oracle (US1, FR-002, FR-008).
- [x] T003 Repairs "both", "speed", "tail", "short" in `prior.py` and `evidence4.py` (US2, FR-003 to FR-005, FR-007).
- [x] T004 `ctl2.py`: `solve_ctl2`, `best_quiet`, `elimination_path2` (FR-006).
- [x] T005 Tests: `tests/unit/test_evidence4.py` (oracle at interior, edges, floor, ceiling, speed, combined; version 3's misses; q divides out; one test per repair), `tests/unit/test_ctl2.py` (equals `ctl` without "start"; best start).
- [x] T006 Runner `run11`, `study11`, `tma2-tlsolve`/`tma2-tlscore` branches; plan and run `tl-r-dev` (US3, FR-009).
- [x] T007 Development run on spent seed 341 through `timelate.yml`; record `experiments/<date>-tl11-dev/` with tables generated from `summary.json`.
- [-] T008 (not run: owner closed step a, 2026-12-01) Decision record with `registration.json` (passes `tma2-reglint`), plan `tl-r.json` bound by digest (US4, FR-010 to FR-012).
- [-] T009 (not run) Validation seed 376; test seed 377, scored once.
- [x] T010 Slides post with the critical reading; AGENTS.md; PR (no panel: nothing registered).
