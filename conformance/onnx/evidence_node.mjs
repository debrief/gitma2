// Spec 055: the browser's leg splitter against the Python one that passed the fresh-seed check, by
// its decisions, on golden periods of the spent seed 341: node --test evidence_node.mjs.
import test from "node:test";
import assert from "node:assert/strict";
import { golden, solve, compare, network } from "./evidence_lib.mjs";
import * as E from "../../site/static/demo-data/js/evidence.js";
import * as F from "../../site/static/demo-data/js/fan.js";
import { evidence } from "../../site/static/demo-data/js/splitters.js";

const cases = golden(new URL("demo/golden-evidence.json", import.meta.url).pathname);

for (const c of cases) {
  test(`${c.id}: the same history as Python`, async () => {
    const r = await solve(c);
    const d = compare(c, r);
    assert.ok(d.prob < 1e-3, `network ${d.prob}`);
    assert.ok(d.same, `${JSON.stringify(c.chosen.spans)} against ${JSON.stringify(r.chosen.spans)}`);
    assert.ok(d.time < 5, `turn times differ by ${d.time} s`);
    assert.ok(d.move < 0.01, `track differs by ${d.move} of range`);
    assert.ok(Math.abs(d.score) < 0.05, `score differs by ${d.score}`);
  });
}

// speed readings (owner 2026-12-27): the Python splitter of spec 055's fourth check, given the
// starting speed to 5% (speed_golden.py, used seed 413)
const speedCases = golden(new URL("demo/golden-speed.json", import.meta.url).pathname);
for (const c of speedCases) {
  test(`${c.id}: with a speed reading, the same history as Python`, async () => {
    const r = await solve(c);
    const d = compare(c, r);
    if (!d.same) {
      // a near tie (the port's record, browser-port.md): the page must hold Python's history at
      // Python's score, and prefer its own by less than the margin
      const kin = (h) => JSON.stringify(h.kinds.map((k) => k.map(Number)));
      const twin = r.judged.find((h) => h.spans.length === c.chosen.spans.length && kin(h) === kin(c.chosen) && h.spans.every((x, i) => Math.abs(x[0] - c.chosen.spans[i][0]) < 10 && Math.abs(x[1] - c.chosen.spans[i][1]) < 10));
      assert.ok(twin, `Python's history is not among the page's: ${JSON.stringify(c.chosen.spans)}`);
      assert.ok(Math.abs(twin.score - c.chosen.score) < 0.1, `its score differs by ${twin.score - c.chosen.score}`);
      assert.ok(r.chosen.spans.length === c.chosen.spans.length && r.chosen.score - twin.score < E.MARGIN, "not a near tie");
      return;
    }
    assert.ok(d.time < 5, `turn times differ by ${d.time} s`);
    assert.ok(d.move < 0.01, `track differs by ${d.move} of range`);
    assert.ok(Math.abs(d.score) < 0.05, `score differs by ${d.score}`);
  });
}

test("a speed reading is a measurement: it pulls the speed, and none changes nothing", async () => {
  const c = speedCases.find((x) => x.chosen.spans.length === 0);
  const out = [];
  for (const speeds of [undefined, [], [{ t: 0, v: 2 * c.speeds[0].v, sd: 0.02 }]]) out.push(await solve({ ...c, speeds }));
  assert.deepEqual(Array.from(out[0].chosen.theta), Array.from(out[1].chosen.theta));
  assert.ok(Math.abs(out[2].chosen.theta[3] / (2 * c.speeds[0].v) - 1) < 0.05, "the fit follows a tight reading");
  assert.equal(E.problem([0, 5], [0, 0], [0, 0], [0, 0], [1, 1], 0.01, [{ t: 99, v: 3, sd: 0.05 }, { t: 0, v: -1, sd: 0.05 }]).speeds.length, 0, "readings outside the window or without a speed are dropped");
});

test("the declared history: fewest turns within the margin of the best score", () => {
  const h = (score, n) => ({ score, spans: Array.from({ length: n }, (_, i) => [100 * i, 100 * i + 50]) });
  assert.equal(E.choose([h(10, 2), h(9.5, 1), h(8.9, 0)]).spans.length, 1); // 0 turns is outside the margin
  assert.equal(E.choose([h(10, 2), h(9.5, 1), h(9.2, 1)]).score, 9.5); // equal counts: the higher score
  assert.equal(E.choose([h(10, 2), h(9.5, 1)], 0.4).spans.length, 2);
  const c = cases.find((x) => x.id === "man2L-40"), top = c.judged.reduce((b, x) => (x.score > b.score ? x : b));
  assert.ok(top.spans.length > c.chosen.spans.length, "a golden period where the margin decides");
});

