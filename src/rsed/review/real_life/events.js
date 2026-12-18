// Read-only event review. All times in the result are relative to the full recording.
"use strict";
async function reviewEvents() {
  const query = new URLSearchParams(location.search);
  const slug = encodeURIComponent(location.hash.slice(1).split("/")[0]);
  const source = encodeURIComponent(query.get("source"));
  const $ = id => document.getElementById(id);
  const get = async path => {
    const response = await fetch(path);
    if (!response.ok) throw new Error("Không đọc được kết quả của bản ghi.");
    return response.json();
  };
  const [meta, run] = await Promise.all([get(`/data/${slug}/meta.json`), get(`/api/events/${slug}/${source}`)]);
  const audio = document.querySelector("audio");
  const when = event => event.alert_s ?? event.start_s;
  const chosen = run.events[query.get("event")];
  const events = run.events.sort((a, b) => when(a) - when(b));
  $("title").textContent = meta.title || meta.slug;
  $("identity").textContent = ["RSED", run.detector.id, run.detector.version].join("  /  ");
  let part, selected, active;
  const fraction = time => Math.max(0, Math.min(1, (time - part.start) / (part.end - part.start)));
  function seek(time, play) {
    const next = meta.parts.find(p => time >= p.start && time < p.end) || meta.parts.at(-1);
    if (part !== next) {
      part = next;
      const url = key => `/data/${slug}/${encodeURIComponent(part[key])}`;
      audio.src = url("audio");
      $("wave").querySelector("img").src = url("image");
      $("range").textContent = `Phần ${part.index}  ·  ${part.start.toFixed(2)} – ${part.end.toFixed(2)} s`;
    }
    if (selected) {
      $("span").style.left = fraction(selected.start_s) * 100 + "%";
      $("span").style.right = (1 - fraction(selected.end_s)) * 100 + "%";
    }
    audio.currentTime = Math.max(0, Math.min(time, part.end - 0.001) - part.start);
    if (play) audio.play().catch(() => {});
  }
  function select(event, button, play) {
    selected = event;
    $("span").hidden = false;
    active?.removeAttribute("aria-current");
    active = button;
    button.setAttribute("aria-current", "true");
    $("detail").textContent = [event.label, event.profile, ...(event.evidence || [])].filter(Boolean).join("  ·  ");
    seek(when(event), play);
  }
  audio.ontimeupdate = () => { $("cursor").style.left = fraction(part.start + audio.currentTime) * 100 + "%"; };
  audio.onended = () => { if (part.end < meta.duration) seek(part.end, true); };
  $("wave").onclick = e => {
    const rect = $("wave").getBoundingClientRect();
    seek(part.start + (e.clientX - rect.left) / rect.width * (part.end - part.start), true);
  };
  for (const event of events) {
    const b = document.createElement("button");
    b.textContent = [`${event.start_s} – ${event.end_s} s`, event.label, event.profile,
      event.score == null ? "" : `${run.score_kind} ${event.score}`].filter(Boolean).join("   ·   ");
    b.onclick = () => select(event, b, true);
    $("events").append(b);
  }
  if (!meta.parts?.length) throw new Error("Bản ghi thiếu âm thanh và phổ âm.");
  const requested = query.has("t") ? Number(query.get("t")) : null;
  const index = chosen ? events.indexOf(chosen) : events.findIndex(e =>
    Math.abs(when(e) - requested) < 0.0001 && (e.profile || "") === query.get("profile"));
  if (!events.length || (index < 0 && Number.isFinite(requested))) {
    $("span").hidden = true;
    $("detail").textContent = events.length ? "Không có cảnh báo tại mốc đã chọn." : "Không có sự kiện trong bản ghi.";
    seek(Number.isFinite(requested) ? requested : 0, false);
    return;
  }
  const initial = Math.max(0, index);
  select(events[initial], $("events").children[initial], false);
  active.scrollIntoView({block: "nearest"});
}
reviewEvents().catch(error => { document.getElementById("title").textContent = error.message; });
