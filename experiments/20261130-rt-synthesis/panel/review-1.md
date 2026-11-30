# Fidelity review: spec 043 synthesis (`site/blog/2026-11-30-realtime-synthesis.md` and deck)

**Verdict: approve with findings.** No figure is invented. Almost every number matches `tables.md` once rounded. `tables.md` regenerates byte for byte: I ran a copy of `rt_synthesis.py` writing to the scratchpad, and both `tables.md` and `summary.json` came out identical. The charts' sidecars bind the current `summary.json` (sha256 `3f2f68e9…`). The findings below are about labelling and missing narrowings, plus one figure read from a different variant than the record's headline. There are also two figures that are not in `tables.md`.

## Checks done

- **Regeneration:** identical (see above).
- **Spot check 1, spec 039 derived cut-ctl ÷ T0:** I recomputed it from `experiments/20261129-pic/summary.json` `runs["in / off"].all.ratios.range` as true ÷ cut-ctl. I get 1.651/1.422 = 1.161 clean and 1.887/1.406 = 1.341 primary. Both match.
- **Spot check 2, spec 041 derived C″-robust ÷ cut-hard:** I recomputed it from `20261129-hc/man/summary.json` and get 1.724/1.181 = 1.460 and 2.067/1.392 = 1.485. These match `tables.md`. But the record also holds the direct paired figure, and it is different (finding 3).
- **Log-gap check:** "Most of the clean gap is misses" works out to ln 1.529 / ln 1.712 = 0.79, which matches the supplement's 0.79.

## Figure by figure (write-up)

| Line | Figure | Status |
|---|---|---|
| 20–22 | seeds 373/374/375; 500 a seed; 149 (374), 297 (375) quiet | Found (t.1, t.2). Exception: seed 373's primary run scored 497 engagements (`pic` summary `scenarios`), not 500. Minor. |
| 27–28 | primary = corr + slow bias + untold sd ≤1.5 + 2% outliers | Found: `configs/gateh/conditions.json#all-central` |
| 32–34 | C″ 0.3% clean quiet (375); 1.65–1.72 × T0; 94–95% primary | Found (t.1, t.2). The manoeuvring figure is C″-robust and the quiet figure is `c2`, but both are labelled "C″". 1.651 is derived (no interval) and is mixed in with direct figures. |
| 36–38 | cut-hard 1.18 / 1.39; 0.3% / 32% | Found (t.1, t.2) |
| 38 | "about 13 to 22 seconds on shared runners" | **Not in tables.md** (finding 5) |
| 46–48 | 1.19–1.42 on six pairs; 1.083 [0.987, 1.180]; 1.487 [1.371, 1.616] | Found (t.4, t.3) |
| 49–51 | 039 narrowings | Found: `20261129-pic/review.md` items 1, 4, 5 |
| 53–54 | 1.71 / 1.98 | Found (t.1) |
| 56 | 1.53 post hoc | Found (t.5 post hoc) |
| 57–58 | 94% C″, 62% cut control; "much of it is false transitions" | Rates found (t.2). The causal clause is not measured (finding 7). |
| 61 | H1 0.627 [0.581, 0.670] | Found |
| 62–63 | H2 "holds", 10 and 113 | Figures found (t.5 null). "Holds" is mislabelled as the rule's output (finding 2). |
| 63–64 | H3 8%, 35–50% | Found, clean only (t.5 variants). "Revised" is a judgement (finding 2). |
| 65–66 | H4 corrected 1.02 / 0.98 | Found as T-bounds-soft-fixed. The record's headline is 1.03 / 0.97 (finding 4). |
| 67 | H5 1.206 [1.151, 1.266] | Found |
| 72–75 | 0.623→0.320; −0.303 [−0.350, −0.249]; 1.049 […]; 1.064 […] | Found (t.2, t.6) |
| 77–79 | 76% / 56% unchanged; 0.87, 0.69 | Found (t.6 supplement), but **post hoc, not labelled** (finding 6) |
| 82–83 | line 0.151; 0.247; 0.168; seed 376 | Found (t.7). The line is half of the hardened control's *primary* rate (0.301), not half of its rate "under the mixes" (0.286 without outliers). Minor. |
| 86–88 | 0.07 (0.9–1.1), 0.91 (>1.3) | Found (t.7 by true sd; 0.066, 0.911) |
| 97–98 | 1.4–1.5 better than C″ (375) | Found as derived 1.460 / 1.485. Direct figures are 1.464 / 1.496 (finding 3). Panel narrowing omitted (finding 8). |
| 98–99 | behind regressor 1.48–1.50 | 1.496 is in t.3 (post hoc). **1.482 is not in tables.md**: it is `20261129-hc/man/runs/all-central/decomp.json` `all.versus.range.cut-hard` = 1.4824 [1.368, 1.605]. |
| 100–101 | "below about one in six…" | Supported by `gc-dev2/README.md` (0.168; the alternatives lose under slow bias or exceed 3%). Omits that the stop depends on the 3% line (finding 1). |
| 119–120 | "gives up weak changes" withdrawn | Found: `20261129-hc/review.md` |
| 122–126 | 042 withdrawals; 1 in 4; 0.47 | Found: `gc-dev/review.md` (reviewer 2, major 1) and `gc-dev2/review.md` (items 1 and 3; 0.467 in t.7) |
| 128–131 | 1.482 vs 1.496; 149 vs 299 | Both exist: decomp.json and supplement.json; `headroom-e2/held-tables.md` (149) and README (299, scan null) |
| 152–154 | 0.47; 15–20 s | 0.47 found. 15–20 s is not in any table and does not agree with line 38's 13–22. |

