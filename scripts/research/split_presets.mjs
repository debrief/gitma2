// Research note 21: the demonstrator's presets as problems (six noise draws each) with the joined
// splitter's answer beside, for split_presets.py.
//   node scripts/research/split_presets.mjs <out.json>
import { writeFileSync } from "node:fs";
import { PRESETS, clone } from "../../site/static/demo-data/js/presets.js";
import { bearings, problemOf, windowRows } from "../../site/static/demo-data/js/scenario.js";
import { splitterArrays } from "../../site/static/demo-data/js/splitters.js";
import { joinedSlicing, JOINED } from "../../site/static/demo-data/js/arctan.js";

const out = [];
for (const { id, scenario } of PRESETS)
  for (let seed = 1; seed <= 6; seed++) {
    const sc = { ...clone(scenario), seed };
    const b = bearings(sc);
    const rows = windowRows(sc, b);
    const { problem, origin } = problemOf(sc, b, rows);
    const s = splitterArrays(problem);
    const t0 = performance.now();
    const r = await joinedSlicing(s, JOINED);
    out.push({ ...problem, preset: id, seed, truth: rows.map((i) => [b.tx[i] - origin[0], b.ty[i] - origin[1], b.tvx[i], b.tvy[i]]), joined: { spans: r.spans.map((x) => [s.t[x.lo], s.t[x.hi]]), theta: r.theta, knots: (r.knots || []).map((x) => s.t[x]), took: (performance.now() - t0) / 1000 } });
  }
writeFileSync(process.argv[2], JSON.stringify(out));
