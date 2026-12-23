// Spec 055: worked examples for the slides, the old and the new leg splitter on the same periods.
//   node scripts/research/split_examples.mjs run <periods.json> <part.json>
//   node scripts/research/split_examples.mjs pick <out.json> <part.json>...
// Periods are chosen by rule, not by eye (RULES), and the rule is printed beside each figure.
import { readFileSync, writeFileSync } from "node:fs";
import { network } from "../../conformance/onnx/evidence_lib.mjs";
import { joinedSlicing, JOINED } from "../../site/static/demo-data/js/arctan.js";
import * as E from "../../site/static/demo-data/js/evidence.js";
import { splitterArrays } from "../../site/static/demo-data/js/splitters.js";

const median = (a) => a.slice().sort((x, y) => x - y)[a.length >> 1];
const NEAR = 120;

// the joined-legs track: a start and a velocity, then a velocity step at each knot
function chord(th, knots, t) {
  return t.map((s) => {
    let x = th[0] + th[2] * s, y = th[1] + th[3] * s;
    knots.forEach((k, j) => { if (s > k) { x += th[4 + 2 * j] * (s - k); y += th[5 + 2 * j] * (s - k); } });
    return [x, y];
  });
}

const error = (c, xy) => median(xy.map((p, i) => Math.abs(Math.log(Math.hypot(p[0] - c.ox[i], p[1] - c.oy[i]) / Math.hypot(c.tgt[i][0] - c.ox[i], c.tgt[i][1] - c.oy[i])))));

// true turns found (within two minutes, one to one) and turns invented
function score(truth, spans) {
  const left = spans.slice();
  let found = 0;
  for (const s of truth) {
    const m = (s[0] + s[1]) / 2, d = left.map((q) => Math.abs((q[0] + q[1]) / 2 - m)), i = d.indexOf(Math.min(...d));
    if (left.length && d[i] <= NEAR) { found += 1; left.splice(i, 1); }
  }
  return { found, invented: left.length };
}

async function run(file, out) {
  const rows = [];
  for (const c of JSON.parse(readFileSync(file)).cases) {
    const t = c.z.map((_, k) => 5 * k);
    const s = splitterArrays({ t_s: t, own_x_m: c.ox, own_y_m: c.oy, bearing_rad: c.z, bearing_valid: c.valid, sigma_rad: c.sigma });
    const j = await joinedSlicing(s, JOINED);
    const oldSpans = j.spans.map((q) => [s.t[q.lo], s.t[q.hi]]), oldXy = chord(j.theta, (j.knots || []).map((k) => s.t[k]), t);
    const r = await E.searchHistories(E.problem(t, c.ox, c.oy, c.z, c.valid, c.sigma), network, { fill: c.lost, noise: c.noise });
    const xy = E.arcStates(r.chosen.theta, t, r.chosen.spans).map((p) => p.slice(0, 2));
    const turns = r.turns.map((q) => ({ span: [q.start, q.end], from: q.from, to: q.to, doubtful: q.doubtful }));
    rows.push({
      id: c.id, sigma: c.sigma, valid: c.valid, z: c.z, own: t.map((_, i) => [c.ox[i], c.oy[i]]), target: c.tgt, truth: c.true,
      before: { spans: oldSpans, xy: oldXy, error: error(c, oldXy), ...score(c.true, oldSpans) },
      now: { turns, xy, error: error(c, xy), ...score(c.true, turns.map((q) => q.span)) },
    });
    writeFileSync(out, JSON.stringify(rows));
  }
}

const gain = (r) => r.before.error / r.now.error;
const RULES = [
  ["usual", "man2L", "two or more true turns: the median improvement in range error", (r) => r.truth.length >= 2, gain, (a) => a[a.length >> 1]],
  ["loses", "man2L", "at least one true turn: the period where the new splitter loses most to the old", (r) => r.truth.length >= 1, gain, (a) => a[0]],
  ["steady", "quietL", "steady targets given a turn: the larger range error", (r) => r.now.turns.length > 0, (r) => r.now.error, (a) => a.at(-1)],
  ["messy", "man2A", "all four bearing errors: the median range error", () => true, (r) => r.now.error, (a) => a[a.length >> 1]],
];

function pick(out, files) {
  const rows = files.flatMap((f) => JSON.parse(readFileSync(f)));
  const examples = [];
  for (const [name, group, rule, keep, key, take] of RULES) {
    const a = rows.filter((r) => r.id.split("-")[0] === group && keep(r)).sort((x, y) => key(x) - key(y));
    if (!a.length) { console.log(`${name}: none`); continue; }
    const r = take(a), thin = (v) => v.filter((_, i) => i % 3 === 0), m = (v) => v.map((p) => [+p[0].toFixed(1), +p[1].toFixed(1)]);
    console.log(name, r.id, `of ${a.length}`, "before", r.before.found, r.before.invented, r.before.error.toFixed(3), "now", r.now.found, r.now.invented, r.now.error.toFixed(3), "of", r.truth.length);
    examples.push({ name, id: r.id, rule, of: a.length, dt_s: 15, sigma: r.sigma, valid: thin(r.valid), z: thin(r.z).map((v) => +v.toFixed(5)), own: m(thin(r.own)), target: thin(r.target).map((p) => p.map((v) => +v.toFixed(3))), truth: r.truth,
      before: { ...r.before, xy: m(thin(r.before.xy)) }, now: { ...r.now, xy: m(thin(r.now.xy)) } });
  }
  writeFileSync(out, JSON.stringify({ seed: 341, examples }) + "\n");
}

const [what, a, ...rest] = process.argv.slice(2);
if (what === "run") await run(a, rest[0]);
else pick(a, rest);
