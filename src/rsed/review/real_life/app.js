// Review app for real-world recordings (served by rsed.review.server). Plain JS, no build step.
// Chart legend: blue score line on a logit axis, black threshold line,
// red dots for windows decided "hazard", red vertical line + "⚠ cảnh báo" at each alert onset.
"use strict";

const NAMES = {
  explosion: "tiếng nổ", glass_break: "kính vỡ", scream: "tiếng hét", alarm: "chuông báo động",
  baby_cry: "trẻ khóc", siren: "còi hú", fireworks: "pháo", dog_bark: "chó sủa", adult_cry: "người lớn đau đớn / khóc / rên",
  other: "âm khác",
};
const SET_NOTE = {
  hospital: "Dùng cho nơi có nhiều tiếng ồn, chẳng hạn như bệnh viện đông người.",
  home: "Dùng cho môi trường yên tĩnh, chẳng hạn như phòng ở ít tiếng ồn.",
};
const C = { s1: "#257de0", ink: "#242925", muted: "#525d55", grid: "#e4e8e4", axis: "#c2c8c2", surface: "#fafbf9",
  critical: "#dc3c3d", pink: "#f4b9b9", lane: "#f3f5f2" };
const PROB_TICKS = [0.001, 0.01, 0.1, 0.5, 0.9, 0.99, 0.999, 0.9999];
const L = 132, R = 14, SPEC_H = 200, ROW_H = 18, CH_H = 172, CH_TOP = 12, CH_PLOT = 128;

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const logit = p => Math.log(Math.max(p, 1e-6) / Math.max(1 - p, 1e-6));
const fmt = s => { const m = Math.floor(s / 60), r = s - m * 60; return `${m}:${r.toFixed(1).padStart(4, "0")}`; };
const fmt0 = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const parseT = str => {
  str = String(str).trim().replace(",", ".");
  if (!str) return null;
  const v = str.includes(":") ? str.split(":").reduce((acc, x) => acc * 60 + Number(x), 0) : Number(str);
  return Number.isFinite(v) ? v : null;
};

const query = new URLSearchParams(location.search);
const S = { recs: [], slug: null, meta: null, models: {}, source: query.get("source"), set: query.get("profile") || "hospital", part: 0,
  hz: null, hzManual: false, labels: null, sel: null, audioCache: new Map(), saveTimer: null };

// ------------------------------------------------------------------------------------------ data access
const M = () => S.models[S.source];
const D = () => M().decisions[S.set];
const SC = () => M().scores_by_set[S.set];  // a source with site parameters (calibrated OR) makes scores depend on the site
const thr = k => M().thresholds[S.set][k][0];
const part = () => S.meta.parts[S.part];
const winEnd = i => M().window_starts[i] + M().window_seconds;

// alert episodes come with the model output (rsed.reallife.run.episodes), the same ones the evaluation scores
function episodes() {
  return M().episodes[S.set].map(e => ({ i0: e.i0, i1: e.i1, tOn: e.t_on, tOff: winEnd(e.i1), span: e.span,
    hazards: e.hazards, hz: new Set(e.hazards), key: `${S.set}@${e.t_on.toFixed(2)}` }));
}
const partOf = t => { const i = S.meta.parts.findIndex(p => t >= p.start && t < p.end); return i >= 0 ? i : t <= 0 ? 0 : S.meta.parts.length - 1; };
const overlaps = (a0, a1, b0, b1) => a0 < b1 && b0 < a1;

// a labelled event of hazard k is detected if a window decided "k" overlaps [start, end + 2 s]
// (2 s for the k-of-N delay), the same tolerance as one extra window of the benchmark's event matching
const asModel = k => (M().hazards.includes(k) ? k : M().label_map?.[k] ?? k);  // classes the model merged into another
function firedDuring(ev, k) {
  const m = M(), d = D(), j = m.hazards.indexOf(asModel(k));
  return m.window_starts.some((s, i) => d.fired[i][j] && overlaps(s, s + m.window_seconds, ev.start, ev.end + 2));
}
function hazardsDuring(ev) { return M().hazards.filter(k => firedDuring(ev, k)); }

// --------------------------------------------------------------------------------------------- labels
function emptyLabels() {
  return { slug: S.slug, title: S.meta.title, youtube: S.meta.youtube, model: M()?.model,
    time_unit: "seconds from the start of the recording", events: [], verdicts: {}, parts: {} };
}
// the pending save is bound to its recording, so switching recordings cannot lose or misplace it
function save() {
  S.labels.updated = new Date().toISOString();
  $("save").textContent = "Đang lưu…";
  S.pending = { slug: S.slug, doc: S.labels };
  updateProgress();
  clearTimeout(S.saveTimer);
  S.saveTimer = setTimeout(flush, 400);
}
async function flush() {
  clearTimeout(S.saveTimer);
  const p = S.pending;
  if (!p) return true;
  S.pending = null;
  try {
    const r = await fetch(`/api/labels/${p.slug}`, { method: "PUT", keepalive: true, headers: { "Content-Type": "application/json" },
      body: JSON.stringify(p.doc) });
    if (!r.ok) throw new Error(r.status);
    $("save").textContent = "Đã lưu " + new Date().toLocaleTimeString("vi-VN");
    return true;
  } catch (e) { $("save").textContent = "⚠ Lỗi lưu (" + e.message + ")"; return false; }
}
window.addEventListener("beforeunload", ev => { if (S.pending) { flush(); ev.preventDefault(); } });

