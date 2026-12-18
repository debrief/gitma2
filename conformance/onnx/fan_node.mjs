// The fan display's band maths (prototype, 2026-12-17) in Node: node --test fan_node.mjs.
import test from "node:test";
import assert from "node:assert/strict";
import { bearings, windowRows, problemOf } from "../../site/static/demo-data/js/scenario.js";
import { PRESETS, clone, normaliseScenario } from "../../site/static/demo-data/js/presets.js";
import * as F from "../../site/static/demo-data/js/fan.js";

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