test("the splitter: spans in order, each inside its interval, a doubtful turn marked, no truth needed", async () => {
  const c = cases.find((x) => x.chosen.spans.length > 1);
  const valid = Array.from(c.valid, Number);
  const p = { t_s: c.z.map((_, k) => k * c.dt), bearing_rad: c.z, own_x_m: c.ox, own_y_m: c.oy, sigma_rad: c.sigma, bearing_valid: valid, knots: [] };
  const run = async (_name, feeds) => network(feeds);
  const r = await evidence.split(p, { run });
  assert.ok(r.spans.length > 0);
  r.spans.forEach((s, i) => {
    assert.ok(s.earliest_s <= s.start_s && s.end_s <= s.latest_s && s.end_s > s.start_s);
    assert.ok(i === 0 || s.start_s >= r.spans[i - 1].end_s);
    assert.equal(s.doubtful, s.stat < E.DOUBT);
  });
  await assert.rejects(evidence.split(p, { run, cancelled: () => true }), /cancelled/);
});

test("a window the learned model cannot read is searched without it, and says so", async () => {
  const c = cases.find((x) => x.chosen.spans.length === 0);
  const every = (a) => a.filter((_, k) => k % 2 === 0);
  const p = { t_s: every(c.z.map((_, k) => k * c.dt)), bearing_rad: every(c.z), own_x_m: every(c.ox), own_y_m: every(c.oy), sigma_rad: c.sigma, bearing_valid: every(Array.from(c.valid, Number)), knots: [] };
  const r = await evidence.split(p, { run: () => assert.fail("the model was run") });
  assert.match(r.message, /without the learned model/);
});

test("turnsOf: the lead is over the best history without a turn there", () => {
  const h = (score, ...spans) => ({ score, spans, kinds: spans.map(() => [true, false]) });
  const top = h(10, [100, 200], [1000, 1100]);
  const [a, b] = E.turnsOf(top, [top, h(8, [120, 260], [1000, 1100]), h(6, [100, 200]), h(-20, [1010, 1100])]);
  assert.deepEqual([a.lead, a.doubtful, a.from, a.to], [30, false, 100, 260]);
  assert.deepEqual([b.lead, b.doubtful], [4, true]);
});

test("the fan's bands from the search's tracks hold the truth on the golden periods, and repeat", async () => {
  let held = 0, rows = 0;
  for (const c of cases) {
    const r = await solve(c);
    const draws = E.drawTracks(r.problem, r.judged, 200);
    assert.ok(draws.length > 150, `${c.id}: ${draws.length} tracks`);
    assert.deepEqual(draws, E.drawTracks(r.problem, r.judged, 200));
    const p = { t_s: c.z.map((_, k) => k * c.dt), bearing_rad: c.z, own_x_m: c.ox, own_y_m: c.oy, sigma_rad: c.sigma, bearing_valid: Array.from(c.valid, Number) };
    const m = F.build(p, r.chosen.spans.map((s) => (s[0] + s[1]) / 2), { skip: r.chosen.spans, displayRows: 40 });
    const b = F.drawBands(m, draws);
    const step = Math.floor(c.z.length / 8);
    c.true_xy.forEach(([x, y], j) => {
      const i = j * step, n = m.disp.reduce((a, v, q) => (Math.abs(v - i) < Math.abs(m.disp[a] - i) ? q : a), 0), v = Math.hypot(x - c.ox[i], y - c.oy[i]);
      held += v >= b.q[n][0] && v <= b.q[n][4] ? 1 : 0;
      rows += 1;
    });
    // real-ship drift: the same warp for the same input, off when asked, and never a narrower band
    const drifted = E.wanderWarp(r.problem, draws);
    assert.deepEqual(drifted, E.wanderWarp(r.problem, draws));
    assert.ok(drifted.every((h) => h.warp && h.warp.g.every((g) => Math.abs(g) <= E.WANDER.cap)));
    assert.deepEqual(F.drawBands(m, drifted, { drift: false }).q, b.q);
    const wide = F.drawBands(m, drifted).q, ratio = (q) => q.map((x) => Math.log(x[4] / x[0])).reduce((u, v) => u + v, 0);
    assert.ok(ratio(wide) > ratio(b.q), `${c.id}: the drift did not widen the range band`);
    const near = F.bandOf(F.givenRange(b, 0, b.Rref[0]).speed), far = F.bandOf(F.givenRange(b, 0, b.Rref.at(-1)).speed);
    assert.ok([...near, ...far].every(Number.isFinite));
  }
  assert.ok(held / rows > 0.6, `${held} of ${rows}`); // a guard against a broken band; coverage is measured in fan_bands.mjs
});
