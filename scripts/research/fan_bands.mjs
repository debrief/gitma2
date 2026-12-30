// Spec 055: how often the fan display's bands hold the truth, on simulated periods.
//   node scripts/research/fan_bands.mjs run <periods.json> <part.json>
//   node scripts/research/fan_bands.mjs read <part.json>...
// Range: at every display row. Course and speed: given the true range at the reference time, as the
// strips show them given the analyst's. "legs": the profile on the legs found (the bands before);
// "search": the turn search's own tracks, softened (SOFTEN), softened by 3 (the first repair) and
// at face value.
import { readFileSync, writeFileSync } from "node:fs";
import { network } from "../../conformance/onnx/evidence_lib.mjs";
import * as E from "../../site/static/demo-data/js/evidence.js";
import * as F from "../../site/static/demo-data/js/fan.js";

const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
const median = (a) => a.slice().sort((x, y) => x - y)[a.length >> 1];
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const held = (v, q, lo = 0, hi = 4) => +(v >= q[lo] && v <= q[hi]);

// FAN_GRID=1: the settings tried for the bands (softening of scores; the spread of each history's
// fit scaled, or scaled by `tail` for a `share` of tracks)
const W = (scale, share = 0, tail = 1) => ({ scale, share, tail });
const GRID = process.env.FAN_GRID
  ? [3, 6, 12].flatMap((s) => [W(1), W(1.3), W(1.6), W(1, 0.2, 2.5), W(1, 0.3, 3), W(1.3, 0.2, 3)].map((w) => [`s${s} k${w.scale} h${w.share}x${w.tail}`, s, w]))
  : [["search", E.SOFTEN, E.WIDEN], ["search, softened by 3", 3, E.WIDEN], ["search, face value", 1, E.WIDEN]];

const MODEL = process.env.FAN_MODEL ? JSON.parse(readFileSync(process.env.FAN_MODEL)) : null;

