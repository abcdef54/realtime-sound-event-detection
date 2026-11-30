// Small SVG chart components for the 2026-11-30 report (no chart library).
// Marks follow the dataviz rules: thin bars with rounded data ends, 2px lines, hairline grid,
// a legend for 2+ series, text in text inks, hover titles, and a table view under every figure.
import { useEffect, useRef, useState } from "react";

export const C = {
  s1: "#257de0", s2: "#f47230", ink: "#242925", muted: "#525d55", grid: "#e4e8e4", axis: "#c2c8c2",
  surface: "#fafbf9", critical: "#dc3c3d", good: "#0aac23", tint: "#edf5ee", accent: "#365a45",
};

export const pct = (v, d = 1) => v == null ? "–" : (v * 100).toLocaleString("vi-VN", { maximumFractionDigits: d, minimumFractionDigits: d }) + "%";
export const num = (v, d = 1) => v == null ? "–" : Number(v).toLocaleString("vi-VN", { maximumFractionDigits: d, minimumFractionDigits: 0 });

export function Figure({ n, title, children, caption, table }) {
  return (
    <figure className="wr-figure">
      {title && <div className="wr-figure-title">{title}</div>}
      {children}
      <figcaption><strong>Hình {n}.</strong> {caption}</figcaption>
      {table && (
        <details className="wr-table-view">
          <summary>Xem bảng số liệu</summary>
          <Table {...table} />
        </details>
      )}
    </figure>
  );
}

export function Table({ head, rows, highlight, text }) {
  return (
    <div className={"scroll" + (text ? " wr-text-table" : "")} tabIndex={0}>
      <table>
        <thead><tr>{head.map(h => <th key={h} scope="col">{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => (
          <tr key={i} className={highlight?.(r, i) ? "continued" : undefined}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>
        ))}</tbody>
      </table>
    </div>
  );
}

export function Legend({ series }) {
  return (
    <div className="wr-legend">{series.map(s => (
      <span key={s.name}><i style={{ background: s.color }} />{s.name}</span>
    ))}</div>
  );
}

// Horizontal grouped bars. rows: [{label, values: [v per series]}]; series: [{name, color}].
export function HBars({ rows, series, max, format = v => num(v), refLine, width = 720, band = 34 }) {
  const left = 168, right = 70, top = 8;
  const plotW = width - left - right;
  const barH = Math.min(14, (band - 10) / series.length);
  const height = top + rows.length * band + 26;
  const x = v => left + (Math.min(v, max) / max) * plotW;
  const ticks = niceTicks(max);
  return (
    <>
      {series.length > 1 && <Legend series={series} />}
      <svg viewBox={`0 0 ${width} ${height}`} className="wr-svg" role="img">
        {ticks.map(t => (
          <g key={t}>
            <line x1={x(t)} x2={x(t)} y1={top} y2={height - 22} stroke={C.grid} />
            <text x={x(t)} y={height - 8} textAnchor="middle" className="wr-tick">{format(t)}</text>
          </g>
        ))}
        {rows.map((r, i) => {
          const y0 = top + i * band + (band - barH * series.length - 2 * (series.length - 1)) / 2;
          return (
            <g key={r.label}>
              <text x={left - 10} y={top + i * band + band / 2 + 4} textAnchor="end" className="wr-label">{r.label}</text>
              {r.values.map((v, j) => v == null ? null : (
                <g key={j}>
                  <path d={barPath(left, y0 + j * (barH + 2), x(v) - left, barH)} fill={series[j].color}>
                    <title>{`${r.label} · ${series[j].name}: ${format(v)}`}</title>
                  </path>
                  <text x={x(v) + 6} y={y0 + j * (barH + 2) + barH - 2} className="wr-value">
                    {v > max ? "› " : ""}{format(v)}
                  </text>
                </g>
              ))}
            </g>
          );
        })}
        <line x1={left} x2={left} y1={top} y2={height - 22} stroke={C.axis} />
        {refLine && (
          <g>
            <line x1={x(refLine.value)} x2={x(refLine.value)} y1={top - 4} y2={height - 22} stroke={C.ink} strokeWidth="1.5" />
            <text x={x(refLine.value) + 5} y={top + 8} className="wr-ref">{refLine.label}</text>
          </g>
        )}
      </svg>
    </>
  );
}

// Columns for a short ordered sequence (e.g. development stages). values in [0, max].
export function Columns({ items, max, format = v => num(v), height = 210, width = 720, color = C.s1, highlight }) {
  const left = 40, right = 10, top = 20, bottom = 62;
  const plotW = width - left - right, plotH = height - top - bottom;
  const band = plotW / items.length, barW = Math.min(24, band * 0.5);
  const y = v => top + plotH - (Math.min(v, max) / max) * plotH;
  const ticks = niceTicks(max, 4);
  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="wr-svg" role="img">
      {ticks.map(t => (
        <g key={t}>
          <line x1={left} x2={width - right} y1={y(t)} y2={y(t)} stroke={C.grid} />
          <text x={left - 6} y={y(t) + 4} textAnchor="end" className="wr-tick">{format(t)}</text>
        </g>
      ))}
      {items.map((it, i) => {
        const cx = left + band * i + band / 2;
        const h = y(0) - y(it.value);
        return (
          <g key={it.label}>
            <path d={colPath(cx - barW / 2, y(it.value), barW, h)} fill={highlight?.(it, i) ? C.accent : color}>
              <title>{`${it.label}: ${format(it.value)}`}</title>
            </path>
            <text x={cx} y={y(it.value) - 6} textAnchor="middle" className="wr-value">{format(it.value)}</text>
            {wrap(it.label, 14).map((line, k) => (
              <text key={k} x={cx} y={height - bottom + 16 + k * 13} textAnchor="middle" className="wr-tick">{line}</text>
            ))}
          </g>
        );
      })}
      <line x1={left} x2={width - right} y1={y(0)} y2={y(0)} stroke={C.axis} />
    </svg>
  );
}

