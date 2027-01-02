// Spec 055: the time-late leg splitter that passed the fresh-seed check
// (experiments/20261223-splitter-fresh/, `search+net`), ported from Python. A classical search over
// manoeuvre histories, each fitted by an arc model (constant course and speed on legs, constant
// rates between a manoeuvre's two times) with a prior on how targets manoeuvre, and scored by its
// evidence (Laplace). Spec 016's trained network adds candidates at the turns it sees and 0.2 of
// its log-likelihood to each score; the history declared is the one of fewest turns within 1 of the
// best score (the tuned setting that passed the second check, experiments/20261223-splitter-fresh2/). Ports of tma2.timelate.{arc,retest,prior,search,hedge,corr,
// thin} and scripts/research/split_{dev,fast,fresh}.py, whose names are kept; checked against
// Python by decisions in conformance/onnx/evidence_node.mjs.
//
// A history is {theta, spans, kinds, prior, ev, legs}: theta = [x0, y0, course0, speed0, (dcourse,
// dspeed) per manoeuvre], spans = [[start, end], ...] s, kinds = [[turn, speed change], ...].
import { interp, periodFeatures, smoothedBearing, tokenRows, MAX_ROWS, N_FEATURES, DT } from "./tlm.js";

const TAU = 2 * Math.PI;
const LOG_2PI = Math.log(TAU);
const SUB = 5, MIN_SPEED = 0.05, MAX_TURN = 3.0, MAX_DV = 6.0, MAX_ANGLE_STEP = 0.5; // arc.py
const MIN_DURATION = 10, MAX_DURATION = 900, NEW_DURATION = 90, EVERY = 30, CLEAR = 60, TOP_ADD = 3; // retest.py
const TURN_STARTS = [-1.75, -0.8, 0.8, 1.75];
const KINDS = [[true, false], [false, true], [true, true]];
const SAME_S = 120, MOST = 10, STEPS = 12, TOP = 10;
export const QUIET = 0.01, WEIGHT = 0.2, MARGIN = 1, THRESHOLDS = [0.2, 0.3, 0.5];

const wrap = (a) => a - TAU * Math.floor((a + Math.PI) / TAU);
const clamp = (x, lo, hi) => Math.min(Math.max(x, lo), hi);
const sum = (a) => a.reduce((s, x) => s + x, 0);
const range = (lo, hi) => ({ min: lo, max: hi });

// ---------- the prior (prior.py, version 3; configs/timelate/tl-ranges.json and tl-broad.json) ----------
export const PRIORS = {
  v3: {
    name: "v3", leg: { mean: 1500, sd: 546, min: 300 }, weights: { course: 0.8, speed: 0.1, both: 0.1 },
    angle: range(0.5235987755982988, 2.0943951023931953), turnRate: range(0.004363323129985824, 0.017453292519943295), dv: range(1.028888888888889, 3.086666666666667),
    acc: range(0.01, 0.05), speed: range(1.5433333333333334, 10.28888888888889), range0: range(2000, 20000),
  },
  broad: {
    name: "broad", leg: { mean: 1320, sd: 819, min: 300 }, weights: { course: 0.5, speed: 0.25, both: 0.25 },
    angle: range(0.17453292519943295, 2.6179938779914944), turnRate: range(0.002908882086657216, 0.026179938779914945), dv: range(0.6859259259259259, 4.630000000000001),
    acc: range(0.006666666666666667, 0.075), speed: range(1.5433333333333334, 10.28888888888889), range0: range(2000, 20000),
  },
};

function erfc(x) {
  const a = Math.abs(x);
  let r;
  if (a < 2.5) {
    let term = a, s = a;
    for (let n = 1; n < 80; n++) {
      term *= (-a * a) / n;
      s += term / (2 * n + 1);
      if (Math.abs(term) < 1e-18 * Math.abs(s)) break;
    }
    r = 1 - (2 / Math.sqrt(Math.PI)) * s;
  } else {
    let f = 0;
    for (let n = 60; n > 0; n--) f = (n / 2) / (a + f);
    r = Math.exp(-a * a) / (Math.sqrt(Math.PI) * (a + f));
  }
  return x >= 0 ? r : 2 - r;
}
const phi = (x) => 0.5 * erfc(-x / Math.SQRT2);

function logSoft(x, u) {
  const s = (u.max - u.min) / 10;
  const d = Math.max(u.min - x, x - u.max, 0);
  return -0.5 * (d / s) ** 2 - Math.log(u.max - u.min + s * Math.sqrt(TAU));
}
const shoulder = (x, u) => Math.max(u.min - x, x - u.max, 0) / ((u.max - u.min) / 10);

function legPdf(p, g) {
  const zmin = (p.leg.min - p.leg.mean) / p.leg.sd;
  const atMin = Math.exp(-0.5 * zmin * zmin) / (p.leg.sd * Math.sqrt(TAU));
  const s = p.leg.min / 10;
  const norm = 1 - phi(zmin) + atMin * s * Math.sqrt(Math.PI / 2);
  if (g >= p.leg.min) {
    const z = (g - p.leg.mean) / p.leg.sd;
    return -0.5 * z * z - Math.log(p.leg.sd) - 0.5 * LOG_2PI - Math.log(norm);
  }
  return Math.log(atMin) - 0.5 * ((p.leg.min - g) / s) ** 2 - Math.log(norm);
}
function legSf(p, g) {
  if (g < p.leg.min) return 1;
  return (1 - phi((g - p.leg.mean) / p.leg.sd)) / (1 - phi((p.leg.min - p.leg.mean) / p.leg.sd));
}
const tails = new Map();
function legTail(p, g) {
  const key = `${p.name}:${g}`;
  if (!tails.has(key)) {
    const end = Math.max(g, p.leg.mean + 8 * p.leg.sd), h = (end - g) / 399;
    let s = 0;
    for (let i = 0; i < 400; i++) s += legSf(p, g + i * h) * (i === 0 || i === 399 ? 0.5 : 1);
    if (tails.size > 500) tails.clear();
    tails.set(key, s * h);
  }
  return tails.get(key);
}

