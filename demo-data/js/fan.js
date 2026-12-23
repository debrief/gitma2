// The fan display (prototype, 2026-12-17): range, course and speed bands over a time-late window,
// from a classical profile of a legs fit to the window's bearings, with an analyst's solution the
// operator moves by hand. Plain ES module, shared by the page and the Node tests.
//
// Model. The target holds a constant velocity on each leg; legs join at knot times (position
// continuous, velocity steps). The state is the position at a reference time tr (range R and
// bearing beta from ownship at tr) and one velocity per leg. Bearings carry Gaussian noise of the
// stated sigma. Priors: flat in log range on [R_MIN, R_MAX]; each velocity component N(0, SV^2)
// (a weak prior: about 95% of speeds under 40 kt).
//
// Bands. The range axis is profiled: at each range on a grid the other parameters are fitted by
// Gauss-Newton, and a Laplace approximation gives their conditional Gaussian and the range's
// weight (exp(-J/2) times the conditional volume). Samples from that mixture give the range
// bands at every time. Course and speed bands are the conditional Gaussian at the analyst's own
// range at tr. Nothing here is calibrated on real data; it is right to the extent the legs, the
// sigma and the priors are right.
export const R_MIN = 300;
export const R_MAX = 150000;
export const SV = 15; // m/s, prior sd of each velocity component
const KT = 1852 / 3600;
const DEG = Math.PI / 180;

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

// xoshiro128** seeded: the bands do not flicker between redraws
function rng(seed) {
  let s = [0x9e3779b9 ^ seed, 0x243f6a88, 0xb7e15162, 0x12345678 ^ (seed * 31)];
  const rotl = (x, k) => (x << k) | (x >>> (32 - k));
  const next = () => {
    const r = Math.imul(rotl(Math.imul(s[1], 5), 7), 9) >>> 0;
    const t = s[1] << 9;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 11);
    return r / 4294967296;
  };
  for (let i = 0; i < 8; i++) next();
  let spare = null;
  return {
    u: next,
    n: () => {
      if (spare !== null) { const v = spare; spare = null; return v; }
      let a = 0;
      while (a <= 1e-12) a = next();
      const b = next();
      const m = Math.sqrt(-2 * Math.log(a));
      spare = m * Math.sin(2 * Math.PI * b);
      return m * Math.cos(2 * Math.PI * b);
    },
  };
}

// small dense helpers (m up to about 11)
function cholesky(A) {
  const n = A.length;
  const L = Array.from({ length: n }, () => new Float64Array(n));
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let s = A[i][j];
      for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
      if (i === j) {
        if (!(s > 0)) return null;
        L[i][i] = Math.sqrt(s);
      } else L[i][j] = s / L[j][j];
    }
  }
  return L;
}
function cholSolve(L, b) {
  const n = L.length;
  const y = new Float64Array(n);
  for (let i = 0; i < n; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y[i] = s / L[i][i]; }
  const x = new Float64Array(n);
  for (let i = n - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < n; k++) s -= L[k][i] * x[k]; x[i] = s / L[i][i]; }
  return x;
}
function cholInverse(L) {
  const n = L.length;
  const out = Array.from({ length: n }, () => new Float64Array(n));
  for (let j = 0; j < n; j++) {
    const e = new Float64Array(n); e[j] = 1;
    const x = cholSolve(L, e);
    for (let i = 0; i < n; i++) out[i][j] = x[i];
  }
  return out;
}

