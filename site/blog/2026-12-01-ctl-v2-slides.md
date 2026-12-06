---
title: "Slides: ctl v2, the evidence repaired and why it declares worse"
date: 2026-12-01
tags: [slides, spec-044]
---

import Slides from "@site/src/components/Slides";

Spec 044 (developed as 042) repaired the Laplace evidence behind `ctl`, the standing time-late system: prior
version 4 integrates each manoeuvre's prior factor instead of pairing it with a volume, and five
smaller recorded errors are fixed beside it. The repair is right (within 0.5 nat of a brute-force
integral where version 3 missed by 1 to 3.5), but with `ctl`'s declaration unchanged it makes
the declared track worse on quiet targets and with wild bearings. The owner closed the step on
the development record; `ctl` stands unchanged. [Kickoff](./2026-11-30-ctl-v2-kickoff.md).

<!-- truncate -->

<Slides slug="2026-12-01-ctl-v2" />

## What the figures show

**ctl ÷ ctl v2 by split** (spent seed 341, 48 periods a split, all systems in one job): above 1
means version 4 is better. Annex B 1.11 [0.84, 1.40] and busier targets 1.18 [0.93, 1.53] in
range, not separated; held course 0.64 [0.42, 0.90] and wild bearings 0.58 [0.34, 0.85] in
course, shown worse; held-course false manoeuvres rise from 0.146 to 0.208. Every median
per-period ratio is 1.00: the effect is a minority of periods in both directions.

**Each repair alone**, in course on held course and wild bearings: the integrated evidence
reproduces almost all of `ctl v2`'s effect. The combined-manoeuvre and speed repairs move it by
hundredths; the short-leg repair is small and mixed; the best start changes one or two periods
a split; the leg tail never fires (no period here reaches 5,868 s).

## Critical reading

- The panel's expectation was one-sided. Version 3's pairing over-credited manoeuvres at the
  duration floor and under-credited them beyond a support edge; invented manoeuvres sit mostly
  beyond an edge (spec 015), so the error penalised them. Correcting it removes the penalty. This
  is the reading the records allow; the fitted sizes are not stored, so it is not tested here.
- The comparison held `ctl`'s declaration (margin 1, quiet probability 0.01) fixed. That
  setting was chosen for version 3 and may be what fails, not the evidence. A re-tuned
  declaration was offered and not chosen.
- 48 periods a split; one-manoeuvre counts 7 to 15. Nothing is separated in range.

## Reproducing the figures

```bash
uv run python scripts/research/tl11_tables.py experiments/20261130-tl11-dev
uv run python scripts/research/tl11_charts.py --out-dir site/static/img/2026-12-01-ctl-v2
```

## Not achieved

- No registered comparison on fresh seeds; 376 and 377 are claimed and unused.
- No declaration tuned for version 4.

## Next

- Step (b) of the owner's programme: robustness to bearing errors the model does not hold.