function logPrior(p, theta, spans, kinds, tEnd, range0) {
  const m = spans.length;
  const mean = legTail(p, 0);
  const log = (x) => Math.log(Math.max(x, 1e-300));
  let legs = 0;
  if (m === 0) legs = log(legTail(p, tEnd) / mean);
  else {
    legs += log(legSf(p, spans[0][0]) / mean);
    for (let i = 0; i < m - 1; i++) legs += legPdf(p, spans[i + 1][0] - spans[i][1]);
    legs += log(legSf(p, tEnd - spans[m - 1][1]));
  }
  let changes = 0, speed = theta[3], state = logSoft(speed, p.speed);
  for (let i = 0; i < m; i++) {
    const dv = theta[5 + 2 * i], dur = spans[i][1] - spans[i][0];
    const [turn, change] = kinds[i];
    changes += Math.log(turn && change ? p.weights.both : turn ? p.weights.course : p.weights.speed);
    if (turn) {
      const a = Math.max(Math.abs(theta[4 + 2 * i]), 1e-6);
      changes += Math.log(0.5) + logSoft(a, p.angle) + logSoft(a / dur, p.turnRate) + Math.log(a / (dur * dur));
    }
    if (change) {
      const a = Math.max(Math.abs(dv), 1e-6);
      changes += Math.log(0.5) + logSoft(a, p.dv);
      if (!turn) changes += logSoft(a / dur, p.acc) + Math.log(a / (dur * dur));
      speed += dv;
      state += logSoft(speed, p.speed) - logSoft(0.5 * (p.speed.min + p.speed.max), p.speed);
    }
  }
  const lo = p.range0.min / 4, hi = p.range0.max * 4, r = clamp(range0, 1, 1e9);
  state += -2 * Math.log(r) - Math.log(Math.log(hi / lo)) - 2 * LOG_2PI;
  if (!(r >= lo && r <= hi)) state += -0.5 * (Math.log(r / clamp(r, lo, hi)) / 0.3) ** 2;
  return { legs, changes, state };
}

// the volume each factor without a Gaussian residual leaves, as a diagonal precision
function openPrecision(p, theta, spans, kinds, range0) {
  const m = spans.length;
  const dens = (x, u) => Math.exp(logSoft(x, u));
  const r = clamp(range0, 1, 1e9);
  const xy = 1 / (r * r * Math.log((p.range0.max * 4) / (p.range0.min / 4)));
  const d = [xy, xy, 1 / TAU, TAU * dens(theta[3], p.speed) ** 2], durs = [];
  for (let i = 0; i < m; i++) {
    const a = Math.max(Math.abs(theta[4 + 2 * i]), 1e-6), b = Math.max(Math.abs(theta[5 + 2 * i]), 1e-6);
    const dur = Math.max(spans[i][1] - spans[i][0], 1e-3);
    const [turn, change] = kinds[i];
    d.push(turn ? TAU * (0.5 * dens(a, p.angle)) ** 2 : 1, change ? TAU * (0.5 * dens(b, p.dv)) ** 2 : 1);
    const [size, rate] = turn ? [a, p.turnRate] : [b, p.acc];
    durs.push(TAU * ((dens(size / dur, rate) * size) / (dur * dur)) ** 2);
  }
  for (let i = 0; i < m; i++) d.push(i ? 0 : TAU * (legSf(p, spans[0][0]) / legTail(p, 0)) ** 2);
  return d.concat(durs);
}

function priorResiduals(p, theta, spans, kinds, out, o) {
  const m = spans.length;
  let speed = theta[3];
  out[o++] = shoulder(speed, p.speed);
  for (let i = 0; i < m; i++) {
    const a = Math.abs(theta[4 + 2 * i]), b = Math.abs(theta[5 + 2 * i]);
    const dur = Math.max(spans[i][1] - spans[i][0], 1e-3);
    const [turn, change] = kinds[i];
    out[o++] = turn ? shoulder(a, p.angle) : 0;
    out[o++] = turn ? shoulder(a / dur, p.turnRate) : 0;
    out[o++] = change ? shoulder(b, p.dv) : 0;
    out[o++] = change && !turn ? shoulder(b / dur, p.acc) : 0;
    if (change) speed += theta[5 + 2 * i];
    out[o++] = shoulder(speed, p.speed);
  }
  const zmin = (p.leg.min - p.leg.mean) / p.leg.sd;
  for (let i = 0; i < m - 1; i++) {
    const g = spans[i + 1][0] - spans[i][1];
    out[o++] = g >= p.leg.min ? (g - p.leg.mean) / p.leg.sd : -Math.sqrt(zmin * zmin + ((p.leg.min - g) / (p.leg.min / 10)) ** 2);
  }
}
const nPrior = (m) => 1 + 5 * m + Math.max(m - 1, 0);

// ---------- the arc model (arc.py; the compiled form of split_fast.py) ----------
// calls row(i, x, y, vx, vy) at every time
function eachState(theta, times, spans, row) {
  const n = times.length, m = spans.length;
  let px = 0, py = 0, c, s;
  const at = (t) => {
    c = theta[2];
    s = theta[3];
    for (let j = 0; j < m; j++) {
      const r = clamp((t - spans[j][0]) / (spans[j][1] - spans[j][0]), 0, 1);
      c += r * theta[4 + 2 * j];
      s += r * theta[5 + 2 * j];
    }
    s = Math.max(s, MIN_SPEED);
  };
  // on a leg the velocity does not change, so it is worked out once per leg
  let still = false, vx = 0, vy = 0;
  for (let i = 0; i < n; i++) {
    const t = times[i];
    if (!still) {
      at(t);
      vx = s * Math.sin(c);
      vy = s * Math.cos(c);
    }
    row(i, theta[0] + px, theta[1] + py, vx, vy);
    if (i + 1 === n) break;
    const t1 = times[i + 1], h = t1 - t;
    let turning = false;
    for (let j = 0; j < m; j++) if (spans[j][0] < t1 && spans[j][1] > t) turning = true;
    still = !turning;
    if (!turning) {
      px += vx * h;
      py += vy * h;
      continue;
    }
    for (let k = 0; k < SUB; k++) {
      at(t + (h * (k + 0.5)) / SUB);
      px += (s * Math.sin(c) * h) / SUB;
      py += (s * Math.cos(c) * h) / SUB;
    }
  }
}

export function arcStates(theta, times, spans) {
  const out = [];
  eachState(theta, times, spans, (_i, x, y, vx, vy) => out.push([x, y, vx, vy]));
  return out;
}

