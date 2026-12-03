// Listening example of the 02/12 report: the same view as the review app (tools/real_life_review/app.js, renderPlot):
// log-mel image with the user's labels, one lane per hazard (pink = score above its threshold, red = window decided
// "hazard"), the score of one hazard on a logit axis with its threshold, red lines at alert onsets, a playhead, and the
// silent video following the audio. Scores and decisions come from the full-stream run of the whole recording.
import { useEffect, useLayoutEffect, useRef, useState } from "react";

const C = { s1: "#257de0", ink: "#242925", muted: "#525d55", grid: "#e4e8e4", axis: "#c2c8c2", surface: "#fafbf9",
  critical: "#dc3c3d", pink: "#f4b9b9", lane: "#f3f5f2", laneCur: "#e6eefa" };
const PROB_TICKS = [0.001, 0.01, 0.1, 0.5, 0.9, 0.99, 0.999, 0.9999];
const L = 150, R = 14, SPEC_H = 150, ROW_H = 18, CH_H = 160, CH_TOP = 12, CH_PLOT = 118;
const logit = p => Math.log(Math.max(p, 1e-6) / Math.max(1 - p, 1e-6));
const sec = s => `${s.toFixed(1).replace(".", ",")} s`;
// scores of a window for a threshold set (Strix 3.2: the merged explosion score depends on the site's calibration)
const sc = (w, set) => (Array.isArray(w.s) ? w.s : w.s[set]);
const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

// Same rule as scripts/real_life_event_eval.py: earliest class-aware / class-agnostic detection of the event.
export function outcome(ex, hazards, set, swap, bothHigh) {
  const onsets = ex.windows.filter(w => w.o[set]).length;
  if (!ex.event) return onsets ? { kind: "false_alarm", text: "Báo nhầm" } : { kind: "quiet", text: "Không cảnh báo" };
  const k = hazards.indexOf(ex.hazard), mate = swap[ex.hazard] ? hazards.indexOf(swap[ex.hazard]) : -1;
  let aware = null, any = null;
  for (const w of ex.windows) {
    if (!(w.t < ex.event.end + 2 && ex.event.start < w.t + 2)) continue;
    const f = w.f[set], d = w.t + 2 - ex.event.start;
    if (f.includes("1") && any === null) any = d;
    const hit = f[k] === "1" || (mate >= 0 && f[mate] === "1" && sc(w, set)[k] >= bothHigh);
    if (hit && aware === null) aware = d;
  }
  if (aware !== null && aware <= 5) return { kind: "hit", text: `Phát hiện đúng loại sau ${sec(aware)}` };
  if (aware !== null && aware <= 10) return { kind: "late", text: `Phát hiện đúng loại, muộn (${sec(aware)})` };
  if (any !== null && any <= 10) return { kind: "other", text: `Có cảnh báo sau ${sec(any)}, nhưng khác loại` };
  return { kind: "miss", text: "Bỏ sót" };
}