// ------------------------------------------------------------------------------------------ dialogs
// In-page dialog instead of alert / confirm / prompt: the browser can silence those for a page ("do not allow this
// page to prompt you again"), after which confirm and prompt return "cancel" at once. Resolves to the input text
// (or "" without input) on OK, null on cancel / Escape.
function dialog({ title = "", text = "", input = null, inputLabel = "", ok = "OK", cancel = true, danger = false }) {
  const d = $("dlg");
  d.innerHTML = `<form method="dialog">${title ? `<h3>${esc(title)}</h3>` : ""}<p>${esc(text)}</p>`
    + (input !== null ? `<label class="dlg-in">${esc(inputLabel)}<input type="text" id="dlg-input" value="${esc(input)}"></label>` : "")
    // OK first in the markup (Enter in the text box submits with the first button), shown on the right by CSS
    + `<div class="dlg-btns"><button value="ok" type="submit" class="${danger ? "danger-solid" : "primary"}">${esc(ok)}</button>`
    + `${cancel ? `<button value="cancel" type="submit">Hủy</button>` : ""}</div></form>`;
  return new Promise(res => {
    d.onclose = () => res(d.returnValue === "ok" ? (input !== null ? $("dlg-input").value.trim() : "") : null);
    d.returnValue = "";
    d.showModal();
    (input !== null ? $("dlg-input") : d.querySelector("button[value=ok]")).focus();
  });
}

// ------------------------------------------------------------------------------------ recordings list
const recIndex = () => S.recs.findIndex(r => r.slug === S.slug);
function updateProgress() {  // keep the list marks of the open recording up to date
  const r = S.recs[recIndex()];
  if (!r || !S.labels) return;
  r.labelled = true;
  r.parts_done = Object.values(S.labels.parts).filter(v => v.done).length;
  r.events = S.labels.events.length;
  renderRecList();
}
function recMark(r) { return r.parts_done >= r.parts ? "✓ " : r.labelled && (r.events || r.parts_done) ? "◐ " : "○ "; }
function renderRecList() {
  const i = recIndex(), done = S.recs.filter(r => r.parts_done >= r.parts).length;
  $("recording").innerHTML = S.recs.map(r => `<option value="${esc(r.slug)}"${r.slug === S.slug ? " selected" : ""}>${recMark(r)}${esc(r.title.replace(/_/g, " ").slice(0, 60))}</option>`).join("");
  $("rec-pos").textContent = `${i + 1} / ${S.recs.length} · ${done} đã xong`;
  $("rec-pos").title = "✓ đã đánh dấu xong mọi phần · ◐ đang gán nhãn · ○ chưa gán";
  $("prev-rec").disabled = i <= 0;
  $("next-rec").disabled = i < 0 || i >= S.recs.length - 1;
}
async function stepRecording(d) {
  const i = recIndex() + d;
  if (i < 0 || i >= S.recs.length) return;
  await openRecording(S.recs[i].slug);
}
const partState = i => (S.labels.parts[String(i + 1)] ??= { done: false, note: "" });

// ---------------------------------------------------------------------------------------------- audio
const audio = $("audio");
async function loadAudio(i) {
  const p = S.meta.parts[i];
  if (!S.audioCache.has(i)) {
    S.audioCache.set(i, fetch(`/data/${S.slug}/${p.audio}`).then(r => r.blob()).then(b => URL.createObjectURL(b)));
  }
  return S.audioCache.get(i);
}
const now = () => part().start + (audio.currentTime || 0);

// video: silent, on the recording's timeline (rsed real-life video attach); it follows the audio, never the reverse
const video = $("video");
const showVideo = () => localStorage.getItem("rl.showVideo") !== "0";
function setupVideo() {
  const v = S.meta.video, on = !!v && showVideo();
  $("video-col").hidden = !on;
  $("view-body").classList.toggle("novideo", !on);
  if (!on) { video.pause(); video.removeAttribute("src"); video.load(); }
  else if (!video.src.endsWith(`/data/${S.slug}/${v.file}`)) video.src = `/data/${S.slug}/${v.file}`;
  const clip = S.meta.clip;
  $("video-cap").innerHTML = !v ? "" : (clip
    ? `Đoạn ${fmt0(clip.start)}–${fmt0(clip.end)} của video gốc; thời gian trong app tính từ đầu đoạn.`
    : "Video không tiếng, chạy theo trình phát.")
    + (v.alignment_correlation ? ` Khớp với âm thanh mô hình nghe (tương quan ${v.alignment_correlation.toFixed(2)}).` : "");
  $("show-video").checked = on;
  $("show-video").disabled = !v;
  $("show-video").parentElement.title = v ? "Hiện video cùng lúc với phổ và dự đoán (V)" : "Bản ghi này không có video (chỉ có âm thanh)";
}
function syncVideo(force = false) {
  if (!S.geom || $("video-col").hidden || !video.src || video.readyState < 1 || video.seeking) return;
  const t = Math.min(now(), (video.duration || Infinity) - 0.02);
  if (force || Math.abs(video.currentTime - t) > 0.25) video.currentTime = Math.max(0, t);
  if (video.playbackRate !== audio.playbackRate) video.playbackRate = audio.playbackRate;
  if (!audio.paused && video.paused) video.play().catch(() => {});
  if (audio.paused && !video.paused) video.pause();
}
async function seek(t, play) {
  const i = partOf(t);
  if (i !== S.part) await goPart(i);
  audio.currentTime = Math.max(0, t - part().start);
  updatePlayhead();
  if (play) audio.play();
}

// ------------------------------------------------------------------------------------------- rendering
function renderAll() {
  renderParts();
  renderPlot();
  renderLabels();
  renderAlerts();
  renderSummary();
  const ps = partState(S.part);
  $("part-note").value = ps.note;
  $("part-done").checked = ps.done;
}

