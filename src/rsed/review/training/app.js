// Listening app for one hazard's training clips (served by rsed.review.server, `rsed review training`).
// Each clip gets a verdict, saved to the hazard's review CSV: keep (the hazard), negative (sounds like it
// but is not: a hard negative) or drop. Candidate queues also support normal sounds. Plain JS, no build step.
"use strict";

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmt = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;
const KINDS = ["keep", "negative", "drop"];
const MARK = { keep: "✓", negative: "↺", drop: "✗", normal: "♫" };
const S = { doc: null, clips: [], verdicts: {}, view: [], i: 0, stopAt: null, timer: null };
const audio = $("audio");
const labelOf = kind => kind === "keep" ? S.doc.hazard : kind;  // UI kind -> CSV label
const kindOf = c => { const l = S.verdicts[c.fname]?.label ?? c.label; return !l ? null : l === S.doc.hazard ? "keep" : l; };
const PARENT = new Set(["Domestic_sounds_and_home_sounds"]);  // FSD50K parent classes: not another sound

function filtered() {
  const v = $("f-verdict").value;
  if (S.doc.audit) return auditFilter(v);
  return S.clips.filter(c => !v || (v === "todo" ? !kindOf(c) : kindOf(c) === v));
}
function save() {
  $("save").textContent = "đang lưu…";
  clearTimeout(S.timer);
  S.timer = setTimeout(async () => {
    const r = await fetch("/api/verdicts", { method: "PUT", body: JSON.stringify(S.verdicts) });
    $("save").textContent = r.ok ? "đã lưu" : "LƯU LỖI";
  }, 300);
}
function renderProgress() {
  if (S.doc.audit) return auditProgress();
  const n = k => S.clips.filter(c => kindOf(c) === k).length;
  const done = S.clips.filter(c => kindOf(c)).length;
  $("progress").textContent = `Đã nghe ${done}/${S.clips.length} · ${S.doc.text.keep}: ${n("keep")} · mẫu âm: ${n("negative")} · bỏ: ${n("drop")}` +
    (S.doc.candidates ? ` · bình thường: ${n("normal")}` : "");
}
function renderList() {
  S.view = filtered();
  const cur = S.clips[S.i];
  $("list").innerHTML = S.view.map(c => {
    const k = kindOf(c);
    const extra = S.doc.audit ? [c.reason || "Đã phân loại"] : c.labels.filter(l => !S.doc.watch.includes(l) && !PARENT.has(l));
    return `<button data-k="${esc(c.fname)}" class="item ${c === cur ? "cur" : ""} ${k ? "v-" + k : ""}">
      <span class="mark">${S.doc.audit ? (legacy(c) ? "?" : S.verdicts[c.fname] ? "✓" : "○") : k ? MARK[k] : "○"}</span>
      <span class="t">${esc(c.title || c.fname)}</span>
      <small>${c.duration.toFixed(1)} s${extra.length ? ` · ${esc(extra.join(", ").replace(/_/g, " "))}` : ""}</small></button>`;
  }).join("") || `<p class="muted small">Không có clip nào khớp bộ lọc.</p>`;
  renderProgress();
}
function renderClip() {
  const c = S.clips[S.i];
  if (!c) return;
  const v = S.verdicts[c.fname] ?? {};
  const pos = S.view.indexOf(c);
  $("pos").textContent = pos >= 0 ? `${pos + 1} / ${S.view.length}` : "";
  $("c-kicker").textContent = c.source || `FSD50K ${c.fname}${c.hold_out ? " · phần giữ lại (hold-out)" : ""}`;
  $("c-title").textContent = c.title || c.fname;
  $("c-links").innerHTML = c.source ? `${c.duration.toFixed(1)} s` : `<a href="${esc(c.freesound)}" target="_blank" rel="noopener">Freesound</a> · ${esc(c.uploader)} · ${c.duration.toFixed(1)} s`;
  $("c-img").src = `/data/${c.image}`;
  const [a, b] = c.used;
  $("c-used").style.left = `${(a / c.duration) * 100}%`;
  $("c-used").style.width = `${((b - a) / c.duration) * 100}%`;
  const step = c.duration > 10 ? 2 : c.duration > 4 ? 1 : 0.5;
  let ticks = "";
  for (let t = 0; t <= c.duration + 1e-6; t += step) ticks += `<span style="left:${(t / c.duration) * 100}%">${t.toFixed(step < 1 ? 1 : 0)}s</span>`;
  $("axis").innerHTML = ticks;
  const k = kindOf(c);
  document.querySelectorAll("#verdict button").forEach(el => el.classList.toggle("on", el.dataset.v === k));
  $("note").value = v.note ?? "";
  const rating = S.doc.watch.map(w => c.ratings?.[w] ? `${w}: ${c.ratings[w].map(x => x === 1 ? "nổi bật" : x === 0.5 ? "có nhưng không nổi bật" : x === 0 ? "không chắc" : x).join(", ")}` : null).filter(Boolean);
  $("c-meta").innerHTML = S.doc.candidates ? `
    <dt>Nhãn gốc</dt><dd>${esc(c.labels.join(", "))}</dd>
    <dt>Nguồn</dt><dd>${esc(c.description)}</dd>
    <dt>Giấy phép</dt><dd>${esc(c.license)}</dd>` : `
    <dt>Đoạn mô hình học</dt><dd>${a.toFixed(1)}–${b.toFixed(1)} s (${(b - a).toFixed(1)} s), trộn vào ${c.mixtures} hỗn hợp với âm nền khác nhau</dd>
    <dt>Nhãn FSD50K</dt><dd>${c.labels.map(l => `<span class="chip ${S.doc.watch.includes(l) ? "own" : PARENT.has(l) ? "parent" : "other"}">${esc(l.replace(/_/g, " "))}</span>`).join(" ")}</dd>
    <dt>Người chấm FSD50K</dt><dd>${esc(rating.join(" · ") || "không có")}</dd>
    <dt>Tag Freesound</dt><dd class="small">${esc(c.tags.join(", "))}</dd>
    <dt>Mô tả</dt><dd class="small desc">${esc(c.description.replace(/<[^>]+>/g, "")).slice(0, 600)}</dd>
    <dt>Giấy phép</dt><dd class="small">${esc(c.license)}</dd>`;
  if (S.doc.audit) auditOpen(c);
  updatePlayhead();
}
function openClip(i) {
  if (S.doc.audit && !auditLeave()) return;
  audio.pause();
  S.i = i; S.stopAt = null;
  const c = S.clips[i];
  audio.src = `/data/${c.audio}`;
  history.replaceState(null, "", `#${c.fname}`);
  renderList(); renderClip();
  document.querySelector("#list .cur")?.scrollIntoView({ block: "nearest" });
}
function step(d) {
  const pos = S.view.indexOf(S.clips[S.i]);
  const next = S.view[pos < 0 ? 0 : pos + d];
  if (next) openClip(S.clips.indexOf(next));
}
function play(from, to) {
  audio.currentTime = from; S.stopAt = to; audio.play();
  const loop = () => { updatePlayhead(); if (S.stopAt != null && audio.currentTime >= S.stopAt) { audio.pause(); S.stopAt = null; }
    if (!audio.paused) requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
}
function updatePlayhead() {
  const c = S.clips[S.i];
  if (!c) return;
  $("ph").style.left = `${(Math.min(audio.currentTime || 0, c.duration) / c.duration) * 100}%`;
  $("clock").textContent = `${fmt(audio.currentTime || 0)} / ${fmt(c.duration)}`;
}
function setVerdict(kind) {
  if (S.doc.audit) return auditLabel(kind);
  const c = S.clips[S.i], cur = S.verdicts[c.fname] ?? {};
  const label = kindOf(c) === kind ? "" : labelOf(kind);
  S.verdicts[c.fname] = { ...cur, label, reviewed: new Date().toISOString().slice(0, 10) };
  save(); renderList(); renderClip();
  if (label && $("auto").checked) step(1);
}

function setup() {
  const t = { ...S.doc.text, normal: "Âm thanh bình thường" };
  if (S.doc.candidates) KINDS.push("normal");
  document.title = `Dữ liệu huấn luyện: ${t.name}`;
  $("title").textContent = `${t.name}: các clip mô hình học`;
  $("f-verdict").innerHTML = `<option value="">Tất cả</option><option value="todo">Chưa nghe</option>` +
    KINDS.map(k => `<option value="${k}">${esc(t[k])}</option>`).join("");
  $("verdict").innerHTML = `<span class="muted">Đánh giá:</span>` +
    KINDS.map((k, i) => `<button data-v="${k}" class="v-${k}" title="${i + 1}">${i + 1} · ${esc(t[k])}</button>`).join("") +
    `<label class="small muted"><input type="checkbox" id="auto" checked> tự chuyển clip tiếp</label>`;
  $("hint").innerHTML = `Phím tắt: Space nghe đoạn dùng để huấn luyện, F nghe cả clip, 1–3 đánh giá, N / P clip tiếp / trước.
    Bấm vào phổ để nghe từ chỗ đó. Mô hình chỉ học <b>đoạn được tô</b>: đã cắt bỏ khoảng lặng hai đầu và giữ
    ${S.doc.cap_seconds} giây to nhất, rồi trộn vào âm nền ở nhiều mức to nhỏ khác nhau.`;
  if (S.doc.candidates) {
    document.querySelector(".top .kicker").textContent = "DataSED · FSDKaggle2019";
    $("title").textContent = "Kính vỡ · Clip cần duyệt";
    $("c-used").hidden = true;
    $("play-used").textContent = "▶ Nghe cả clip";
    $("play-full").hidden = true;
    $("hint").textContent = "Space hoặc F nghe cả clip, 1–4 đánh giá, N / P clip tiếp / trước. Bấm vào phổ để nghe từ chỗ đó. Ghi chú có thể ghi thời điểm kính vỡ hoặc loại âm thanh bình thường (ví dụ: bước chân trên sỏi, nhạc).";
  }
  if (S.doc.audit) auditSetup();
  document.querySelectorAll("#verdict button").forEach(b => { b.onclick = () => setVerdict(b.dataset.v); });
}

$("list").onclick = ev => { const b = ev.target.closest("button[data-k]"); if (b) openClip(S.clips.findIndex(c => c.fname === b.dataset.k)); };
$("f-verdict").onchange = () => { renderList(); renderClip(); };
$("prev").onclick = () => step(-1);
$("next").onclick = () => step(1);
$("play-used").onclick = () => { const c = S.clips[S.i]; play(c.used[0], c.used[1]); };
$("play-full").onclick = () => play(0, null);
$("note").onchange = ev => {
  const c = S.clips[S.i];
  S.verdicts[c.fname] = { ...(S.verdicts[c.fname] ?? { label: "" }), note: ev.target.value.trim(),
    reviewed: new Date().toISOString().slice(0, 10) };
  save(); renderList();
};
$("spec").onclick = ev => {
  const r = $("spec").getBoundingClientRect(), c = S.clips[S.i];
  play(Math.max(0, ((ev.clientX - r.left) / r.width) * c.duration), null);
};
audio.onpause = audio.onseeked = audio.ontimeupdate = updatePlayhead;
document.addEventListener("keydown", ev => {
  if (!S.doc) return;
  if (S.doc.audit && ev.key === "Enter" && !ev.target.matches("button, select")) {
    ev.preventDefault(); return auditCommit();
  }
  if (ev.target.matches("input, textarea, select")) return;
  if (S.doc.audit && ev.key.toLowerCase() === "r") return $("preview").click();
  const k = ev.key.toLowerCase();
  if (k === " ") { ev.preventDefault(); audio.paused ? $("play-used").click() : audio.pause(); }
  else if (k === "f") $("play-full").click();
  else if (k === "n") step(1);
  else if (k === "p") step(-1);
  else if (/^[1-4]$/.test(k) && Number(k) <= KINDS.length) setVerdict(KINDS[Number(k) - 1]);
});

(async () => {
  S.doc = await fetch("/data/manifest.json", { cache: "no-store" }).then(r => r.json());
  S.clips = S.doc.clips;
  S.verdicts = await fetch("/api/verdicts", { cache: "no-store" }).then(r => r.json());
  setup();
  const i = S.clips.findIndex(c => c.fname === decodeURIComponent(location.hash.slice(1)));
  renderList();
  openClip(i >= 0 ? i : Math.max(0, S.clips.indexOf(S.view[0])));
})();