const nValid = (pb) => pb.nValid;
function bearingResiduals(pb, theta, spans, out) {
  let k = 0;
  eachState(theta, pb.t, spans, (i, x, y) => {
    if (pb.valid[i]) out[k++] = wrap(pb.z[i] - Math.atan2(x - pb.ox[i], y - pb.oy[i])) / pb.sigma;
  });
  return out;
}

const dot = (a, b) => {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += a[i] * b[i];
  return s;
};

// LU with partial pivoting: the solution of A x = b (b given) and log |det A|; null when singular
function lu(A, b) {
  const n = A.length, M = A.map((r) => Float64Array.from(r)), x = b ? Float64Array.from(b) : null;
  let logdet = 0;
  for (let c = 0; c < n; c++) {
    let p = c;
    for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
    if (M[p][c] === 0) return null;
    [M[c], M[p]] = [M[p], M[c]];
    if (x) [x[c], x[p]] = [x[p], x[c]];
    logdet += Math.log(Math.abs(M[c][c]));
    for (let r = c + 1; r < n; r++) {
      const f = M[r][c] / M[c][c];
      if (f === 0) continue;
      for (let j = c; j < n; j++) M[r][j] -= f * M[c][j];
      if (x) x[r] -= f * x[c];
    }
  }
  if (x) for (let i = n - 1; i >= 0; i--) {
    for (let j = i + 1; j < n; j++) x[i] -= M[i][j] * x[j];
    x[i] /= M[i][i];
  }
  return { x, logdet };
}

function normal(cols) {
  const n = cols.length, A = cols.map(() => new Float64Array(n));
  for (let i = 0; i < n; i++) for (let j = i; j < n; j++) A[i][j] = A[j][i] = dot(cols[i], cols[j]);
  return A;
}

// Levenberg-Marquardt, shared by fit_arc and joint_fit: `clip` holds a trial inside its bounds and
// `allowed` refuses it
function marquardt({ x, idx, angle, resid, jacobian, clip, allowed, iterations, tol }) {
  let r = resid(x), cost = dot(r, r), lam = 1e-3;
  for (let it = 0; it < iterations; it++) {
    const cols = jacobian(x, r);
    const A = normal(cols), g = cols.map((c) => -dot(c, r));
    let gain = -1;
    for (let k = 0; k < 8; k++) {
      const B = A.map((row, i) => {
        const b = Float64Array.from(row);
        b[i] += lam * Math.max(row[i], 1e-30);
        return b;
      });
      const sol = lu(B, g);
      if (!sol) {
        lam *= 10;
        continue;
      }
      let big = 0;
      idx.forEach((p, i) => { if (angle(p)) big = Math.max(big, Math.abs(sol.x[i])); });
      const f = big > MAX_ANGLE_STEP ? MAX_ANGLE_STEP / big : 1;
      const trial = Float64Array.from(x);
      idx.forEach((p, i) => { trial[p] += f * sol.x[i]; });
      clip(trial);
      if (allowed(trial)) {
        const r2 = resid(trial), c2 = dot(r2, r2);
        if (Number.isFinite(c2) && c2 <= cost) {
          gain = cost - c2;
          x = trial;
          r = r2;
          cost = c2;
          lam = Math.max(lam / 10, 1e-12);
          break;
        }
      }
      lam *= 10;
    }
    if (gain < 0 || gain < tol * Math.max(cost, 1)) break;
  }
  return { x, cost };
}

function clipChanges(x, m) {
  const e = 1e-6;
  for (let i = 0; i < m; i++) {
    x[4 + 2 * i] = clamp(x[4 + 2 * i], -MAX_TURN + e, MAX_TURN - e);
    x[5 + 2 * i] = clamp(x[5 + 2 * i], -MAX_DV + e, MAX_DV - e);
  }
}
function changesAllowed(x, m) {
  let s = x[3], ok = s > MIN_SPEED;
  for (let i = 0; i < m; i++) {
    s += x[5 + 2 * i];
    ok = ok && s > MIN_SPEED && Math.abs(x[4 + 2 * i]) < MAX_TURN && Math.abs(x[5 + 2 * i]) < MAX_DV;
  }
  return ok;
}
const isAngle = (m) => (p) => p === 2 || (p >= 4 && p < 4 + 2 * m && p % 2 === 0);

// arc.fit_arc: the manoeuvres' times fixed, bearings only
function fitArc(pb, spans, theta0) {
  const m = spans.length, x = Float64Array.from(theta0);
  const steps = [1, 1, 1e-6, 1e-4];
  x[3] = Math.max(x[3], 2 * MIN_SPEED);
  let s = x[3], low = Infinity;
  for (let i = 0; i < m; i++) {
    steps.push(1e-6, 1e-4);
    x[4 + 2 * i] = clamp(x[4 + 2 * i], -0.95 * MAX_TURN, 0.95 * MAX_TURN);
    x[5 + 2 * i] = clamp(x[5 + 2 * i], -0.95 * MAX_DV, 0.95 * MAX_DV);
    s += x[5 + 2 * i];
    low = Math.min(low, s);
  }
  if (low <= 2 * MIN_SPEED) for (let i = 0; i < m; i++) x[5 + 2 * i] = 0;
  const idx = steps.map((_, p) => p);
  const resid = (y) => bearingResiduals(pb, y, spans, new Float64Array(nValid(pb)));
  const f = marquardt({
    x, idx, angle: isAngle(m), resid, iterations: 40, tol: 1e-9,
    jacobian: (y) => idx.map((p) => {
      const up = Float64Array.from(y), dn = Float64Array.from(y);
      up[p] += steps[p];
      dn[p] -= steps[p];
      const a = resid(up), b = resid(dn);
      for (let i = 0; i < a.length; i++) a[i] = (a[i] - b[i]) / (2 * steps[p]);
      return a;
    }),
    clip: (y) => clipChanges(y, m),
    allowed: (y) => changesAllowed(y, m),
  });
  return { theta: f.x, cost: f.cost };
}