function renderHeader() {
  $("title").textContent = S.meta.title.replace(/_/g, " ");
  $("kicker").textContent = `${M().model} · âm thanh thực tế`;
  $("links").innerHTML = (S.meta.youtube ? `<a href="${esc(S.meta.youtube)}" target="_blank" rel="noopener">Video YouTube</a> · ` : "")
    + `${fmt0(S.meta.duration)} · ${S.meta.parts.length} phần · mô hình ${esc(M().model)}`;
  renderRecList();
  $("source").innerHTML = Object.keys(S.models).map(s => `<option value="${esc(s)}"${s === S.source ? " selected" : ""}>${esc(S.models[s].model)}${S.models[s].source === "board" ? " · chạy trên ESP32-S3" : ""}</option>`).join("");
  const sites = Object.keys(M().decisions);
  if (!sites.includes(S.set)) S.set = sites[0];
  $("set").replaceChildren(...sites.map(site => new Option(
    ({home: "Yên tĩnh", hospital: "Bệnh viện"})[site] || site, site)));
  $("all-results").href = "events.html?" + new URLSearchParams({source:"model_" + S.source + ".json", profile:S.set}) + "#" + encodeURIComponent(S.slug);
  $("set").value = S.set;
  $("setnote").textContent = SET_NOTE[S.set] || S.set;
  $("l-hazard").replaceChildren(...[...M().hazards, "other"].map(k => new Option(NAMES[k] || k, k)));
}

function renderParts() {
  const eps = episodes();
  $("parts").innerHTML = S.meta.parts.map((p, i) => {
    const n = eps.filter(e => partOf(e.tOn) === i).length;
    const nl = S.labels.events.filter(e => partOf(e.start) === i).length;
    const done = partState(i).done;
    return `<button data-part="${i}" class="${i === S.part ? "cur" : ""}">${done ? "✓ " : ""}Phần ${i + 1}
      <small>${fmt0(p.start)}–${fmt0(p.end)} · ⚠ ${n} · nhãn ${nl}</small></button>`;
  }).join("");
}

function autoHazard() {
  const m = M(), d = D(), p = part();
  const idx = m.window_starts.map((_, i) => i).filter(i => winEnd(i) >= p.start && winEnd(i) <= p.end + 1);
  const counts = m.hazards.map((_, j) => idx.filter(i => d.fired[i][j]).length);
  const best = Math.max(...counts);
  if (best > 0) return m.hazards[counts.indexOf(best)];
  const margin = m.hazards.map((k, j) => Math.max(...idx.map(i => logit(SC()[i][j]) - logit(thr(k)))));
  return m.hazards[margin.indexOf(Math.max(...margin))];
}

