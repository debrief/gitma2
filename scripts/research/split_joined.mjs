// Research note 21: the demonstrator's joined-legs splitter, unchanged, on exported periods.
//   node scripts/research/split_joined.mjs <problems.json> <out.json>
import { readFileSync, writeFileSync } from "node:fs";
import { splitterArrays } from "../../site/static/demo-data/js/splitters.js";
import { joinedSlicing, JOINED } from "../../site/static/demo-data/js/arctan.js";

const out = [];
for (const p of JSON.parse(readFileSync(process.argv[2]))) {
  const s = splitterArrays(p);
  const t0 = performance.now();
  const r = await joinedSlicing(s, JOINED);
  out.push({ ordinal: p.ordinal, spans: r.spans.map((x) => [s.t[x.lo], s.t[x.hi]]), knots: (r.knots || []).map((k) => s.t[k]), theta: r.theta, took: (performance.now() - t0) / 1000 });
}
writeFileSync(process.argv[3], JSON.stringify(out));
