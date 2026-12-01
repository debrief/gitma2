# Critical review: `site/blog/2026-11-30-realtime-synthesis.md` (spec 043)

Read against: `experiments/20261130-rt-synthesis/tables.md` and `scripts/research/rt_synthesis.py`;
the records and reviews of specs 039 (`20261129-pic`), 040 (`20261129-headroom-summary`,
including `supplement-run/`), 041 (`20261129-hc`, `20261129-hc-dev`), 042 (`20261129-gc-dev`,
`20261130-gc-dev2`, `owner.md`); AGENTS.md entries 039 to 042 and the gotchas; the two earlier
syntheses and `20261121-long-synthesis/review.md` as the standard; the two figures' sidecars.

**Verdict: approve with findings.** I found no fabricated figure. Every number I checked is in a
record, and test, post-hoc and development figures are kept apart in the tables and the quiet
chart. But the account repeats the faults the long-synthesis review flagged as major:
- the standing control's faults are not set beside its gains;
- one headline clause is a development association written as a cause;
- the regressor comparison is quoted only where it flatters the control;
- one attribution was never measured.

Findings 1 to 5 are major, 6 to 12 moderate and 13 to 19 minor.

## Major

**1. "Mostly where the true sd exceeds the stated one" is development data written as a cause,
and the record says the cause is confounded.**
- The headline carries the clause with no label. The one-paragraph summary goes further: "its
  false-manoeuvre rate is driven by how far the true bearing error exceeds the stated one".
- The evidence is a truth-side reading of spec 042's development data. It comes from spent seeds
  321 and 375 (594 engagements, `tables.md` §7), and the seed-375 half is the post-hoc grid's new
  searches (`cut-hard` re-reads 0.333 there, against 0.320 in the test).
- No registered figure is split by the realised sd.
- The step-2 reviewer (`gc-dev2/review.md` finding 3; README "Would giving the search the
  estimated sd fix it?") recorded three facts against a simple sd story:
  - Above 1.3 times the stated sd, the correlation estimate reads "uncorrelated" on 91% of moments
    in a half-correlated mix. That loses a factor of about 2.5 in sd, more than the untold factor.
  - The cut control is also worse where the stated sd is too large.
  - Where the stated sd is right, the cut control still declares on 0.467 of quiet targets and
    the hardened control on 0.066.
- So the record supports "sits where", not "driven by".
- **Fix:**
  - Label the clause in the headline: "in development data on spent seeds, the remaining false
    manoeuvres sit where…".
  - Replace "driven by" with the record's "sit where".
  - Give the confound (the correlation correction switches off in the same band) beside it.

**2. "What stands" does not set the hardened control's known faults beside its gains.** This is
the standard the long-synthesis critical reviewer set (major 3). The bullet gives T0 ratios, the
quiet rates and a timing. These faults are missing or sit far away in other sections:
- **The regressor is ahead of `cut-hard` in range on clean data too.** The test record gives
  1.130 [1.042, 1.227], and the hardening turned "not separated" into "regressor better". Under
  the primary errors it is 1.475 [1.362, 1.594] (`20261129-hc/README.md`). The synthesis mentions
  only the primary figure (see 3).
- **The cost against `cut-ctl`:** 1.049 / 1.064 in range, 8% in course on clean data, about one
  engagement in 25 twice as bad, and 10% in range where the bound is tight under the primary
  errors.
- **How the setting was chosen:** at the edge of the 5% line, and on the post-hoc grid of seed
  375 the registered pair re-reads 1.061, outside its own line.
- **Quiet probability 0.5 encodes the evaluation's design** (half of targets never manoeuvre).
  The synthesis never says this.
- **Slow bias alone:** 0.111 false in development, the worst non-mix condition, and nothing tried
  helps it.
- **Two thirds of the remaining false moments carry two or more manoeuvres.** The greedy walk is
  a second, named mechanism besides the sd.
- **The lead over C″-robust is seed-dependent and partly editing:** 1.46 / 1.50 on seed 375,
  1.27 / 1.29 on seed 374, and 1.22 against C with edited bearings under the primary errors.
- **The cut control is far from efficient where the bearings decide:** range efficiency 2.0 to
  2.6 in the tight third (spec 039 panel, item 10).
- **It was built and tuned on this generator family**, and no split scored lies outside its prior
  (spec 039 panel, item 7). The one-paragraph summary says "within this simulator and its error
  family", which is not the same statement.
- **The warm start's sign change and the unmeasured cost per estimate** appear only under "never
  tested".

**3. The regressor comparison is quoted on one condition and one row set.**
- The one-paragraph summary says the hardened control is behind the regressor "under the primary
  errors … by 1.48 to 1.50". It omits clean data, where it is also behind in range (1.13,
  interval wholly above 1).