// The window's data: rows with a valid bearing, the reference row, the legs' time shares.
// knots: times (problem frame, s) where one leg ends and the next begins.
// skip: [start, end] spans (problem frame) whose bearings are left out (the target's turns, which
// the legs model as an instant change of velocity at the knot)
export function prepare(problem, knots = [], skip = []) {
  const n = problem.t_s.length;
  const T = problem.t_s[n - 1];
  const tTarget = T / 2;
  let iref = 0;
  for (let i = 0; i < n; i++) if (Math.abs(problem.t_s[i] - tTarget) < Math.abs(problem.t_s[iref] - tTarget)) iref = i;
  const tr = problem.t_s[iref];
  const ks = knots.filter((k) => k > 0 && k < T).sort((a, b) => a - b);
  const K = ks.length + 1;
  const edges = [-Infinity, ...ks, Infinity];
  // signed time spent on each leg between tr and t
  const share = (t) => {
    const a = new Float64Array(K);
    const lo = Math.min(t, tr), hi = Math.max(t, tr), sg = t >= tr ? 1 : -1;
    for (let j = 0; j < K; j++) a[j] = sg * Math.max(0, Math.min(hi, edges[j + 1]) - Math.max(lo, edges[j]));
    return a;
  };
  const legOf = (t) => { let j = 0; while (j < K - 1 && t >= edges[j + 1]) j++; return j; };
  const rows = [];
  const skipped = (t) => skip.some(([a, b]) => t > a && t < b);
  for (let i = 0; i < n; i++) if ((!problem.bearing_valid || problem.bearing_valid[i]) && !skipped(problem.t_s[i])) rows.push(i);
  const A = rows.map((i) => share(problem.t_s[i]));
  const sigma = Math.max(problem.sigma_rad, 0.05 * DEG);
  return { problem, n, T, iref, tr, ox: problem.own_x_m[iref], oy: problem.own_y_m[iref], knots: ks, K, edges, share, legOf, rows, A, sigma, m: 1 + 2 * K };
}

// position at reference + velocities → position at row times
function posAt(d, R, beta, v, a) {
  let x = d.ox + R * Math.sin(beta), y = d.oy + R * Math.cos(beta);
  for (let j = 0; j < d.K; j++) { x += a[j] * v[2 * j]; y += a[j] * v[2 * j + 1]; }
  return [x, y];
}

// cost J = sum of squared normalised residuals + prior rows; with grad = J'e and GN matrix J'J
// for theta = (beta, v...) at fixed R. `free` = false skips the normal equations.
function evalAt(d, R, th, free = true) {
  const m = d.m, p = d.problem;
  const H = free ? Array.from({ length: m }, () => new Float64Array(m)) : null;
  const g = free ? new Float64Array(m) : null;
  const v = th.subarray(1);
  const sb = Math.sin(th[0]), cb = Math.cos(th[0]);
  let J = 0;
  const row = new Float64Array(m);
  for (let k = 0; k < d.rows.length; k++) {
    const i = d.rows[k];
    const a = d.A[k];
    let x = d.ox + R * sb, y = d.oy + R * cb;
    for (let j = 0; j < d.K; j++) { x += a[j] * v[2 * j]; y += a[j] * v[2 * j + 1]; }
    const dx = x - p.own_x_m[i], dy = y - p.own_y_m[i];
    const r2 = dx * dx + dy * dy;
    const e = wrap(Math.atan2(dx, dy) - p.bearing_rad[i]) / d.sigma;
    J += e * e;
    if (!free) continue;
    const gx = dy / r2 / d.sigma, gy = -dx / r2 / d.sigma;
    row[0] = gx * R * cb - gy * R * sb;
    for (let j = 0; j < d.K; j++) { row[1 + 2 * j] = gx * a[j]; row[2 + 2 * j] = gy * a[j]; }
    for (let q = 0; q < m; q++) {
      g[q] += row[q] * e;
      const rq = row[q];
      if (rq === 0) continue;
      for (let s = q; s < m; s++) H[q][s] += rq * row[s];
    }
  }
  for (let q = 1; q < m; q++) {
    const e = th[q] / SV;
    J += e * e;
    if (free) { g[q] += e / SV; H[q][q] += 1 / (SV * SV); }
  }
  if (free) for (let q = 0; q < m; q++) for (let s = 0; s < q; s++) H[q][s] = H[s][q];
  return { J, g, H };
}

// Gauss-Newton with Levenberg damping on theta at fixed R
export function fitAt(d, R, th0, iters = 25) {
  let th = Float64Array.from(th0);
  let cur = evalAt(d, R, th);
  let lam = 1e-3;
  for (let it = 0; it < iters; it++) {
    const A = cur.H.map((r, q) => { const c = Float64Array.from(r); c[q] *= 1 + lam; c[q] += 1e-12; return c; });
    const L = cholesky(A);
    if (!L) { lam *= 10; continue; }
    const step = cholSolve(L, cur.g);
    const nt = th.map((x, q) => x - step[q]);
    nt[0] = wrap(nt[0]);
    const nx = evalAt(d, R, nt);
    if (nx.J < cur.J) {
      const dec = cur.J - nx.J;
      th = nt; cur = nx; lam = Math.max(lam / 10, 1e-9);
      if (dec < 1e-7 * (1 + cur.J)) break;
    } else {
      lam *= 10;
      if (lam > 1e10) break;
    }
  }
  const L = cholesky(cur.H);
  const cov = L ? cholInverse(L) : null;
  let logdet = 0;
  if (L) for (let q = 0; q < d.m; q++) logdet -= 2 * Math.log(L[q][q]);
  return { R, th, J: cur.J, cov, chol: cov ? cholesky(cov) : null, logdet };
}

