"use strict";
const $ = id => document.getElementById(id);
const data = JSON.parse($("data").textContent);
const paired = data.runs.length === 2;
const images = $("media").querySelectorAll("img"), tracks = $("media").querySelectorAll("audio");
const parts = data.parts.map(([start, end], i) => ({
  start, end, image: images[i], audio: tracks[i]
}));
const words = {
  report: ["Recording report", "Báo cáo bản ghi"], print: ["Print", "In"],
  timeline: ["Detection timeline", "Dòng thời gian"], detections: ["Detections", "Phát hiện"],
  withAudio: ["Audio included", "Có âm thanh"], silent: ["Audio omitted", "Không kèm âm thanh"],
  prev: ["← Previous", "← Trước"], next: ["Next →", "Tiếp →"], play: ["▶ Play", "▶ Phát"], pause: ["Ⅱ Pause", "Ⅱ Tạm dừng"],
  prevPart: ["Previous segment", "Phần trước"], nextPart: ["Next segment", "Phần tiếp"],
  segment: ["Part", "Phần"], profile: ["Profile", "Môi trường"], sound: ["Sound", "Loại âm"],
  allProfiles: ["All profiles", "Mọi môi trường"], allSounds: ["All sounds", "Mọi loại âm"],
  diff: ["Device differences only", "Chỉ hiển thị khác biệt giữa hai thiết bị"],
  empty: ["No detections match these filters.", "Không có phát hiện phù hợp."],
  none: ["No detections in this recording.", "Không có phát hiện trong bản ghi."],
  time: ["Alert time", "Thời điểm"], interval: ["Interval (s)", "Khoảng thời gian (giây)"],
  score: ["Score", "Điểm"], match: ["Both devices", "Cả hai thiết bị"], device: ["Detected by", "Thiết bị báo"],
  note: ["Matched by sound, profile and exact alert time.", "Đối chiếu theo loại âm, môi trường và thời điểm báo chính xác."],
  single: ["Select a time to inspect the detection.", "Chọn thời điểm để xem phát hiện."],
  seek: ["Recording position", "Vị trí trong bản ghi"], speed: ["Playback speed", "Tốc độ phát"],
  hint: ["Click the spectrogram to seek", "Chọn vị trí trên phổ âm"],
  offline: ["Offline report", "Báo cáo ngoại tuyến"], spectrum: ["Log-mel spectrogram", "Phổ âm log-mel"],
  error: ["Could not play the audio.", "Không thể phát âm thanh."],
  padded: ["Some alerts fall after the audio ends because the detector uses padded windows.",
           "Một số cảnh báo nằm sau cuối bản ghi vì mô hình thêm khoảng lặng cho đủ cửa sổ."],
  home: ["Quiet", "Yên tĩnh"], hospital: ["Hospital", "Bệnh viện"]
};
const sounds = {
  glass_break:["Glass break","Kính vỡ"], scream:["Scream","Tiếng hét"], adult_cry:["Adult cry","Người lớn khóc"],
  baby_cry:["Baby cry","Em bé khóc"], dog_bark:["Dog bark","Chó sủa"], alarm:["Alarm","Chuông báo"],
  siren:["Siren","Còi báo động"], explosion:["Explosion","Tiếng nổ"]
};
let lang = data.lang, part, current = 0, selected, filtered = [];
const local = pair => pair[lang === "vi" ? 1 : 0];
const t = key => local(words[key]);
const sound = label => Object.hasOwn(sounds, label) ? local(sounds[label]) : label;
const profile = id => ["home", "hospital"].includes(id) ? t(id) : id || "—";
function stamp(time) {
  const ms = Math.round(time * 1000);
  return String(Math.floor(ms / 60000)).padStart(2, "0") + ":" + ((ms % 60000) / 1000).toFixed(3).padStart(6, "0");
}
function element(tag, text) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  return el;
}