async function run(file, out) {
  const rows = [];
  for (const c of JSON.parse(readFileSync(file)).cases) {
    const t = c.z.map((_, k) => 5 * k);
    if (process.env.FAN_ONLY_MODEL) {
      // the model's stated spread alone, on the display's rows (no search; the bands' rows exist)
      const q = MODEL?.[c.id];
      if (!q) continue;
      const m = F.build({ t_s: t, bearing_rad: c.z, own_x_m: c.ox, own_y_m: c.oy, sigma_rad: c.sigma, bearing_valid: c.valid, knots: [] }, [], { skip: [] });
      const tr = m.disp.map((i) => ({ r: Math.hypot(c.tgt[i][0] - c.ox[i], c.tgt[i][1] - c.oy[i]), c: Math.atan2(c.tgt[i][2], c.tgt[i][3]), s: Math.hypot(c.tgt[i][2], c.tgt[i][3]) }));
      const qr = m.disp.map((i) => q.range[i]), qc = m.disp.map((i) => q.course[i]), qs = m.disp.map((i) => q.speed[i]);
      rows.push({ id: c.id, rows: tr.length, res: { "AIS model": {
        range: mean(tr.map((v, j) => held(v.r, qr[j]))), range50: mean(tr.map((v, j) => held(v.r, qr[j], 1, 3))),
        err: median(tr.map((v, j) => Math.abs(Math.log(qr[j][2] / v.r)))), width: median(qr.map((x) => Math.sqrt(x[4] / x[0]))),
        course: mean(tr.map((v, j) => held(qc[j][2] + wrap(v.c - qc[j][2]), qc[j]))), speed: mean(tr.map((v, j) => held(v.s, qs[j]))),
      } } });
      writeFileSync(out, JSON.stringify(rows));
      continue;
    }
    const pb = E.problem(t, c.ox, c.oy, c.z, c.valid, c.sigma);
    const r = await E.searchHistories(pb, network, { fill: c.lost, noise: c.noise });
    const p = { t_s: t, bearing_rad: c.z, own_x_m: c.ox, own_y_m: c.oy, sigma_rad: c.sigma, bearing_valid: c.valid, knots: [] };
    const legs = r.chosen.spans;
    const m = F.build(p, legs.map((s) => (s[0] + s[1]) / 2), { skip: legs });
    const own = (i) => [c.ox[i], c.oy[i]];
    const truth = m.disp.map((i) => ({ r: Math.hypot(c.tgt[i][0] - own(i)[0], c.tgt[i][1] - own(i)[1]), c: Math.atan2(c.tgt[i][2], c.tgt[i][3]), s: Math.hypot(c.tgt[i][2], c.tgt[i][3]) }));
    const i0 = m.d.iref, Rtrue = Math.hypot(c.tgt[i0][0] - m.d.ox, c.tgt[i0][1] - m.d.oy);
    const kb = F.kinBands(m, F.conditional(m, Rtrue));
    const score = (q, course, speed) => ({
      range: mean(truth.map((v, j) => held(v.r, q[j]))), range50: mean(truth.map((v, j) => held(v.r, q[j], 1, 3))),
      err: median(truth.map((v, j) => Math.abs(Math.log(q[j][2] / v.r)))), width: median(q.map((x) => Math.sqrt(x[4] / x[0]))),
      course: mean(truth.map((v, j) => held(course(j)[2] + wrap(v.c - course(j)[2]), course(j)))), speed: mean(truth.map((v, j) => held(v.s, speed(j)))),
    });
    const leg = m.dispT.map((x) => m.d.legOf(x));
    const res = { legs: score(m.rangeBands.q, (j) => kb.course[leg[j]], (j) => kb.speed[leg[j]]) };
    for (const [name, soften, widen] of GRID) {
      const b = F.drawBands(m, E.drawTracks(r.problem, r.judged, 400, soften, widen));
      const g = m.disp.map((_, j) => F.givenRange(b, j, Rtrue)), qc = g.map((x) => F.bandOf(x.course)), qs = g.map((x) => F.bandOf(x.speed));
      res[name] = score(b.q, (j) => qc[j], (j) => qs[j]);
    }
    if (process.env.FAN_WANDER) for (const gain of process.env.FAN_WANDER.split(",").map(Number)) {
      const b = F.drawBands(m, E.wanderWarp(r.problem, E.drawTracks(r.problem, r.judged), { ...E.WANDER, gain }));
      const g = m.disp.map((_, j) => F.givenRange(b, j, Rtrue)), qc = g.map((x) => F.bandOf(x.course)), qs = g.map((x) => F.bandOf(x.speed));
      res[`search + drift x${gain}`] = score(b.q, (j) => qc[j], (j) => qs[j]);
    }
    if (MODEL && MODEL[c.id]) {
      // the AIS-trained model's own stated spread (fan_model.py): course and speed not given a range
      const q = MODEL[c.id];
      res["AIS model"] = score(m.disp.map((i) => q.range[i]), (j) => q.course[m.disp[j]], (j) => q.speed[m.disp[j]]);
    }
    const st = E.arcStates(r.chosen.theta, t, r.chosen.spans);
    const err = median(st.map((q, i) => Math.abs(Math.log(Math.hypot(q[0] - c.ox[i], q[1] - c.oy[i]) / Math.hypot(c.tgt[i][0] - c.ox[i], c.tgt[i][1] - c.oy[i])))));
    rows.push({ id: c.id, res, spans: r.chosen.spans, err, turns: r.turns.map((q) => ({ span: [q.start, q.end], lead: Number.isFinite(q.lead) ? q.lead : null, doubtful: q.doubtful })) });
    writeFileSync(out, JSON.stringify(rows));
  }
}

// 95% interval of a mean over periods, by bootstrap
function interval(a) {
  let s = 1;
  const u = () => { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; return s / 0x80000000; };
  const m = Array.from({ length: 2000 }, () => mean(a.map(() => a[Math.floor(u() * a.length)]))).sort((x, y) => x - y);
  return `[${m[50].toFixed(2)}, ${m[1949].toFixed(2)}]`;
}

function read(files) {
  const rows = files.flatMap((f) => JSON.parse(readFileSync(f)));
  console.log("| periods | bands | 90% range band held the truth | 50% band | half-width × ÷ | median range error | 90% course held | 90% speed held |\n|---|---|---|---|---|---|---|---|");
  for (const s of [...new Set(rows.map((r) => r.id.split("-")[0]))]) for (const k of Object.keys(rows[0].res)) {
    const a = rows.filter((r) => r.id.split("-")[0] === s).map((r) => r.res[k]), of = (q) => a.map((x) => x[q]);
    console.log(`| ${s}, ${a.length} | ${k} | ${mean(of("range")).toFixed(2)} ${interval(of("range"))} | ${mean(of("range50")).toFixed(2)} | ${median(of("width")).toFixed(2)} | ${(100 * median(of("err"))).toFixed(1)}% | ${mean(of("course")).toFixed(2)} | ${mean(of("speed")).toFixed(2)} |`);
  }
}

const [what, ...args] = process.argv.slice(2);
if (what === "run") await run(...args);
else read(args);
