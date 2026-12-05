# Implementation Plan: slow course wander (spec 052)

**Branch**: `claude/project-thread-gr2gjz` | **Date**: 2026-12-05 | **Spec**: `spec.md`

## Summary

US1 is done: `experiments/20261205-wander-dev/`. Real wander is heterogeneous, and it is
continuous with slow turns. The wander twin therefore resamples real development wander.
`ctl-w` keeps `ctl` whole and integrates a Gaussian wander process out of the bearing
likelihood. Everything runs on CPU and CI, and nothing is trained.

## Design

### 1. Wander bank (`src/tma2/real/wander.py`, `scripts/research/wander_bank.py`)

- Source: the 614 development quiet periods. These are spec 049's development days with no
  derived manoeuvre, from the smoothed track.
- Each row holds two series:
  - the course deviation, c(t) − c(0), unwrapped;
  - the speed ratio, v(t) / v(0).
- Both are sampled at 30 s over 2 hours: 241 points, float32.
- Stored as `real/wander/bank.npy` with shape [614, 241, 2]. A `.npy` file carries no
  timestamp, so its file digest is reproducible. `bank.json` beside it holds the source rule,
  the counts, the array digest and the build commit.
- The bank is rebuilt by the script from the committed raw data. A test checks that the rebuild
  matches the committed digest.
- The bank also gives the speed process's fit, which the `ctl-w` covariance needs. That fit is
  OU-mix on speed at lags of 10 to 90 minutes, the same machinery as the course fit.

### 2. The wander twin (`real.wander.wander_twin`, split kind `wander`)

- The same draws as the Annex B twin: plan, start, ownship stream and noise. Spec 049's
  `engage.engage` is not edited. The wander twin repeats its twin block, then:
  - draws a bank row j and a sign from a stream of its own (`WANDER_STREAM`, per index);
  - adds sign × Δc_j(t) to the Annex B course profile;
  - multiplies the speed profile by r_j(t);
  - integrates positions again with the long simulator's integrator, then assembles the
    ownship and bearings from the copied stream.
- The truth table is Annex B's plan. The bound and references read it, so on wander twins they
  are told the manoeuvres and not the wander. This is the same limit as on real tracks.
- `meta.wander` records the bank row, the sign and the bank digest.
- `real.split.periods(..., kind="wander")` gives these periods; addendum 1's exclusion still
  reads the real side.
- Tests:
  - the Annex B twin is unchanged (digest of arrays before and after);
  - with a zero bank row, the wander twin equals the twin;
  - the twin's course minus Annex B's equals the drawn deviation.

### 3. `ctl-w` (`src/tma2/timelate/wander.py`)

**The model.** Wander is a Gaussian process on the target's course, δc ~ OU(σ_c, T_c), and on
its speed, δv/v ~ OU(σ_v, T_v), scaled by an intensity k. It moves the target by

    δp(t) = ∫₀ᵗ v̄ (δc n̂ + (δv/v) û) ds,

where:

- û and n̂ are the reference track's along-track and normal unit vectors;
- the bearing moves by δb = (Δy δp_x − Δx δp_y) / R².

Then:

- on a 30-s grid, δb = W_c δc + W_v δv;
- Σ_w = k² (W_c K_c W_cᵀ + W_v K_v W_vᵀ), at the valid rows.

**Low rank.**

- Keep each kernel's leading eigenvectors (enough for 99.9% of the trace), so B = [W V Λ^½]
  and Σ = σ²I + B Bᵀ.
- A thin SVD of B/σ, written Q S, gives Σ^-½ = σ⁻¹ (I − Q diag(1 − (1 + s²)^-½) Qᵀ).
- Whitening a residual costs O(n r).

**The reference track.** This is C″'s track where it is finite. Otherwise it is the best
no-manoeuvre start fit, which is `ctl`'s own start. It is fixed per period, so Σ, and with it
log det Σ, is the same for every history and cancels between them.

**Applied.** `solve_ctl_w(pb, ..., wander)` runs `carry.solve_ctl` inside a context that swaps
`retest._resid` for the whitened residual of that problem. This is the pattern of spec 030's
`carried_evidence()`, so no registered file is edited. Every joint fit, score test, evidence,
elimination path and declaration reads it. `arc.fit_arc`, which makes starts and seeds, stays
on plain residuals.

