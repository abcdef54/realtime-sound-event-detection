// Listening app for background clips that may hold a real hazard (served by rsed.review.server, `rsed review background`).
// Each clip gets the hazards heard in it, "none" or "unsure"; every change is saved at once. Plain JS, no build step.
"use strict";

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fmt = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, "0")}`;
const MARK = { hazard: "!", none: "✓", unsure: "?" };
const RESULT = { todo: "Chưa nghe", hazard: "Có hazard", none: "Không có hazard", unsure: "Không chắc" };
const S = { doc: null, clips: [], verdicts: {}, view: [], cur: null, stopAt: null, saving: Promise.resolve() };
const audio = $("audio");
const verdict = c => S.verdicts[c.id] ?? { result: "", hazards: [], note: "" };
const names = ks => ks.map(k => S.doc.hazards[k]).join(", ");

function filtered() {
  const g = $("f-group").value, h = $("f-hazard").value, r = $("f-result").value;
  return S.clips.filter(c => (!g || c.group === g) && (!h || h in c.suspects) && (!r || (verdict(c).result || "todo") === r));
}
function store(c, change) {
  const v = S.verdicts[c.id] = { ...verdict(c), ...change };
  $("save").textContent = "đang lưu…";
  S.saving = S.saving.then(async () => {  // one at a time, in order
    const ok = await fetch(`/api/verdicts/${c.id}`, { method: "PUT", body: JSON.stringify(v) }).then(r => r.ok, () => false);
    $("save").textContent = ok ? "đã lưu" : "LƯU LỖI: app có còn chạy không?";
  });
  renderList(); renderVerdict();
}
function renderList() {
  $("list").innerHTML = S.view.map(c => {
    const v = verdict(c);
    return `<button data-id="${c.id}" class="item ${c === S.cur ? "cur" : ""} ${v.result ? "r-" + v.result : ""}">
      <span class="mark">${MARK[v.result] ?? "○"}</span><span class="t">${c.id} · nghi ${esc(names(Object.keys(c.suspects)))}</span>
      <small>${esc(v.result === "hazard" ? "Có: " + names(v.hazards) : S.doc.groups[c.group])}</small></button>`;
  }).join("") || `<p class="muted small">Không có đoạn nào khớp bộ lọc.</p>`;
  const n = r => S.clips.filter(c => verdict(c).result === r).length, done = n("hazard") + n("none") + n("unsure");
  $("progress").textContent = `Đã nghe ${done}/${S.clips.length} · có hazard: ${n("hazard")} · không chắc: ${n("unsure")}`;
  const pos = S.view.indexOf(S.cur);
  $("pos").textContent = pos >= 0 ? `${pos + 1} / ${S.view.length}` : "";
}
function renderVerdict() {
  const v = verdict(S.cur);
  document.querySelectorAll("#hazards button").forEach(b => {
    const on = v.hazards.includes(b.dataset.k);
    b.classList.toggle("on", on); b.setAttribute("aria-pressed", on); b.classList.toggle("suspect", b.dataset.k in S.cur.suspects);
  });
  $("r-none").classList.toggle("on", v.result === "none"); $("r-unsure").classList.toggle("on", v.result === "unsure");
  if (document.activeElement !== $("note")) $("note").value = v.note;
}
function open(c, start = true) {
  audio.pause(); $("note").blur();
  S.cur = c; S.stopAt = null;
  audio.src = `/data/${c.id}.mp3`;
  history.replaceState(null, "", `#${c.id}`);
  $("c-kicker").textContent = `Đoạn ${c.id} · ${S.doc.groups[c.group]}`;
  $("c-title").textContent = `Model nghi có: ${names(Object.keys(c.suspects))}`;
  $("c-img").src = `/data/${c.id}.png`;
  $("c-marks").innerHTML = Object.entries(c.suspects).map(([k, t]) =>
    `<div class="used" style="left:${t / c.duration * 100}%;width:${2 / c.duration * 100}%"><span>${esc(S.doc.hazards[k])}</span></div>`).join("");
  $("axis").innerHTML = Array.from({ length: Math.floor(c.duration / 2) + 1 }, (_, i) => `<span style="left:${i * 200 / c.duration}%">${i * 2}s</span>`).join("");
  renderList(); renderVerdict(); tick();
  document.querySelector("#list .cur")?.scrollIntoView({ block: "nearest" });
  if (start && $("auto").checked) play(0, null);
}
function step(d) {
  const next = S.view[S.view.indexOf(S.cur) + d];
  if (next) open(next);
}
function tick() {
  const c = S.cur;
  $("ph").style.left = `${Math.min(audio.currentTime || 0, c.duration) / c.duration * 100}%`;
  $("clock").textContent = `${fmt(audio.currentTime || 0)} / ${fmt(c.duration)}`;
}
function play(from, to) {
  audio.currentTime = from; S.stopAt = to;
  audio.play().catch(() => {});  // refused before the first click, or the clip was changed
  requestAnimationFrame(function loop() {
    tick();
    if (S.stopAt != null && audio.currentTime >= S.stopAt) { audio.pause(); S.stopAt = null; }
    if (!audio.paused) requestAnimationFrame(loop);
  });
}
function toggle(k) {
  const h = verdict(S.cur).hazards, hazards = h.includes(k) ? h.filter(x => x !== k) : [...h, k];
  store(S.cur, { hazards, result: hazards.length ? "hazard" : "" });
}
function finish(result) {
  store(S.cur, { hazards: [], result });
  if ($("auto").checked) step(1);
}
function playMark() {
  const t = Object.values(S.cur.suspects);
  play(Math.max(0, Math.min(...t) - 0.5), Math.min(S.cur.duration, Math.max(...t) + 2.5));
}

