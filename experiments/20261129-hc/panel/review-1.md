# Spec 041, reviewer 1 (reproduction and arithmetic)

Record: `experiments/20261129-hc/` (seed 375). Nothing in the repository was edited.

## What I reproduced

- **Digests.** `hc_digests.py experiments/20261129-hc-decision --check` prints `changed: none`. The decision folder has one commit (5d0e25de, the commit every `run.json` names). Since then only `hc_charts.py` was added under `scripts/research`, `src` and `configs`.
- **Held course.** Re-running `hc_held.py` on the raw `hct-held` results with the record's scan files gives `held.md` and `held.json` byte for byte. The scan lists 300 engagements, 3 with a target change (ordinals 56, 170, 209), so 297.
- **Rule (a).** −0.303 [−0.350, −0.249], n 297.
- **Rule (b), independently from `errors.npz`** (per-engagement median |log range error|, geometric mean, my own bootstrap seed):

| cut-hard ÷ cut-ctl | Mine | Record |
|---|---|---|
| clean | 1.0492 [1.023, 1.077] | 1.049 [1.023, 1.079] |
| primary | 1.0642 [1.032, 1.099] | 1.064 [1.031, 1.099] |

  Points agree to 16 digits. Neither lower limit is near 1.05 under a different bootstrap seed, so (b) is not a bootstrap-noise decision.
- **Other pairs from `errors.npz`.** Points identical to `decomp.json` for cut-hard ÷ cut-ctl in course and speed (1.083, 1.032; 1.005, 1.022), C″-robust ÷ cut-hard (1.464, 1.496; course 1.431, 1.481; speed 1.656, 1.296) and warm ÷ hard (0.997, 0.981). Median ratio 1.00; twice as bad 3.6% and 4.8%, twice as good 0.8% and 1.8%.
- **Thirds.** Both lines of thirds in the README match `decomp.json` (`by_range_bound_third`).
- **Matching.** Re-running `hc_match.py` on `hct-omit` and `hct-man` reproduces `match.md` byte for byte. Every README matching cell agrees.
- **Raw against committed.** The raw `decomp.json` files and scan shards are identical to the committed ones.
- **Rule application.** `hc_rules.py` implements the decision record's wording: (a) upper limit below 0; (b) both lower limits at most 1.05; outcomes as registered. `rules.json` says "hardened preferred" correctly.
- **Forecasts.** Those the README quotes match the decision record: outcome, primary cost 2 to 5%, warm start 1.03 to 1.10.
- **Development and check READMEs.** Every table cell in `hc-dev/README.md` and `hc-check/README.md` matches its own tables and `rules.json`, apart from the wording in findings 6 and 7.

I found no numerical mismatch in `experiments/20261129-hc/README.md`.

## Findings

**Major**

1. **The fine-tuned regressors are scored and not reported.** The decision record lists them as "scored beside", and `decomp.json` → `common_rows.versus` holds the figures. They are in neither `README.md` nor `man/tables.md`. Range, system ÷ regressor:

| | clean | primary |
|---|---|---|
| cut-ctl | 1.080 [0.998, 1.172] | 1.384 [1.281, 1.502] |
| cut-hard | 1.130 [1.042, 1.227] | 1.475 [1.362, 1.594] |
| T0 | 0.963 | 1.063 |

   The hardening turns spec 039's "not separated from the regressor on clean data" into "regressor better". In course and speed on clean data the cut controls are ahead (0.81, 0.67). This bears on "real-time candidate" and belongs in the record (AGENTS.md, spec 039 lesson: put every scored system in the record).

2. **A missed forecast goes unremarked.** The decision record forecast C″-robust ÷ cut-hard in range at 1.2 to 1.35; the result is 1.464 and 1.496, with both intervals wholly above 1.35. The README flags the primary-cost and warm-start misses but not this one. The headline "1.46 to 1.50 times better than C″-robust" was 1.27 and 1.29 on seed 374, so it is seed-dependent and should be quoted with that.

**Moderate**

3. **The summary states the cost in range only.** "What this supports" gives "about 5 to 6% in range". Other figures in the record are larger:
   - clean course: 1.083 [1.048, 1.119], wholly above the 5% line;
   - primary range, tight third: 1.096 [1.036, 1.160];
   - primary range, loose third: 1.090 [1.025, 1.163].

   The rule reads range by registration, but the summary sentence should carry the course figure and the 10% in the tight third.

4. **Cost is not measured on this run** (FR-020, FR-021, SC-003). "About 20 s on a CI runner" traces only to seed 321's development table (19.5 and 22.2 s, four engagements in parallel on shared runners). The share of warm-start estimates with a different declared history is not given for seed 375.

5. **"On clean data, no detectable ones (4.9% → 5.1%)" compares unpaired shares.** The intervals, [0.035, 0.064] and [0.036, 0.067], cannot show "none". The same holds for "a few" under the primary condition (9.7% → 12.4%, overlapping intervals). A paired count over the 884 and 701 detectable changes is cheap and missing.

**Minor**

6. `cut-hard-warm` pairs rest on 499 engagements on clean data (answered share 0.9959 against 0.9944 for cut-hard). The README does not say so. Answered shares per system are not given at all.
7. `hc-dev/README.md`: "about 6% are twice as bad" is 0.06 primary but 0.03 clean. "One prior is three times cheaper" is 3.1 clean, 2.6 primary. "0.01 → 0.1 … for 1 to 2%" is 0.8% and 2.1%.
8. `hc-check/held.md`: the correlated and primary paired rows are identical (−0.302 [−0.376, −0.228]). It is arithmetically possible on a 1/149 grid (45 of 149 each) and is not quoted, but worth a look.
9. "Declared a row" on held course is reported in `held.md` only: the warm start declares 0.54 a row against 0.42 under the primary condition. A registered "reported beside" item is absent from the README.
10. Not traceable from the record's tables: the README's limit that the 115 threshold comes "from the edited scan while costs are on unedited bearings". It is plausible from spec 040 but nothing in this record shows it.
11. Conditions ran on different CPU families (EPYC 7763, 9V74, 9V45). Every quoted ratio is within one condition, so nothing is affected, but no cross-condition difference (clean 1.049 against primary 1.064) should be read as a result.

## Verdict

**Approve with findings.** Every number in the quoted README reproduces. The rule was applied as registered, the bound files are unchanged, and the outcome "hardened preferred" is correct. Before the write-up:

1. Add the regressor rows (finding 1).
2. State the missed C″-robust forecast with the seed-374 figure beside it (2).
3. Put the course cost and the cost by thirds in the summary sentence (3).
4. Mark the cost story (FR-020, FR-021) as not delivered (4).
5. Replace the "no detectable ones" wording with a paired count or soften it (5).
6. Give n = 499 and the answered shares (6).
7. Correct the three loose phrases in the development README (7).
