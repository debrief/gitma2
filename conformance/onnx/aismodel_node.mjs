// Spec 055: the page's port of the retrained AIS model's statement (aismodel.js, the graph
// ais-loss.onnx in onnxruntime-web) against Python (aismodel_golden.py) on the leg splitter's
// golden periods, and the fan display's bands built from it: node --test aismodel_node.mjs.
import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import * as A from "../../site/static/demo-data/js/aismodel.js";
import * as F from "../../site/static/demo-data/js/fan.js";

const site = new URL("../../site/static/demo-data/", import.meta.url).pathname;
const gold = JSON.parse(readFileSync(new URL("demo/golden-aismodel.json", import.meta.url)));
const inputs = JSON.parse(readFileSync(new URL("demo/golden-evidence.json", import.meta.url))).cases;
const info = JSON.parse(readFileSync(site + "ais-loss.json"));

let ort = null, ses = null;
async function run(feeds) {
  if (!ses) {
    ort = await import("onnxruntime-web");
    ort.env.wasm.numThreads = 1;
    ses = await ort.InferenceSession.create(site + "ais-loss.onnx");
  }
  const o = await ses.run({
    features: new ort.Tensor("float32", feeds.features.data, feeds.features.shape),
    mask: new ort.Tensor("bool", feeds.mask.data, feeds.mask.shape),
  });
  return Object.fromEntries(Object.entries(o).map(([k, t]) => [k, Float64Array.from(t.data, Number)]));
}
const problem = (c) => ({ t_s: c.z.map((_, k) => k * c.dt), bearing_rad: c.z, own_x_m: c.ox, own_y_m: c.oy, sigma_rad: c.sigma, bearing_valid: Uint8Array.from(c.valid, Number), knots: [] });

test("the graph and the golden statements are of the checkpoint the record judged", () => {
  assert.equal(createHash("sha256").update(readFileSync(site + "ais-loss.onnx")).digest("hex"), info.onnx_sha256);
  assert.equal(gold.checkpoint_sha256, info.checkpoint_sha256);
});

for (const g of gold.cases) {
  test(`${g.id}: the page states what Python states`, async () => {
    const p = problem(inputs.find((c) => c.id === g.id));
    assert.equal(A.refusal(p), null);
    const { feeds, th } = A.feeds(p);
    const st = A.statement(p, await run(feeds), th);
    let dr = 0, ds = 0, dv = 0;
    g.range.forEach((r, j) => {
      const k = j * g.step;
      dr = Math.max(dr, Math.abs(Math.log(st.range[k] / r)));
      ds = Math.max(ds, Math.abs(Math.log(st.sdLn[k] / g.sd[j][0])), Math.abs(Math.log(st.sv[k][0] / 10 / g.sd[j][1])), Math.abs(Math.log(st.sv[k][1] / 10 / g.sd[j][2])));
      dv = Math.max(dv, Math.abs(st.v[k][0] / 10 - g.velocity[j][0]), Math.abs(st.v[k][1] / 10 - g.velocity[j][1]));
    });
    assert.ok(dr < 2e-3, `range differs by ${dr} in ln`);
    assert.ok(ds < 5e-3, `an sd differs by ${ds} in ln`);
    assert.ok(dv < 2e-3, `a velocity mean differs by ${dv} (units of 10 m/s)`);
    // the display's bands: the range points are the log-normal's, at the display's rows
    const m = F.build(p, [], { skip: [] });
    const b = F.modelBands(m, st);
    m.disp.forEach((i, j) => {
      if (i % g.step) return;
      b.q[j].forEach((v, q) => assert.ok(Math.abs(Math.log(v / g.range_points[i / g.step][q])) < 4e-3));
    });
    // sampled course and speed: the middle is the model's own velocity, within sampling error
    const j = Math.floor(m.disp.length / 2), i = m.disp[j];
    const sp = F.bandOf(b.rows[j].speed), own = Math.hypot(st.track[i][2], st.track[i][3]);
    assert.ok(sp[0] <= sp[2] && sp[2] <= sp[4]);
    assert.ok(Math.abs(sp[2] - own) < 0.5 * Math.max(st.sv[i][0], st.sv[i][1]) + 0.1, `speed median ${sp[2]} against ${own}`);
    assert.equal(b.rows[j].course.length, b.lnRef.length);
    assert.deepEqual(F.givenRange(b, j, 2 * st.range[m.d.iref]).speed, b.rows[j].speed);
  });
}

test("a problem the model cannot read is refused with a reason", () => {
  const p = problem(inputs[0]);
  assert.match(A.refusal({ ...p, t_s: p.t_s.map((t) => 2 * t) }), /5-second/);
  assert.match(A.refusal({ ...p, bearing_valid: new Uint8Array(p.t_s.length) }), /twelve/);
});