## Figure by figure (deck)

- Slide 2: "1.7 … about 2". Found (1.71 to 1.72; 1.89 to 2.07).
- Slide 4: 32% (test), 17% (development), C″ 95% (seed 375, 0.949). Found.
- Slide 5: the true-sd table. All twelve cells match t.7 after rounding.
- Slide 6: 1.18 / 1.39, 0.3% / 32%. Found. **The bullet "C frozen. Behind the fine-tuned regressor in range under the primary errors (about 1.5)" puts the regressor comparison on C.** It belongs to the hardened cut control (finding 9).
- Slide 8: "15 to 20 s". Same issue as finding 5.

## Findings

1. **Moderate: spec 042's stop is presented without its condition.**
   - The step-2 reviewer gave conditions for "stop and write up: supported": the write-up must say the stop is conditional on the 3% line and on this estimate (`gc-dev2/review.md`, "The reviewer on what could follow"; README lines 17–19).
   - At a 4% line, 5 of 30 settings pass. At 5%, 18 of 61 pass, the best at 0.079. A ratio-of-scan family leaves 0.072 at 1.025 clean.
   - The post says only "within a 3% cost" and "stopped short" (lines 82–83). The one-paragraph summary (100–101) and the deck's "not achieved" slide read as unconditional.
   - Add the 4% and 5% outcomes and the seed-wise lines (seed 321: 0.172 against 0.135).
2. **Moderate: rule outputs and judgements are mixed up.**
   - Line 59 says "by the rules' own outputs", then gives H2 "holds" and H3 "revised".
   - `headroom-summary/README.md` says: "'Holds' and 'revised' are judgements; 'undecided' and 'rejected' are the registered rules' outputs". The panel finding "'Confirmed' and 'rejected' for H2 and H4 are judgements" was labelled accordingly.
   - The rules' outputs (`rules.json`) are "achievable at T* on: 12/edit, 20/edit, 40/edit, whole/edit" (H2) and "it is not" (H3).
3. **Minor, script: the "derived" seed-375 ratios are approximations, although the record holds the exact paired figure.**
   - The script's docstring calls them "the quotient of two geometric means over the same engagements". But `regress/decomp.py` takes each pair's per-engagement median over *the rows both sides answer*. The row sets differ by pair, so the quotient is not the paired ratio.
   - `hc/man/runs/{off,all-central}/decomp.json` `pairs.all["c2-robust/cut-hard"].range` holds 1.464 [1.354, 1.588] and 1.496 [1.372, 1.634]. This is the figure in the hc README and in the panel reproduction. `tables.md` t.4 prints 1.460 and 1.485 as "test (derived)", with no interval.
   - Read the paired figure instead. The seed-373 derived T0 ratios carry the same approximation, so say "approximate" in the table and chart notes.
4. **Minor/moderate: H4's corrected figure is a different variant from the record's headline.**
   - The post and t.5 quote 1.017 / 0.981, which is `supplement-run` `T-bounds-soft-fixed`.
   - The spec 040 owner page, `review.md` and AGENTS.md quote 1.03 [1.01, 1.06] / 0.97 [0.94, 1.01], which is `T-bounds-fixed`, the hard limits.
   - The soft variant is the like-for-like correction of what the H4 rule read (`rules.json` `read: T-bounds-soft`), so the choice is defensible. But the post must name the variant, or readers will see a disagreement with the record. Both variants are "no gain".
