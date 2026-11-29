# Review 1 (reproduction and arithmetic): spec 040, steady-leg headroom

## What I did

- **E1:** recomputed every share and interval from `rows-<cond>.json.gz` (main, `threshold-25/`, `white/`) with my own engagement bootstrap.
- **E2:** recomputed all percentiles, shares over 25 and shares over T* from `e2/scan/*.json`; checked `held-tables.md` against `held-summary.json`.
- **E3:** checked every README cell against `tables.md`, `summary.json` and `runs/*/decomp.json`.
- **Rules:** read `sl_rules.py` against the decision record's wording.
- **Binding:** ran `sl_digests.py experiments/20261129-headroom-decision --check` ("changed: none"). `git diff 7f4ee928 f6d95509` adds only the two costs files.

## What reproduces

- **E1:** all 30-odd figures. U = 271/432 = 0.6273. My interval is [0.583, 0.674] against the record's [0.581, 0.670]. Cost bands, tolerances, whole-window 0.539, kind, zig, range, whitened 0.361 / 0.400, medians 174.2 / 179.8 and the 7 / 13 floored costs all match.
- **E2:** every cell of the README table. T* = 179.81. Three of 299 engagements exceed it (0.0100); my upper limit is 0.0234. Shorter windows: 0, 1/258, 0. Held-course table exact.
- **E3:** every cell of the README table and all three rule intervals.
- **Rules as registered:**
  - Intervals are read wholly beyond the line.
  - H4 reads the lower of the stiff and soft point ratios (soft).
  - T* is the median floored cost, one reading per change, under `all-central`.
  - H1 takes its interval as 1 − the detectable-share interval, which is correct.

## Findings

### Major (wording the tables do not support; no decided outcome changes)

1. **Summary README row H1, "Undecided, leaning yes".** The point (0.627) is below the 2/3 line and the interval lies almost wholly below it. Over 20 bootstrap seeds the upper limit is 0.670 to 0.674, so only its last 0.003 to 0.007 crosses the line. "Undecided" is right, but the evidence leans against "wholly above 2/3", not towards it. The related readings are 0.654 (primary), 0.639 (whitened) and 0.634 (C with edited bearings). The cut control's U is 0.786 [0.734, 0.834], wholly above 2/3, and is not stated as such.

2. **Summary item 1, "where the factor 1.7 to 2.0 … mostly sits" and "the cut control already takes about half of it".** No table decomposes the C″ ÷ T0 gap by detectable misses. In logs the cut control closes 71% clean (ln 1.169 / ln 1.712 = 0.29 left) and 58% primary, not "about half". The claim also sits awkwardly beside H5: dropping only undetectable changes costs 1.21.

3. **E3 README line 49–50, "timing costs are larger where the bound is tight".** This holds for the positive shifts on clean data only.
   - Clean −60 s: tight 1.037, middle 1.190, loose 1.058.
   - Primary −120 s: 1.205 against 1.233.
   - Primary −60 s: 1.022 against 1.012.
   - The thirds' engagement counts (246 + 313 + 291) show they overlap; this is not said.

4. **Summary row H3 and item 2 quote clean figures only.** Under the primary condition ±120 s costs 1.14 to 1.20, not "35 to 50%", and +240 s costs 1.55, not "more than doubles". No −240 s variant exists.

### Moderate

5. **E2 short windows are a selected subset, unstated.** n is 244 to 258 of 299 at 12 and 20 min and 285 to 288 at 40 min, because `scan` returns None where there is no fit. The sets differ between variants (primary 12 min: 14 engagements in plain only, 10 in edit only) and between conditions (clean and primary share 231 of about 250). The README says "300 engagements per condition". Whole/edit on the 12-min subset is 113.7, so selection does not explain the window effect, but every short-window null is conditional on a fit existing.

6. **"H2 confirmed" and "H4 rejected" are not registered outcomes.** The decision record gives H2 one rule (T*) and H4 one branch (fires or does not). `rules.json` is correct; the labels are judgements and should be marked so. The soft penalty is wholly above 1 on clean data (1.018), a small harm, not "no gain".

7. **E2 README line 29, "the stand-alone figures hold".** 129 against 171 is 25% lower. 10.3 is the edited scan, where the like-for-like plain figure is 10.2. Summary item 4's "most of the way back" is 30.5 against clean 6.5 at 12 min (4.7 times), with 0.076 of engagements over 25 against 0.

8. **T* moved from "about 245" (development forecast) to 180, unremarked in the E2 README.** The rule is insensitive: the share over 115 is 0.040 on the whole history and 0.017 or less on shorter windows.

9. **E3 cannot be recomputed from the record.** `decomp.json` holds aggregates only, with no per-engagement ratios. I could check transcription, not arithmetic.

### Minor

10. **H3's interval is that of the variant with the larger point** (1.08161 against 1.08146), not a bootstrap of the maximum. Immaterial here.
11. **E3 README line 9 gives `sl_digests.py --check` without the record path.** As written it crashes with `FileNotFoundError: '--check/bound.json'`.
12. **The E3 README does not say that T-det under the primary condition uses threshold 115.**
13. **`sl_rules.py` is unbound**, which the record admits. The H2 share uses strict `>`.
14. **E1 README table:** the primary "of undetectable changes, missed" row is omitted (0.670 / 0.630 / 0.717). C with edited bearings carries no intervals.
15. **Decision README says "Written 2026-11-28"**; it was committed at 00:18 on 29 November. It still precedes both run commits.

## Not traced

- The stand-alone figures (10.6, 58, 171, × 4.8, 3.5, 0.66 / 0.55).
- The run ids.
- The claim that the E1 segmentations came from the E3 run.

## Verdict

**Approve with findings.** Every number reproduces and all five rule outcomes follow from the registered wording. Findings 1 to 4 are corrections to prose in the summary and E3 READMEs. Finding 5 needs a sentence in E2.