- §3 of `tables.md` labels the hardened ÷ regressor rows **post hoc** and gives no interval
  (supplement 1.138 / 1.496). But the regressors were scored in the test run, and the record
  quotes test figures with intervals:
  - 1.130 [1.042, 1.227] and 1.475 [1.362, 1.594] on common rows;
  - `decomp.json` all rows: primary 1.482 [1.368, 1.605].
- The "two figures that the records do not match" bullet names 1.482 and 1.496 and misses the
  README's own quoted 1.475. That makes three figures, not two.
- **Fix:** quote the test figures with intervals and their row convention, both conditions, and
  course and speed beside them. `cut-hard` is ahead in course and speed on clean data (0.82,
  0.67) and behind in all three under the primary errors.

**4. "Under the primary errors much of it is false transitions" (spec 040 section) was never
measured.**
- Spec 040's post-hoc join says misses are under half of the primary gap (0.31 / 0.43 of the log
  gap), and C″ is 1.9 × T0 even where it found every change.
- No record attributes the remainder to false transitions on manoeuvring targets.
- The quoted support (94% of *quiet* targets) is another population. Spec 040's panel adds that
  matching is not one to one and C″'s false transitions overlap by chance under mismatch (chance
  0.51 in spec 041).
- This is the "gap mostly sits" kind of sentence that spec 040's panel withdrew.
- **Fix:** "misses are under half; the rest is not attributed (C″ is 1.9 × T0 where it found
  every change, and declares false transitions on 94% of quiet targets)".

**5. The stop in spec 042 is presented without the condition its reviewer attached to "stop and
write up".**
- `gc-dev2/review.md`: "Stop and write up: supported, **provided the write-up says the stop is
  conditional on the 3% line and on this estimate**."
- The synthesis gives the 3% line and says the estimate's flaw is removable. It does not say what
  happens at other lines:
  - at 4%, 5 of 30 settings pass the stop;
  - at 5%, 18 of 61 pass, the best at 0.079;
  - the first step's stop held at 5%; the second's does not.
- So "No setting tried brought that rate … below about one in six without either a cost on clean
  data or a loss under slow bias" is the 3% line's verdict on development data.
- The sentence is also logically loose: the one-in-six setting (0.168) itself loses under slow
  bias (+0.098 [+0.051, +0.141]). The best setting without a slow-bias loss is the hardened
  control's 0.30 to 0.32.
- **Fix:** state the line-dependence with the 4% and 5% figures, mark them as development, and
  reword the sentence.

## Moderate

**6. The question of spec 039 is reframed, so "learning was not tested on this track" is
misleading.**
- Spec 039 was registered to ask whether the regressor's gain is prior knowledge (K1, K2, Q1,
  Q2). That is a question about the learned model, and its answer is "still open".
- The fine-tuned regressors of spec 037 were registered comparators in spec 039 (K1) and were
  scored beside in spec 041. The opening ("asked whether a classical system could replace C″")
  fits specs 040 to 042, not 039.