function coldStart(d) {
  // bearing at the reference row (or the nearest valid one), velocity zero
  let best = d.rows[0];
  for (const i of d.rows) if (Math.abs(i - d.iref) < Math.abs(best - d.iref)) best = i;
  const th = new Float64Array(d.m);
  th[0] = d.problem.bearing_rad[best];
  return th;
}

function profile(d, Rs, seeds) {
  const out = [];
  let prev = null;
  Rs.forEach((R, k) => {
    const starts = [coldStart(d)];
    if (prev) starts.push(prev.th);
    if (seeds && seeds[k]) starts.push(seeds[k]);
    let best = null;
    for (const s of starts) {
      const f = fitAt(d, R, s);
      if (!best || f.J < best.J) best = f;
    }
    out.push(best);
    prev = best;
  });
  return out;
}

const logw = (f) => (f.cov ? -0.5 * f.J + 0.5 * f.logdet : -Infinity);

function weights(fits) {
  const lw = fits.map(logw);
  const mx = Math.max(...lw);
  const w = lw.map((x) => (Number.isFinite(x) ? Math.exp(x - mx) : 0));
  const s = w.reduce((a, b) => a + b, 0);
  return w.map((x) => x / s);
}

const logspace = (a, b, n) => Array.from({ length: n }, (_, k) => Math.exp(Math.log(a) + ((Math.log(b) - Math.log(a)) * k) / (n - 1)));

// Build the fan model for a window. `displayEvery`: one display row per this many problem rows.
export function build(problem, knots = [], opts = {}) {
  const d = prepare(problem, knots, opts.skip || []);
  const nCoarse = opts.nCoarse || 36, nFine = opts.nFine || 40;
  const coarseR = logspace(R_MIN, R_MAX, nCoarse);
  const coarse = profile(d, coarseR);
  // refine: each pass spans the previous grid's 0.05%..99.95% plus one step either side, until
  // the posterior covers most of the grid (a narrow posterior needs two or three passes)
  let Rs = coarseR, fits = coarse;
  for (let pass = 0; pass < 4; pass++) {
    const wc = weights(fits);
    const nn = Rs.length;
    let c = 0, lo = 0, hi = nn - 1;
    for (let k = 0; k < nn; k++) { c += wc[k]; if (c < 5e-4) lo = k; }
    c = 0;
    for (let k = nn - 1; k >= 0; k--) { c += wc[k]; if (c < 5e-4) hi = k; }
    if (pass > 0 && hi - lo >= 0.6 * nn) break;
    lo = Math.max(0, lo - 1); hi = Math.min(nn - 1, hi + 1);
    if (hi <= lo) hi = Math.min(nn - 1, lo + 2);
    const nextR = logspace(Rs[lo], Rs[hi], nFine);
    const seeds = nextR.map((R) => {
      let k = 0;
      for (let q = 0; q < nn; q++) if (Math.abs(Math.log(Rs[q] / R)) < Math.abs(Math.log(Rs[k] / R))) k = q;
      return fits[k].th;
    });
    fits = profile(d, nextR, seeds);
    Rs = nextR;
  }
  const fine = fits, fineR = Rs;
  const w = weights(fine);
  let kb = 0;
  for (let k = 0; k < nFine; k++) if (fine[k].J < fine[kb].J) kb = k;
  // the best solution: polish the range by a parabola through the profile's lowest three points
  let bestFit = fine[kb];
  if (kb > 0 && kb < nFine - 1) {
    const x = [-1, 0, 1].map((o) => Math.log(fineR[kb + o])), y = [-1, 0, 1].map((o) => fine[kb + o].J);
    const den = y[0] - 2 * y[1] + y[2];
    if (den > 0) {
      const xs = x[1] + ((x[1] - x[0]) * (y[0] - y[2])) / (2 * den);
      const f = fitAt(d, Math.exp(xs), fine[kb].th);
      if (f.J < bestFit.J) bestFit = f;
    }
  }
  const model = { d, coarse, fine, fineR, w, best: { R: bestFit.R, beta: bestFit.th[0], v: Float64Array.from(bestFit.th.subarray(1)) }, Jbest: bestFit.J };
  // display rows
  const every = Math.max(1, Math.ceil(d.n / (opts.displayRows || 160)));
  const disp = [];
  for (let i = 0; i < d.n; i += every) disp.push(i);
  if (disp[disp.length - 1] !== d.n - 1) disp.push(d.n - 1);
  model.disp = disp;
  model.dispT = disp.map((i) => problem.t_s[i]);
  model.dispA = disp.map((i) => d.share(problem.t_s[i]));
  model.rangeBands = rangeBands(model, opts.samples || 1500);
  return model;
}