function renderPlot() {
  const m = M(), d = D(), p = part(), a = p.start, b = p.end;
  const width = Math.max(600, $("plot").clientWidth), PW = width - L - R;
  const x = t => L + ((t - a) / (b - a)) * PW;
  if (!S.hzManual || !S.hz) S.hz = autoHazard();
  const h = m.hazards.indexOf(S.hz);
  const idx = m.window_starts.map((_, i) => i).filter(i => winEnd(i) >= a - 1 && winEnd(i) <= b + 1);
  const eps = episodes().filter(e => e.tOn >= a && e.tOn <= b);
  $("part-title").textContent = `Phần ${S.part + 1} / ${S.meta.parts.length} · ${fmt0(a)}–${fmt0(b)}`;

  // spectrogram + labels + selection
  const labs = S.labels.events.filter(e => overlaps(e.start, e.end, a, b)).map(e => {
    const l = x(Math.max(a, e.start)), r = x(Math.min(b, e.end));
    return `<div class="lab ${e.hazard === "other" ? "other" : ""}" style="left:${l}px;width:${Math.max(2, r - l)}px"><span>${esc(NAMES[e.hazard] || e.hazard)}${e.note ? " · " + esc(e.note) : ""}</span></div>`;
  }).join("");
  const sel = S.sel && overlaps(S.sel[0], S.sel[1], a, b)
    ? `<div class="sel" style="left:${x(Math.max(a, S.sel[0]))}px;width:${x(Math.min(b, S.sel[1])) - x(Math.max(a, S.sel[0]))}px"></div>` : "";
  const spec = `<div class="spec" id="spec" style="height:${SPEC_H}px">
      <div class="yl" style="top:4px;width:${L - 10}px">16 kHz</div>
      <div class="yl" style="top:${SPEC_H / 2 - 16}px;width:${L - 10}px">Phổ mel<br>(âm thanh mô hình nghe)</div>
      <div class="yl" style="bottom:2px;width:${L - 10}px">0 Hz</div>
      <img src="/data/${S.slug}/${p.image}" style="left:${L}px;width:${PW}px" alt="Phổ mel phần ${S.part + 1}">
      ${labs}${sel}<div class="playhead ph" style="height:${SPEC_H}px"></div></div>`;

  // lanes: one row per hazard, each window drawn on its newest second [end - 1, end]
  const lanesH = m.hazards.length * ROW_H + 4;
  let lanes = `<svg id="lanes" width="${width}" height="${lanesH}" viewBox="0 0 ${width} ${lanesH}">`;
  m.hazards.forEach((k, j) => {
    const y0 = 2 + j * ROW_H;
    lanes += `<text x="${L - 8}" y="${y0 + 13}" text-anchor="end" class="lane-label${k === S.hz ? " cur" : ""}" data-hz="${esc(k)}">${k === S.hz ? "▸ " : ""}${esc(NAMES[k] || k)}</text>
      <rect x="${L}" y="${y0 + 2}" width="${PW}" height="${ROW_H - 4}" rx="3" fill="${k === S.hz ? "#e6eefa" : C.lane}"/>`;
    for (const i of idx) {
      const f = d.fired[i][j], above = SC()[i][j] >= thr(k);
      if (!f && !above) continue;
      const x0 = x(Math.max(a, winEnd(i) - m.hop_seconds)), x1 = x(Math.min(b, winEnd(i)));
      if (x1 <= x0) continue;
      lanes += `<rect x="${x0 + 0.5}" y="${y0 + 3}" width="${Math.max(1, x1 - x0 - 1)}" height="${ROW_H - 6}" rx="2" fill="${f ? C.critical : C.pink}"/>`;
    }
  });
  for (const e of eps) lanes += `<line x1="${x(e.tOn)}" x2="${x(e.tOn)}" y1="0" y2="${lanesH}" stroke="${C.critical}" stroke-width="2"/>`;
  lanes += `<line class="ph" x1="0" x2="0" y1="0" y2="${lanesH}" stroke="${C.ink}" stroke-width="1.5"/></svg>`;

  // score chart of the selected hazard (logit axis, as in the report)
  const lo = logit(0.0005), hi = logit(0.99995);
  const y = q => CH_TOP + CH_PLOT - ((Math.min(hi, Math.max(lo, logit(q))) - lo) / (hi - lo)) * CH_PLOT;
  const t0 = thr(S.hz);
  let ch = `<svg id="chart" width="${width}" height="${CH_H}" viewBox="0 0 ${width} ${CH_H}">`;
  for (const q of PROB_TICKS) ch += `<line x1="${L}" x2="${width - R}" y1="${y(q)}" y2="${y(q)}" stroke="${C.grid}"/><text x="${L - 6}" y="${y(q) + 3}" text-anchor="end" class="tick">${q}</text>`;
  const step = (b - a) > 120 ? 30 : 10;
  for (let s = Math.ceil(a / step) * step; s <= b; s += step) {
    ch += `<line x1="${x(s)}" x2="${x(s)}" y1="${CH_TOP}" y2="${CH_TOP + CH_PLOT}" stroke="${C.grid}"/><text x="${x(s)}" y="${CH_H - 14}" text-anchor="middle" class="tick">${fmt0(s)}</text>`;
  }
  ch += `<text x="${L - 6}" y="${CH_TOP + CH_PLOT / 2}" text-anchor="end" class="tick" transform="rotate(-90 ${L - 38} ${CH_TOP + CH_PLOT / 2})">điểm</text>`;
  ch += `<line x1="${L}" x2="${width - R}" y1="${y(t0)}" y2="${y(t0)}" stroke="${C.ink}" stroke-width="1.5"/>
    <text x="${width - R - 4}" y="${y(t0) + 13}" text-anchor="end" class="ref">ngưỡng ${esc(NAMES[S.hz] || S.hz)} (${t0.toFixed(4)})</text>`;
  const shown = idx.filter(i => winEnd(i) >= a && winEnd(i) <= b);
  if (shown.length > 1) ch += `<polyline fill="none" stroke="${C.s1}" stroke-width="2" stroke-linejoin="round" points="${shown.map(i => `${x(winEnd(i))},${y(SC()[i][h])}`).join(" ")}"/>`;
  for (const i of shown) {
    const f = d.fired[i][h];
    ch += `<circle cx="${x(winEnd(i))}" cy="${y(SC()[i][h])}" r="${f ? 4.5 : 2.6}" fill="${f ? C.critical : C.s1}" stroke="${C.surface}" stroke-width="${f ? 1.5 : 1}"/>`;
  }
  eps.forEach((e, n) => {  // full "⚠ cảnh báo" text only where it does not run into the next alert
    const xe = x(e.tOn), flip = xe > width - 110, next = eps[n + 1] ? x(eps[n + 1].tOn) : Infinity;
    const label = flip || next - xe > 82 ? "⚠ cảnh báo" : "⚠";
    ch += `<line x1="${xe}" x2="${xe}" y1="${CH_TOP}" y2="${CH_TOP + CH_PLOT}" stroke="${C.critical}" stroke-width="2"/>
      <text x="${xe + (flip ? -4 : 4)}" y="${CH_TOP + 10}" text-anchor="${flip ? "end" : "start"}" class="alert-t">${label}</text>`;
  });
  ch += `<line x1="${L}" x2="${width - R}" y1="${CH_TOP + CH_PLOT}" y2="${CH_TOP + CH_PLOT}" stroke="${C.axis}"/>
    <line class="ph" x1="0" x2="0" y1="${CH_TOP}" y2="${CH_TOP + CH_PLOT}" stroke="${C.muted}"/></svg>`;

  $("plot").innerHTML = spec + lanes + ch;
  $("legend").innerHTML = `<span><i class="box"></i>nhãn của bạn</span>
    <span><i style="background:${C.pink}"></i>điểm vượt ngưỡng (chưa đủ luật k-of-N)</span>
    <span><i style="background:${C.critical}"></i>cửa sổ quyết định là có nguy hiểm</span>
    <span><i class="line" style="background:${C.critical};width:3px;height:12px;vertical-align:-1px"></i>bắt đầu một cảnh báo</span>
    <span><i class="line" style="background:${C.s1}"></i>điểm ${esc(NAMES[S.hz] || S.hz)} tại cuối mỗi cửa sổ 2 giây</span>
    <span><i class="line" style="background:${C.ink}"></i>ngưỡng</span>`;
  S.geom = { a, b, x, PW, width, idx, y };
  bindPlot();
  updatePlayhead();
}

