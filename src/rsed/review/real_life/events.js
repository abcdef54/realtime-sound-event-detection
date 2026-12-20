// Shared event viewer. Times use seconds from the start of the recording.
"use strict";
async function reviewEvents() {
  const query = new URLSearchParams(location.search);
  const $ = id => document.getElementById(id);
  const get = async path => {
    const response = await fetch(path);
    if (!response.ok) throw new Error("Không đọc được kết quả của bản ghi.");
    return response.json();
  };
  const clips = await get("/api/recordings");
  if (!clips.length) throw new Error("Thêm bản ghi ở tab 3 hoặc nhấn S để chạy mẫu.");
  const clip = clips.find(c => c.slug === decodeURIComponent(location.hash.slice(1).split("/")[0])) || clips[0];
  const slug = encodeURIComponent(clip.slug);
  const file = clip.results.includes(query.get("source")) ? query.get("source") : clip.results[0];
  const source = encodeURIComponent(file || "");
  function go(id, name, profile) {
    const params = new URLSearchParams({clip:id});
    if (name) params.set("source", name);
    if (profile) params.set("profile", profile);
    location.assign("events.html?" + params + "#" + encodeURIComponent(id));
  }
  $("clips").replaceChildren(...clips.map(c => new Option(c.title || c.slug, c.slug)));
  $("clips").value = clip.slug;
  $("clips").onchange = e => go(e.target.value);
  $("runs").replaceChildren(...clip.results.map(f => new Option(f.replace(/^model_|\.json$/g, ""), f)));
  $("runs").value = file || "";
  $("runs").onchange = e => go(clip.slug, e.target.value);
  const [meta, run, labels] = await Promise.all([get("/data/" + slug + "/meta.json"),
    file ? get("/api/events/" + slug + "/" + source) : null, get("/api/labels/" + slug)]);
  if (!run) {
    $("title").textContent = clip.title || clip.slug;
    $("detail").textContent = "Chạy mô hình cho bản ghi này ở tab 3 để xem kết quả.";
    return;
  }
  $("runs").selectedOptions[0].textContent = [run.detector.id, run.detector.version, run.hardware].filter(Boolean).join(" · ");
  const profile = run.profiles?.includes(query.get("profile")) ? query.get("profile") : "";
  $("profile").replaceChildren(new Option("Tất cả", ""), ...(run.profiles || []).map(p => new Option(p, p)));
  $("profile").value = profile;
  $("profile").onchange = e => go(clip.slug, file, e.target.value);
  if (file.startsWith("model_")) {
    $("native").hidden = false;
    $("native").href = "/?" + new URLSearchParams({source:file.slice(6,-5), profile}) + "#" + slug;
  }
  const annotations = Object.assign({slug:clip.slug, events:[], parts:{}, verdicts:{}}, labels || {});
  const classes = run.classes || [...new Set(run.events.map(e => e.label))];
  $("classes").replaceChildren(...classes.map(k => new Option(k,k)));
  async function save(events) {
    const body = {...annotations, events};
    const response = await fetch("/api/labels/" + slug, {method:"PUT",
      headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
    if (!response.ok) { $("message").textContent = "Không lưu được nhãn."; return; }
    annotations.events = events;
    renderLabels();
    $("message").textContent = "Đã lưu nhãn trong dự án.";
  }
  function renderLabels() {
    $("labels").replaceChildren(...annotations.events.map((e,i) => {
      const row = document.createElement("p");
      row.textContent = [e.hazard, e.start, "–", e.end, "s "].join(" ");
      const remove = document.createElement("button");
      remove.textContent = "Xóa";
      remove.onclick = () => { if (confirm("Xóa nhãn này?")) save(annotations.events.filter((_,j) => i !== j)); };
      row.append(remove);
      return row;
    }));
  }
  renderLabels();
  $("annotation").onsubmit = event => {
    event.preventDefault();
    const start = $("begin").valueAsNumber, end = $("end").valueAsNumber, hazard = $("classes").value;
    if (!hazard || !(0 <= start && start < end && end <= meta.duration)) {
      $("message").textContent = "Chọn khoảng thời gian hợp lệ trong bản ghi.";
      return;
    }
    save([...annotations.events, {id:crypto.randomUUID(), hazard, start, end, note:""}]);
  };
  const p = run.performance || {};
  $("performance").textContent = [run.hardware, run.runtime, p.elapsed_ms != null && p.elapsed_ms.toFixed(1)+" ms",
    p.process_peak_bytes && "RSS "+(p.process_peak_bytes/1048576).toFixed(1)+" MiB",
    p.invoke_ms != null && "ESP32 "+p.invoke_ms.toFixed(1)+" ms", p.cache_hit && "cache"].filter(Boolean).join(" · ");
  const audio = document.querySelector("audio");
  const when = event => event.alert_s ?? event.start_s;
  const chosen = run.events[query.get("event")];
  const events = run.events.filter(e => !profile || e.profile === profile).sort((a, b) => when(a) - when(b));
  $("title").textContent = meta.title || meta.slug;
  $("identity").textContent = ["RSED", run.detector.id, run.detector.version].join("  /  ");
  let part, selected, active;
  const video = $("video");
  function showVideo(found) {
    video.hidden = false;
    video.src = "/data/" + slug + "/" + encodeURIComponent(found.file);
    audio.onplay = () => { sync(); video.play().catch(() => {}); };
    audio.onpause = () => video.pause();
    audio.onratechange = () => { video.playbackRate = audio.playbackRate; };
    if (!audio.paused) audio.onplay();
  }
  if (meta.video?.file) showVideo(meta.video);
  else lateVideo(slug, () => true, text => { $("video-note").textContent = text; }, showVideo);
  function sync() {
    if (!part) return;
    const time = part.start + audio.currentTime;
    if (!video.hidden && Math.abs(video.currentTime - time) > .12) video.currentTime = time;
    const item = (run.windows || []).find(w => w.start_s <= time && time < w.end_s && (!profile || w.profile === profile));
    $("window").textContent = item ? item.start_s + " – " + item.end_s + " s · " +
      classes.map((k,i) => k + " " + item.values[i].toFixed(3)).join(" · ") : "";
  }
  audio.onseeked = sync;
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
    $("begin").value = event.start_s;
    $("end").value = Math.min(event.end_s, meta.duration);
    $("classes").value = event.label;
    $("span").hidden = false;
    active?.removeAttribute("aria-current");
    active = button;
    button.setAttribute("aria-current", "true");
    $("detail").textContent = [event.label, event.profile, ...(event.evidence || [])].filter(Boolean).join("  ·  ");
    seek(when(event), play);
  }
  audio.ontimeupdate = () => { sync(); $("cursor").style.left = fraction(part.start + audio.currentTime) * 100 + "%"; };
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