// Each row represents one sound at one onset in one profile. Retain duplicate detections.
const rows = [], unmatched = new Map();
data.runs.forEach((run, side) => {
  for (const event of run.events) {
    const time = event.alert_s ?? event.start_s;
    const key = JSON.stringify([event.profile, event.label, time]);
    let row = side === 1 && unmatched.get(key)?.shift();
    if (!row) {
      row = {time, label:event.label, profile:event.profile, events:[]};
      rows.push(row);
      if (!side && paired) {
        if (!unmatched.has(key)) unmatched.set(key, []);
        unmatched.get(key).push(row);
      }
    }
    row.events[side] = event;
    row.both = Boolean(row.events[0] && row.events[1]);
  }
});
rows.sort((a, b) => a.time - b.time);
const padded = rows.some(row => row.time > data.duration);
const running = () => Boolean(part?.audio && !part.audio.paused);
function paint() {
  $("time").textContent = stamp(current);
  $("seek").value = current;
  $("needle").style.left = Math.min(99.8, 100 * (current-part.start)/(part.end-part.start)) + "%";
  $("play").textContent = running() ? t("pause") : t("play");
}
function draw() {
  $("from").textContent = stamp(part.start);
  $("to").textContent = stamp(part.end);
  $("segment").textContent = t("segment") + " " + (parts.indexOf(part)+1) + " / " + parts.length;
  $("prevPart").disabled = part === parts[0];
  $("nextPart").disabled = part === parts.at(-1);
  part.image.alt = t("spectrum");
  $("spectrum").replaceChildren(part.image);
  const lanes = data.runs.map((run, side) => {
    const lane = element("div");
    lane.className = "lane";
    const onsets = new Map();
    for (const row of filtered) {
      const event = row.events[side];
      if (!event) continue;
      if (row.time >= part.start && (row.time < part.end || part === parts.at(-1))) {
        if (!onsets.has(row.time)) onsets.set(row.time, []);
        onsets.get(row.time).push(row);
      }
      if (event.end_s <= part.start || event.start_s >= part.end) continue;
      const begin = Math.max(part.start, event.start_s), end = Math.min(part.end, event.end_s);
      const marker = element("i");
      marker.className = row === selected ? "mark active" : "mark";
      marker.title = stamp(row.time) + " · " + sound(row.label) + " · " + profile(row.profile);
      marker.style.left = 100 * (begin-part.start)/(part.end-part.start) + "%";
      marker.style.width = 100 * (end-begin)/(part.end-part.start) + "%";
      marker.onclick = e => { e.stopPropagation(); choose(row); };
      lane.append(marker);
    }
    for (const [time, group] of onsets) {
      const tick = element("i");
      tick.className = group.includes(selected) ? "onset active" : "onset";
      tick.style.left = Math.min(99.7, 100 * (time-part.start)/(part.end-part.start)) + "%";
      tick.title = stamp(time) + " · " + group.map(row => sound(row.label)).join(", ");
      tick.onclick = e => {
        e.stopPropagation();
        choose(group[(group.indexOf(selected) + 1) % group.length]);
      };
      lane.append(tick);
    }
    lane.append(element("span", run.device));
    return lane;
  });
  $("lanes").replaceChildren(...lanes);
}
function play() {
  const audio = part.audio;
  audio.playbackRate = parseFloat($("speed").value);
  audio.play().catch(error => {
    if (error.name !== "AbortError") $("message").textContent = t("error");
  });
}
function seek(time, resume = running()) {
  current = Math.min(Math.max(time, 0), data.duration);
  const next = parts.find(p => current < p.end) || parts.at(-1);
  if (part !== next) {
    part?.audio?.pause();
    part = next;
    draw();
  }
  if (part.audio) {
    part.audio.currentTime = Math.max(0, current - part.start);
    if (resume) play();
  }
  paint();
}
for (const p of parts) {
  if (!p.audio) continue;
  p.audio.onplay = p.audio.onpause = paint;
  p.audio.ontimeupdate = () => {
    if (p !== part) return;
    current = Math.min(p.end, p.start + p.audio.currentTime);
    paint();
  };
  p.audio.onended = () => {
    if (p !== part) return;
    if (p !== parts.at(-1)) seek(p.end, true);
    else { current = data.duration; paint(); }
  };
}
function choose(row, scroll = true) {
  selected?.tr.classList.remove("selected");
  selected = row;
  row.tr.classList.add("selected");
  if (scroll) {
    const list = $("list");
    list.scrollTop += row.tr.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight/2;
  }
  const previous = part;
  seek(row.time);
  if (part === previous) draw();
  navigation();
}
function navigation() {
  const index = filtered.indexOf(selected);
  $("prev").disabled = index <= 0;
  $("next").disabled = index >= filtered.length - 1;
}
function fill() {
  const site = $("profile").value, label = $("sound").value;
  filtered = rows.filter(r => (!site || r.profile === site) && (!label || r.label === label)
    && (!$("only").checked || !r.both));
  if (!filtered.includes(selected)) selected = undefined;
  const cols = [t("time"), t("sound"), t("profile"), t("interval")];
  const score = !paired && rows.some(r => r.events[0].score != null);
  if (paired) cols.push(t("device"));
  if (score) cols.push(t("score") + " · " + data.runs[0].score_kind);
  $("columns").replaceChildren(...cols.map(c => element("th", c)));
  const body = document.createDocumentFragment();
  filtered.forEach(row => {
    const tr = row.tr = element("tr");
    if (paired && !row.both) tr.classList.add("changed");
    if (row === selected) tr.classList.add("selected");
    const cell = element("td"), link = element("button", stamp(row.time));
    cell.append(link);
    tr.append(cell, element("td", sound(row.label)), element("td", profile(row.profile)));
    const intervals = row.events.map(e => e.start_s.toFixed(3) + " – " + e.end_s.toFixed(3));
    const span = element("td");
    if (row.both && intervals[0] !== intervals[1]) {
      intervals.forEach((v, i) => span.append(element("div", data.runs[i].device + "  " + v)));
    } else span.textContent = intervals[0] || intervals[1];
    tr.append(span);
    if (paired) tr.append(element("td", row.both ? t("match") : row.events[0] ? "PC" : "ESP32"));
    if (score) tr.append(element("td", row.events[0].score?.toFixed(4) ?? "—"));
    [...tr.cells].forEach((cell, i) => { cell.dataset.field = cols[i]; });
    tr.onclick = () => choose(row, false);
    body.append(tr);
  });
  document.querySelector("tbody").replaceChildren(body);
  $("count").textContent = filtered.length + " / " + rows.length;
  $("empty").hidden = filtered.length > 0;
  $("empty").textContent = t(rows.length ? "empty" : "none");
  navigation();
  draw();
}
function options(id, values, display, all) {
  const previous = $(id).value;
  $(id).replaceChildren(new Option(t(all), ""), ...[...new Set(values)].map(v => new Option(display(v), v)));
  $(id).value = previous;
}
function render() {
  document.documentElement.lang = lang;
  document.title = data.title + " · RSED";
  $("title").textContent = data.title;
  document.querySelectorAll("[data-i]").forEach(e => e.textContent = t(e.dataset.i));
  for (const id of ["prevPart","nextPart","seek","speed","profile","sound"]) {
    $(id).setAttribute("aria-label", t(id));
    $(id).title = t(id);
  }
  $("lang").textContent = lang === "vi" ? "English" : "Tiếng Việt";
  $("details").replaceChildren(...data.runs.map(run => element("div",
    [run.device, run.detector, run.version, run.runtime, run.profiles.map(profile).join(", ")].filter(Boolean).join("   ·   "))));
  $("build").textContent = "RSED " + data.version + "   ·   " + data.date;
  $("privacy").textContent = t(data.audio ? "withAudio" : "silent");
  $("privacy").classList.toggle("audio", data.audio);
  $("diff").hidden = !paired;
  $("note").textContent = t(paired ? "note" : "single");
  $("message").textContent = padded ? t("padded") : "";
  $("total").textContent = stamp(data.duration);
  options("profile", data.runs.flatMap(run => run.profiles), profile, "allProfiles");
  options("sound", rows.map(row => row.label), sound, "allSounds");
  paint();
  fill();
}
$("seek").max = data.duration;
$("seek").oninput = () => seek(Number($("seek").value));
$("prevPart").onclick = () => seek(parts[parts.indexOf(part)-1].start);
$("nextPart").onclick = () => seek(part.end);
$("prev").onclick = () => choose(filtered[filtered.indexOf(selected)-1]);
$("next").onclick = () => choose(filtered[filtered.indexOf(selected)+1]);
$("profile").onchange = $("sound").onchange = $("only").onchange = fill;
$("plot").onclick = e => {
  const rect = $("plot").getBoundingClientRect();
  seek(part.start + (part.end - part.start) * (e.clientX-rect.left)/rect.width);
};
$("speed").hidden = $("play").hidden = !data.audio;
$("speed").onchange = () => { part.audio.playbackRate = parseFloat($("speed").value); };
$("play").onclick = () => {
  if (running()) part.audio.pause();
  else if (current >= data.duration) seek(0, true);
  else play();
};
$("print").onclick = () => window.print();
$("lang").onclick = () => { lang = lang === "en" ? "vi" : "en"; render(); };
part = parts[0];
render();