$("list").onclick = ev => { const b = ev.target.closest("button[data-id]"); if (b) open(S.clips.find(c => c.id === b.dataset.id)); };
for (const f of ["f-group", "f-hazard", "f-result"]) $(f).onchange = () => { S.view = filtered(); S.view.length && !S.view.includes(S.cur) ? open(S.view[0], false) : renderList(); };
$("prev").onclick = () => step(-1);
$("next").onclick = () => step(1);
$("play-full").onclick = () => play(0, null);
$("play-mark").onclick = playMark;
$("r-none").onclick = () => finish("none");
$("r-unsure").onclick = () => finish("unsure");
$("clear").onclick = () => store(S.cur, { hazards: [], result: "" });
$("note").onchange = ev => store(S.cur, { note: ev.target.value.trim() });
$("spec").onclick = ev => { const r = $("spec").getBoundingClientRect(); play(Math.max(0, (ev.clientX - r.left) / r.width * S.cur.duration), null); };
audio.onpause = audio.onseeked = audio.ontimeupdate = tick;
document.addEventListener("keydown", ev => {
  if (ev.target.matches("input[type=text], select") || ev.ctrlKey || ev.altKey || ev.metaKey) return;
  const k = ev.key.toLowerCase(), keys = Object.keys(S.doc.hazards);
  if (k === " ") { ev.preventDefault(); audio.paused ? play(0, null) : audio.pause(); }
  else if (k === "f") playMark();
  else if (k === "n") step(1);
  else if (k === "p") step(-1);
  else if (k === "u") finish("unsure");
  else if (k === "0") finish("none");
  else if (k >= "1" && k <= String(keys.length) && k.length === 1) toggle(keys[k - 1]);
});

(async () => {
  const get = u => fetch(u, { cache: "no-store" }).then(r => r.json());
  [S.doc, S.verdicts] = await Promise.all([get("/data/manifest.json"), get("/api/verdicts")]);
  S.clips = S.doc.clips;
  const options = (id, all, entries) => { $(id).innerHTML = `<option value="">${all}</option>` + entries.map(([k, t]) => `<option value="${k}">${esc(t)}</option>`).join(""); };
  options("f-group", "Tất cả", Object.entries(S.doc.groups)); options("f-hazard", "Mọi loại", Object.entries(S.doc.hazards)); options("f-result", "Tất cả", Object.entries(RESULT));
  $("hazards").innerHTML = Object.entries(S.doc.hazards).map(([k, t], i) => `<button data-k="${k}"><kbd>${i + 1}</kbd>${esc(t)}</button>`).join("");
  document.querySelectorAll("#hazards button").forEach(b => { b.onclick = () => toggle(b.dataset.k); });
  S.view = filtered();
  open(S.clips.find(c => c.id === location.hash.slice(1)) ?? S.clips.find(c => !verdict(c).result) ?? S.clips[0], false);
})();
