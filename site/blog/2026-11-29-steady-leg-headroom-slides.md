---
title: "Slides: what a better steady-leg detector has to deliver"
date: 2026-11-29T16:00
tags: [slides, spec-040]
---

import Slides from "@site/src/components/Slides";

Spec 040 measured, before anyone builds a new detector, where the gap between our real-time
segmenter and a solve told the true manoeuvre times lies. The deck shows the three experiments
on the fresh seed and what the review panel made of them. The critical account is the
[write-up](/blog/2026/11/29/steady-leg-headroom); this post is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-11-29-steady-leg-headroom" />

## What the figures show

- **Miss by cost** (E1): the share of true target changes each system misses, grouped by how
  much leaving the change out raises the solve's cost at the scored moment.
- **Scan null** (E2): the 95th percentile of a split test's statistic on targets that hold
  their course, by bearing-error condition and window length, with wild bearings edited out.
  The dashed line is the threshold of 25.
- **Variants** (E3): the solve told the true structure, altered, against the same solve
  unaltered. The two "limits" bars carry the sign error described in the write-up.
- **Gap** (after the panel, on the spent seed): the told-truth solve without the changes C″
  missed, the corrected limits, the cut control and C″.

## Reproducing the figures

```bash
uv run python scripts/research/sl_charts.py --out-dir site/static/img/2026-11-29-steady-leg-headroom
```

The charts are built from the committed `summary.json` files of
`experiments/20261129-headroom-e1/`, `-e2/`, `-e3/` and `-summary/supplement-run/`; sidecars
beside each SVG name the inputs' digests and the commit.

## Not achieved

- A test of limits on speed and range in the quoted run (a sign error; corrected afterwards).
- A decided answer on whether C″'s misses are mostly undetectable.
- Timing isolated from structure in C″'s own errors; the scan's power on short windows.
- Track plots: the study scores structure and has no single-engagement figure.

## Next

The owner's choice: harden the cut control on held course (recommended), the joined-leg splitter
as its own spec, or stop here.
