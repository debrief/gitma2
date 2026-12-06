# Tasks: ctl under bearing errors its model does not hold

- [ ] T001 `timelate/robust.py`: `Noise` (whiten, Huber, bias; residuals and normalising constant), `problem(pb, parts)`, `solve_robust` (FR-002 to FR-004).
- [ ] T002 `retest._resid` and `log_evidence` (and `evidence4`) read a `Noise`; unchanged without one (FR-001).
- [ ] T003 Tests `tests/unit/test_robust.py`: whitening equals the full-covariance Cholesky and whitens a simulated series; below the share threshold the problem is `ctl`'s; Huber density integrates to one and equals the Gaussian inside c; bias marginal equals the direct Gaussian marginal and β̂ ≈ 0 on clean data; evidence against importance-sampled integral within 0.5 nat; `solve_robust` with no parts equals `solve_ctl` (FR-005, SC-001).
- [ ] T004 Runner `run12` (whole path, every member's row errors, error-model estimates); `tlsolve`/`tlscore` branches; plan `tl-s-dev.json`, runs `tl-s-tune.json` (seed 340), `tl-s-dev.json` (seed 341) (FR-010).
- [ ] T005 `study12`: offline re-declaration, the tuning rule, readings at two declarations, diagnostics, the choice rule (FR-006, FR-007).
- [ ] T006 Tuning run on CI; record `experiments/<date>-tl12r-tune/` with each variant's setting.
- [ ] T007 Development run on CI; record `experiments/<date>-tl12r-dev/` (tables from `summary.json`), choice of `ctl-robust`.
- [ ] T008 Decision record with `registration.json` (passes `tma2-reglint`), plan `tl-s.json` bound by digest (FR-008, FR-009).
- [ ] T009 Validation seed 378; test seed 379, scored once; panel (FR-011).
- [ ] T010 Write-up, slides post, AGENTS.md, PR.
