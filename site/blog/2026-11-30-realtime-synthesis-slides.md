---
title: "Slides: the real-time segmenter track"
date: 2026-11-30T19:00
tags: [slides, spec-043]
---

import Slides from "@site/src/components/Slides";

Specs 039 to 042 in one deck: what the cut controls achieved against C″, what keeps them from
being candidates, and what was withdrawn on the way. The critical account is the
[write-up](/blog/2026/11/30/realtime-synthesis); this post is its illustrated companion.

<!-- truncate -->

<Slides slug="2026-11-30-realtime-synthesis" />

## What the figures show

- **vs T0**: range error on manoeuvring targets of C″-robust, C with edited bearings, the cut
  control and the hardened cut control, each over the robust solve told the true manoeuvre times,
  for the three registered seeds, clean and under the primary bearing errors.
- **Quiet**: the share of quiet targets given a false manoeuvre. The left panel holds registered
  figures on seed 375. The right panel holds spec 042's development figures on spent seeds, which
  are not test results.

## Reproducing the figures

```bash
uv run python scripts/research/rt_synthesis.py
```

```bash
uv run python scripts/research/rt_charts.py --out-dir site/static/img/2026-11-30-realtime-synthesis
```

The first command reads the committed records of specs 039 to 042 into
`experiments/20261130-rt-synthesis/`. The second draws the figures from that summary; sidecars
beside each SVG name its digest and the commit.

## Not achieved

- A real-time candidate: under the primary errors the best registered system still invents a
  manoeuvre on a third of quiet targets.
- Track plots: the studies scored declarations and pooled errors.

## Next

The track is closed unless the owner reopens it. C″ stands.
