# Spec 042 development record: review 1 (fidelity and reproduction)

**Verdict: approve with findings.** Every number in `experiments/20261129-gc-dev/` reproduces, the
code reads the stored paths correctly, and the stop rule fires under every reading of it. No
finding changes the outcome. Five statements in the README are not supported by its own tables as
worded (findings 1 to 5) and should be corrected before the record is quoted.

## What was reproduced

- Re-run of `scripts/research/gc_eval.py` with the stated command into
  `<scratchpad>/rev1-out`: `tables.md` is byte-identical to the committed one; `summary.json` is
  equal except for the `runs` paths. The protocol block in the summary equals
  `configs/gc/protocol.json`.
- Independent re-computation (`<scratchpad>/rev1b/chk.py`: own declaration walk, gate, last look,
  quiet adjustment, pooling, medians and geometric means; none of `gc_eval`/`hc_eval`/`follow`):
  - held-course false rates for cut-ctl, cut-hard, the selected gate, last look 5, the edits
    flag, "either", and last look 3 + gate 25/115: all six conditions equal the tables to the
    printed digit (e.g. selected 0.0101, 0.0421, 0.0000, 0.2896, 0.2475, 0.2290; hard 0.0051,
    0.0303, 0.0101, 0.1111, 0.3013, 0.2862);
  - range cost ÷ cut-ctl for the same settings: equal (selected 1.0289, 1.0281, 1.0210, 1.0254,
    1.0239, 1.0213; hard 1.0541, 1.0623, 1.0288, 1.0237, 1.0546, 1.0687);
  - the whole one-level table (5 thresholds × 6 conditions, false and cost): equal;
  - the grid: 216 settings, 17 within 1.03, the same setting selected (0.2475 against half of
    0.3013 = 0.1507): the stop rule fires;
  - flags table (edits ≥ 1, share ≥ 0.2, scan 95th percentile) for quiet targets: equal.
- `follow.declare` against `hard.declare` on every stored row (91,032 row × setting pairs at
  (1, 0.01), (5, 0.5), (5, 0.1), (2, 0), each also with a one-level gate at 15, 60, 115 on the
  whole-history scan): 0 disagreements. The cut control at defaults is reproduced exactly and
  `cut-hard` (margin 5, quiet 0.5) is read correctly.
- Held-course exclusion: 3 engagements with a target change per seed (ordinals 41, 94, 187 on
  321; 56, 170, 209 on 375), the same in every condition: 297 a seed. No duplicate (seed,
  ordinal) after pooling. No row has a missing path, and no path lacks a "no manoeuvre" end, so
  the two special branches of `follow.declare` and `read` never fire in these data. 2 to 6
  manoeuvring rows a condition are too short to scan and are not gated.
- Ownship for seed 321 comes from the regenerated pack: the pack's true range at every scored
  row equals the records' truth to 6e-8 relative (7,048 rows); on seed 375 the pack-derived
  ownship equals the stored one exactly. The pairing in `Data.cost` is positional over the same
  list and nothing is dropped.
- Run ids and counts in the README's Data table equal each directory's `ci.json`/`run.json`.
  The protocol was committed at 683af508; the single-kind runs ran at f87cdbb1 (six minutes
  earlier) and the no-outlier runs at 683af508 itself, consistent with "written before those
  runs were read" (not provable from the repository).

## Findings

1. **minor: "Told the condition, a gate could hold every condition at 3% false or under for a
   cost of 4% or less" is false in three cells as written.**
   - outliers at gate 15: 0.042 false (over 3%); only 25 qualifies (0.020, 1.026), so "15 or 25
     on clean data and outliers" is wrong for outliers;
   - primary at gate 115: 0.034 false (over 3%); no threshold on the grid reaches 3% there;
   - slow bias at gate 60: cost 1.041 (over 4%); 25 gives 0.141 false.
   What the table supports: 3.4% false or under for a cost of 4.1% or less, with 15 or 25 clean,
   25 outliers, 60 or 90 correlated (60 already gives 0.029 at 0.994), 60 slow bias, 115 the
   mixes. Also unstated: these are per-condition picks from five thresholds on the same data
   (an in-sample oracle), so the "worth" is an upper reading.
2. **minor: "A setting no worse than the hardened control anywhere" is false.** For last look 3
   with gate 25/115 at share ≥ 0.2, the false rate under slow bias is 0.114 against the
   hardened 0.111 (34 against 33 of 297; paired +0.003 [−0.027, +0.037]). Read with `--setting`
   (`<scratchpad>/rev1-out-ll3`), it is also behind in course under the primary condition (gate ÷
   hard 1.022 [0.988, 1.060]), in speed without outliers (1.010), and in false moments under
   slow bias (0.068 against 0.055). "Not separated from the hardened control under slow bias,
   better elsewhere in range and false rate" is what the data give. The README quotes range only.
3. **minor: "a raised threshold there buys nothing" (wild-bearing flag, outliers alone)
   overstates.** The same table row shows the false rate under outliers alone falling from 0.042
   (gate 15) to 0.005 for the 13% cost. It buys 3.7 points at a bad price; not nothing.
4. **minor: "0.04 false under the primary condition" for the wild-bearing flag does not match
   the table beneath it**, where that flag alone gives 0.061; 0.042 is the "either" row. Either
   the exploration figure was another setting (say which) or the sentence names the wrong row.
