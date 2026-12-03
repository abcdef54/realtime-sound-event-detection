// Listening app for the scream / adult crying training clips (served by rsed.review.server). Plain JS, no build step.
"use strict";

const NAMES = { scream: "Tiếng hét", adult_cry: "Người lớn khóc" };
const VERDICT = { clean: "Sạch", minor: "Có nhiễu, dùng được", noisy: "Nhiễu nặng", wrong: "Sai nhãn" };
const MARK = { clean: "✓", minor: "~", noisy: "✗", wrong: "⚠" };
const WATCH = { scream: "Screaming", adult_cry: "Crying_and_sobbing" };
const PARENT = new Set(["Human_voice"]);  // FSD50K adds the parent class to every voice clip: not another sound
const others = c => c.labels.filter(l => l !== WATCH[c.hazard] && !PARENT.has(l));
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmt = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;
const key = c => `${c.hazard}/${c.fname}`;
const S = { clips: [], verdicts: {}, view: [], i: 0, stopAt: null, timer: null };
const audio = $("audio");

function filtered() {
  const h = $("f-hazard").value, v = $("f-verdict").value;
  return S.clips.filter(c => (!h || c.hazard === h) &&
    (!v || (v === "todo" ? !S.verdicts[key(c)]?.verdict : S.verdicts[key(c)]?.verdict === v)));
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
  const by = h => S.clips.filter(c => !h || c.hazard === h);
  const part = h => { const a = by(h), d = a.filter(c => S.verdicts[key(c)]?.verdict);
    const bad = a.filter(c => ["noisy", "wrong"].includes(S.verdicts[key(c)]?.verdict)).length;
    return `${NAMES[h]}: đã nghe ${d.length}/${a.length}${bad ? `, ${bad} nhiễu nặng / sai nhãn` : ""}`; };
  $("progress").textContent = `${part("scream")} · ${part("adult_cry")}`;
}
function renderList() {
  S.view = filtered();
  const cur = S.clips[S.i];
  $("list").innerHTML = S.view.map(c => {
    const v = S.verdicts[key(c)]?.verdict;
    return `<button data-k="${esc(key(c))}" class="item ${c === cur ? "cur" : ""} ${v ? "v-" + v : ""}">
      <span class="mark">${v ? MARK[v] : "○"}</span>
      <span class="t">${esc(c.title || c.fname)}</span>
      <small>${NAMES[c.hazard]} · ${c.duration.toFixed(1)} s${others(c).length ? ` · thêm: ${esc(others(c).join(", ").replace(/_/g, " "))}` : ""}</small></button>`;
  }).join("") || `<p class="muted small">Không có clip nào khớp bộ lọc.</p>`;
  renderProgress();
}
function renderClip() {
  const c = S.clips[S.i];
  if (!c) return;
  const v = S.verdicts[key(c)] ?? {};
  const pos = S.view.indexOf(c);
  $("pos").textContent = pos >= 0 ? `${pos + 1} / ${S.view.length}` : "";
  $("c-kicker").textContent = `${NAMES[c.hazard]} · FSD50K ${c.fname}${c.hold_out ? " · phần giữ lại (hold-out)" : ""}`;
  $("c-title").textContent = c.title || c.fname;
  $("c-links").innerHTML = `<a href="${esc(c.freesound)}" target="_blank" rel="noopener">Freesound</a> · ${esc(c.uploader)} · ${c.duration.toFixed(1)} s`;
  $("c-img").src = `/data/${c.image}`;
  const [a, b] = c.used;
  $("c-used").style.left = `${(a / c.duration) * 100}%`;
  $("c-used").style.width = `${((b - a) / c.duration) * 100}%`;
  const step = c.duration > 10 ? 2 : c.duration > 4 ? 1 : 0.5;
  let ticks = "";
  for (let t = 0; t <= c.duration + 1e-6; t += step) ticks += `<span style="left:${(t / c.duration) * 100}%">${t.toFixed(step < 1 ? 1 : 0)}s</span>`;
  $("axis").innerHTML = ticks;
  document.querySelectorAll(".verdict button").forEach(el => el.classList.toggle("on", el.dataset.v === v.verdict));
  $("note").value = v.note ?? "";
  const watch = WATCH[c.hazard];
  const rating = c.ratings?.[watch];
  const ratingText = rating ? rating.map(x => x === 1 ? "nổi bật" : x === 0.5 ? "có nhưng không nổi bật" : x === 0 ? "không chắc" : x).join(", ") : "không có";
  const other = others(c);
  $("c-meta").innerHTML = `
    <dt>Đoạn mô hình học</dt><dd>${a.toFixed(1)}–${b.toFixed(1)} s (${(b - a).toFixed(1)} s), trộn vào ${c.mixtures} hỗn hợp với âm nền khác nhau</dd>
    <dt>Nhãn FSD50K</dt><dd>${c.labels.map(l => `<span class="chip ${l === watch ? "own" : PARENT.has(l) ? "parent" : "other"}" title="${PARENT.has(l) ? "nhóm cha, FSD50K tự thêm" : ""}">${esc(l.replace(/_/g, " "))}</span>`).join(" ")}
      ${other.length ? `<div class="muted small">Clip còn được gán: ${esc(other.join(", ").replace(/_/g, " "))}. Nếu đó là âm thanh khác cùng lúc (tiếng nói, tiếng cười, đám đông…), mô hình học cả chúng như "${NAMES[c.hazard].toLowerCase()}".</div>` : ""}</dd>
    <dt>Người chấm FSD50K: "${esc(watch.replace(/_/g, " "))}"</dt><dd>${esc(ratingText)}</dd>
    ${c.review_note ? `<dt>Ghi chú khi duyệt (30/11)</dt><dd>${esc(c.review_note)}</dd>` : ""}
    <dt>Tag Freesound</dt><dd class="small">${esc(c.tags.join(", "))}</dd>
    <dt>Mô tả</dt><dd class="small desc">${esc(c.description.replace(/<[^>]+>/g, "")).slice(0, 600)}</dd>
    <dt>Giấy phép</dt><dd class="small">${esc(c.license)}</dd>`;
  updatePlayhead();
}
function openClip(i) {
  audio.pause();
  S.i = i; S.stopAt = null;
  const c = S.clips[i];
  audio.src = `/data/${c.audio}`;
  history.replaceState(null, "", `#${key(c)}`);
  renderList(); renderClip();
  document.querySelector("#list .cur")?.scrollIntoView({ block: "nearest" });
}
function step(d) {
  const view = S.view, pos = view.indexOf(S.clips[S.i]);
  const next = view[pos < 0 ? 0 : pos + d];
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
function setVerdict(v) {
  const c = S.clips[S.i], k = key(c), cur = S.verdicts[k] ?? {};
  S.verdicts[k] = { ...cur, verdict: cur.verdict === v ? null : v, hazard: c.hazard, fname: c.fname, title: c.title,
    time: new Date().toISOString() };
  save(); renderList(); renderClip();
  if (S.verdicts[k].verdict && $("auto").checked) step(1);
}

$("list").onclick = ev => { const b = ev.target.closest("button[data-k]"); if (b) openClip(S.clips.findIndex(c => key(c) === b.dataset.k)); };
$("f-hazard").onchange = $("f-verdict").onchange = () => { renderList(); renderClip(); };
$("prev").onclick = () => step(-1);
$("next").onclick = () => step(1);
$("play-used").onclick = () => { const c = S.clips[S.i]; play(c.used[0], c.used[1]); };
$("play-full").onclick = () => play(0, null);
document.querySelectorAll(".verdict button").forEach(b => { b.onclick = () => setVerdict(b.dataset.v); });
$("note").onchange = ev => {
  const c = S.clips[S.i], k = key(c);
  S.verdicts[k] = { ...(S.verdicts[k] ?? { hazard: c.hazard, fname: c.fname, title: c.title }), note: ev.target.value.trim(), time: new Date().toISOString() };
  save();
};
$("spec").onclick = ev => {
  const r = $("spec").getBoundingClientRect(), c = S.clips[S.i];
  play(Math.max(0, ((ev.clientX - r.left) / r.width) * c.duration), null);
};
audio.onpause = audio.onseeked = audio.ontimeupdate = updatePlayhead;
document.addEventListener("keydown", ev => {
  if (ev.target.matches("input, textarea, select")) return;
  const k = ev.key.toLowerCase();
  if (k === " ") { ev.preventDefault(); audio.paused ? $("play-used").click() : audio.pause(); }
  else if (k === "f") $("play-full").click();
  else if (k === "n") step(1);
  else if (k === "p") step(-1);
  else if ("1234".includes(k) && k.length === 1) setVerdict(["clean", "minor", "noisy", "wrong"][Number(k) - 1]);
});

(async () => {
  S.clips = await fetch("/data/manifest.json", { cache: "no-store" }).then(r => r.json());
  S.verdicts = await fetch("/api/verdicts", { cache: "no-store" }).then(r => r.json());
  const want = decodeURIComponent(location.hash.slice(1));
  const i = S.clips.findIndex(c => key(c) === want);
  renderList();
  openClip(i >= 0 ? i : 0);
})();