const unpack = (x, m) => ({
  theta: x.subarray(0, 4 + 2 * m),
  spans: Array.from({ length: m }, (_, i) => [x[4 + 2 * m + i], x[4 + 2 * m + i] + x[4 + 3 * m + i]]),
});
const pack = (theta, spans) => Float64Array.from([...theta, ...spans.map((s) => s[0]), ...spans.map((s) => s[1] - s[0])]);
const freeIndex = (kinds, m) => {
  const idx = [0, 1, 2, 3];
  kinds.forEach((k, i) => k.forEach((on, j) => { if (on) idx.push(4 + 2 * i + j); }));
  for (let i = 0; i < 2 * m; i++) idx.push(4 + 2 * m + i);
  return idx;
};
const stepOf = (p, m) => (p < 2 ? 1 : p >= 4 + 2 * m ? 0.5 : p % 2 ? 1e-4 : 1e-6);
const forward = (resid, idx, m) => (x, r) => idx.map((p) => {
  const up = Float64Array.from(x), h = stepOf(p, m);
  up[p] += h;
  const a = resid(up);
  for (let i = 0; i < a.length; i++) a[i] = (a[i] - r[i]) / h;
  return a;
});
// Speed readings (pb.speeds: [{t, v, sd}], owner 2026-12-27): each is one more measurement, a
// Gaussian on the log of the target's speed at its time (sd a fraction of the speed), in the fit and
// in the evidence of every history. scripts/research/speed_dev.py's HintPrior is a reading at t = 0.
const speedAt = (theta, spans, t) => {
  let s = theta[3];
  for (let j = 0; j < spans.length; j++) s += clamp((t - spans[j][0]) / (spans[j][1] - spans[j][0]), 0, 1) * theta[5 + 2 * j];
  return Math.max(s, MIN_SPEED);
};
const nSpeeds = (pb) => (pb.speeds ? pb.speeds.length : 0);
function speedResiduals(pb, theta, spans, out, o) {
  for (const q of pb.speeds || []) out[o++] = Math.log(speedAt(theta, spans, q.t) / q.v) / q.sd;
}
const posterior = (pb, kinds, prior, m) => (x) => {
  const { theta, spans } = unpack(x, m), n = nValid(pb);
  const out = new Float64Array(n + nPrior(m) + nSpeeds(pb));
  bearingResiduals(pb, theta, spans, out);
  priorResiduals(prior, theta, spans, kinds, out, n);
  speedResiduals(pb, theta, spans, out, n + nPrior(m));
  return out;
};

// retest.joint_fit with a prior: times free
function jointFit(pb, theta0, spans0, kinds, prior, iterations = 30) {
  const m = spans0.length, tEnd = pb.t[pb.t.length - 1], idx = freeIndex(kinds, m);
  const resid = posterior(pb, kinds, prior, m);
  const f = marquardt({
    x: pack(theta0, spans0), idx, angle: isAngle(m), resid, jacobian: forward(resid, idx, m), iterations, tol: 1e-7,
    clip: (x) => {
      clipChanges(x, m);
      for (let i = 0; i < m; i++) x[4 + 3 * m + i] = clamp(x[4 + 3 * m + i], MIN_DURATION, MAX_DURATION);
    },
    allowed: (x) => {
      if (!changesAllowed(x, m)) return false;
      const { spans } = unpack(x, m);
      for (let i = 0; i < m; i++) {
        const d = x[4 + 3 * m + i];
        if (!(d >= MIN_DURATION && d <= MAX_DURATION && spans[i][0] >= (i ? spans[i - 1][1] : 0))) return false;
      }
      return m === 0 || spans[m - 1][1] <= tEnd;
    },
  });
  const { theta, spans } = unpack(f.x, m);
  return { theta: Float64Array.from(theta), spans };
}

// the information matrix at a fitted history: Gauss-Newton on the posterior's residuals plus the
// volumes of the factors that have none
function information(pb, s, kinds, prior) {
  const m = s.spans.length, idx = freeIndex(kinds, m), x = pack(s.theta, s.spans);
  const resid = posterior(pb, kinds, prior, m), r = resid(x);
  const H = normal(forward(resid, idx, m)(x, r));
  const range0 = Math.hypot(s.theta[0] - pb.ox[0], s.theta[1] - pb.oy[0]);
  const open = openPrecision(prior, s.theta, s.spans, kinds, range0);
  idx.forEach((p, i) => { H[i][i] += open[p]; });
  return { H, r, idx, x, range0 };
}

// retest.log_evidence (prior version 3)
function logEvidence(pb, s, kinds, prior) {
  const { H, r, idx, range0 } = information(pb, s, kinds, prior);
  const det = lu(H);
  const pr = logPrior(prior, s.theta, s.spans, kinds, pb.t[pb.t.length - 1], range0);
  const rd = r.subarray(0, nValid(pb)), rs = r.subarray(r.length - nSpeeds(pb));
  const total = det ? -0.5 * dot(rd, rd) - 0.5 * dot(rs, rs) + pr.legs + pr.changes + pr.state + 0.5 * idx.length * LOG_2PI - 0.5 * det.logdet : -Infinity;
  return { total: Number.isFinite(total) ? total : -Infinity, legs: pr.legs };
}

// ---------- the search (search.py, hedge.py) ----------
function score(pb, theta, spans, kinds, prior) {
  const th = Float64Array.from(theta);
  kinds.forEach((k, i) => k.forEach((on, j) => {
    const q = 4 + 2 * i + j;
    if (!on) th[q] = 0;
    else if (th[q] === 0) th[q] = j ? 1.0 : 0.5;
  }));
  const f = jointFit(pb, th, spans, kinds, prior);
  const e = logEvidence(pb, f, kinds, prior);
  return { theta: f.theta, spans: f.spans, kinds, prior, ev: e.total, legs: e.legs };
}
const insert = (a, k, ...x) => [...a.slice(0, k), ...x, ...a.slice(k)];
const without = (a, k, n = 1) => [...a.slice(0, k), ...a.slice(k + n)];
const best = (hs, f = (h) => h.ev) => hs.reduce((b, h) => (b === null || f(h) > f(b) ? h : b), null);