// One whole split into parts (tall segmented bar, 28px), legend below.
export function Segments({ parts, total, unit = "ms", width = 720 }) {
  const gap = 2;
  let x = 0;
  const scale = width / total;
  return (
    <>
      <svg viewBox={`0 0 ${width} 28`} className="wr-svg" role="img">
        {parts.map(p => {
          const w = Math.max(0, p.value * scale - gap);
          const el = (
            <g key={p.label}>
              <rect x={x} y={0} width={w} height={28} rx={4} fill={p.color}>
                <title>{`${p.label}: ${num(p.value)} ${unit}`}</title>
              </rect>
              {w > 70 && <text x={x + 8} y={18} className="wr-inbar" fill={p.dark ? "#0b0b0b" : "#fff"}>{num(p.value, 0)} {unit}</text>}
            </g>
          );
          x += p.value * scale;
          return el;
        })}
      </svg>
      <Legend series={parts.map(p => ({ name: `${p.label} · ${num(p.value)} ${unit}`, color: p.color }))} />
    </>
  );
}

export function StatTiles({ tiles }) {
  return (
    <div className="wr-tiles">{tiles.map(t => (
      <div key={t.label} className="wr-tile">
        <div className="wr-tile-label">{t.label}</div>
        <div className="wr-tile-value">{t.value}</div>
        {t.note && <div className="wr-tile-note">{t.note}</div>}
      </div>
    ))}</div>
  );
}

// ------------------------------------------------------------------------------------------ examples
const logit = p => Math.log(Math.max(p, 1e-4) / Math.max(1 - p, 1e-4));
const PROB_TICKS = [0.001, 0.01, 0.1, 0.5, 0.9, 0.99, 0.999];