5. **minor: "the estimate is noisy on 5 to 20 minutes of bearings" is not what the rows are.**
   The scored rows are k = 140 to 574 at 5 s: 11.7 to 47.8 minutes of bearings.
6. **minor: "The rule's two additions ... are what changed the answer": only one did.** With the
   cost line on every condition, the best setting by the primary condition alone is the same one
   (0.2475); taking the worse of the two mixes changes nothing inside the 3% line. It is the
   every-condition cost that excludes the edits flag (clean 1.004, primary 1.027, outliers
   1.128; 0.061 false under primary, which would have passed half of 0.301). The worse-mix
   clause matters only above the line (within 1.10 the best primary-only setting is 0.069, by
   the edits flag; the best worse-mix one 0.155).
7. **minor: the stop rule exists in three wordings.** Kickoff: primary-condition false rate
   under half the hardened control's, cost "under 3%". Protocol and code: the larger of primary
   and no-outlier mix, cost ≤ 1.03. `spec.md` and research R4 do not state a stop rule at all.
   The README says "the rule written in the kickoff". It fires under each wording (0.2475
   against 0.1507 both ways), but the record should cite the protocol and say the kickoff's
   wording is narrower. Robustness, which the README could state: the rule would still fire
   with the line at 1.05 (best 0.224) and at 1.10 (0.155 against 0.151, by 3 engagements of
   594); it stops firing only with no line (gate 115: 0.034).
8. **minor: "17 of 216 within the line" counts the cut control itself** (cost 1.000 by
   construction; it is the grid's first member and the last row of the within-line table).
   Sixteen settings that change anything are within the line.
9. **minor: the selected setting sits at the edge of the selection line and is over it on one
   seed.** Worst pooled cost 1.029 (clean, interval [1.015, 1.044]). By seed: clean 1.018 on
   321, 1.036 on 375; primary 1.011 and 1.032. The four single-seed conditions are all seed 375,
   the dearer seed. This is the situation spec 041's panel warned about; the Limits section says
   "optimistic" but not this. It does not affect the stop verdict (a looser line still fires).
10. **minor: "It is cheaper than the hardened control"** holds on four conditions; under slow
    bias it is not (1.025 against 1.024; gate ÷ hard 1.002 [0.975, 1.033]) and under correlated
    errors it is not separated (0.992 [0.965, 1.021]).
11. **minor: item 3's "Normalising the statistic ... did not separate it from a manoeuvre
    either (research R2)"** is exploration on scratch scripts, on clean, correlated and primary
    data; R4 says slow bias alone had not been seen then. Nothing in the record or repository
    reproduces it, and it was not run on the slow-bias condition. It should be marked as
    unrecorded exploration, or dropped.
12. **nit: Limits omits that manoeuvring outliers and correlated are also one seed** (300 each,
    seed 375); the Data table shows it. The primary false rate pools two seeds (594) while the
    no-outlier mix, which the rule takes the maximum with, is one seed (297).
13. **nit: the hardened control differs by seed from these paths**: 0.269 on 321 and 0.333 on
    375 (pooled 0.301). The README's comparison with spec 041's 0.320 is correct; the stop line
    (half of the pooled rate) therefore depends on the seed mix (0.135 to 0.167). It fires for
    each.
14. **nit: "The cost of an estimate is unchanged (about 20 s)"** is the manoeuvring figure (14 to
    22 s by condition); held course is 7 to 14 s.
15. **nit (code, not used by this record): the `tma2-hpredict` hook.** `if cut_cfg.get("follow")`
    treats an empty block as absent (harmless: it falls back to the same defaults), but with a
    `follow` block present, top-level `margin`/`quiet` in the same `--cut` object are silently
    ignored, and `Follow.of` silently drops unknown keys (a misspelt `t_lo` gives the cut
    control). The repository's own notes record this failure mode for workflow plans. Refuse
    unknown keys, or refuse `margin`/`quiet` beside `follow`.
16. **nit (tests):** `test_defaults_are_the_cut_control` compares on one synthetic path. The
    equality holds on all stored rows (checked here); a fixture of a few real records would
    pin it.

## Code checks with no finding

- `follow.declare`: gate before last look; both skipped when the walk already ends at "no
  manoeuvre" or the path has no quiet end; an unscanned row is not gated; the last look
  compares quiet-adjusted evidences at the walk's quiet probability. Matches the module's
  description and research R3.
- Selection as implemented equals protocol and R4: cost ≤ 1.03 on every manoeuvring condition,
  lowest max(primary, no-outlier mix) false rate, ties by worst cost, then no last look, then
  lower thresholds. Stop: no within-line setting under half of cut-hard's primary rate.
- "Each part alone", "told the condition" and the flags table are computed as labelled; the
  told table's costs are the manoeuvring cost under the same condition.
- Intervals: engagement bootstrap, 2,000 draws, one generator seeded 42; the paired differences
  are paired on the same engagements (gate − hard under slow bias 0.2896 − 0.1111 = 0.1785).

## Not verified

- That the protocol was written before the single-kind and no-outlier results were read (commit
  order is consistent with it).
- Research R1 to R3's exploration figures (scratch scripts, not in the repository).
- The results branches themselves: the review read the scratchpad copies; their `ci.json` run
  ids equal the README's.