// Follow the last completed inference window. Stepping pauses playback and
// seeks the shared audio/video clock, including across listening parts.
function showWindow(t) {
  const m = M();
  if (!m?.window_starts.length) return;
  let lo = 0, hi = m.window_starts.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (winEnd(mid) <= t + 0.001) lo = mid + 1;
    else hi = mid;
  }
  const i = Math.max(0, lo - 1);
  if (S.geom.windowIndex === i) return;
  S.geom.windowIndex = i;
  $("prev-window").disabled = i === 0;
  $("next-window").disabled = i === m.window_starts.length - 1;
  $("window-time").textContent = `Cửa sổ ${i + 1}/${m.window_starts.length} · ${fmt(m.window_starts[i])}–${fmt(winEnd(i))}`;
  const fired = D().fired[i];
  $("window-alerts").textContent = m.hazards.filter((_, j) => fired[j]).map(k => NAMES[k] || k).join(", ") || "Không phát hiện";
  $("window-scores").innerHTML = m.hazards.map((k, j) =>
    `<tr class="${fired[j] ? "here" : ""}"><td>${esc(NAMES[k] || k)}</td><td>${SC()[i][j].toFixed(4)}</td>` +
    `<td>${thr(k).toFixed(4)}</td><td>${fired[j] ? "Có" : "Không"}</td></tr>`).join("");
}
function stepWindow(delta) {
  const i = S.geom?.windowIndex + delta;
  if (!(i >= 0 && i < M().window_starts.length)) return;
  audio.pause();
  seek(Math.min(winEnd(i), S.meta.duration));
}
$("prev-window").onclick = () => stepWindow(-1);
$("next-window").onclick = () => stepWindow(1);

function updatePlayhead() {
  if (!S.geom || !S.meta) return;
  const t = now(), px = S.geom.x(Math.min(S.geom.b, Math.max(S.geom.a, t)));
  document.querySelectorAll("#plot .ph").forEach(el => {
    if (el.tagName === "line") { el.setAttribute("x1", px); el.setAttribute("x2", px); } else el.style.left = px - 1 + "px";
  });
  showWindow(t);
  $("clock").textContent = `${fmt(t)} / ${fmt0(S.meta.duration)}`;
  $("play").textContent = audio.paused ? "▶ Phát" : "❚❚ Dừng";
  syncVideo();
}

// ------------------------------------------------------------------------------------- plot interaction
function timeAt(ev, el) {
  const r = el.getBoundingClientRect();
  const px = ev.clientX - r.left;
  return S.geom.a + ((px - L) / S.geom.PW) * (S.geom.b - S.geom.a);
}
function nearestWindow(t) {
  let best = -1, bd = 1e9;
  for (const i of S.geom.idx) { const dd = Math.abs(winEnd(i) - t - 0.5 * M().hop_seconds); if (dd < bd && winEnd(i) - M().hop_seconds <= t + 1e-9) { bd = dd; best = i; } }
  return best < 0 ? S.geom.idx[0] : best;
}
function tip(ev, html) {
  const el = $("tip");
  if (!html) { el.hidden = true; return; }
  el.innerHTML = html; el.hidden = false;
  el.style.left = Math.min(window.innerWidth - 330, ev.clientX + 14) + "px";
  el.style.top = ev.clientY + 14 + "px";
}
function bindPlot() {
  const m = M(), d = D();
  const spec = $("spec");
  let drag = null;
  spec.onmousedown = ev => { const t = timeAt(ev, spec); if (t < S.geom.a - 0.5) return; drag = { t, x: ev.clientX, moved: false }; };
  window.onmousemove = ev => {
    if (!drag) return;
    if (Math.abs(ev.clientX - drag.x) > 4) drag.moved = true;
    if (drag.moved) {
      const t = Math.min(S.geom.b, Math.max(S.geom.a, timeAt(ev, spec)));
      S.sel = [Math.min(drag.t, t), Math.max(drag.t, t)];
      const sel = spec.querySelector(".sel") || spec.appendChild(Object.assign(document.createElement("div"), { className: "sel" }));
      sel.style.left = S.geom.x(S.sel[0]) + "px"; sel.style.width = S.geom.x(S.sel[1]) - S.geom.x(S.sel[0]) + "px";
    }
  };
  window.onmouseup = ev => {
    if (!drag) return;
    if (drag.moved && S.sel) { $("l-start").value = fmt(S.sel[0]); $("l-end").value = fmt(S.sel[1]); seek(S.sel[0]); }
    else { S.sel = null; spec.querySelector(".sel")?.remove(); seek(Math.max(S.geom.a, drag.t)); }
    drag = null;
  };
  for (const id of ["lanes", "chart"]) {
    const el = $(id);
    el.onclick = ev => {
      const hz = ev.target.dataset?.hz;
      if (hz) { S.hz = hz; S.hzManual = true; renderPlot(); return; }
      const t = timeAt(ev, el);
      if (t >= S.geom.a && t <= S.geom.b) seek(t);
    };
    el.onmousemove = ev => {
      const t = timeAt(ev, el);
      if (t < S.geom.a || t > S.geom.b) return tip(ev, null);
      const i = nearestWindow(t);
      let j = m.hazards.indexOf(S.hz);
      if (id === "lanes") {
        const r = el.getBoundingClientRect();
        j = Math.min(m.hazards.length - 1, Math.max(0, Math.floor((ev.clientY - r.top - 2) / ROW_H)));
      }
      const k = m.hazards[j], sc = SC()[i][j];
      tip(ev, `cửa sổ ${fmt(m.window_starts[i])}–${fmt(winEnd(i))}<br><b>${esc(NAMES[k] || k)}</b>: ${sc.toFixed(4)} (ngưỡng ${thr(k).toFixed(4)})`
        + (d.fired[i][j] ? "<br>→ quyết định: có nguy hiểm" : sc >= thr(k) ? "<br>vượt ngưỡng, chưa đủ luật k-of-N" : ""));
    };
    el.onmouseleave = () => tip(null, null);
  }
}