const QS = [0.05, 0.25, 0.5, 0.75, 0.95];
function quantiles(arr) {
  const s = Float64Array.from(arr).sort();
  return QS.map((q) => {
    const x = q * (s.length - 1), i = Math.floor(x), f = x - i;
    return i + 1 < s.length ? s[i] * (1 - f) + s[i + 1] * f : s[i];
  });
}

function drawTheta(f, r) {
  const m = f.th.length;
  const z = Array.from({ length: m }, () => r.n());
  const th = Float64Array.from(f.th);
  for (let i = 0; i < m; i++) for (let k = 0; k <= i; k++) th[i] += f.chol[i][k] * z[k];
  return th;
}

// Samples of the whole state from the profile mixture; range quantiles at every display row and
// the marginal of the range at tr.
function rangeBands(model, N) {
  const { d, fine, fineR, w } = model;
  const r = rng(7);
  const dl = fineR.length > 1 ? Math.log(fineR[1] / fineR[0]) : 0;
  const samples = [];
  // systematic allocation of N draws over the grid
  let acc = 0, u = r.u() / N;
  for (let k = 0; k < fine.length; k++) {
    acc += w[k];
    while (u < acc && samples.length < N) {
      if (fine[k].chol) {
        const R = fineR[k] * Math.exp((r.u() - 0.5) * dl);
        samples.push({ R, th: drawTheta(fine[k], r) });
      }
      u += 1 / N;
    }
  }
  const p = d.problem;
  const q = model.disp.map((i, j) => {
    const a = model.dispA[j];
    const vals = samples.map((s) => {
      const [x, y] = posAt(d, s.R, s.th[0], s.th.subarray(1), a);
      return Math.hypot(x - p.own_x_m[i], y - p.own_y_m[i]);
    });
    return quantiles(vals);
  });
  const Rref = samples.map((s) => s.R).sort((a, b) => a - b);
  return { q, Rref, n: samples.length };
}

// The conditional fit at a given range at tr (warm-started from the nearest grid point)
export function conditional(model, R) {
  const { fine, fineR, coarse } = model;
  const all = [...fine, ...coarse];
  let k = 0;
  for (let q = 1; q < all.length; q++) if (Math.abs(Math.log(all[q].R / R)) < Math.abs(Math.log(all[k].R / R))) k = q;
  const f1 = fitAt(model.d, R, all[k].th);
  if (Math.abs(Math.log(all[k].R / R)) < 1e-9) return f1;
  const f2 = fitAt(model.d, R, coldStart(model.d));
  return f2.J < f1.J ? f2 : f1;
}

// the conditional fit at R warm-started from a given theta only (cheap enough to run on every
// pointer move; `conditional` adds a cold start, for when the drag ends)
export const conditionalFrom = (model, R, th0) => fitAt(model.d, R, th0, 12);

// course (rad) and speed (m/s) of each leg from the velocity vector
export const legKinematics = (v, K) => Array.from({ length: K }, (_, j) => ({ course: Math.atan2(v[2 * j], v[2 * j + 1]), speed: Math.hypot(v[2 * j], v[2 * j + 1]) }));

