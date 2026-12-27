// Spec 055: runs the browser's leg splitter (site/static/demo-data/js/evidence.js) on the golden
// periods of evidence_golden.py, with spec 016's network in onnxruntime-web's Node build.
import { readFileSync } from "node:fs";
import * as E from "../../site/static/demo-data/js/evidence.js";

const site = new URL("../../site/static/", import.meta.url).pathname;
let ort = null, ses = null;
export async function network(feeds) {
  if (!ses) {
    ort = await import("onnxruntime-web");
    ort.env.wasm.numThreads = 1;
    ses = await ort.InferenceSession.create(site + "demo-data/tlm-s1.onnx");
  }
  const o = await ses.run({
    features: new ort.Tensor("float32", feeds.features.data, feeds.features.shape),
    mask: new ort.Tensor("bool", feeds.mask.data, feeds.mask.shape),
  });
  return Object.fromEntries(Object.entries(o).map(([k, t]) => [k, Float64Array.from(t.data, Number)]));
}

export const golden = (path) => JSON.parse(readFileSync(path)).cases;

export async function solve(c) {
  const t = Float64Array.from(c.z, (_, k) => k * c.dt);
  const pb = E.problem(t, Float64Array.from(c.ox), Float64Array.from(c.oy), Float64Array.from(c.z), Uint8Array.from(c.valid, Number), c.sigma, c.speeds || []);
  const t0 = performance.now();
  const r = await E.searchHistories(pb, network, { fill: c.lost, noise: c.noise });
  const states = E.arcStates(r.chosen.theta, t, r.chosen.spans);
  const step = Math.floor(t.length / 8);
  return { ...r, xy: states.filter((_, i) => i % step === 0).map((s) => s.slice(0, 2)), seconds: (performance.now() - t0) / 1000 };
}

// how the two answers differ: the same turns (count, kinds) or not, the largest difference of a
// turn's time (s) and of position as a share of range
export function compare(c, r) {
  const a = c.chosen, b = r.chosen;
  const same = a.spans.length === b.spans.length && a.kinds.every((k, i) => k.every((v, j) => Boolean(v) === b.kinds[i][j]));
  const time = same ? Math.max(0, ...a.spans.flatMap((s, i) => s.map((v, j) => Math.abs(v - b.spans[i][j])))) : NaN;
  const step = Math.floor(c.z.length / 8);
  const move = Math.max(...c.chosen_xy.map((p, i) => Math.hypot(p[0] - r.xy[i][0], p[1] - r.xy[i][1]) / Math.hypot(p[0] - c.ox[i * step], p[1] - c.oy[i * step])));
  const prob = Math.max(...c.prob.map((v, j) => Math.abs(v - r.prob[j])));
  return { same, time, move, score: b.score - a.score, prob, judged: r.judged.length - c.judged.length, seconds: r.seconds };
}
