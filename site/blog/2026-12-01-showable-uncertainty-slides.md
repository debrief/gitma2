---
title: "Slides: an uncertainty the time-late control can show, scored"
date: 2026-12-01
tags: [slides, spec-046]
---

import Slides from "@site/src/components/Slides";

Spec 046 put a statement of uncertainty beside `ctl`'s declared track: a 90% interval for range,
course and speed on every row, and the probability that the declared manoeuvre history is right.
On test seed 381 (400 Annex B periods, scored once) the registered rule shows course and the
history probability, and not range or speed, which over-cover by 0.003. The panel narrowed that:
the probability fails the spec's own ±0.05 criterion, the intervals are the wrong shape, and the
candidates' spread adds nothing over a scaled Laplace sd. Nothing is shown to an operator yet;
`ctl` stands unchanged. [Kickoff](./2026-12-01-showable-uncertainty-kickoff.md).

<!-- truncate -->

<Slides slug="2026-12-01-showable-uncertainty" />

## What the figures show

**Coverage** (test record `experiments/20261201-tlu/`): Annex B range 0.935 [0.916, 0.953],
course 0.911 [0.891, 0.930] (15% of rows undetermined), speed 0.937 [0.919, 0.953]; by thirds
of the bound from about 0.96 where it is tight to 0.85 to 0.90 where it is loose; 0.83 to 0.89
where the declared history is wrong; quiet targets over-cover (0.97 to 0.98) and the shifted
prior under-covers (0.85 to 0.87).

**History probability**: stated 0.631, right 0.693; every bin under-confident; by true
manoeuvre count the stated value is flat while the rate right falls from 0.79 to 0.55.

## Critical reading

- The registered history band ([0.8, 1.25] on right ÷ stated) was looser than the spec's
  SC-003 (±0.05 on the difference); on SC-003 it fails, +0.061 [0.021, 0.102].
- A median normalised squared error of 0.10 to 0.20 (0.45 nominal) means the stated widths are
  too large on typical rows and too short in the tail: 90% is reached on average.
- Against a scaled Laplace sd the statement is level in range and course and worse in speed: the
  1.9× gain over a constant width is an sd beating a constant.
- Range and speed's "not shown" is the rule's output by 0.003 and nothing more.

## Reproducing the figures

```bash
uv run python scripts/research/tlu_freeze.py <fit record> <check record>   # the frozen statement
uv run python scripts/research/tlu_charts.py --out-dir site/static/img/2026-12-01-showable-uncertainty
```

## Not achieved

- No statement fit to show; the agreeing / disputed and settled / unsettled slices.

## Next

- The owner's choice: a bound-conditioned statement on spent seeds, re-registered against
  stronger controls; or step (d), an ambiguity report and ownship advice.