// retest.candidates: the cost a small change at each time would save to first order
function candidates(pb, h) {
  const m = h.spans.length, n = nValid(pb), tEnd = pb.t[pb.t.length - 1];
  const x = pack(h.theta, h.spans);
  const resid = (y) => {
    const u = unpack(y, m);
    return bearingResiduals(pb, u.theta, u.spans, new Float64Array(n));
  };
  const r = resid(x);
  // an orthonormal basis of the fitted parameters' columns (Gram-Schmidt, twice)
  const Q = [];
  for (const c of forward(resid, Array.from({ length: 4 + 2 * m }, (_, p) => p), m)(x, r)) {
    const size = Math.sqrt(dot(c, c));
    for (let pass = 0; pass < 2; pass++) for (const q of Q) {
      const f = dot(q, c);
      for (let i = 0; i < n; i++) c[i] -= f * q[i];
    }
    const left = Math.sqrt(dot(c, c));
    if (left > 1e-13 * size) Q.push(c.map((v) => v / left));
  }
  const out = [], half = NEW_DURATION / 2;
  for (let c = CLEAR + half; c < tEnd - CLEAR - half; c += EVERY) {
    const a = c - half, b = c + half;
    if (h.spans.some((s) => s[0] - CLEAR < b && s[1] + CLEAR > a)) continue;
    const k = h.spans.filter((s) => s[0] < a).length;
    const sp = insert(h.spans, k, [a, b]);
    const d = [[0, 1e-4], [1, 1e-3]].map(([j, e]) => {
      const th = insert(Array.from(h.theta), 4 + 2 * k, j ? 0 : e, j ? e : 0);
      const col = bearingResiduals(pb, th, sp, new Float64Array(n));
      for (let i = 0; i < n; i++) col[i] = (col[i] - r[i]) / e;
      const f = Q.map((q) => dot(q, col));
      Q.forEach((q, l) => { for (let i = 0; i < n; i++) col[i] -= f[l] * q[i]; });
      return col;
    });
    const G = normal(d), tr = 1e-12 * (G[0][0] + G[1][1]);
    G[0][0] += tr;
    G[1][1] += tr;
    const rhs = d.map((v) => -dot(v, r)), sol = lu(G, rhs);
    if (sol) out.push([dot(rhs, sol.x), c]);
  }
  return out.sort((p, q) => q[0] - p[0] || q[1] - p[1]);
}

function additions(pb, h, prior) {
  const picked = [];
  for (const [, c] of candidates(pb, h)) {
    if (picked.every((q) => Math.abs(c - q) >= 2 * CLEAR)) picked.push(c);
    if (picked.length === TOP_ADD) break;
  }
  return picked.flatMap((c) => {
    const a = c - NEW_DURATION / 2, k = h.spans.filter((s) => s[0] < a).length;
    const spans = insert(h.spans, k, [a, a + NEW_DURATION]);
    const fit = best(TURN_STARTS.map((dc) => fitArc(pb, spans, insert(Array.from(h.theta), 4 + 2 * k, dc, 0))), (f) => -f.cost);
    return KINDS.map((kind) => score(pb, fit.theta, spans, insert(h.kinds, k, kind), prior));
  });
}
const removals = (pb, h, prior) => h.spans.map((_, i) => score(pb, without(Array.from(h.theta), 4 + 2 * i, 2), without(h.spans, i), without(h.kinds, i), prior));
const rekind = (pb, h, prior) => h.spans.flatMap((_, i) => KINDS.filter((k) => k[0] !== h.kinds[i][0] || k[1] !== h.kinds[i][1]).map((k) => score(pb, h.theta, h.spans, h.kinds.map((q, j) => (j === i ? k : q)), prior)));

async function evidenceSearch(pb, theta0, prior, tick) {
  let cur = score(pb, theta0, [], [], prior);
  const seen = [cur];
  for (let k = 0; k < STEPS; k++) {
    await tick(prior.name, cur.spans.length);
    const moves = [...removals(pb, cur, prior), ...rekind(pb, cur, prior)];
    await tick(prior.name, cur.spans.length);
    if (cur.spans.length < MOST) moves.push(...additions(pb, cur, prior));
    seen.push(...moves);
    const b = best(moves);
    if (!b || b.ev <= cur.ev + 1e-6) break;
    cur = b;
  }
  return seen;
}

const centre = (s) => 0.5 * (s[0] + s[1]);
const same = (a, b) => a.spans.length === b.spans.length && a.spans.every((s, i) => Math.abs(centre(s) - centre(b.spans[i])) < SAME_S);
// search.candidate_set and hedge.pool: distinct histories, most evidence first
function distinct(hs, top) {
  const kept = [];
  for (const h of hs.slice().sort((a, b) => b.ev - a.ev)) {
    if (!Number.isFinite(h.ev) || kept.some((k) => same(h, k))) continue;
    kept.push(h);
    if (kept.length === top) break;
  }
  return kept;
}
const withQuiet = (h) => (h.spans.length ? h.ev + Math.log(1 - QUIET) : h.ev - h.legs + Math.log(QUIET + (1 - QUIET) * Math.exp(h.legs)));

// split_dev.starts: the best one-leg fit to the posterior from 24 nominal states, every sixth row
function start(pb, prior) {
  const pick = (a) => a.filter((_, i) => i % 6 === 0);
  const q = problem(pick(pb.t), pick(pb.ox), pick(pb.oy), pick(pb.z), pick(pb.valid), pb.sigma / Math.sqrt(6));
  const z0 = pb.z[pb.valid.findIndex((v) => v)];
  const fits = [];
  for (const r of [3e3, 8e3, 2e4]) for (let k = 0; k < 8; k++) {
    const f = jointFit(q, [pb.ox[0] + r * Math.sin(z0), pb.oy[0] + r * Math.cos(z0), (k * Math.PI) / 4, 6], [], [], prior, 20);
    fits.push({ ...f, ev: logEvidence(q, f, [], prior).total });
  }
  return best(fits.filter((f) => Number.isFinite(f.ev)));
}

// ---------- the bearings' preparation (corr.py, thin.edit_wild) ----------
// `speeds`: readings of the target's speed, [{t (s), v (m/s), sd (fraction)}], or none
export function problem(t, ox, oy, z, valid, sigma, speeds = []) {
  const ok = (speeds || []).filter((q) => q.v > 0 && q.sd > 0 && q.t >= 0 && q.t <= t[t.length - 1]);
  return { t, ox, oy, z, valid, sigma, nValid: valid.reduce((a, v) => a + (v ? 1 : 0), 0), speeds: ok };
}
const median = (a) => {
  const s = Float64Array.from(a).sort(), h = s.length >> 1;
  return s.length % 2 ? s[h] : 0.5 * (s[h - 1] + s[h]);
};
function unwrapped(z, rows) {
  const out = [];
  let turn = 0;
  rows.forEach((k, i) => {
    if (i) {
      const d = z[k] - z[rows[i - 1]];
      if (Math.abs(d) >= Math.PI) turn += wrap(d) - d;
    }
    out.push(z[k] + turn);
  });
  return out;
}
const rowsOf = (valid) => Array.from(valid.keys()).filter((k) => valid[k]);