**With k = 0** the context is not entered: `ctl-w` is `ctl` by construction. A test also runs
k = 1e-9 against `ctl` on fixture periods (same histories, tracks within 1 mm).

**Tests:**

- the whitened cost equals rᵀ Σ⁻¹ r by a dense solve;
- Σ is positive definite;
- the swap is restored after an exception.

### 4. Runner `run11` (`src/tma2/timelate/run11.py`)

- Runs `run4`'s systems unchanged (`ctl` and C″), then the IMM and EKF as tracks (spec 017's
  code), then `ctl-w-k<K>` for each k in `settings["wander_k"]`.
- `ctl` and `ctl-w` are timed per period in one job.
- `tma2-tlsolve` gains `runner: run11`. The `real` split block takes `kind: wander`.

### 5. Development (spent data only)

- Plan `configs/timelate/tl-w-dev.json`:
  - real tracks, Annex B twins and wander twins;
  - spec 049's validation days with seed 382 and test days with seed 383, both spent;
  - k ∈ {0.5, 1, 2}.
- It runs on CI in shards of five periods.
- Reading:
  - `ctl` ÷ `ctl-w` on each kind, by derived manoeuvre count and by thirds of the bound;
  - declarations on quiet real periods;
  - run time.
- k is chosen on the real tracks of the validation days only. Test days are kept to confirm.
  The rule, written before the run, is the k with the largest median per-period ratio on real
  tracks, among those with no median loss (median ratio ≥ 1.00) on Annex B twins.
- Power for W1 at the planned test size comes from the development per-period log ratios
  (FR-008).
- Every decision clause is checked to see whether it can fire.

### 6. Fresh real tracks (FR-002)

- `configs/real/selection-052.json` is written before any fetch. It names new days:
  - one per fortnight of 2025, drawn by a seeded hash from days not yet fetched;
  - classes and per-class counts as spec 049's;
  - vessels whose MMSI hashes to spec 049's **test** bucket only.
- `ais-fetch.yml` takes the selection file as an input. The raw subset goes to
  `real/ais-052/` with its own manifest, and `real.split` takes a root.
- No vessel in the new pool can be in spec 049's development or validation split: the bucket
  rule forbids it. The record states how many appeared in spec 049's test.

### 7. Registration and scoring

- The decision record is `experiments/<date>-wander-decision/`. It holds:
  - the estimands W1 to W5;
  - the rule;
  - the digests of the bank, `ctl-w`'s code and settings (k), the selection, and the plan;
  - `registration.json`, passing `tma2-reglint`.
- Seeds come from `tma2-seeds next`, after PR 73's claims: 396 onward (PR 73 claimed up to 395).
- Validation reads a small fresh share of the new pool and its soundness check. The soundness
  check is spec 049's S1 on the wander twins' `ref-full`: their median efficiency must lie in
  [0.8, 1.6]. The test reads the rest, scored once.
- `tlmerge.yml` merges the shards.
- The scorer `real/study52.py` reuses `real.study` (paired ratios, day bootstrap, shares and
  trims, thirds) with W1 to W5.

### 8. Reporting

- Slides post: course over time (real, twin, wander twin); course-range distributions; track
  plots of `ctl` and `ctl-w`; W1 to W3 with intervals.
- Write-up, panel (three reviewers: fidelity, critical, realism) and the AGENTS.md entry.

## Constitution check

- Seeded randomness only: the twin streams derive from the claimed seed, and the bank row is
  drawn per index.
- Types: no schema change. Period metadata gains a `wander` dict, as spec 049 added its keys.
- References on the same rows: C″, the IMM and the EKF are scored beside `ctl` and `ctl-w`.
  Efficiency is reported by thirds of the bound.
- Real data: public domain and committed raw (constitution 1.4.0), and no vessel is named.
- Fresh test seed and test tracks, scored once.

## Risks and stop lines

- **No k beats `ctl` on development real tracks** (no median per-period ratio above 1.00):
  stop before registering and report, as spec 042 did.
- **`ctl-w` costs more than three times `ctl`'s time:** reduce the test size and state the
  power at that size.
- **The low-rank Σ misses short-lag structure:** the dense check on fixture periods bounds the
  error.