- "Nothing was trained" is correct. "Learning was not tested" is not.
- **Suggested:**
  - "Nothing was trained. The fine-tuned regressors (spec 037) were scored beside as registered
    comparators and stay ahead in range in distribution (`cut-hard` 1.13 clean, 1.48 primary)."
  - Spec 039's far-split 0.95 is the regressor degrading, not the control improving.
  - The regressors have no held-course reading (no manoeuvre output).
  - Whether their gain is prior knowledge is still open.
  - No learned component inside the cut control was tested.

**7. The reopening condition "this track's main failure is an untold sd" overstates.**
- Its basis is the development association in finding 1.
- Even where the stated sd is right, the hardened control is at 0.066 under the primary mix. That
  is above the synthesis's own example requirement of 5%.
- Slow bias alone gives 0.111.
- A calibrated sd does not supply the correlated share or the drift.
- **Fix:** "one of its failures, in development data"; add "and correlation and drift, which
  calibration does not supply".

**8. "What stands" for C″ mixes systems and seeds without saying so.**
- "1.65 to 1.72 times T0" is C″-robust (the robust final solve), not the standing C″, and the
  primary figures (1.89 to 2.07) are not given.
- The range includes seed 373's derived value (1.651, no interval) beside two interval-bearing
  figures, with no mark.
- "94 to 95%" combines 0.940 on 149 engagements (seed 374) and 0.949 on 297 (seed 375).
- Likewise C″-robust ÷ `cut-hard` (`tables.md` §4) is shown "test (derived)" as 1.460 / 1.485.
  The record holds the direct paired test figures with intervals, 1.464 [1.354, 1.588] and
  1.496 [1.372, 1.634].
- **Fix:** use the paired figures, and give seed and n per number.

**9. Spec 040's H3 is quoted on clean data only.**
- "A minute costs 8%, two minutes 35 to 50%" are clean figures. Under the primary errors they are
  1.04, 1.14 to 1.20 and 1.55.
- Spec 040's panel corrected exactly this ("H3 quoted clean figures only"; primary figures added).

**10. Labels of standing inside the prose.**
- "Holds" (H2) and "revised" (H3) are judgements, not registered outcomes. The spec 040 summary
  says so; the synthesis presents all five as "by the rules' own outputs".
- These spec 041 figures are post hoc but unlabelled in the prose:
  - quiet-target errors 0.87 / 0.69;
  - 76% / 56% unchanged.
- "An estimate costs about 13 to 22 seconds on shared runners" should say:
  - it was never measured in a test run (FR-020/021 not delivered);
  - 13 s is spec 039's figure, and 19.5 / 22.2 s are development timings with four engagements in
    parallel.

**11. "The cut control, and its hardened form, are better than C″ in range on every seed scored"
needs its scope.**
- The hardened form was scored on one test seed (375) and a check on spent seed 374.
- The comparator is C″-robust.
- Spec 039's panel: in range only (course and speed level on busier targets under mismatch). The
  gain is C″'s failures being repaired, and where C″-robust is within 1.25 of T0 the cut control
  is level or worse (0.85 [0.75, 0.97] in one cell).
- Under the primary errors about half of the gain is editing.
- The spec 039 paragraph has most of this, but the headline and the one-paragraph summary carry
  none of it.

**12. "What was never tested" is incomplete. Items owed by the panels and not listed:**
- editing and the effective sd switched one at a time (spec 041 panel; three of the spec's five
  measures not really tested);
- a split outside the cut control's prior (spec 039 panel: a condition before any candidacy);
- spec 039's three separating controls (the cut history handed to the chord layer, C″'s
  transitions refitted with arcs, a flat-prior cut search), which leave "prior or bearings" open;
- C″'s transitions with true times substituted;
- one-at-a-time omission;
- the scan's power on short windows (spec 040's not-done list);
- a decision rule that reads slow bias alone (spec 042, still defective);
- the reading by thirds of the bound and the systems beside for spec 042 (FR-011/013/015);
- course and speed by thirds.