// ------------------------------------------------------------------------------------------- tables
function chips(list, cls = "") { return list.length ? list.map(k => `<span class="chip ${cls}">${esc(NAMES[k] ?? k)}</span>`).join("") : `<span class="chip none">không</span>`; }

function renderLabels() {
  const p = part();
  const evs = S.labels.events.filter(e => overlaps(e.start, e.end, p.start, p.end) || partOf(e.start) === S.part).sort((u, v) => u.start - v.start);
  const opts = k => [...new Set([...M().hazards, ...S.labels.events.map(e => e.hazard), "other"])].map(h => `<option value="${esc(h)}"${h === k ? " selected" : ""}>${esc(NAMES[h] || h)}</option>`).join("");
  $("labels").innerHTML = `<thead><tr><th></th><th>Bắt đầu</th><th>Kết thúc</th><th>Loại</th><th>Ghi chú</th><th>Mô hình báo</th><th></th></tr></thead><tbody>`
    + (evs.length ? evs.map(e => {
      const fired = hazardsDuring(e);
      const verdict = e.hazard === "other" ? chips(fired) : fired.includes(asModel(e.hazard)) ? `<span class="chip" style="background:#e3f4e6;color:#116b24">✓ phát hiện</span>${chips(fired.filter(k => k !== asModel(e.hazard)))}` : `<span class="chip" style="background:#fdecd9;color:#8a4410">○ bỏ sót</span>${fired.length ? chips(fired) : ""}`;
      return `<tr data-id="${e.id}"><td><button data-act="play" title="Nghe đoạn này">▶</button></td>
        <td><input class="t" type="text" data-f="start" value="${fmt(e.start)}"></td>
        <td><input class="t" type="text" data-f="end" value="${fmt(e.end)}"></td>
        <td><select data-f="hazard">${opts(e.hazard)}</select></td>
        <td><input type="text" data-f="note" value="${esc(e.note)}"></td>
        <td>${verdict}</td><td><button data-act="del" title="Xóa nhãn">✕</button></td></tr>`;
    }).join("") : `<tr><td colspan="7" class="empty">Chưa có nhãn nào trong phần này.</td></tr>`) + "</tbody>";
}

function renderAlerts() {
  const p = part();
  const eps = episodes().filter(e => e.tOn >= p.start && e.tOn <= p.end);
  $("alerts").innerHTML = `<thead><tr><th></th><th>Lúc</th><th>Kéo dài</th><th>Mô hình báo</th><th>Nhãn trùng</th><th>Đánh giá</th><th>Ghi chú</th></tr></thead><tbody>`
    + (eps.length ? eps.map(e => {
      const v = S.labels.verdicts[e.key] ?? {};
      const labs = S.labels.events.filter(l => overlaps(l.start, l.end + 2, e.span[0], e.span[1])).map(l => l.hazard);
      const b = (val, txt, cls) => `<button class="${cls}${v.verdict === val ? " on" : ""}" data-v="${val}">${txt}</button>`;
      return `<tr data-key="${e.key}"><td><button data-act="play" title="Nghe từ 4 giây trước cảnh báo">▶</button></td>
        <td class="num">${fmt(e.tOn)}</td><td class="num">${e.i1 - e.i0 + 1} cửa sổ</td>
        <td>${chips(e.hazards)}</td><td>${labs.length ? chips([...new Set(labs)], "lab") : chips([])}</td>
        <td class="verdict">${b("ok", "✓ Đúng", "v-ok")} ${b("bad", "✗ Sai", "v-bad")} ${b("unsure", "? Chưa rõ", "v-unsure")}</td>
        <td><input type="text" data-f="note" value="${esc(v.note)}" placeholder="thực ra là…"></td></tr>`;
    }).join("") : `<tr><td colspan="7" class="empty">Mô hình không cảnh báo lần nào trong phần này.</td></tr>`) + "</tbody>";
}

