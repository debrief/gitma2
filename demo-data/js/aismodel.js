// Spec 055 (owner, 2026-12-30): spec 054's AIS-trained whole-period model, trained on with bearings
// lost in ownship's turns, as a source of the fan display's bands for a real ship. It reads what
// spec 016's model reads (tlm.js: 5-second bearings, at most two hours, lost bearings given as
// lost) and states, per token of six rows, a Gaussian in ln(range / 10 km) and in each of the two
// velocity components / 10 m/s, in a frame turned so the first bearing points north. A port of
// scripts/research/fan_model.py's `stated`. Development: see ais-loss.json.
import * as TLM from "./tlm.js";

export const GRAPH = "ais-loss";
const L_UNIT = 1.0e4, V_UNIT = 10.0;

// why the model cannot read this problem, or null
export function refusal(p) {
  const n = p.t_s.length;
  const dt = n > 1 ? p.t_s[1] - p.t_s[0] : 0;
  if (Math.abs(dt - TLM.DT) > 1e-6) return "the model reads 5-second bearings";
  if (n > TLM.MAX_ROWS) return "the model reads at most two hours: narrow the window";
  const valid = p.bearing_valid || new Uint8Array(n).fill(1);
  let got = 0;
  for (let k = 0; k < n; k++) got += valid[k] ? 1 : 0;
  if (n < 2 * TLM.PATCH || got < 2 * TLM.PATCH) return "fewer than twelve bearings in the window";
  return null;
}

export function feeds(p) {
  const valid = p.bearing_valid || new Uint8Array(p.t_s.length).fill(1);
  const { f, mask, th } = TLM.periodFeatures(p.t_s, p.own_x_m, p.own_y_m, p.bearing_rad, Math.max(p.sigma_rad, 1e-6), valid);
  return {
    th,
    feeds: {
      features: { dtype: "float32", shape: [1, TLM.MAX_ROWS, TLM.N_FEATURES], data: f },
      mask: { dtype: "bool", shape: [1, TLM.MAX_ROWS], data: mask },
    },
  };
}

// The model's statement at every row from the graph's outputs `o` (mean and logvar, [T * 3]):
// range (m) along the smoothed bearing, the sd of ln range, the velocity means and sds (model
// frame, m/s), and the model's own track's velocity (north up, m/s).
export function statement(p, o, th) {
  const n = p.t_s.length;
  const valid = p.bearing_valid || new Uint8Array(n).fill(1);
  const last = TLM.tokenRows(n);
  const T = last.length;
  const mean = [], sd = [];
  for (let j = 0; j < T; j++) {
    mean.push([o.mean[3 * j], o.mean[3 * j + 1], o.mean[3 * j + 2]]);
    sd.push([o.logvar[3 * j], o.logvar[3 * j + 1], o.logvar[3 * j + 2]]);
  }
  if (!mean.flat().every(Number.isFinite) || !sd.flat().every(Number.isFinite)) throw new Error("the model's output is not finite");
  const tr = TLM.directTrack(mean, p.own_x_m, p.own_y_m, p.bearing_rad, th, valid);
  const col = (a, c) => TLM.interp(n, last, a.map((r) => r[c]));
  const lv = [0, 1, 2].map((c) => col(sd, c)), v0 = col(mean, 1), v1 = col(mean, 2);
  const out = { th, range: new Float64Array(n), sdLn: new Float64Array(n), v: [], sv: [], track: tr };
  for (let k = 0; k < n; k++) {
    out.range[k] = Math.hypot(tr[k][0] - p.own_x_m[k], tr[k][1] - p.own_y_m[k]);
    out.sdLn[k] = Math.exp(0.5 * lv[0][k]);
    out.v.push([V_UNIT * v0[k], V_UNIT * v1[k]]);
    out.sv.push([V_UNIT * Math.exp(0.5 * lv[1][k]), V_UNIT * Math.exp(0.5 * lv[2][k])]);
  }
  return out;
}

export const units = { L_UNIT, V_UNIT };