function editWild(pb) {
  const ks = rowsOf(pb.valid), WINDOW = 9, half = WINDOW >> 1;
  if (ks.length < WINDOW) return pb;
  const u = unwrapped(pb.z, ks), valid = Uint8Array.from(pb.valid);
  ks.forEach((k, i) => {
    const w = [];
    for (let j = i - half; j <= i + half; j++) w.push(u[clamp(j, 0, u.length - 1)]);
    if (Math.abs(u[i] - median(w)) > 4.0 * pb.sigma) valid[k] = 0;
  });
  return problem(pb.t, pb.ox, pb.oy, pb.z, valid, pb.sigma, pb.speeds);
}

// corr.estimate: the correlated share of the bearing error and its time, from second differences
function correlated(pb) {
  const ks = rowsOf(pb.valid), u = new Float64Array(pb.z.length);
  unwrapped(pb.z, ks).forEach((v, i) => { u[ks[i]] = v; });
  const lags = [], vars = [];
  for (let h = 1; h <= 12; h++) {
    const d = [];
    for (let i = h; i + h < u.length; i++) if (pb.valid[i - h] && pb.valid[i] && pb.valid[i + h]) d.push(u[i - h] - 2 * u[i] + u[i + h]);
    if (d.length < 30) continue;
    const c = median(d);
    lags.push(h);
    vars.push((1.4826 * median(d.map((x) => Math.abs(x - c)))) ** 2 / pb.sigma ** 2);
  }
  if (lags.length < 6) return { share: 0, tau: 0 };
  const dt = pb.dt;
  let b = { e: Infinity, share: 0, tau: 0 };
  for (let i = 0; i < 40; i++) {
    const tau = 10 * 60 ** (i / 39);
    const cor = lags.map((h) => { const rho = Math.exp((-h * dt) / tau); return 6 - 8 * rho + 2 * rho * rho; });
    for (let j = 0; j < 46; j++) {
      const s = j * 0.02;
      const e = sum(vars.map((v, l) => (v - (6 * (1 - s) + s * cor[l])) ** 2));
      if (e < b.e) b = { e, share: s, tau };
    }
  }
  return b;
}

function prepared(pb) {
  const p = editWild(pb), dt = median(Array.from(pb.t.slice(1), (t, i) => t - pb.t[i]));
  const { share, tau } = correlated({ ...p, dt });
  if (share < 0.2) return p;
  const rho = Math.exp(-dt / tau);
  return { ...p, sigma: p.sigma * Math.sqrt(1 - share + (share * (1 + rho)) / (1 - rho)) };
}

// ---------- the network's part (split_dev.filled, Net, net_spans, refit; split_read.token_loglik) ----------
function gaussian(seed) {
  let a = seed >>> 0;
  const u = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
  const g = () => Math.sqrt(-2 * Math.log(1 - u())) * Math.cos(TAU * u());
  g.u = u;
  return g;
}

// least-squares polynomial (np.polyfit's fit), as a function
function polynomial(x, y, degree) {
  const mid = median(x), scale = Math.max(...x.map((v) => Math.abs(v - mid)), 1e-9);
  const cols = Array.from({ length: degree + 1 }, (_, p) => Float64Array.from(x, (v) => ((v - mid) / scale) ** p));
  const c = lu(normal(cols), cols.map((k) => dot(k, y))).x;
  return (v) => c.reduce((s, k, p) => s + k * ((v - mid) / scale) ** p, 0);
}

// Every block of six or more lost bearings filled, for the network only: a cubic through up to 24
// bearings either side plus noise at the stated sd. No track is fitted to the filled bearings.
export function filled(pb, noise) {
  const z = Float64Array.from(pb.z), valid = Uint8Array.from(pb.valid);
  const ks = rowsOf(pb.valid), u = unwrapped(pb.z, ks);
  if (!noise) {
    const g = gaussian(1);
    noise = Float64Array.from(z, () => pb.sigma * g());
  }
  for (let j = 0; j + 1 < ks.length; j++) {
    const a = ks[j] + 1, b = ks[j + 1];
    if (b - a < 6) continue;
    const lo = Math.max(0, j - 23), hi = Math.min(ks.length, j + 25);
    const f = polynomial(ks.slice(lo, hi).map((k) => (k - a) / 50), u.slice(lo, hi), hi - lo > 20 ? 3 : 1);
    for (let k = a; k < b; k++) {
      z[k] = f((k - a) / 50) + noise[k];
      valid[k] = 1;
    }
  }
  return problem(pb.t, pb.ox, pb.oy, z, valid, pb.sigma);
}

async function network(pb, run) {
  const n = pb.t.length;
  const { f, mask, th } = periodFeatures(pb.t, pb.ox, pb.oy, pb.z, pb.sigma, pb.valid);
  const o = await run({
    features: { dtype: "float32", shape: [1, MAX_ROWS, N_FEATURES], data: f },
    mask: { dtype: "bool", shape: [1, MAX_ROWS], data: mask },
  });
  const last = tokenRows(n), c = Math.cos(th), s = Math.sin(th);
  const [lr, vx, vy] = [0, 1, 2].map((q) => interp(n, last, last.map((_, j) => o.mean[3 * j + q])));
  const zs = smoothedBearing(pb.z, pb.valid);
  const track = Array.from(zs, (b, k) => {
    const r = 1e4 * Math.exp(lr[k]);
    return [pb.ox[k] + r * Math.sin(b), pb.oy[k] + r * Math.cos(b), 10 * (vx[k] * c + vy[k] * s), 10 * (vy[k] * c - vx[k] * s)];
  });
  return { prob: last.map((_, j) => 1 / (1 + Math.exp(-o.logit[j]))), track };
}