function renderSummary() {
  const done = S.meta.parts.map((_, i) => partState(i).done);
  const nDone = done.filter(Boolean).length;
  const use = i => nDone ? done[i] : true;
  const eps = episodes().filter(e => use(partOf(e.tOn)));
  const evs = S.labels.events.filter(e => use(partOf(e.start)));
  const hours = S.meta.parts.reduce((s, p, i) => s + (use(i) ? p.end - p.start : 0), 0) / 3600;
  $("summary-note").textContent = (nDone ? `Tính trên ${nDone}/${S.meta.parts.length} phần đã đánh dấu "xong".` : `Chưa phần nào được đánh dấu "xong", nên đang tính trên toàn bộ ${S.meta.parts.length} phần.`)
    + ` Một nhãn được coi là phát hiện nếu có một cửa sổ được quyết định đúng loại đó chồng lên đoạn nhãn (cho phép trễ 2 giây vì luật k-of-N). Ngưỡng: ${$("set").selectedOptions[0].text}; mô hình: ${esc(M().model)}.`;
  const rows = [...M().hazards, "other"].map(k => {
    const lab = evs.filter(e => asModel(e.hazard) === k);
    const hit = k === "other" ? null : lab.filter(e => firedDuring(e, k)).length;
    const al = eps.filter(e => e.hazards.includes(k));
    const vv = al.map(e => S.labels.verdicts[e.key]?.verdict);
    const unmatched = al.filter(e => !evs.some(l => asModel(l.hazard) === k && overlaps(l.start, l.end + 2, e.span[0], e.span[1]))).length;
    return { k, lab: lab.length, hit, al: al.length, ok: vv.filter(v => v === "ok").length, bad: vv.filter(v => v === "bad").length,
      unsure: vv.filter(v => v === "unsure").length, todo: vv.filter(v => !v).length, unmatched };
  }).filter(r => r.lab || r.al);
  const vAll = eps.map(e => S.labels.verdicts[e.key]?.verdict);
  $("summary").innerHTML = `<thead><tr><th>Loại</th><th>Số nhãn</th><th>Mô hình phát hiện</th><th>Số cảnh báo có loại này</th><th>✓ Đúng</th><th>✗ Sai</th><th>? Chưa rõ</th><th>Chưa đánh giá</th><th>Cảnh báo không trùng nhãn cùng loại</th></tr></thead><tbody>`
    + (rows.length ? rows.map(r => `<tr><td>${esc(NAMES[r.k] || r.k)}</td><td class="num">${r.lab}</td><td class="num">${r.hit == null ? "–" : r.lab ? `${r.hit}/${r.lab} (${Math.round(100 * r.hit / r.lab)}%)` : "–"}</td>
      <td class="num">${r.al}</td><td class="num">${r.ok}</td><td class="num">${r.bad}</td><td class="num">${r.unsure}</td><td class="num">${r.todo}</td><td class="num">${r.unmatched}</td></tr>`).join("")
      : `<tr><td colspan="9" class="empty">Chưa có nhãn hay cảnh báo nào.</td></tr>`)
    + `<tr><td><b>Tổng số lần cảnh báo</b></td><td></td><td></td><td class="num"><b>${eps.length}</b> (${(eps.length / Math.max(hours, 1e-9)).toFixed(0)}/giờ)</td>
      <td class="num">${vAll.filter(v => v === "ok").length}</td><td class="num">${vAll.filter(v => v === "bad").length}</td><td class="num">${vAll.filter(v => v === "unsure").length}</td><td class="num">${vAll.filter(v => !v).length}</td><td></td></tr></tbody>`;
}

// ---------------------------------------------------------------------------------------- navigation
let recordingRequest = 0;
async function goPart(i) {
  const request = recordingRequest;
  const wasPlaying = !audio.paused;
  audio.pause();
  S.part = i; S.hzManual = false; S.sel = null;
  history.replaceState(null, "", `#${S.slug}/${i + 1}`);
  const src = await loadAudio(i);
  if (request !== recordingRequest || i !== S.part) return;
  audio.src = src;
  audio.playbackRate = Number($("rate").value);
  if (i + 1 < S.meta.parts.length) loadAudio(i + 1);
  renderAll();
  if (wasPlaying) audio.play();
}

async function openRecording(slug, partNo = 1) {
  const request = ++recordingRequest;
  audio.pause();
  video.pause();
  S.geom = null;  // ignore late events from the previous media element while loading
  await flush();
  const get = u => fetch(u, { cache: "no-store" }).then(r => r.ok ? r.json() : null);
  const rec = S.recs.find(r => r.slug === slug);
  const [meta, labels, ...runs] = await Promise.all([
    get(`/data/${slug}/meta.json`), get(`/api/labels/${slug}`),
    ...rec.sources.map(s => get(`/data/${slug}/model_${s}.json`)),
  ]);
  if (request !== recordingRequest) return;
  for (const u of S.audioCache.values()) u.then(URL.revokeObjectURL);
  S.audioCache.clear();
  S.models = Object.fromEntries(rec.sources.map((s, i) => [s, runs[i]]).filter(([, m]) => m));
  if (!Object.hasOwn(S.models, S.source)) S.source = Object.keys(S.models)[0];
  S.slug = slug;
  S.meta = meta;
  S.labels = Object.assign(emptyLabels(), labels || {});
  renderHeader();
  setupVideo();
  $("video-note").textContent = "";
  if (!meta.video) lateVideo(slug, () => S.meta === meta, text => { $("video-note").textContent = text; }, found => {
    meta.video = found;
    setupVideo();
    syncVideo(true);
  });
  await goPart(Math.min(S.meta.parts.length, Math.max(1, partNo)) - 1);
}

// ------------------------------------------------------------------------------------------- events
function addLabel() {
  const s = parseT($("l-start").value), e = parseT($("l-end").value);
  if (s == null || e == null || e <= s) { dialog({ text: "Hãy nhập thời điểm bắt đầu và kết thúc (kết thúc phải sau bắt đầu).", cancel: false }); return; }
  S.labels.events.push({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), start: +s.toFixed(2), end: +e.toFixed(2),
    hazard: $("l-hazard").value, note: $("l-note").value.trim() });
  $("l-start").value = $("l-end").value = $("l-note").value = "";
  S.sel = null;
  save(); renderAll();
}

$("parts").onclick = ev => { const b = ev.target.closest("button[data-part]"); if (b) goPart(Number(b.dataset.part)); };
$("recording").onchange = ev => openRecording(ev.target.value);
$("prev-rec").onclick = () => stepRecording(-1);
$("next-rec").onclick = () => stepRecording(1);
$("set").onchange = ev => { S.set = ev.target.value; renderHeader(); renderAll(); };
$("source").onchange = ev => { S.source = ev.target.value; S.hzManual = false; renderHeader(); renderAll(); };
$("rate").onchange = ev => { audio.playbackRate = Number(ev.target.value); };
$("play").onclick = () => audio.paused ? audio.play() : audio.pause();
video.onclick = () => $("play").click();
video.onloadedmetadata = () => syncVideo(true);
video.onseeked = () => syncVideo();
$("show-video").onchange = ev => { localStorage.setItem("rl.showVideo", ev.target.checked ? "1" : "0"); setupVideo(); syncVideo(true); };
$("back").onclick = () => seek(Math.max(0, now() - 5));
$("fwd").onclick = () => seek(Math.min(S.meta.duration - 0.05, now() + 5));
$("l-mark-start").onclick = () => { $("l-start").value = fmt(now()); };
$("l-mark-end").onclick = () => { $("l-end").value = fmt(now()); };
$("l-add").onclick = addLabel;
$("part-note").oninput = ev => { partState(S.part).note = ev.target.value; save(); };
$("part-done").onchange = ev => { partState(S.part).done = ev.target.checked; save(); renderParts(); renderSummary(); };