// Course and speed bands per leg given the range at tr: quantiles of the conditional Gaussian.
// Course quantiles are unwrapped around the conditional mean's course.
export function kinBands(model, cond, N = 800) {
  const K = model.d.K;
  const r = rng(11);
  const mean = legKinematics(cond.th.subarray(1), K);
  const cs = Array.from({ length: K }, () => []), ss = Array.from({ length: K }, () => []);
  if (cond.chol) {
    for (let n = 0; n < N; n++) {
      const th = drawTheta(cond, r);
      for (let j = 0; j < K; j++) {
        const vx = th[1 + 2 * j], vy = th[2 + 2 * j];
        cs[j].push(mean[j].course + wrap(Math.atan2(vx, vy) - mean[j].course));
        ss[j].push(Math.hypot(vx, vy));
      }
    }
  }
  return {
    mean,
    course: cs.map((a) => (a.length ? quantiles(a) : null)),
    speed: ss.map((a) => (a.length ? quantiles(a) : null)),
    courseSamples: cs,
    speedSamples: ss,
  };
}

// beta that best fits the bearings given R and every velocity (1-D Newton on the full cost)
export function fitBeta(model, R, v, beta0) {
  const d = model.d;
  let beta = beta0;
  const th = new Float64Array(d.m);
  th.set(v, 1);
  for (let it = 0; it < 20; it++) {
    th[0] = beta;
    const e = evalAt(d, R, th);
    const h = e.H[0][0];
    if (!(h > 0)) break;
    let step = e.g[0] / h;
    // a few halvings keep the step downhill
    let ok = false;
    for (let s = 0; s < 6; s++) {
      th[0] = wrap(beta - step);
      if (evalAt(d, R, th, false).J <= e.J) { ok = true; break; }
      step /= 2;
    }
    if (!ok) break;
    const nb = wrap(beta - step);
    if (Math.abs(nb - beta) < 1e-9) { beta = nb; break; }
    beta = nb;
  }
  return beta;
}

export function costOf(model, sol) {
  const th = new Float64Array(model.d.m);
  th[0] = sol.beta;
  th.set(sol.v, 1);
  return evalAt(model.d, sol.R, th, false).J;
}

// χ² survival function for even degrees of freedom
export function chi2sf(x, dof) {
  if (!(x > 0)) return 1;
  const h = x / 2;
  let term = 1, s = 1;
  for (let i = 1; i < dof / 2; i++) { term *= h / i; s += term; }
  return Math.exp(-h) * s;
}

// the joint score: how far the solution's cost is above the best, as a χ² tail on all its
// parameters (range, bearing and two per leg)
export function score(model, sol) {
  const J = costOf(model, sol);
  const dJ = Math.max(0, J - model.Jbest);
  const dof = 2 + 2 * model.d.K;
  return { J, dJ, dof, p: chi2sf(dJ, dof) };
}

// a solution's track at every problem row (positions in the problem frame) and its residuals in σ
export function trackOf(model, sol) {
  const d = model.d, p = d.problem;
  const x = [], y = [], vx = [], vy = [], res = [];
  for (let i = 0; i < d.n; i++) {
    const t = p.t_s[i];
    const [px, py] = posAt(d, sol.R, sol.beta, sol.v, d.share(t));
    const j = d.legOf(t);
    x.push(px); y.push(py); vx.push(sol.v[2 * j]); vy.push(sol.v[2 * j + 1]);
    const ok = !p.bearing_valid || p.bearing_valid[i];
    res.push(ok ? wrap(Math.atan2(px - p.own_x_m[i], py - p.own_y_m[i]) - p.bearing_rad[i]) / d.sigma : NaN);
  }
  return { t: p.t_s.slice(), x, y, vx, vy, res };
}

// range of a solution at every display row
export function rangeLine(model, sol) {
  const p = model.d.problem;
  return model.disp.map((i, j) => {
    const [x, y] = posAt(model.d, sol.R, sol.beta, sol.v, model.dispA[j]);
    return Math.hypot(x - p.own_x_m[i], y - p.own_y_m[i]);
  });
}

// the share of samples below a value (a percentile in 0..1)
export function rankIn(sorted, x) {
  if (!sorted || !sorted.length) return NaN;
  let lo = 0, hi = sorted.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (sorted[mid] < x) lo = mid + 1; else hi = mid; }
  return lo / sorted.length;
}

export const units = { KT, DEG };