export function netSpans(prob, threshold, rows) {
  const last = tokenRows(rows);
  let runs = [];
  prob.forEach((p, j) => {
    if (!(p > threshold)) return;
    const a = Math.max(6 * j - 1, 0) * DT, b = last[j] * DT, end = runs[runs.length - 1];
    if (end && a - end.b <= 60) {
      end.b = b;
      end.w += p - threshold;
    } else runs.push({ a, b, w: p - threshold });
  });
  if (runs.length > MOST) runs = runs.slice().sort((p, q) => q.w - p.w).slice(0, MOST).sort((p, q) => p.a - q.a);
  const out = runs.map((r) => [r.a, r.b]);
  out.forEach((s, i) => { if (s[1] - s[0] < MIN_DURATION) s[0] = Math.max(s[1] - MIN_DURATION, i ? out[i - 1][1] : 0); });
  return out.filter((s) => s[1] - s[0] >= MIN_DURATION);
}

function refit(pb, spans, track, prior) {
  const end = pb.t[pb.t.length - 1];
  let sp = spans.map(([a, b]) => {
    const e = Math.min(Math.max(b, a + 20), end);
    return [Math.min(a, e - 20), e];
  });
  sp = sp.filter((s, i) => i === 0 || s[0] >= sp[i - 1][1]);
  const cs = (k) => [Math.atan2(track[k][2], track[k][3]), Math.hypot(track[k][2], track[k][3])];
  const [c0, s0] = cs(0), th = [track[0][0], track[0][1], c0, Math.max(s0, MIN_SPEED)];
  for (const [a, b] of sp) {
    let ia = -1, ib = 0;
    while (ia + 1 < pb.t.length && pb.t[ia + 1] <= a) ia++;
    while (ib < pb.t.length - 1 && pb.t[ib] < b) ib++;
    const [ca, sa] = cs(Math.max(ia, 0)), [cb, sb] = cs(ib);
    th.push(wrap(cb - ca), sb - sa);
  }
  let h = score(pb, th, sp, sp.map(() => [true, false]), prior);
  for (let i = 0; i < sp.length; i++) for (const alt of [[false, true], [true, true]]) {
    const g = score(pb, h.theta, h.spans, h.kinds.map((k, j) => (j === i ? alt : k)), prior);
    if (g.ev > h.ev) h = g;
  }
  return h;
}

export function tokenLoglik(prob, spans) {
  return sum(prob.map((q, j) => {
    const a = 30 * j, p = clamp(q, 1e-4, 1 - 1e-4);
    const on = spans.some(([s, e]) => Math.min(a + 25, e) - Math.max(a - 5, s) > 5);
    return Math.log(on ? p : 1 - p);
  }));
}

// split_fresh.best: of the histories within `margin` of the best score, the one of fewest turns
// (the higher score between two of equal count).
export function choose(judged, margin = MARGIN) {
  const top = Math.max(...judged.map((h) => h.score));
  return judged.filter((h) => top - h.score < margin).reduce((b, h) => (b === null || h.spans.length < b.spans.length || (h.spans.length === b.spans.length && h.score > b.score) ? h : b), null);
}

// ---------- what is said of each turn ----------
// `lead`: how far the chosen history's score is above the best judged history without a turn there
// (within two minutes). Under DOUBT the turn is "cannot tell". The line was read on the used seed
// 412 (experiments/20261223-splitter-fresh/turn-doubt.md), not registered. `from`, `to`: the turn's
// earliest start and latest end over the histories within CLOSE of the chosen one.
export const DOUBT = 5, CLOSE = 3;
const nearTurn = (h, s) => h.spans.filter((x) => Math.abs(centre(x) - centre(s)) <= SAME_S);
export function turnsOf(chosen, judged) {
  return chosen.spans.map((s, i) => {
    const rival = best(judged.filter((h) => !nearTurn(h, s).length), (h) => h.score);
    const versions = judged.filter((h) => chosen.score - h.score < CLOSE).flatMap((h) => nearTurn(h, s));
    const lead = rival ? chosen.score - rival.score : Infinity;
    return { start: s[0], end: s[1], kind: chosen.kinds[i], lead, doubtful: lead < DOUBT, from: Math.min(...versions.map((x) => x[0])), to: Math.max(...versions.map((x) => x[1])) };
  });
}