5. **Moderate: the cost per estimate is not in tables.md and is not a measurement of the hardened control.**
   - The only sources are: 13 s, development, cut-ctl, "not re-measured" (`pic/README.md` l.125; `pic/review.md` item 8); 14–22 s, spec 042 step 1, development (`gc-dev/README.md` l.199); and "about 20 seconds … not measured" (`hc/owner.md` l.35).
   - The spec 041 panel lists "seconds an estimate measured alone" under "not done".
   - Line 38 gives "about 13 to 22 seconds" as a property of `cut-hard`, and line 154 and the deck say "15 to 20". Label it development and unmeasured, give its sources, and use one range.
6. **Minor: post-hoc figures are not labelled.**
   - The 76% / 56% unchanged and the quiet-target 0.87 / 0.69 (lines 78–79) are from the spec 041 supplement (post hoc) and carry no label.
   - Line 99's 1.48–1.50 combines the test run's decomposition (1.482, not a registered criterion) with the post-hoc supplement (1.496) and has no standing label. The post's own lines 128–129 discuss these two figures.
7. **Minor: "under the primary errors much of [C″'s gap] is false transitions" (line 57) is not measured.**
   - The supplement says misses reproduce 0.43 of the primary log gap, and C″ is 1.90 × T0 where it found every change begun (`headroom-summary/README.md`).
   - The 94% quiet-target rate is another population and does not decompose the manoeuvring gap. Say "the rest is not decomposed; false declarations are common (94% of quiet targets)".
8. **Moderate: the "what the track supports" paragraph drops the spec 041 panel's narrowing of C″-robust ÷ hardened.**
   - `hc/review.md`: "the forecast (1.2 to 1.35) was wrong and the figure is seed-dependent (1.27, 1.29 on seed 374); half the lead under primary is editing; 1.1 to 1.2 where C″'s segmentation holds".
   - `tables.md` t.4 holds C edited ÷ cut-hard 1.218 primary. The post says only "1.4 to 1.5 on seed 375". It gives the editing caveat for spec 039 (line 51) but not here.
9. **Moderate (deck): misattribution on the "What stands" slide.** "C frozen. Behind the fine-tuned regressor in range under the primary errors (about 1.5)" reads as a statement about C. The figure is cut-hard ÷ fine-tuned (1.48 / 1.50). Move it to the hardened-control bullet.
10. **Minor: system names across conventions.**
    - "C″" (line 32 onward, deck) stands for C″-robust on manoeuvring targets and for `c2` on quiet targets. C″-robust uses the same segmentation with a robust final solve, so the rates are comparable, but say so once.
    - The range "1.65 to 1.72" mixes a derived seed-373 figure with direct ones.
    - `tables.md` t.1's header says "per-engagement median error ratio". The statistic is the ratio of per-engagement medians over shared rows. The post's line 25–26 wording is closer to right.
11. **Minor: withdrawal attribution.**
    - The heading says "Each withdrawal is the panel's or reviewer's, not mine". The last group ("Two figures in my project notes…") is the author's own correction, not a reviewer's. Retitle it or say so.
    - The others check out against the review files:
      - 039 items 1 and 9 (the "10% worse" is in the panel's "may be written");
      - 040 table rows 1–4 (the sign error was "misdiagnosed … as stiffness", which matches "a stiff penalty traps the solve" in `e3/README.md`);
      - 041 rows 1 and 7;
      - 042 step 1 reviewer 2 major 1, and step 2 items 1 and 3.
    - Spec 040's withdrawn "leaning yes" on H1 is not listed (it appears only as "undecided"). This is optional.
12. **Minor: counts in tables.md t.7.** "Settings within the cost line: 17 / 8" includes the cut control itself, per both reviews ("17 of 216 counts the cut control"; "eight are within the line, one of them the cut control"). Add a note.

## Pooling

- Nothing is pooled silently across seeds in the write-up. Spec 042's figures are two-seed pools, labelled "321+375" in the tables and "spent seeds" in the post and the deck.
- The step-2 reviewer noted that the stop line itself compares a two-seed hardened rate (0.301) with the gate's rate. The post could say so in passing.
- Across conventions, the derived-versus-direct mix is covered in findings 3 and 10.