Two listed items need a qualifier:
- **"An estimate of slow drift":** short-window scans were tried (spec 040 E2: bias 60 → 8 at
  12 min), and as a global veto in spec 041 they were 3 to 7 times worse. Say "a drift estimate
  as a declaration input".
- **"The joined-leg splitter (E4)":** never as a registered study, but spec 036's demonstrator has
  anecdotal readings of a joined-leg arctan splitter. Say so.

Nothing listed as never tested is answered by a record.

## Minor

**13.** "Primary … an untold sd up to 1.5 times the stated one". The factor is drawn log-uniformly
between 1/1.5 and 1.5 (`gc-dev2/README.md`), so the true sd is also often smaller. That matters
here: the cut control is also worse where the stated sd is too large.

**14.** H4: the synthesis gives 1.02 / 0.98 (the soft-penalty variant, the one the rule read). The
spec 040 summary and AGENTS give 1.03 [1.01, 1.06] / 0.97 (hard bounds), whose clean interval is
wholly above 1, a small cost. Name the variant and give both.

**15.** "Withdrawn or narrowed" leaves out several panel corrections:
- spec 041's forecast of C″-robust ÷ hardened (1.2 to 1.35, wrong);
- "warm start level", reworded "not characterised";
- spec 042 step 1's wild-bearing flag (0.061), a false lead that the stop rule caught and the
  decision rule would have passed;
- "by a hair", quoted from the favourable seed (0.172 against 0.135 on seed 321);
- spec 039's forecasts marked "right" that restated a same-day development run.

**16.** The development rows in `tables.md` §2 pool 594 engagements for some conditions and 297
for others (slow bias, untold sd, no-outlier mix: one seed each). The quiet chart's sidecar says
"297 to 594", but the post does not, and step 2's stop compares a two-seed line with one-seed
rates. Add one line.

**17.** "Close much of the gap to a solve told the true manoeuvre times": T0 is an oracle, and the
cut control "behaves as a told-truth solve about 10% worse" (spec 039). Consider quoting that
instead of "much of the gap".

**18.** The spec 041 trade sentence "the cost is real and about 5%, though most engagements are
unchanged" should keep the panel's "a tail: one engagement in 25 twice as bad" and the 8% course
cost on clean data.

**19.** The headline's "None of them is a candidate, because…" names one reason. The panels also
cited:
- the unmeasured cost per estimate (about 20 s);
- the regressor's lead;
- no split outside the cut control's prior.

"Among other reasons, …" would match spec 041's panel ("still ruled out by a one-in-three
false-manoeuvre rate under bearing errors **and about 20 s an estimate**").

## On the questions asked

1. **Headline:**
   - The C″ part follows, but needs C″-robust, range only, the seed-374 values and the editing
     share.
   - The "not a candidate" part follows from spec 041's test.
   - The "mostly where the true sd exceeds the stated one" part is development, a truth-side
     association with a recorded confound, and is not labelled in the headline or the summary
     paragraph (findings 1, 11, 19).
2. **Over- and understatement:**
   - Overstated: "driven by", "much of it is false transitions", "main failure is an untold sd".
   - Understated: the regressor's lead on clean data, the line-dependence of the stop.
   - Juxtapositions: seed 373's derived values beside interval figures; 149 against 297
     engagements; 594 against 297 in development (findings 3, 4, 5, 7, 8, 16).
3. **Faults beside gains:** not met for `cut-hard` (finding 2).
4. **Never tested:** incomplete; two items need qualifiers; none is already answered
   (finding 12).
5. **"Learning was not tested":** incorrect as worded. Nothing was trained, but the learned
   regressors were registered comparators and spec 039's question was about them (finding 6).
6. **Development grid read as results:**
   - "No setting tried … below about one in six" (finding 5);
   - "An estimate of the error's size helped, but not enough" (development, at the 3% line);
   - the true-sd sentences (finding 1).