$("labels").onclick = async ev => {
  const tr = ev.target.closest("tr[data-id]"), act = ev.target.dataset.act;
  if (!tr || !act) return;
  const e = S.labels.events.find(x => x.id === tr.dataset.id);
  if (act === "play") seek(Math.max(0, e.start - 1), true);
  if (act === "del" && await dialog({ text: "Xóa nhãn này?", ok: "Xóa", danger: true }) !== null) { S.labels.events.splice(S.labels.events.indexOf(e), 1); save(); renderAll(); }
};
$("labels").onchange = ev => {
  const tr = ev.target.closest("tr[data-id]"), f = ev.target.dataset.f;
  if (!tr || !f) return;
  const e = S.labels.events.find(x => x.id === tr.dataset.id);
  if (f === "start" || f === "end") {
    const v = parseT(ev.target.value);
    if (v == null) { ev.target.value = fmt(e[f]); return; }
    e[f] = +v.toFixed(2);
    if (e.end < e.start) [e.start, e.end] = [e.end, e.start];
  } else e[f] = f === "note" ? ev.target.value.trim() : ev.target.value;
  save(); renderAll();
};
$("alerts").onclick = ev => {
  const tr = ev.target.closest("tr[data-key]");
  if (!tr) return;
  const ep = episodes().find(e => e.key === tr.dataset.key);
  if (ev.target.dataset.act === "play") return seek(Math.max(0, ep.tOn - 4), true);
  const v = ev.target.dataset.v;
  if (!v) return;
  const cur = S.labels.verdicts[ep.key] ?? {};
  S.labels.verdicts[ep.key] = { ...cur, verdict: cur.verdict === v ? null : v, time: +ep.tOn.toFixed(2), thresholds: S.set,
    source: S.source, hazards: ep.hazards };
  save(); renderAlerts(); renderSummary();
};
$("alerts").onchange = ev => {
  const tr = ev.target.closest("tr[data-key]");
  if (!tr || ev.target.dataset.f !== "note") return;
  const ep = episodes().find(e => e.key === tr.dataset.key);
  S.labels.verdicts[ep.key] = { ...(S.labels.verdicts[ep.key] ?? {}), note: ev.target.value.trim(), time: +ep.tOn.toFixed(2),
    thresholds: S.set, source: S.source, hazards: ep.hazards };
  save(); renderSummary();
};

document.addEventListener("keydown", ev => {
  if (!S.geom || $("dlg").open) return;  // keys belong to the dialog
  if (ev.target.matches("input, textarea, select") && ev.key !== "Enter") return;
  if (ev.key === " ") { ev.preventDefault(); $("play").click(); }
  else if (ev.key === "[") stepWindow(-1);
  else if (ev.key === "]") stepWindow(1);
  else if (ev.key === "ArrowLeft") $("back").click();
  else if (ev.key === "ArrowRight") $("fwd").click();
  else if (ev.key === "s" || ev.key === "S") $("l-mark-start").click();
  else if (ev.key === "e" || ev.key === "E") $("l-mark-end").click();
  else if (ev.key === "n" || ev.key === "N") $("next-rec").click();
  else if (ev.key === "p" || ev.key === "P") $("prev-rec").click();
  else if ((ev.key === "v" || ev.key === "V") && !$("show-video").disabled) $("show-video").click();
  else if (ev.key === "Enter" && ev.target.closest(".labeler") && ev.target.matches("input, select")) addLabel();
});

let raf = 0;
const loop = () => { updatePlayhead(); raf = audio.paused ? 0 : requestAnimationFrame(loop); };
audio.onplay = () => { if (!raf) raf = requestAnimationFrame(loop); };
audio.onpause = audio.ontimeupdate = () => updatePlayhead();
audio.onseeked = () => { updatePlayhead(); syncVideo(true); };
audio.onended = async () => { if (S.geom && S.part + 1 < S.meta.parts.length) { await goPart(S.part + 1); audio.play(); } };
let lastW = 0;
new ResizeObserver(() => { const w = $("plot").clientWidth; if (S.geom && w !== lastW) { lastW = w; renderPlot(); } }).observe($("plot"));

(async () => {
  const all = await fetch("/api/recordings").then(r => r.json());
  const requested = decodeURIComponent(location.hash.slice(1)).split("/")[0];
  S.recs = all.filter(r => r.sources.length);
  if (all.length && (!S.recs.length || all.some(r => r.slug === requested && !r.sources.length))) {
    location.replace("events.html" + location.search + location.hash);
    return;
  }
  if (!S.recs.length) { $("title").textContent = "Chưa có bản ghi nào (chạy rsed real-life prepare và rsed real-life run trước)"; return; }
  const [slug, p] = decodeURIComponent(location.hash.slice(1)).split("/");
  const rec = S.recs.find(r => r.slug === slug) ?? S.recs[0];
  await openRecording(rec.slug, Number(p) || 1);
  const start = parseT(query.get("t"));
  if (start != null && rec.slug === slug && start >= 0 && start < S.meta.duration) {
    await seek(start, false);
    syncVideo(true);
  }
})();