export function ExamplePlayer({ ex, hazards, names, thresholds, audioUrl, imageUrl }) {
  const audio = useRef(null);
  const [t, setT] = useState(0);
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    let raf;
    const tick = () => { if (audio.current) setT(audio.current.currentTime); raf = requestAnimationFrame(tick); };
    if (playing) raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing]);

  const win = ex.board ?? [];
  const firedAny = win.map(w => w.fired.some(Boolean));
  // the hazard shown: the true hazard, else the one that fired, else the highest-scoring one
  let h = ex.hazard ? hazards.indexOf(ex.hazard) : -1;
  if (h < 0) {
    const firing = hazards.map((_, i) => win.some(w => w.fired[i]));
    h = firing.indexOf(true);
    if (h < 0) {
      const peak = hazards.map((_, i) => Math.max(...win.map(w => logit(w.scores[i]) - logit(thresholds[hazards[i]][0]))));
      h = peak.indexOf(Math.max(...peak));
    }
  }
  const key = hazards[h];
  const thr = thresholds[key][0];
  const others = hazards.filter((k, i) => k !== key && win.some(w => w.fired[i]));
  const W = 720, left = 46, right = 12, plotW = W - left - right;
  const tx = s => left + (s / ex.duration) * plotW;
  const H = 150, top = 10, plotH = 110;
  const lo = logit(0.0005), hi = logit(0.9995);
  const y = p => top + plotH - ((Math.min(hi, Math.max(lo, logit(p))) - lo) / (hi - lo)) * plotH;
  const shown = win.filter(w => w.t + 2 >= 0 && w.t + 2 <= ex.duration + 1e-6);
  const onsets = win.filter(w => w.onset && w.t + 2 >= 0 && w.t + 2 <= ex.duration + 1e-6);

  return (
    <div className="wr-example">
      <div className="wr-spec" style={{ marginLeft: left, marginRight: right }}>
        <img src={imageUrl} alt={`Phổ mel của đoạn ${ex.title}`} />
        {ex.event && <div className="wr-event" style={{ left: `${(ex.event[0] / ex.duration) * 100}%`, width: `${((ex.event[1] - ex.event[0]) / ex.duration) * 100}%` }}><span>sự kiện</span></div>}
        <div className="wr-playhead" style={{ left: `${(t / ex.duration) * 100}%` }} />
      </div>
      <svg viewBox={`0 0 ${W} ${H}`} className="wr-svg" role="img" aria-label={`Điểm ${names[key]} theo thời gian`}>
        {PROB_TICKS.map(p => (
          <g key={p}>
            <line x1={left} x2={W - right} y1={y(p)} y2={y(p)} stroke={C.grid} />
            <text x={left - 5} y={y(p) + 3} textAnchor="end" className="wr-tick">{p}</text>
          </g>
        ))}
        <line x1={left} x2={W - right} y1={y(thr)} y2={y(thr)} stroke={C.ink} strokeWidth="1.5" />
        <text x={left + 6} y={y(thr) - 4} className="wr-ref">ngưỡng {names[key]}</text>
        {shown.length > 1 && <polyline fill="none" stroke={C.s1} strokeWidth="2" strokeLinejoin="round"
          points={shown.map(w => `${tx(w.t + 2)},${y(w.scores[h])}`).join(" ")} />}
        {shown.map((w, i) => {
          const fired = w.fired[h];
          return (
            <g key={i}>
              <circle cx={tx(w.t + 2)} cy={y(w.scores[h])} r={fired ? 5 : 3.5} fill={fired ? C.critical : C.s1} stroke={C.surface} strokeWidth="2">
                <title>{`cửa sổ ${num(Math.max(0, w.t), 0)}–${num(w.t + 2, 0)} s · ${names[key]}: ${w.scores[h].toFixed(4)}${fired ? " · vượt ngưỡng" : ""}`}</title>
              </circle>
            </g>
          );
        })}
        {onsets.map((w, i) => (
          <g key={"o" + i}>
            <line x1={tx(w.t + 2)} x2={tx(w.t + 2)} y1={top} y2={top + plotH} stroke={C.critical} strokeWidth="2" />
            <text x={tx(w.t + 2) + (tx(w.t + 2) > W - 110 ? -4 : 4)} y={top + 10} className="wr-alert"
              textAnchor={tx(w.t + 2) > W - 110 ? "end" : "start"}>⚠ cảnh báo</text>
          </g>
        ))}
        <line x1={tx(t)} x2={tx(t)} y1={top} y2={top + plotH} stroke={C.muted} />
        {[0, 2, 4, 6, 8, 10, 12, 14].filter(s => s <= ex.duration).map(s => (
          <text key={s} x={tx(s)} y={H - 8} textAnchor="middle" className="wr-tick">{s} s</text>
        ))}
      </svg>
      <div className="wr-example-controls">
        <audio ref={audio} src={audioUrl} preload="none" controls
          onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onEnded={() => setPlaying(false)} />
        <div className="wr-example-meta">
          Đường xanh: điểm <strong>{names[key]}</strong> của Strix 2 trên ESP32 tại cuối mỗi cửa sổ 2 giây;
          chấm đỏ: cửa sổ quyết định là có nguy hiểm.
          {others.length > 0 && <> Loại khác cũng vượt ngưỡng: {others.map(k => names[k]).join(", ")}.</>}
          {firedAny.some(Boolean) ? "" : " Không có cửa sổ nào vượt ngưỡng."}
        </div>
      </div>
    </div>
  );
}

