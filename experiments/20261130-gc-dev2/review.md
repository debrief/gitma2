# Spec 042, second development step: review (one reviewer, reproduction and method)

Approve with findings. The full review is in [panel/review-3.md](panel/review-3.md).

## What reproduces

A re-run gives byte-identical `tables.md` and `summary.json`. An independent recomputation
(own loader, walk, gate, last look and cost) matches every false rate on seven conditions,
pooled and by seed, the range and course costs, the held-course error ratios and all twelve rows
of the tables by true sd. "96 of the 100 false engagements" is exact. The grid has 111 settings
as the protocol says; eight are within the line, one of them the cut control. `error_state` is
causal. The truth rides in `scale.json` and only the reading by true sd uses it. Git history
supports "the protocol was committed before any setting was evaluated" as far as history can
(protocol 23:56, amended 23:58, first estimate file 23:59, record 00:16).

## Findings, and what I did

1. **Major: "would probably pass the decision rule on a fresh seed" was unsupported.** The cost
   clause would more likely fail at the spec's sample size. Withdrawn in the README, with the
   reviewer's figures.
2. **Major: the stop is the 3% line's.** At a 4% or 5% cost line settings pass the stop. Now
   the second paragraph of the README.
3. **Major: "the gate treats a symptom; the search runs at the stated sd" was another untested
   explanation, and incomplete.** The cut control is also worse where the stated sd is too
   large; in the mix above 1.3 the larger loss is the correlation correction switching off; and
   where the stated sd is right the search still gives 0.47 false. Rewritten as what is for and
   against. My recommendation changed with it.
4. **Moderate: "by a hair" was quoted from the favourable side.** Seed 321's line (0.172 against
   0.135) is now beside seed 375's, with the bootstrap.
5. **Moderate: the scale's excess on clean data is geometry, removable, and strongly dependent
   on range.** Now in the README with the reviewer's measurements. Not repaired: that would be a
   third design on these seeds and is put to the owner.
6. **Moderate: the decision rule still does not read slow bias alone.** Stated.
7. **Minor:** unequal tuning against the hardened control; "cheaper" not separated under
   correlation; the stop line mixes a two-seed and a one-seed rate. Stated.
8. **Minor:** the estimate table came from a scratch script that kept three engagements with a
   target change; four cells corrected in the second decimal. The unit test of the estimate does
   not cover curved geometry; stated, not repaired.

## The reviewer on what could follow

- **Stop and write up: supported**, provided the write-up says the stop is conditional on the 3%
  line and on this estimate.
- **Overrule the stop and register on a fresh seed: weakly supported.** The forecast is "gain,
  cost not bounded" for a setting that still leaves one quiet target in six with a false
  manoeuvre and loses under slow bias. If done: at least 800 manoeuvring engagements on clean
  and primary data, slow bias in the rule, the setting fixed first.
- **Give the search an estimated sd: the direction is supported, the size of the prize is not.**
  Do the cheap parts first: remove the geometry from the estimate and re-read this grid on
  stored searches; run one oracle search told the true sd and correlated share on the spent
  held-course engagements to measure the ceiling.

## Lesson

Twice in one spec I wrote down a cause, or a forecast, that I had not computed: the slow bias in
the first step, "the search runs at the stated sd" and "would probably pass" in the second. The
tables that would have checked each took a reviewer minutes. Compute the check before writing
the sentence, including for forecasts about a rule: an interval that must lie wholly below a
line needs a power calculation, not a look at the point estimate.
