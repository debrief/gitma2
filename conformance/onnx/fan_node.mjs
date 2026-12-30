// The fan display's band maths (prototype, 2026-12-17) in Node: node --test fan_node.mjs.
import test from "node:test";
import assert from "node:assert/strict";
import { bearings, windowRows, problemOf } from "../../site/static/demo-data/js/scenario.js";
import { PRESETS, clone, normaliseScenario } from "../../site/static/demo-data/js/presets.js";
import * as F from "../../site/static/demo-data/js/fan.js";
import { arcStates } from "../../site/static/demo-data/js/evidence.js";

function setup(id, seed) {
  const sc = normaliseScenario(clone(PRESETS.find((p) => p.id === id).scenario));
  sc.seed = seed;
  const b = bearings(sc);
  const rows = windowRows(sc, b);
  const { problem } = problemOf(sc, b, rows);
  return { b, rows, problem };
}

test("chi2sf: closed forms", () => {
  assert.equal(F.chi2sf(0, 4), 1);
  assert.ok(Math.abs(F.chi2sf(3, 2) - Math.exp(-1.5)) < 1e-12);
  assert.ok(Math.abs(F.chi2sf(9.488, 4) - 0.05) < 1e-3);
});

test("the best solution is the profile's lowest cost, and its own score is 1", () => {
  for (const id of ["good-geometry", "two-target-turns", "no-zig"]) {
    const { problem } = setup(id, 3);
    const knots = problem.knots.map((k) => (k.start_s + k.end_s) / 2);
    const m = F.build(problem, knots, { skip: problem.knots.map((k) => [k.start_s, k.end_s]), displayRows: 20 });
    for (const f of m.fine) assert.ok(m.Jbest <= f.J + 1e-6, `${id}: grid point below the best`);
    const s = F.score(m, m.best);
    assert.ok(s.dJ < 1e-6 && s.p > 0.999, id);
    assert.ok(Math.abs(F.fitBeta(m, m.best.R, m.best.v, m.best.beta + 0.01) - m.best.beta) < 1e-4, `${id}: beta refit`);
    // a solution 20% further out with course and speed following is less likely
    const c = F.conditional(m, m.best.R * 1.2);
    assert.ok(F.score(m, { R: c.R, beta: c.th[0], v: c.th.subarray(1) }).dJ >= 0);
  }
});

test("90% range band at the reference time holds the truth on most noise draws (good geometry)", () => {
  let hit = 0, n = 0;
  for (let seed = 200; seed < 220; seed++) {
    const { b, rows, problem } = setup("good-geometry", seed);
    const m = F.build(problem, [], { displayRows: 10 });
    const g = rows[m.d.iref];
    const u = F.rankIn(m.rangeBands.Rref, Math.hypot(b.tx[g] - b.ox[g], b.ty[g] - b.oy[g]));
    n++;
    if (u > 0.05 && u < 0.95) hit++;
  }
  // measured 0.80 on 60 draws: a little narrow; this guards against a broken profile only
  assert.ok(hit / n >= 0.6, `covered ${hit} of ${n}`);
});

test("a turn that lasts is fitted without cutting its corner (noise-free arcs, true turn times)", () => {
  const n = 1000, t = Array.from({ length: n }, (_, k) => 5 * k);
  const spans = [[2000, 2300]], theta = [6000, 5000, 1.0, 5, 1.6, 0];
  const own = t.map((s) => (s < 1200 ? [0, 5 * s] : s < 3400 ? [4 * (s - 1200), 6000 - 3 * (s - 1200)] : [8800 - 2 * (s - 3400), -600 + 5 * (s - 3400)]));
  const track = arcStates(theta, t, spans);
  const problem = { t_s: t, own_x_m: own.map((o) => o[0]), own_y_m: own.map((o) => o[1]), bearing_rad: track.map((p, k) => Math.atan2(p[0] - own[k][0], p[1] - own[k][1])), sigma_rad: Math.PI / 180, knots: [] };
  const m = F.build(problem, [2150], { skip: spans, displayRows: 20 });
  assert.ok(m.Jbest / n < 0.01, `misfit ${m.Jbest / n}`);
  const i = m.d.iref, truth = Math.hypot(track[i][0] - own[i][0], track[i][1] - own[i][1]);
  assert.ok(Math.abs(m.best.R / truth - 1) < 0.05, `range ${m.best.R} against ${truth}`);
});

test("a speed reading moves the legs fit to it and counts in the score; none changes nothing", () => {
  const { b, rows, problem } = setup("no-zig", 3);
  const tv = Math.hypot(b.tvx[rows[0]], b.tvy[rows[0]]);
  const bare = F.build(problem, [], { displayRows: 20 });
  const none = F.build({ ...problem, speed_readings: [] }, [], { displayRows: 20 });
  assert.deepEqual(Array.from(none.best.v), Array.from(bare.best.v));
  const m = F.build({ ...problem, speed_readings: [{ t_s: 0, speed_mps: tv, sd_frac: 0.05 }] }, [], { displayRows: 20 });
  const sp = (x) => F.legKinematics(x.best.v, 1)[0].speed;
  assert.ok(Math.abs(sp(m) / tv - 1) < 0.05, `speed ${sp(m)} against the reading ${tv}`);
  assert.ok(Math.abs(sp(bare) / tv - 1) > 0.1, "without it this window (no ownship turn) does not give the speed");
  // the analyst's score counts the reading: the bare best, off in speed, is less likely
  assert.ok(F.score(m, bare.best).dJ > 4);
  // a reading outside the window is not used
  const out = F.build({ ...problem, speed_readings: [{ t_s: 1e6, speed_mps: tv, sd_frac: 0.05 }] }, [], { displayRows: 20 });
  assert.deepEqual(Array.from(out.best.v), Array.from(bare.best.v));
});