// ---------- tracks drawn from the search's own fits ----------
// `n` tracks over the judged histories, each history by exp(score / SOFTEN) and, within it, the
// Gaussian of its fit (Laplace). Scores at face value are overconfident. SOFTEN was 3 (spec 013's
// temperature for candidate histories), under which the 90% bands held about 85% on fresh turning
// targets; 12 was chosen on used seed 412 and checked on seed 413's periods
// (experiments/20261223-fan-bands/, "The second repair"). `widen` scales each history's spread
// (`scale`, or `tail` for a `share` of the tracks); tried there and not adopted.
// Returns [{theta, spans}], the same draws for the same input.
export const SOFTEN = 12, WIDEN = { scale: 1, share: 0, tail: 1 };
export function drawTracks(pb, judged, n = 400, soften = SOFTEN, widen = WIDEN) {
  const top = Math.max(...judged.map((h) => h.score));
  const kept = [];
  for (const h of judged.slice().sort((a, b) => b.score - a.score)) {
    if (top - h.score > 9 * soften || kept.some((k) => same(h, k))) continue; // one version of each history
    kept.push(h);
  }
  const w = kept.map((h) => Math.exp((h.score - top) / soften)), total = sum(w), g = gaussian(7), tEnd = pb.t[pb.t.length - 1];
  const out = [];
  kept.forEach((h, k) => {
    const m = h.spans.length, { H, idx, x } = information(pb, h, h.kinds, h.prior);
    const L = lower(H);
    if (!L) return;
    for (let i = 0; i < Math.round((n * w[k]) / total); i++) {
      // a draw outside the model's bounds is drawn again, at most twenty times
      for (let tries = 0; tries < 20; tries++) {
        const y = Float64Array.from(x), d = backward(L, idx.map(() => g()));
        const k = widen.share > 0 && (g.u() < widen.share) ? widen.tail : widen.scale;
        idx.forEach((p, j) => { y[p] += k * d[j]; });
        const u = unpack(y, m);
        const inOrder = u.spans.every((s, j) => s[1] - s[0] >= 1 && s[0] >= (j ? u.spans[j - 1][1] : 0) && s[1] <= tEnd);
        if (inOrder && changesAllowed(y, m)) { out.push({ theta: u.theta, spans: u.spans }); break; }
      }
    }
  });
  return out;
}
// Real-ship motion for the bands. A real ship's course and speed drift between its turns; the legs
// the search fits do not. Each drawn track is moved along the bearing lines, range × e^g(t), which
// leaves every bearing as it was, with g drawn so that the course and speed changes it implies
// (linearised at the track) follow the drift fitted to AIS tracks in spec 052
// (real/wander/bank-v3.json: an Ornstein-Uhlenbeck process each, its strength varying from ship to
// ship). g is piecewise linear on nodes `node` seconds apart; `gain` scales the drift's sd.
// Returns the draws with `warp: { node, g }`; fan.drawBands applies it.
export const WANDER = { course: { sd: 0.21806, T: 6627.5, lis: 1.13084 }, speed: { sd: 0.08012, T: 5607.3, lis: 0.93916 }, node: 600, step: 150, gain: 3, cap: 0.7 };
export function wanderWarp(pb, draws, w = WANDER, seed = 11) {
  const tEnd = pb.t[pb.t.length - 1], nk = Math.ceil(tEnd / w.node) + 1, g = gaussian(seed);
  const tg = [];
  for (let t = w.step / 2; t < tEnd; t += w.step) tg.push(t);
  // ownship position and velocity at the grid's times
  const own = tg.map((t) => {
    let i = 0;
    while (i + 1 < pb.t.length && pb.t[i + 1] <= t) i++;
    const a = Math.max(0, i - 6), b = Math.min(pb.t.length - 1, i + 6), dt = pb.t[b] - pb.t[a];
    return [pb.ox[i], pb.oy[i], (pb.ox[b] - pb.ox[a]) / dt, (pb.oy[b] - pb.oy[a]) / dt];
  });
  return draws.map((h) => {
    const st = arcStates(h.theta, tg, h.spans), A = [], B = [];
    st.forEach(([x, y, vx, vy], j) => {
      const [ox, oy, ovx, ovy] = own[j], v2 = Math.max(vx * vx + vy * vy, 1e-6), k0 = Math.min(nk - 2, Math.floor(tg[j] / w.node)), f = tg[j] / w.node - k0;
      const a = new Float64Array(nk), b = new Float64Array(nk);
      for (const [k, phi, dphi] of [[k0, 1 - f, -1 / w.node], [k0 + 1, f, 1 / w.node]]) {
        const dvx = dphi * (x - ox) + phi * (vx - ovx), dvy = dphi * (y - oy) + phi * (vy - ovy);
        a[k] = (vy * dvx - vx * dvy) / v2; // change of course, rad
        b[k] = (vx * dvx + vy * dvy) / v2; // change of ln speed
      }
      A.push(a); B.push(b);
    });
    const P = Array.from({ length: nk }, (_, i) => { const r = new Float64Array(nk); r[i] = 1e-9; return r; });
    for (const [M, q] of [[A, w.course], [B, w.speed]]) {
      const sd = q.sd * w.gain * Math.exp(q.lis * g()), rho = Math.exp(-w.step / q.T), s1 = sd * Math.sqrt(1 - rho * rho);
      M.forEach((row, j) => {
        const r = j ? row.map((v, k) => (v - rho * M[j - 1][k]) / s1) : row.map((v) => v / sd);
        for (let i = 0; i < nk; i++) if (r[i] !== 0) for (let k = 0; k < nk; k++) P[i][k] += r[i] * r[k];
      });
    }
    const L = lower(P);
    if (!L) return h;
    const gk = backward(L, Array.from({ length: nk }, () => g())).map((v) => Math.max(-w.cap, Math.min(w.cap, v)));
    return { ...h, warp: { node: w.node, g: Array.from(gk) } };
  });
}
// Cholesky factor of a positive definite matrix (null when it is not), and Lᵀ x = b
function lower(A) {
  const L = A.map((r) => new Float64Array(r.length));
  for (let i = 0; i < A.length; i++) for (let j = 0; j <= i; j++) {
    let s = A[i][j];
    for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
    if (i !== j) L[i][j] = s / L[j][j];
    else if (s > 0) L[i][i] = Math.sqrt(s);
    else return null;
  }
  return L;
}
function backward(L, b) {
  const x = Float64Array.from(b);
  for (let i = x.length - 1; i >= 0; i--) {
    for (let k = i + 1; k < x.length; k++) x[i] -= L[k][i] * x[k];
    x[i] /= L[i][i];
  }
  return x;
}

// ---------- the whole splitter ----------
// `run(feeds)` runs spec 016's network (seed 1); null leaves it out (the search alone, which did not
// pass the fresh-seed check). Returns the chosen
// history, its turns, and every history judged with its score.
export async function searchHistories(pb, run, opts = {}) {
  const tick = opts.tick || (async () => {});
  const px = prepared(pb);
  const sets = [];
  for (const prior of [PRIORS.v3, PRIORS.broad]) {
    await tick(prior.name, 0);
    const seen = await evidenceSearch(px, start(px, prior).theta, prior, tick);
    sets.push(...distinct(seen, TOP));
  }
  const pool = distinct(sets, TOP);
  // hedge.elimination_path: the best history, then one manoeuvre fewer at a time
  let top = pool[0];
  const path = [top];
  while (top.spans.length) {
    await tick("path", top.spans.length);
    top = best(removals(px, top, pool[0].prior).filter((h) => Number.isFinite(h.ev)));
    if (!top) break;
    path.push(top);
  }
  const all = [...pool, ...path];
  let net = null;
  if (run) {
    await tick("network", 0);
    net = await network(opts.fill === false ? pb : filled(pb, opts.noise), run);
    for (const q of THRESHOLDS) all.push(refit(px, netSpans(net.prob, q, pb.t.length), net.track, PRIORS.v3));
  }
  const judged = all.filter((h) => Number.isFinite(h.ev)).map((h) => ({ ...h, score: withQuiet(h) + (net ? WEIGHT * tokenLoglik(net.prob, h.spans) : 0) }));
  const chosen = choose(judged);
  return { chosen, turns: turnsOf(chosen, judged), judged, prob: net ? net.prob : null, problem: px };
}
