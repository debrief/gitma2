// The fan display (prototype, 2026-12-17): bearing residuals beside range, course and speed
// strips with 50% and 90% bands, time down the left as in the demonstrator's other charts. The
// analyst drags the solution in any strip and reads where it sits in the bands, and one joint
// score against the best solution. Bands: a classical profile of a legs fit to the window's
// bearings (static/demo-data/js/fan.js), computed in the page.
import React, { useEffect, useMemo, useRef, useState } from "react";
import * as F from "../../static/demo-data/js/fan.js";

const KT = 1852 / 3600;
const DEG = Math.PI / 180;
const BAND = "#4c78a8";
const ANALYST = "#6a3d9a";
const BEST = "#2ca02c";
const TRUTH = "#d62728";
const fmt = (x, d = 1) => (Number.isFinite(x) ? x.toFixed(d) : "–");
const ordinal = (n) => (n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
const pct = (u) => { if (!Number.isFinite(u)) return "–"; const n = Math.min(99, Math.max(1, Math.round(100 * u))); return `${n}${ordinal(n)}`; };
const edge = (u) => Number.isFinite(u) && (u < 0.05 || u > 0.95);

function useSize(ref) {
  const [size, setSize] = useState({ w: 0, h: 0 });
  useEffect(() => {
    if (!ref.current) return undefined;
    const ro = new ResizeObserver(([e]) => {
      const r = e.contentRect;
      setSize((s) => (Math.abs(s.w - r.width) < 1 && Math.abs(s.h - r.height) < 1 ? s : { w: Math.round(r.width), h: Math.round(r.height) }));
    });
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, [ref]);
  return size;
}

// One strip: time runs down; value across (log for range). bands: [{lo: [..], hi: [..], opacity}]
// over `times`; lines: [{values, colour, width, dash}]; dots: [[t, v]]. onDrag(t, v, phase).
function Strip({ title, unit, times, t0, t1, bands = [], lines = [], dots = [], marks = [], log = false, domain, onDrag, testid, refLines = [], cursor = "ew-resize" }) {
  const box = useRef(null);
  const { w, h } = useSize(box);
  const svg = useRef(null);
  const PADL = 40, PADR = 8, PADT = 34, PADB = 8;
  const W = Math.max(w, 60), H = Math.max(h, 120);
  const f = log ? Math.log : (x) => x;
  const finv = log ? Math.exp : (x) => x;
  const [v0, v1] = [f(domain[0]), f(domain[1])];
  const sx = (v) => PADL + ((Math.min(Math.max(f(v), v0), v1) - v0) / (v1 - v0 || 1)) * (W - PADL - PADR);
  const sy = (t) => PADT + ((t - t0) / (t1 - t0 || 1)) * (H - PADT - PADB);
  const fromPx = (px, py) => [t0 + ((py - PADT) / (H - PADT - PADB)) * (t1 - t0), finv(v0 + ((px - PADL) / (W - PADL - PADR)) * (v1 - v0))];
  const drag = useRef(false);
  const at = (e) => {
    const r = svg.current.getBoundingClientRect();
    return fromPx(((e.clientX - r.left) * W) / r.width, ((e.clientY - r.top) * H) / r.height);
  };
  const ticks = (() => {
    if (!log) {
      const span = domain[1] - domain[0];
      const step = [0.5, 1, 2, 5, 10, 20, 30, 45, 90].find((s) => span / s <= (W < 200 ? 3 : 5)) || 90;
      const out = [];
      for (let v = Math.ceil(domain[0] / step) * step; v <= domain[1]; v += step) out.push(v);
      return out;
    }
    const out = [];
    for (const dec of [0.1, 1, 10, 100]) for (const m of [1, 2, 5]) { const v = dec * m * 1000; if (v >= domain[0] && v <= domain[1]) out.push(v); }
    return out.length > 5 ? out.filter((_, i) => i % 2 === 0) : out;
  })();
  const lab = (v) => (log ? `${Number((v / 1000).toPrecision(2))}` : `${Number(v.toPrecision(3))}`);
  const path = (vals) => vals.map((v, i) => (Number.isFinite(v) ? `${i && Number.isFinite(vals[i - 1]) ? "L" : "M"}${sx(v).toFixed(1)},${sy(times[i]).toFixed(1)}` : "")).join("");
  const nt = 6;
  return (
    <div ref={box} style={{ flex: 1, minWidth: 0, minHeight: 0, position: "relative" }}>
      {w > 40 && h > 80 && (
        <svg ref={svg} viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{ position: "absolute", inset: 0, touchAction: "none", userSelect: "none", cursor: onDrag ? cursor : "default" }} data-testid={testid}
          onPointerDown={(e) => { if (!onDrag) return; svg.current.setPointerCapture(e.pointerId); drag.current = true; const [t, v] = at(e); onDrag(t, v, "start"); }}
          onPointerMove={(e) => { if (!drag.current) return; const [t, v] = at(e); onDrag(t, v, "move"); }}
          onPointerUp={(e) => { if (!drag.current) return; drag.current = false; const [t, v] = at(e); onDrag(t, v, "end"); }}>
          <text x={4} y={12} fontSize={11} fontWeight={700} fill="currentColor">{title}</text>
          <text x={W - 4} y={12} fontSize={10} textAnchor="end" fill="currentColor" fillOpacity={0.7}>{unit}</text>
          <rect x={PADL} y={PADT} width={W - PADL - PADR} height={H - PADT - PADB} fill="none" stroke="currentColor" strokeOpacity={0.2} />
          {marks.map((m, i) => <rect key={i} x={PADL} width={W - PADL - PADR} y={sy(Math.max(m[0], t0))} height={Math.max(sy(Math.min(m[1], t1)) - sy(Math.max(m[0], t0)), 1)} fill={m[2]} fillOpacity={0.12} />)}
          {bands.map((b, k) => {
            const ok = times.map((_, i) => Number.isFinite(b.lo[i]) && Number.isFinite(b.hi[i]));
            const idx = times.map((_, i) => i).filter((i) => ok[i]);
            if (!idx.length) return null;
            const d = idx.map((i, j) => `${j ? "L" : "M"}${sx(b.hi[i]).toFixed(1)},${sy(times[i]).toFixed(1)}`).join("") + idx.slice().reverse().map((i) => `L${sx(b.lo[i]).toFixed(1)},${sy(times[i]).toFixed(1)}`).join("") + "Z";
            return <path key={k} d={d} fill={BAND} fillOpacity={b.opacity} stroke="none" />;
          })}
          {refLines.map((v, i) => <line key={i} x1={sx(v)} x2={sx(v)} y1={PADT} y2={H - PADB} stroke="currentColor" strokeOpacity={0.4} strokeDasharray="3 3" />)}
          {dots.map((p, i) => (Number.isFinite(p[1]) ? <circle key={i} cx={sx(p[1])} cy={sy(p[0])} r={1.4} fill={p[2] || ANALYST} /> : null))}
          {lines.map((l, i) => <path key={i} d={path(l.values)} fill="none" stroke={l.colour} strokeWidth={l.width || 1.5} strokeDasharray={l.dash} />)}
          {ticks.map((v, i) => <text key={i} x={sx(v)} y={PADT - 4} fontSize={10} textAnchor="middle" fill="currentColor">{lab(v)}</text>)}
          {Array.from({ length: nt + 1 }, (_, i) => t0 + ((t1 - t0) * i) / nt).map((t, i) => (
            <text key={i} x={PADL - 3} y={sy(t) + 3} fontSize={10} textAnchor="end" fill="currentColor">{`${Math.round(t / 60)}′`}</text>
          ))}
        </svg>
      )}
    </div>
  );
}

// problem: the window's TmaProblem (frame: metres from ownship at the window's first bearing,
// seconds from it); t0: the window's start (s, scenario time); truth: {x, y, vx, vy} at the
// problem's rows in the problem frame (or null); turns: the target's true manoeuvres in the window
// [{start_s, end_s}] (problem frame); splitterSpans: the current solve's leg splitter spans (or
// null); onTrack(track|null): the analyst's track for the plot.
export default function FanDisplay({ problem, t0, truth, turns, splitterSpans, lost, onTrack }) {
  const [legsMode, setLegsMode] = useState(turns.length ? "truth" : "one");
  const [follow, setFollow] = useState(true);
  const [showTruth, setShowTruth] = useState(true);
  const [rangeView, setRangeView] = useState("auto"); // "abs" (km, log), "rel" (% from the best) or "auto"
  const legs = legsMode === "truth" ? turns : legsMode === "splitter" && splitterSpans ? splitterSpans : [];
  const knots = legs.map((k) => (k.start_s + k.end_s) / 2);
  const skip = legs.filter((k) => k.end_s - k.start_s > 1).map((k) => [k.start_s, k.end_s]);
  const keyLegs = JSON.stringify(knots);
  const model = useMemo(() => {
    const t = performance.now();
    try {
      const m = F.build(problem, knots, { skip });
      m.ms = performance.now() - t;
      return m;
    } catch (e) {
      return { error: String(e && e.message ? e.message : e) };
    }
  }, [problem, keyLegs]);
  const [sol, setSol] = useState(null);
  useEffect(() => {
    if (model && model.best) setSol({ ...model.best, v: Float64Array.from(model.best.v) });
  }, [model]);
  const dragRef = useRef(null);

  const ok = model && model.best && sol && sol.v.length === 2 * model.d.K;
  const cond = useMemo(() => (ok ? F.conditional(model, sol.R) : null), [ok && model, ok && sol.R]);
  const kb = useMemo(() => (cond ? F.kinBands(model, cond) : null), [cond]);
  const track = useMemo(() => (ok ? F.trackOf(model, sol) : null), [ok && sol, model]);
  const bestTrack = useMemo(() => (model && model.best ? F.trackOf(model, model.best) : null), [model]);
  useEffect(() => {
    if (onTrack) onTrack(track);
  }, [track]);
  useEffect(() => () => onTrack && onTrack(null), []);

  if (!model || model.error) return <div style={{ fontSize: "0.85rem" }}>The fan could not be built: {model && model.error}</div>;
  if (!ok || !track || !kb) return <div style={{ fontSize: "0.85rem" }}>Building the fan…</div>;

  const d = model.d;
  const p = problem;
  const times = model.dispT;
  const T1 = p.t_s[p.t_s.length - 1];
  const absT = times.map((t) => t + t0);
  const legAt = times.map((t) => d.legOf(t));

  // the analyst's moves; beta is refitted after each, so the bearings stay as close as they can
  const update = (next) => setSol({ ...next, beta: F.fitBeta(model, next.R, next.v, next.beta) });
  const onRange = (t, v, phase) => {
    const j = Math.max(0, times.findIndex((x) => x + t0 >= t));
    if (phase === "start") dragRef.current = { R0: sol.R, v0: F.rangeLine(model, sol)[j] };
    const g = dragRef.current;
    if (!g) return;
    const want = rel ? (1 + v / 100) * rB[j] : v;
    const R = Math.min(Math.max(g.R0 * (want / g.v0), F.R_MIN), F.R_MAX);
    let vel = sol.v;
    if (follow) {
      const c = F.conditional(model, R);
      vel = Float64Array.from(c.th.subarray(1));
      setSol({ R, beta: c.th[0], v: vel });
      return;
    }
    update({ ...sol, R, v: vel });
  };
  const onKin = (which) => (t, v) => {
    const j = d.legOf(t - t0);
    const vel = Float64Array.from(sol.v);
    const k = F.legKinematics(vel, d.K)[j];
    const course = which === "course" ? v * DEG : k.course;
    const speed = which === "speed" ? Math.max(v, 0) * KT : k.speed;
    vel[2 * j] = speed * Math.sin(course);
    vel[2 * j + 1] = speed * Math.cos(course);
    update({ ...sol, v: vel });
  };

  // range strip: kilometres on a log axis, or per cent from the best solution where the bands
  // would be too thin to see on the kilometre axis
  const rq = model.rangeBands.q;
  const rB = F.rangeLine(model, model.best);
  const rA = F.rangeLine(model, sol);
  const rT = truth ? model.disp.map((i) => Math.hypot(truth.x[i] - p.own_x_m[i], truth.y[i] - p.own_y_m[i])) : null;
  const pathSpan = Math.log(Math.max(...rB) / Math.min(...rB));
  const bandW = rq.map((q) => Math.log(q[4] / q[0])).sort((a, b) => a - b)[Math.floor(rq.length / 2)];
  const rel = rangeView === "rel" || (rangeView === "auto" && bandW < 0.12 * Math.max(pathSpan, 0.2));
  const toV = (r, j) => (rel ? 100 * (r / rB[j] - 1) : r);
  const col = (k) => rq.map((q, j) => toV(q[k], j));
  const rAv = rA.map(toV), rBv = rB.map(toV), rTv = rT ? rT.map(toV) : null;
  const allR = [...col(0), ...col(4), ...rAv, ...(rTv && showTruth ? rTv : [])].filter(Number.isFinite);
  const rDom = rel ? (() => { const lo = Math.min(...allR, 0), hi = Math.max(...allR, 0); const pad = Math.max((hi - lo) * 0.1, 0.5); return [lo - pad, hi + pad]; })() : [Math.min(...allR) / 1.15, Math.max(...allR) * 1.15];

  // course and speed strips (per leg, given the analyst's range at the reference time)
  const kin = F.legKinematics(sol.v, d.K);
  const kinB = F.legKinematics(model.best.v, d.K);
  const unwrapTo = (c, ref) => ref + Math.atan2(Math.sin(c - ref), Math.cos(c - ref));
  const cRef = kb.mean.map((m) => m.course);
  const cBand = (k) => legAt.map((j) => (kb.course[j] ? kb.course[j][k] / DEG : NaN));
  const sBand = (k) => legAt.map((j) => (kb.speed[j] ? kb.speed[j][k] / KT : NaN));
  const cA = legAt.map((j) => unwrapTo(kin[j].course, cRef[j]) / DEG);
  const cB = legAt.map((j) => unwrapTo(kinB[j].course, cRef[j]) / DEG);
  const sA = legAt.map((j) => kin[j].speed / KT);
  const sB = legAt.map((j) => kinB[j].speed / KT);
  const cT = truth ? model.disp.map((i, n) => unwrapTo(Math.atan2(truth.vx[i], truth.vy[i]), cRef[legAt[n]]) / DEG) : null;
  const sT = truth ? model.disp.map((i) => Math.hypot(truth.vx[i], truth.vy[i]) / KT) : null;
  const span = (arrs) => { const v = arrs.flat().filter(Number.isFinite); const lo = Math.min(...v), hi = Math.max(...v); const pad = Math.max((hi - lo) * 0.08, 0.5); return [lo - pad, hi + pad]; };
  const cDom = span([cBand(0), cBand(4), cA, showTruth && cT ? cT : []]);
  const sDom = (() => { const s = span([sBand(0), sBand(4), sA, showTruth && sT ? sT : []]); return [Math.max(0, s[0]), s[1]]; })();

  // residuals (σ) of the analyst's solution, every bearing in the window; the best's in grey
  const resDots = [];
  const every = Math.max(1, Math.floor(p.t_s.length / 600));
  for (let i = 0; i < p.t_s.length; i += every) {
    if (Number.isFinite(bestTrack.res[i])) resDots.push([p.t_s[i] + t0, Math.max(-6, Math.min(6, bestTrack.res[i])), "#bbb"]);
  }
  for (let i = 0; i < p.t_s.length; i += every) {
    if (Number.isFinite(track.res[i])) resDots.push([p.t_s[i] + t0, Math.max(-6, Math.min(6, track.res[i])), ANALYST]);
  }
  const usedRes = d.rows.map((i) => track.res[i]);
  const rms = Math.sqrt(usedRes.reduce((a, x) => a + x * x, 0) / usedRes.length);
  const within2 = usedRes.filter((x) => Math.abs(x) <= 2).length / usedRes.length;

  // scores and where the analyst sits in each band
  const sc = F.score(model, sol);
  const oneIn = sc.p > 0.5 ? null : Math.round(1 / sc.p);
  const uR = F.rankIn(model.rangeBands.Rref, sol.R);
  const legRanks = kin.map((k, j) => {
    const cs = kb.courseSamples[j].slice().sort((a, b) => a - b);
    const ss = kb.speedSamples[j].slice().sort((a, b) => a - b);
    return { c: F.rankIn(cs, unwrapTo(k.course, cRef[j])), s: F.rankIn(ss, k.speed) };
  });
  const marks = [...turns.map((m) => [m.start_s + t0, m.end_s + t0, TRUTH]), ...(lost || []).map(([a, b]) => [a, b, "#888"])];
  const refT = d.tr + t0;
  const truthLine = (vals) => (showTruth && vals ? [{ values: vals, colour: TRUTH, width: 1.2 }] : []);
  const legLabel = d.K === 1 ? "" : (j) => ` leg ${j + 1}`;
  const reset = () => setSol({ ...model.best, v: Float64Array.from(model.best.v) });
  const verdict = sc.p > 0.5 ? "as likely as the best" : sc.p > 0.1 ? "plausible" : sc.p > 0.01 ? "unlikely" : "very unlikely";
  const vColour = sc.p > 0.1 ? "#2ca02c" : sc.p > 0.01 ? "#ff9800" : "#d62728";

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", minHeight: 0, fontSize: "0.8rem" }} data-testid="fan-display">
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.3rem 0.9rem", alignItems: "baseline", marginBottom: "0.2rem" }}>
        <span style={{ background: "#ff9800", color: "#000", borderRadius: 3, padding: "0 0.35rem", fontWeight: 700 }} title="A prototype for a feel of the display, not a validated output">PROTOTYPE</span>
        <span data-testid="fan-score">
          Joint: <b style={{ color: vColour }}>{!oneIn ? "as likely as the best" : sc.p < 1e-6 ? "under 1 in a million" : `1 in ${oneIn.toLocaleString()}`}</b>{oneIn ? ` (${verdict})` : ""}
          <span style={{ opacity: 0.7 }}> · Δχ² {fmt(sc.dJ, 1)} on {sc.dof}</span>
        </span>
        <span>Bearings: RMS <b>{fmt(rms, 2)} σ</b>, {Math.round(100 * within2)}% within 2σ</span>
        <button className="button button--sm button--secondary" style={{ padding: "0 0.5rem" }} onClick={reset} data-testid="fan-reset">Reset to best</button>
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.2rem 0.9rem", marginBottom: "0.2rem" }} data-testid="fan-ranks">
        <span>Range at {Math.round(refT / 60)}′: <b style={{ color: edge(uR) ? "#d62728" : undefined }}>{fmt(sol.R / 1000, 2)} km, {pct(uR)} percentile</b></span>
        {kin.map((k, j) => (
          <span key={j}>{d.K > 1 ? `Leg ${j + 1}: ` : ""}course <b style={{ color: edge(legRanks[j].c) ? "#d62728" : undefined }}>{fmt(((k.course / DEG) + 360) % 360, 0)}° ({pct(legRanks[j].c)})</b>, speed <b style={{ color: edge(legRanks[j].s) ? "#d62728" : undefined }}>{fmt(k.speed / KT, 1)} kt ({pct(legRanks[j].s)})</b></span>
        ))}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.2rem 0.9rem", marginBottom: "0.2rem" }}>
        <label title="The fan's model of the target: constant velocity on each leg, legs joined at the middle of each change (bearings inside a known turn are left out)">Legs{" "}
          <select value={legsMode} onChange={(e) => setLegsMode(e.target.value)} data-testid="fan-legs">
            <option value="one">one leg (whole window)</option>
            <option value="truth" disabled={!turns.length}>at the true manoeuvres (told)</option>
            <option value="splitter" disabled={!splitterSpans || !splitterSpans.length}>the leg splitter's</option>
          </select>
        </label>
        <label title="When you drag the range, course and speed move to their most likely values at that range"><input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} data-testid="fan-follow" /> course & speed follow range</label>
        <label title="Kilometres on a log axis, or per cent from the best solution (automatic: per cent when the bands are too thin to see in kilometres)">Range axis{" "}
          <select value={rangeView} onChange={(e) => setRangeView(e.target.value)} data-testid="fan-range-view">
            <option value="auto">auto ({rel ? "% from best" : "km"})</option>
            <option value="abs">km (log)</option>
            <option value="rel">% from best</option>
          </select>
        </label>
        <label><input type="checkbox" checked={showTruth} onChange={(e) => setShowTruth(e.target.checked)} /> truth (red)</label>
      </div>
      <div style={{ display: "flex", gap: "0.3rem", flex: 1, minHeight: 280 }}>
        <Strip testid="fan-residuals" title="Bearing error" unit="σ (grey: best)" times={absT} t0={t0} t1={T1 + t0} dots={resDots} domain={[-6, 6]} refLines={[-2, 2]} marks={marks} />
        <Strip testid="fan-range" title={rel ? "Range ÷ best" : "Range"} unit={rel ? "% from best" : "km, log"} times={absT} t0={t0} t1={T1 + t0} log={!rel} domain={rDom} refLines={rel ? [0] : []} marks={marks} onDrag={onRange}
          bands={[{ lo: col(0), hi: col(4), opacity: 0.18 }, { lo: col(1), hi: col(3), opacity: 0.35 }]}
          lines={[{ values: rBv, colour: BEST, width: 1, dash: "4 3" }, ...truthLine(rTv), { values: rAv, colour: ANALYST, width: 2.5 }]} />
        <Strip testid="fan-course" title="Course" unit="° | your range" times={absT} t0={t0} t1={T1 + t0} domain={cDom} marks={marks} onDrag={onKin("course")}
          bands={[{ lo: cBand(0), hi: cBand(4), opacity: 0.18 }, { lo: cBand(1), hi: cBand(3), opacity: 0.35 }]}
          lines={[{ values: cB, colour: BEST, width: 1, dash: "4 3" }, ...truthLine(cT), { values: cA, colour: ANALYST, width: 2.5 }]} />
        <Strip testid="fan-speed" title="Speed" unit="kt | your range" times={absT} t0={t0} t1={T1 + t0} domain={sDom} marks={marks} onDrag={onKin("speed")}
          bands={[{ lo: sBand(0), hi: sBand(4), opacity: 0.18 }, { lo: sBand(1), hi: sBand(3), opacity: 0.35 }]}
          lines={[{ values: sB, colour: BEST, width: 1, dash: "4 3" }, ...truthLine(sT), { values: sA, colour: ANALYST, width: 2.5 }]} />
      </div>
      <div style={{ opacity: 0.8, marginTop: "0.25rem", lineHeight: 1.3 }}>
        Drag the <b style={{ color: ANALYST }}>purple</b> line sideways in any strip: range shifts the whole line; course and speed set the leg you grab. Bands: dark 50%, light 90%; green dashed: the best solution.
        Course and speed bands are given <i>your</i> range at {Math.round(refT / 60)}′, because the three trade against each other. The joint score compares your whole solution with the best, as a χ² tail on its {sc.dof} numbers.
        <br />
        <b>Where the bands come from:</b> a classical profile computed in this page from the window's bearings only: constant velocity per leg, the stated bearing σ, flat in log range ({F.R_MIN / 1000}–{F.R_MAX / 1000} km), a weak speed prior (each velocity component sd {F.SV} m/s). Not ctl's output and not the AIS model's spread; calibrated on nothing real. On three presets over 60 noise draws the 90% range band held the truth 80–88% of the time: a little narrow. Wrong legs, a wrong σ or real ship wander make the bands confidently wrong. Built in {fmt(model.ms, 0)} ms.
      </div>
    </div>
  );
}