// --------------------------------------------------------------------------------------------- utils
function niceTicks(max, n = 5) {
  const raw = max / n;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw);
  const out = [];
  for (let v = 0; v <= max + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
}

function barPath(x, y, w, h) { // rounded data end on the right, square at the baseline
  const r = Math.min(4, w / 2, h / 2);
  if (w <= 0) return "";
  return `M${x},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h - r} Q${x + w},${y + h} ${x + w - r},${y + h} H${x} Z`;
}

function colPath(x, y, w, h) { // rounded data end on top
  const r = Math.min(4, w / 2, h / 2);
  if (h <= 0) return "";
  return `M${x},${y + h} V${y + r} Q${x},${y} ${x + r},${y} H${x + w - r} Q${x + w},${y} ${x + w},${y + r} V${y + h} Z`;
}

function wrap(text, n) {
  const words = text.split(" ");
  const lines = [""];
  for (const w of words) {
    if ((lines.at(-1) + " " + w).trim().length > n && lines.at(-1)) lines.push(w);
    else lines[lines.length - 1] = (lines.at(-1) + " " + w).trim();
  }
  return lines.slice(0, 3);
}

// Step-by-step trace of the decision rules on one real example (board scores), window by window.
export function RuleTrace({ ex, hazard, names, thr, rule, weights = [1, 0.7, 0.49], focus }) {
  const h = ex.hazards.indexOf(hazard);
  const [t, u] = thr;
  const [k, n] = rule;
  const rows = [];
  let v1 = 0, v2 = 0, prevP = false, have = false;
  const above = [];
  ex.board.forEach((w, j) => {
    const s = w.scores[h];
    above.push(s >= t);
    const count = above.slice(-n).filter(Boolean).length;
    const primary = count >= k;
    const acc = weights[0] * s + weights[1] * v1 + weights[2] * v2;
    const eligible = !primary && have && !prevP;
    const fallback = eligible && acc >= u;
    rows.push({ j, t: w.t, s, above: s >= t, count, primary, acc, eligible, fallback });
    if (primary) { v1 = 0; v2 = 0; } else { v2 = v1; v1 = s; }
    prevP = primary; have = true;
  });
  const fmt = x => x.toLocaleString("vi-VN", { maximumFractionDigits: 3, minimumFractionDigits: 3 });
  return (
    <div className="scroll wr-trace" tabIndex={0}>
      <table>
        <thead><tr><th scope="row">Cửa sổ (giây)</th>{rows.map(r => <th key={r.j}>{Math.max(0, r.t)}–{r.t + 2}</th>)}</tr></thead>
        <tbody>
          <tr><th scope="row">Điểm {names[hazard]}</th>{rows.map(r => (
            <td key={r.j}><span className="wr-trace-bar"><i style={{ width: `${Math.max(2, r.s * 100)}%` }} /></span>{fmt(r.s)}</td>))}</tr>
          <tr><th scope="row">Vượt ngưỡng {fmt(t)}?</th>{rows.map(r => <td key={r.j} className={r.above ? "wr-yes" : "wr-no"}>{r.above ? "có" : "không"}</td>)}</tr>
          {focus === "kofn" && <tr><th scope="row">Số lần vượt trong {n} cửa sổ gần nhất (cần {k})</th>{rows.map(r =>
            <td key={r.j} className={r.primary ? "wr-yes" : undefined}>{r.count}/{n}</td>)}</tr>}
          {focus === "accum" && <tr><th scope="row">Tổng tích lũy (ngưỡng {fmt(u)})</th>{rows.map(r =>
            <td key={r.j} className={r.fallback ? "wr-yes" : undefined}>{r.eligible ? fmt(r.acc) : "–"}</td>)}</tr>}
          <tr><th scope="row">Quyết định</th>{rows.map((r, i) => {
            const fired = r.primary || r.fallback;
            const before = i > 0 && (rows[i - 1].primary || rows[i - 1].fallback);
            return (
              <td key={r.j} className={fired ? (before ? "wr-on-cell" : "wr-alert-cell") : undefined}>
                {fired ? (before ? "đang báo" : "⚠ cảnh báo") : "–"}
                {r.fallback && <small className="wr-trace-why">nhờ tích lũy</small>}
              </td>);
          })}</tr>
        </tbody>
      </table>
    </div>
  );
}