export function RealLifePlayer({ ex, hazards, names, thresholds, set, audioUrl, imageUrl, videoUrl }) {
  const box = useRef(null), audio = useRef(null), video = useRef(null);
  const [width, setWidth] = useState(720);
  const [t, setT] = useState(0);
  const [hz, setHz] = useState(ex.hazard);
  const [tip, setTip] = useState(null);
  useLayoutEffect(() => {
    const el = box.current;
    const ro = new ResizeObserver(() => setWidth(Math.max(420, el.clientWidth)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  useEffect(() => {  // playhead + video follow the audio (the audio is the clock, as in the app)
    const a = audio.current;
    let raf = 0;
    const sync = (force = false) => {
      setT(a.currentTime);
      const v = video.current;
      if (!v || v.readyState < 1 || v.seeking) return;
      if (force || Math.abs(v.currentTime - a.currentTime) > 0.25) v.currentTime = Math.min(a.currentTime, (v.duration || 1e9) - 0.02);
      if (!a.paused && v.paused) v.play().catch(() => {});
      if (a.paused && !v.paused) v.pause();
    };
    const loop = () => { sync(); raf = a.paused ? 0 : requestAnimationFrame(loop); };
    const onPlay = () => { if (!raf) raf = requestAnimationFrame(loop); };
    const onOther = () => sync(true);
    a.addEventListener("play", onPlay);
    for (const e of ["pause", "seeked", "timeupdate", "ended"]) a.addEventListener(e, onOther);
    return () => {
      cancelAnimationFrame(raf);
      a.removeEventListener("play", onPlay);
      for (const e of ["pause", "seeked", "timeupdate", "ended"]) a.removeEventListener(e, onOther);
    };
  }, []);

  const D = ex.duration, PW = width - L - R;
  const x = s => L + (s / D) * PW;
  const thr = k => thresholds[set][k];
  const h = hazards.indexOf(hz);
  const win = ex.windows;
  const end = w => w.t + 2;
  const fired = (w, j) => w.f[set][j] === "1";
  const onsets = win.filter(w => w.o[set]);
  const seek = s => { const a = audio.current; a.currentTime = Math.min(Math.max(0, s), D - 0.05); a.play(); };
  const timeAt = ev => { const r = ev.currentTarget.getBoundingClientRect(); return ((ev.clientX - r.left - L) / PW) * D; };
  const nearest = s => win.reduce((b, w, i) => (end(w) - 1 <= s + 1e-9 && (b < 0 || Math.abs(end(w) - 0.5 - s) < Math.abs(end(win[b]) - 0.5 - s)) ? i : b), -1);
  const hover = (ev, row) => {
    const s = timeAt(ev);
    const i = nearest(s);
    if (s < 0 || s > D || i < 0) return setTip(null);
    const w = win[i], j = row ?? h, k = hazards[j];
    const r = box.current.getBoundingClientRect();
    setTip({ x: ev.clientX - r.left + 12, y: ev.clientY - r.top + 12,
      html: <>cửa sổ {sec(Math.max(0, w.t))}–{sec(end(w))}<br /><b>{names[k]}</b>: {sc(w, set)[j].toFixed(4)} (ngưỡng {thr(k).toFixed(4)})
        {fired(w, j) ? <><br />→ quyết định: có nguy hiểm</> : sc(w, set)[j] >= thr(k) ? <><br />vượt ngưỡng, chưa đủ luật k trong N</> : null}</> });
  };

  // score chart (logit axis)
  const lo = logit(0.0005), hi = logit(0.99995);
  const y = q => CH_TOP + CH_PLOT - ((Math.min(hi, Math.max(lo, logit(q))) - lo) / (hi - lo)) * CH_PLOT;
  const step = D > 16 ? 4 : 2;
  const lanesH = hazards.length * ROW_H + 4;

  return (
    <div className={"rl-view" + (videoUrl ? "" : " rl-novideo")}>
      <div className="rl-main" ref={box}>
        <div className="rl-spec" style={{ height: SPEC_H }} onClick={ev => seek(timeAt(ev))}>
          <div className="rl-yl" style={{ top: 4, width: L - 10 }}>16 kHz</div>
          <div className="rl-yl" style={{ top: SPEC_H / 2 - 16, width: L - 10 }}>Phổ mel<br />(âm thanh mô hình nghe)</div>
          <div className="rl-yl" style={{ bottom: 2, width: L - 10 }}>0 Hz</div>
          {imageUrl && <img src={imageUrl} alt={`Phổ mel của ví dụ ${names[ex.hazard]}`} style={{ left: L, width: PW }} />}
          {ex.labels.map((l, i) => (
            <div key={i} className={"rl-lab" + (l.hazard === "other" ? " other" : "")} style={{ left: x(l.start), width: Math.max(2, x(l.end) - x(l.start)) }}>
              <span>{names[l.hazard] ?? l.hazard}{l.note ? ` · ${l.note}` : ""}</span>
            </div>))}
          <div className="rl-playhead" style={{ left: x(Math.min(t, D)) - 1 }} />
        </div>
        <svg width={width} height={lanesH} viewBox={`0 0 ${width} ${lanesH}`} className="rl-svg"
          onMouseMove={ev => hover(ev, Math.min(hazards.length - 1, Math.max(0, Math.floor((ev.clientY - ev.currentTarget.getBoundingClientRect().top - 2) / ROW_H))))}
          onMouseLeave={() => setTip(null)}
          onClick={ev => { const s = timeAt(ev); if (s >= 0 && s <= D) seek(s); }}>
          {hazards.map((k, j) => {
            const y0 = 2 + j * ROW_H;
            return (
              <g key={k}>
                <text x={L - 8} y={y0 + 13} textAnchor="end" className={"rl-lane-label" + (k === hz ? " cur" : "")}
                  onClick={ev => { ev.stopPropagation(); setHz(k); }}>{k === hz ? "▸ " : ""}{names[k].split(" / ")[0]}</text>
                <rect x={L} y={y0 + 2} width={PW} height={ROW_H - 4} rx="3" fill={k === hz ? C.laneCur : C.lane} />
                {win.map((w, i) => {
                  const f = fired(w, j), above = sc(w, set)[j] >= thr(k);
                  if (!f && !above) return null;
                  const x0 = x(Math.max(0, end(w) - 1)), x1 = x(Math.min(D, end(w)));
                  return x1 > x0 ? <rect key={i} x={x0 + 0.5} y={y0 + 3} width={Math.max(1, x1 - x0 - 1)} height={ROW_H - 6} rx="2" fill={f ? C.critical : C.pink} /> : null;
                })}
              </g>);
          })}
          {onsets.map((w, i) => <line key={i} x1={x(end(w))} x2={x(end(w))} y1="0" y2={lanesH} stroke={C.critical} strokeWidth="2" />)}
          <line x1={x(Math.min(t, D))} x2={x(Math.min(t, D))} y1="0" y2={lanesH} stroke={C.ink} strokeWidth="1.5" />
        </svg>
        <svg width={width} height={CH_H} viewBox={`0 0 ${width} ${CH_H}`} className="rl-svg"
          onMouseMove={ev => hover(ev)} onMouseLeave={() => setTip(null)}
          onClick={ev => { const s = timeAt(ev); if (s >= 0 && s <= D) seek(s); }}>
          {PROB_TICKS.map(q => (
            <g key={q}>
              <line x1={L} x2={width - R} y1={y(q)} y2={y(q)} stroke={C.grid} />
              <text x={L - 6} y={y(q) + 3} textAnchor="end" className="rl-tick">{q}</text>
            </g>))}
          {Array.from({ length: Math.floor(D / step) + 1 }, (_, i) => i * step).map(s => (
            <g key={s}>
              <line x1={x(s)} x2={x(s)} y1={CH_TOP} y2={CH_TOP + CH_PLOT} stroke={C.grid} />
              <text x={x(s)} y={CH_H - 12} textAnchor="middle" className="rl-tick">{s} s</text>
            </g>))}
          <text x={L - 46} y={CH_TOP + CH_PLOT / 2} textAnchor="middle" className="rl-tick" transform={`rotate(-90 ${L - 46} ${CH_TOP + CH_PLOT / 2})`}>điểm</text>
          <line x1={L} x2={width - R} y1={y(thr(hz))} y2={y(thr(hz))} stroke={C.ink} strokeWidth="1.5" />
          <text x={width - R - 4} y={y(thr(hz)) + 13} textAnchor="end" className="rl-ref">ngưỡng {names[hz]} ({thr(hz).toFixed(4)})</text>
          {win.length > 1 && <polyline fill="none" stroke={C.s1} strokeWidth="2" strokeLinejoin="round"
            points={win.map(w => `${x(end(w))},${y(sc(w, set)[h])}`).join(" ")} />}
          {win.map((w, i) => {
            const f = fired(w, h);
            return <circle key={i} cx={x(end(w))} cy={y(sc(w, set)[h])} r={f ? 4.5 : 2.6} fill={f ? C.critical : C.s1} stroke={C.surface} strokeWidth={f ? 1.5 : 1} />;
          })}
          {onsets.map((w, i) => {
            const xe = x(end(w)), flip = xe > width - 110, next = onsets[i + 1] ? x(end(onsets[i + 1])) : Infinity;
            return (
              <g key={"o" + i}>
                <line x1={xe} x2={xe} y1={CH_TOP} y2={CH_TOP + CH_PLOT} stroke={C.critical} strokeWidth="2" />
                <text x={xe + (flip ? -4 : 4)} y={CH_TOP + 10} textAnchor={flip ? "end" : "start"} className="rl-alert">{flip || next - xe > 82 ? "⚠ cảnh báo" : "⚠"}</text>
              </g>);
          })}
          <line x1={L} x2={width - R} y1={CH_TOP + CH_PLOT} y2={CH_TOP + CH_PLOT} stroke={C.axis} />
          <line x1={x(Math.min(t, D))} x2={x(Math.min(t, D))} y1={CH_TOP} y2={CH_TOP + CH_PLOT} stroke={C.muted} />
        </svg>
        {tip && <div className="rl-tip" style={{ left: tip.x, top: tip.y }}>{tip.html}</div>}
        <div className="rl-legend">
          <span><i className="box" />nhãn (người nghe đánh dấu)</span>
          <span><i style={{ background: C.pink }} />điểm vượt ngưỡng (chưa đủ luật k trong N)</span>
          <span><i style={{ background: C.critical }} />cửa sổ quyết định là có nguy hiểm</span>
          <span><i className="line" style={{ background: C.critical, width: 3, height: 12, verticalAlign: -1 }} />bắt đầu một cảnh báo</span>
          <span><i className="line" style={{ background: C.s1 }} />điểm {names[hz]} ở cuối mỗi cửa sổ 2 giây</span>
          <span><i className="line" style={{ background: C.ink }} />ngưỡng</span>
        </div>
        <audio ref={audio} src={audioUrl} preload="metadata" controls className="rl-audio" />
      </div>
      {videoUrl && (
        <figure className="rl-video">
          <video ref={video} src={videoUrl} muted playsInline preload="metadata" title="Bấm để phát / dừng"
            onClick={() => { const a = audio.current; a.paused ? a.play() : a.pause(); }} />
          <figcaption>Video không tiếng, chạy theo trình phát âm thanh.</figcaption>
        </figure>
      )}
    </div>
  );
}

export { mmss };
