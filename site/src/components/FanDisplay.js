// The fan display (prototype, 2026-12-17): bearing residuals beside range, course and speed
// strips with 50% and 90% bands, time down the left as in the demonstrator's other charts. The
// analyst drags the solution in any strip and reads where it sits in the bands, and one joint
// score against the best solution. Bands: the turn search's own tracks (evidence.js), or a
// classical profile of a legs fit when other legs are chosen (fan.js), computed in the page.
import React, { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import * as F from "../../static/demo-data/js/fan.js";

const KT = 1852 / 3600;
const DEG = Math.PI / 180;
const BAND = "#4c78a8";
const ANALYST = "#6a3d9a";
const BEST = "#2ca02c";
const TRUTH = "#d62728";
const FOUND = "#ff7f0e"; // turns found from the bearings (spec 055)
const READING = "#111"; // speed readings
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
// over `times`; lines: [{values, colour, width, dash}]; dots: [[t, v]]; found: turns as intervals
// [{t0, t1, doubtful}], a doubtful one drawn hollow with a question mark. onDrag(t, v, phase).
function Strip({ title, unit, times, t0, t1, bands = [], lines = [], dots = [], marks = [], found = [], log = false, domain, onDrag, testid, refLines = [], cursor = "ew-resize" }) {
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
  const pending = useRef(null);
  const frame = useRef(0);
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
          onPointerMove={(e) => {
            if (!drag.current) return;
            // one update per animation frame, with the latest pointer position
            pending.current = at(e);
            if (!frame.current) frame.current = requestAnimationFrame(() => { frame.current = 0; const q = pending.current; if (q && drag.current) onDrag(q[0], q[1], "move"); });
          }}
          onPointerUp={(e) => { if (!drag.current) return; drag.current = false; if (frame.current) { cancelAnimationFrame(frame.current); frame.current = 0; } const [t, v] = at(e); onDrag(t, v, "end"); }}>
          <text x={4} y={12} fontSize={11} fontWeight={700} fill="currentColor">{title}</text>
          <text x={W - 4} y={12} fontSize={10} textAnchor="end" fill="currentColor" fillOpacity={0.7}>{unit}</text>
          <rect x={PADL} y={PADT} width={W - PADL - PADR} height={H - PADT - PADB} fill="none" stroke="currentColor" strokeOpacity={0.2} />
          {marks.map((m, i) => <rect key={i} x={PADL} width={W - PADL - PADR} y={sy(Math.max(m[0], t0))} height={Math.max(sy(Math.min(m[1], t1)) - sy(Math.max(m[0], t0)), 1)} fill={m[2]} fillOpacity={0.12} />)}
          {found.map((f, i) => {
            const y0 = sy(Math.max(f.t0, t0)), h0 = Math.max(sy(Math.min(f.t1, t1)) - y0, 2);
            return (
              <g key={`f${i}`} data-testid={f.doubtful ? "fan-turn-doubtful" : "fan-turn"}>
                <rect x={PADL} width={W - PADL - PADR} y={y0} height={h0} fill={f.doubtful ? "none" : FOUND} fillOpacity={0.16} stroke={FOUND} strokeOpacity={f.doubtful ? 0.9 : 0.35} strokeDasharray={f.doubtful ? "4 3" : undefined} />
                {f.doubtful && <text x={W - PADR - 4} y={y0 + h0 / 2 + 4} fontSize={12} fontWeight={700} textAnchor="end" fill={FOUND}>?</text>}
              </g>
            );
          })}
          {bands.map((b, k) => {
            const ok = times.map((_, i) => Number.isFinite(b.lo[i]) && Number.isFinite(b.hi[i]));
            const idx = times.map((_, i) => i).filter((i) => ok[i]);
            if (!idx.length) return null;
            const d = idx.map((i, j) => `${j ? "L" : "M"}${sx(b.hi[i]).toFixed(1)},${sy(times[i]).toFixed(1)}`).join("") + idx.slice().reverse().map((i) => `L${sx(b.lo[i]).toFixed(1)},${sy(times[i]).toFixed(1)}`).join("") + "Z";
            return <path key={k} d={d} fill={BAND} fillOpacity={b.opacity} stroke="none" />;
          })}
          {refLines.map((v, i) => <line key={i} x1={sx(v)} x2={sx(v)} y1={PADT} y2={H - PADB} stroke="currentColor" strokeOpacity={0.4} strokeDasharray="3 3" />)}
          {dots.map((p, i) => (Number.isFinite(p[1]) ? <circle key={i} cx={sx(p[1])} cy={sy(p[0])} r={p[3] || 1.4} fill={p[2] || ANALYST} stroke={p[3] ? "#fff" : undefined} /> : null))}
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

// One speed reading: time (minutes, scenario time), speed (kt) and accuracy (%), committed when a
// field is left or Enter is pressed, so the turn search runs once per change. `actual`: the
// simulated target's true speed then (kt), shown as a hint of what a reading would say.
function ReadingRow({ r, actual, inWindow, onChange, onRemove, index }) {
  const [d, setD] = useState({ t: (r.t_s / 60).toFixed(1), v: String(r.speed_kt), pct: String(r.pct) });
  useEffect(() => setD({ t: (r.t_s / 60).toFixed(1), v: String(r.speed_kt), pct: String(r.pct) }), [r.t_s, r.speed_kt, r.pct]);
  const commit = () => {
    const t = Number(d.t) * 60, v = Number(d.v), pct = Number(d.pct);
    if (!(Number.isFinite(t) && v > 0 && pct > 0)) { setD({ t: (r.t_s / 60).toFixed(1), v: String(r.speed_kt), pct: String(r.pct) }); return; }
    if (t !== r.t_s || v !== r.speed_kt || pct !== r.pct) onChange({ t_s: t, speed_kt: v, pct });
  };
  const field = (k, width, testid) => <input type="number" step="any" value={d[k]} style={{ width }} data-testid={`${testid}-${index}`} onChange={(e) => setD({ ...d, [k]: e.target.value })} onBlur={commit} onKeyDown={(e) => { if (e.key === "Enter") e.currentTarget.blur(); }} />;
  return (
    <span style={{ whiteSpace: "nowrap", opacity: inWindow ? 1 : 0.5 }} data-testid="fan-reading" title={inWindow ? undefined : "Outside the window: not used"}>
      at {field("t", "4.2em", "fan-reading-t")}′ {field("v", "4.2em", "fan-reading-v")} kt ± {field("pct", "3.2em", "fan-reading-pct")}%
      {Number.isFinite(actual) ? <span style={{ opacity: 0.75 }}> (actual {fmt(actual, 1)} kt{" "}<button className="button button--sm button--secondary" style={{ padding: "0 0.3rem" }} title="Set the reading to the simulated target's true speed at this time" onClick={() => onChange({ ...r, speed_kt: Number(actual.toFixed(1)) })}>use</button>)</span> : null}{" "}
      <button className="button button--sm button--secondary" style={{ padding: "0 0.35rem" }} onClick={onRemove} title="Remove this reading" data-testid={`fan-reading-remove-${index}`}>×</button>
    </span>
  );
}

// speedReadings: [{t_s (scenario time), speed_kt, pct}], readings of the target's speed from outside
// the bearings; setSpeedReadings replaces the list. They are in `problem.speed_readings` already.
// problem: the window's TmaProblem (frame: metres from ownship at the window's first bearing,
// seconds from it); t0: the window's start (s, scenario time); truth: {x, y, vx, vy} at the
// problem's rows in the problem frame (or null); turns: the target's true manoeuvres in the window
// [{start_s, end_s}] (problem frame); splitterSpans: the current solve's leg splitter spans (or
// null); foundSpans: the turns spec 055's search found, with their earliest start, latest end and
// whether the bearings can tell them (or null while it runs; foundStage says where it is); foundDraws:
// that search's sample of tracks, from which the bands are drawn when its legs are in use.
// showTruth/setShowTruth: whether truth is drawn (held by the page, which also hides the true
// target track on the plot; off by default).
// plot: {layer (an SVG g in the plot), sx, sy (NM to pixels), origin (m), toWorld(event) → m}: the
// analyst's track is drawn there and can be dragged toward or away from ownship.
export default function FanDisplay({ problem, t0, truth, turns, splitterSpans, foundSpans = null, foundDraws = null, foundStatus = "running", foundStage, foundMessage, lost, plot, showTruth = false, setShowTruth = () => {}, motion = "legs", setMotion = () => {}, stated = null, statedStatus = "running", statedMessage, speedReadings = [], setSpeedReadings = () => {} }) {
  // default: legs found from the bearings (spec 055's search), as an analyst would have them;
  // one leg while they are being found
  const [legsMode, setLegsMode] = useState("found");
  const [follow, setFollow] = useState(true);
  const [rangeView, setRangeView] = useState("auto"); // "abs" (km, log), "rel" (% from the best) or "auto"
  const legs = legsMode === "truth" ? turns : legsMode === "splitter" && splitterSpans ? splitterSpans : legsMode === "found" && foundSpans ? foundSpans : legsMode === "firm" && foundSpans ? foundSpans.filter((k) => !k.doubtful) : [];
  const doubtful = (foundSpans || []).filter((k) => k.doubtful).length;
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
  // "real": the drawn tracks drift between their turns as real ships do (evidence.wanderWarp)
  // "model": the bands are the retrained AIS model's own statement (aismodel.js), whatever the legs
  const drawn = useMemo(() => (legsMode === "found" && foundDraws && foundDraws.length > 50 && model && model.best ? F.drawBands(model, foundDraws, { drift: motion === "real" }) : null), [model, foundDraws, legsMode, motion]);
  const fromModel = useMemo(() => (motion === "model" && stated && model && model.best && stated.range.length === problem.t_s.length ? F.modelBands(model, stated) : null), [model, stated, motion]);
  const searched = motion === "model" ? fromModel : drawn;
  const [sol, setSol] = useState(null);
  useEffect(() => {
    if (model && model.best) setSol({ ...model.best, v: Float64Array.from(model.best.v) });
  }, [model]);
  const dragRef = useRef(null);

  const ok = model && model.best && sol && sol.v.length === 2 * model.d.K;
  const cond = useMemo(() => (ok ? F.conditional(model, sol.R) : null), [ok && model, ok && sol.R]);
  const kb = useMemo(() => (cond ? F.kinBands(model, cond) : null), [cond]);
  // course and speed at each display row given the analyst's range, from the search's tracks
  const given = useMemo(() => (searched && ok ? model.disp.map((_, j) => F.givenRange(searched, j, sol.R)) : null), [searched, ok && sol.R]);
  const givenQ = useMemo(() => (given ? given.map((g) => ({ c: F.bandOf(g.course), s: F.bandOf(g.speed) })) : null), [given]);
  const track = useMemo(() => (ok ? F.trackOf(model, sol) : null), [ok && sol, model]);
  const bestTrack = useMemo(() => (model && model.best ? F.trackOf(model, model.best) : null), [model]);
  const plotDrag = useRef(null);
  const plotPending = useRef(null), plotFrame = useRef(0);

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
  // set the range at the reference time; with "follow", course, speed and bearing move to their
  // best at that range (warm-started from the current solution while dragging)
  const setRange = (R, end) => {
    R = Math.min(Math.max(R, F.R_MIN), F.R_MAX);
    if (follow) {
      const th0 = new Float64Array(d.m);
      th0[0] = sol.beta;
      th0.set(sol.v, 1);
      const c = end ? F.conditional(model, R) : F.conditionalFrom(model, R, th0);
      setSol({ R, beta: c.th[0], v: Float64Array.from(c.th.subarray(1)) });
      return;
    }
    update({ ...sol, R });
  };
  const onRange = (t, v, phase) => {
    const j = Math.max(0, times.findIndex((x) => x + t0 >= t));
    if (phase === "start") dragRef.current = { R0: sol.R, v0: F.rangeLine(model, sol)[j] };
    const g = dragRef.current;
    if (!g) return;
    const want = rel ? (1 + v / 100) * rB[j] : v;
    setRange(g.R0 * (want / g.v0), phase === "end");
  };
  // a drag on the plot: the grabbed point moves toward or away from ownship at that moment
  const onPlotDown = (e) => {
    if (!plot) return;
    e.stopPropagation();
    e.preventDefault();
    const [wx, wy] = plot.toWorld(e);
    const px = wx - plot.origin[0], py = wy - plot.origin[1];
    let i = 0, best = Infinity;
    for (let k = 0; k < track.x.length; k += 4) {
      const dd = (track.x[k] - px) ** 2 + (track.y[k] - py) ** 2;
      if (dd < best) { best = dd; i = k; }
    }
    const ox = p.own_x_m[i], oy = p.own_y_m[i];
    plotDrag.current = { i, ox, oy, d0: Math.hypot(track.x[i] - ox, track.y[i] - oy), R0: sol.R };
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  const plotRange = (e, end) => {
    const g = plotDrag.current;
    if (!g) return;
    const [wx, wy] = plot.toWorld(e);
    const dist = Math.hypot(wx - plot.origin[0] - g.ox, wy - plot.origin[1] - g.oy);
    setRange(g.R0 * (dist / Math.max(g.d0, 1)), end);
  };
  const onPlotMove = (e) => {
    if (!plotDrag.current) return;
    e.stopPropagation();
    plotPending.current = { clientX: e.clientX, clientY: e.clientY };
    if (!plotFrame.current) plotFrame.current = requestAnimationFrame(() => { plotFrame.current = 0; if (plotPending.current && plotDrag.current) plotRange(plotPending.current, false); });
  };
  const onPlotUp = (e) => {
    if (!plotDrag.current) return;
    e.stopPropagation();
    if (plotFrame.current) { cancelAnimationFrame(plotFrame.current); plotFrame.current = 0; }
    plotRange(e, true);
    plotDrag.current = null;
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
  const rq = searched ? searched.q : model.rangeBands.q;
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
  const cBand = (k) => legAt.map((j, n) => (givenQ ? (unwrapTo(givenQ[n].c[2], cRef[j]) + givenQ[n].c[k] - givenQ[n].c[2]) / DEG : kb.course[j] ? kb.course[j][k] / DEG : NaN));
  const sBand = (k) => legAt.map((j, n) => (givenQ ? givenQ[n].s[k] / KT : kb.speed[j] ? kb.speed[j][k] / KT : NaN));
  const cA = legAt.map((j) => unwrapTo(kin[j].course, cRef[j]) / DEG);
  const cB = legAt.map((j) => unwrapTo(kinB[j].course, cRef[j]) / DEG);
  const sA = legAt.map((j) => kin[j].speed / KT);
  const sB = legAt.map((j) => kinB[j].speed / KT);
  const cT = truth ? model.disp.map((i, n) => unwrapTo(Math.atan2(truth.vx[i], truth.vy[i]), cRef[legAt[n]]) / DEG) : null;
  const sT = truth ? model.disp.map((i) => Math.hypot(truth.vx[i], truth.vy[i]) / KT) : null;
  const span = (arrs) => { const v = arrs.flat().filter(Number.isFinite); const lo = Math.min(...v), hi = Math.max(...v); const pad = Math.max((hi - lo) * 0.08, 0.5); return [lo - pad, hi + pad]; };
  const cDom = span([cBand(0), cBand(4), cA, showTruth && cT ? cT : []]);
  const sDom = (() => { const s = span([sBand(0), sBand(4), sA, showTruth && sT ? sT : [], speedReadings.filter((r) => r.t_s >= t0 && r.t_s <= T1 + t0).map((r) => r.speed_kt)]); return [Math.max(0, s[0]), s[1]]; })();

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
  const uR = F.rankIn((searched || model.rangeBands).Rref, sol.R);
  const legRanks = kin.map((k, j) => {
    // the search's tracks are read at the middle of the leg
    const rowsOfLeg = legAt.map((_, n) => n).filter((n) => legAt[n] === j);
    const g = given && rowsOfLeg.length ? given[rowsOfLeg[rowsOfLeg.length >> 1]] : null;
    const cs = (g ? g.course.map((c) => unwrapTo(c, cRef[j])) : kb.courseSamples[j].slice()).sort((a, b) => a - b);
    const ss = (g ? g.speed.slice() : kb.speedSamples[j].slice()).sort((a, b) => a - b);
    return { c: F.rankIn(cs, unwrapTo(k.course, cRef[j])), s: F.rankIn(ss, k.speed) };
  });
  const marks = [...(showTruth || legsMode === "truth" ? turns.map((m) => [m.start_s + t0, m.end_s + t0, TRUTH]) : []), ...(lost || []).map(([a, b]) => [a, b, "#888"])];
  const turnTimes = (k) => [(Number.isFinite(k.earliest_s) ? k.earliest_s : k.start_s) + t0, (Number.isFinite(k.latest_s) ? k.latest_s : k.end_s) + t0];
  const foundMarks = (foundSpans || []).map((k) => { const [a, b] = turnTimes(k); return { t0: a, t1: b, doubtful: k.doubtful }; });
  const refT = d.tr + t0;
  // speed readings: the true speed at a time (the hint), and the readings as dots on the speed strip
  const actualAt = (ts) => {
    if (!truth || !(ts >= t0 && ts <= T1 + t0)) return NaN;
    let i = 0;
    for (let k = 0; k < p.t_s.length; k++) if (Math.abs(p.t_s[k] + t0 - ts) < Math.abs(p.t_s[i] + t0 - ts)) i = k;
    return Math.hypot(truth.vx[i], truth.vy[i]) / KT;
  };
  const inWin = (r) => r.t_s >= t0 && r.t_s <= T1 + t0;
  const readingDots = speedReadings.filter(inWin).map((r) => [r.t_s, r.speed_kt, READING, 4]);
  const addReading = () => {
    // the first at the window's start, later ones at its end; the speed starts at the true one
    const t = speedReadings.some(inWin) ? T1 + t0 : t0, a = actualAt(t);
    setSpeedReadings([...speedReadings, { t_s: Math.round(t), speed_kt: Number.isFinite(a) ? Number(a.toFixed(1)) : 10, pct: 5 }]);
  };
  const truthLine = (vals) => (showTruth && vals ? [{ values: vals, colour: TRUTH, width: 1.2 }] : []);
  const legLabel = d.K === 1 ? "" : (j) => ` leg ${j + 1}`;
  const reset = () => setSol({ ...model.best, v: Float64Array.from(model.best.v) });
  const verdict = sc.p > 0.5 ? "as likely as the best" : sc.p > 0.1 ? "plausible" : sc.p > 0.01 ? "unlikely" : "very unlikely";
  const vColour = sc.p > 0.1 ? "#2ca02c" : sc.p > 0.01 ? "#ff9800" : "#d62728";

  // the analyst's track on the plot, drawn through a portal so a drag redraws only this component
  let overlay = null;
  if (plot && plot.layer) {
    const NMm = 1852;
    const X = (k) => plot.sx((track.x[k] + plot.origin[0]) / NMm), Y = (k) => plot.sy((track.y[k] + plot.origin[1]) / NMm);
    const step = Math.max(1, Math.floor(track.x.length / 400));
    let dPath = "";
    for (let k = 0; k < track.x.length; k += step) dPath += `${k ? "L" : "M"}${Math.max(-1e5, Math.min(1e5, X(k))).toFixed(1)},${Math.max(-1e5, Math.min(1e5, Y(k))).toFixed(1)}`;
    const last = track.x.length - 1;
    overlay = createPortal(
      <g data-testid="fan-track">
        <path d={dPath} fill="none" stroke={ANALYST} strokeWidth={2.5} pointerEvents="none" />
        <circle cx={X(last)} cy={Y(last)} r={5} fill={ANALYST} stroke="#fff" pointerEvents="none" />
        <path d={dPath} fill="none" stroke="transparent" strokeWidth={14} style={{ cursor: "grab" }} data-testid="fan-track-handle"
          onPointerDown={onPlotDown} onPointerMove={onPlotMove} onPointerUp={onPlotUp}>
          <title>Your solution: drag it toward or away from ownship</title>
        </path>
      </g>,
      plot.layer
    );
  }

  return (
    <>
    {overlay}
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
            <option value="found">{foundStatus === "running" ? "found from bearings (searching; one leg meanwhile)" : foundStatus === "error" ? "found from bearings (failed: one leg)" : `found from bearings: ${foundSpans ? foundSpans.length : 0} turn${foundSpans && foundSpans.length === 1 ? "" : "s"}`}</option>
            {doubtful > 0 && <option value="firm">{`found, without the ${doubtful} that cannot be told`}</option>}
            <option value="one">one leg (whole window)</option>
            <option value="truth" disabled={!turns.length}>at the true manoeuvres (told)</option>
            <option value="splitter" disabled={!splitterSpans || !splitterSpans.length}>the solver's leg splitter</option>
          </select>
        </label>
        <label title="How the target is taken to move between its turns when the bands are drawn. Legs and turns: straight legs at steady speed, as the simulator's targets move. Real ship (drifts): course and speed also drift slowly, by the amount measured on AIS tracks, so the bands are wider; only for the legs found from the bearings. Real ship (AIS model): the bands are what a network trained on real ship tracks states from the bearings alone; a development result.">Target motion{" "}
          <select value={motion} onChange={(e) => setMotion(e.target.value)} data-testid="fan-motion">
            <option value="legs">legs and turns</option>
            <option value="real" disabled={!drawn && motion !== "real"}>real ship (drifts)</option>
            <option value="model">real ship (AIS model, development)</option>
          </select>
          {motion === "model" && !fromModel && <span data-testid="fan-model-status" style={{ marginLeft: 6, opacity: 0.8 }}>{statedStatus === "error" ? `not available: ${statedMessage || "the model failed"}; the classical bands are shown` : `${statedMessage || "running the model"}… (a 29 MB download the first time)`}</span>}
        </label>
        <label title="When you drag the range, course and speed move to their most likely values at that range"><input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} data-testid="fan-follow" /> course & speed follow range</label>
        <label title="Kilometres on a log axis, or per cent from the best solution (automatic: per cent when the bands are too thin to see in kilometres)">Range axis{" "}
          <select value={rangeView} onChange={(e) => setRangeView(e.target.value)} data-testid="fan-range-view">
            <option value="auto">auto ({rel ? "% from best" : "km"})</option>
            <option value="abs">km (log)</option>
            <option value="rel">% from best</option>
          </select>
        </label>
        <label><input type="checkbox" checked={showTruth} onChange={(e) => setShowTruth(e.target.checked)} /> truth (red, here and on the plot)</label>
      </div>
      <div style={{ marginBottom: "0.2rem" }} data-testid="fan-turns" title="Orange: when each turn may have happened. Dashed, with a question mark: the bearings cannot tell this turn from no turn.">
        <b style={{ color: FOUND }}>Turns</b>{" "}
        {foundStatus === "running" ? `${foundStage || "turn search: starting"}…` : foundStatus === "error" ? "the search failed" : foundSpans && foundSpans.length ? foundSpans.map((k, i) => {
          const [a, b] = turnTimes(k).map((t) => Math.round(t / 60));
          return <span key={i}>{i ? ", " : ""}{a === b ? `${a}′` : `${a}′–${b}′`}{k.doubtful ? <b> cannot tell</b> : null}</span>;
        }) : "none found"}
        {foundStatus === "done" && foundMessage && /without the learned model|too short/.test(foundMessage) ? ` (${foundMessage})` : ""}
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.2rem 0.9rem", alignItems: "baseline", marginBottom: "0.2rem" }} data-testid="fan-speeds" title="A speed for the target from outside the bearings, such as an acoustic analysis. Each reading says what the speed was at one time and how good it is; add another when the target speeds up or slows down. The turn search and the bands use them as further measurements. A reading that is wrong but stated as good makes the answer worse.">
        <b>Target speed</b>
        {speedReadings.length === 0 && <span style={{ opacity: 0.75 }}>none given (bearings only)</span>}
        {speedReadings.map((r, i) => (
          <ReadingRow key={i} index={i} r={r} actual={actualAt(r.t_s)} inWindow={inWin(r)}
            onChange={(n) => setSpeedReadings(speedReadings.map((x, j) => (j === i ? n : x)))}
            onRemove={() => setSpeedReadings(speedReadings.filter((_, j) => j !== i))} />
        ))}
        <button className="button button--sm button--secondary" style={{ padding: "0 0.5rem" }} onClick={addReading} data-testid="fan-reading-add">Add a speed reading</button>
      </div>
      <div style={{ display: "flex", gap: "0.3rem", flex: 1, minHeight: 280 }}>
        <Strip testid="fan-residuals" title="Bearing error" unit="σ (grey: best)" times={absT} t0={t0} t1={T1 + t0} dots={resDots} domain={[-6, 6]} refLines={[-2, 2]} marks={marks} found={foundMarks} />
        <Strip testid="fan-range" title={rel ? "Range ÷ best" : "Range"} unit={rel ? "% from best" : "km, log"} times={absT} t0={t0} t1={T1 + t0} log={!rel} domain={rDom} refLines={rel ? [0] : []} marks={marks} found={foundMarks} onDrag={onRange}
          bands={[{ lo: col(0), hi: col(4), opacity: 0.18 }, { lo: col(1), hi: col(3), opacity: 0.35 }]}
          lines={[{ values: rBv, colour: BEST, width: 1, dash: "4 3" }, ...truthLine(rTv), { values: rAv, colour: ANALYST, width: 2.5 }]} />
        <Strip testid="fan-course" title="Course" unit="° | your range" times={absT} t0={t0} t1={T1 + t0} domain={cDom} marks={marks} found={foundMarks} onDrag={onKin("course")}
          bands={[{ lo: cBand(0), hi: cBand(4), opacity: 0.18 }, { lo: cBand(1), hi: cBand(3), opacity: 0.35 }]}
          lines={[{ values: cB, colour: BEST, width: 1, dash: "4 3" }, ...truthLine(cT), { values: cA, colour: ANALYST, width: 2.5 }]} />
        <Strip testid="fan-speed" title="Speed" unit="kt | your range" times={absT} t0={t0} t1={T1 + t0} domain={sDom} marks={marks} found={foundMarks} onDrag={onKin("speed")} dots={readingDots}
          bands={[{ lo: sBand(0), hi: sBand(4), opacity: 0.18 }, { lo: sBand(1), hi: sBand(3), opacity: 0.35 }]}
          lines={[{ values: sB, colour: BEST, width: 1, dash: "4 3" }, ...truthLine(sT), { values: sA, colour: ANALYST, width: 2.5 }]} />
      </div>
      <div style={{ opacity: 0.8, marginTop: "0.25rem", lineHeight: 1.3 }}>
        Drag the <b style={{ color: ANALYST }}>purple</b> line sideways in any strip, or drag the purple track on the plot toward or away from ownship: range shifts the whole line; course and speed set the leg you grab. Everything redraws as you drag. Bands: dark 50%, light 90%; green dashed: the best solution.
        Course and speed bands are given <i>your</i> range at {Math.round(refT / 60)}′, because the three trade against each other. The joint score compares your whole solution with the best, as a χ² tail on its {sc.dof} numbers.
        <br />
        <b>Where the bands come from:</b> {searched && searched.stated ? <>a network trained on real ship tracks (spec 054's AIS model, trained on with bearings lost in ownship's turns). It reads the bearings and ownship's track alone, not the legs chosen above and not any speed readings, and states at each moment a spread of range and of velocity; the band's middle is its own estimate, which can differ from the best fit shown. It states no link between range and velocity, so the course and speed bands do not move when you drag the range. <b>A development result:</b> on 126 real ship tracks already used in this project the 90% range band held the truth 89% of the time with bearings lost in ownship's turns and 91% with every bearing; one training run, not checked on fresh data. On simulated targets the turn search is about 12% more accurate: for those, use legs and turns.</> : searched ? <>{foundDraws.length} tracks drawn from the turn search in this page: its histories by how well each fits, and the spread within each. They include doubt about when the target turned and whether it did. On simulated periods that did not choose the settings the 90% range band held the truth 89% of the time on turning targets and 91% on steady ones, 87% with wild, correlated and biased bearings; the course band is a little narrow (87% on turning targets). On real ship tracks the range band held only 63 to 72% and the course band about 55%. {motion === "real" ? <><b>Real-ship motion is on:</b> each track also drifts in course and speed between its turns, by three times the drift measured on AIS tracks (the strength was chosen on 120 real periods). On 132 real periods that did not choose it the range band held 82%, course 82% and speed 86%: closer, still short of 90%. On simulated targets it makes the bands 2 to 5% wider.</> : <>For a real ship, set Target motion to “real ship”: the range band then held 82% on real periods that did not choose its setting; or try “real ship (AIS model)”, a trained network's own bands (development).</>}</> : <>a classical profile on the legs chosen, taking their times as known: constant velocity per leg, the stated bearing σ, flat in log range ({F.R_MIN / 1000}–{F.R_MAX / 1000} km), a weak speed prior (each velocity component sd {F.SV} m/s). When the target turns these are too narrow: on simulated periods the 90% range band held the truth about 70–75% of the time. Choose the legs found from the bearings for fairer bands.</>}{" "}
        {speedReadings.some(inWin) ? <><b>Speed readings</b> (black dots on the speed strip) are used as further measurements by the turn search, the bands and the legs fit. On 1,000 fresh simulated periods one speed good to 5% cut the typical range error on turning targets from 6.0% to 3.4%, though about one period in seven got twice as bad; a speed that is wrong but stated as good makes things worse, and on real ship tracks no gain was seen. With no ownship turn in the window two different ranges can fit the same speed. </> : null}The joint score and the green line are always the legs fit's. {searched && searched.stated ? <>Not ctl's output.</> : <>Not ctl's output and not the AIS model's spread; checked on simulated tracks only.</>} <b>Turns</b> (orange): when each may have happened; dashed with a “?”, the bearings cannot tell it from no turn. On fresh simulated periods with otherwise clean bearings about 97% of the undashed turns were real and 68% of the dashed ones; with wild, correlated and biased bearings the undashed ones were real only 61% of the time. Wrong legs, a wrong σ or real ship wander make the bands confidently wrong. Built in {fmt(model.ms, 0)} ms.
      </div>
    </div>
    </>
  );
}
