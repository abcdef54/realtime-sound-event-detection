// Optional second pass in the training reviewer. All edits are clip-relative.
const A = { label: "", spans: [], dirty: false, saving: false };
const focusReasons = ["Kính vỡ dài", "Bỏ sót 10/10", "Báo nhầm lặp lại"];
const current = () => S.clips[S.i];
const legacy = c => S.verdicts[c.fname]?.needs_confirmation;
const spanNames = {glass_break: "Kính vỡ", negative: "Dễ nhầm", normal: "Bình thường", drop: "Bỏ đoạn"};
const pending = c => c.reason && !S.verdicts[c.fname];

function auditFilter(value) {
  if (value === "legacy") return S.clips.filter(legacy);
  if (value === "focus") return S.clips.filter(c => pending(c) && focusReasons.includes(c.reason));
  if (value === "pending") return S.clips.filter(pending);
  if (value === "done") return S.clips.filter(c => S.verdicts[c.fname]);
  return S.clips.filter(c => !value || c.reason === value);
}
function auditProgress() {
  const left = S.clips.filter(pending);
  $("progress").textContent = `${S.clips.filter(legacy).length} cần xác nhận · Còn ${left.filter(c => focusReasons.includes(c.reason)).length} ưu tiên · ${left.length} cần kiểm tra`;
}
function auditLeave() {
  return !A.saving && (!A.dirty || confirm("Bỏ thay đổi chưa lưu của clip này?"));
}
function changed() {
  A.dirty = true;
  $("save").textContent = "Chưa lưu";
  $("feedback").textContent = "";
}
function auditLabel(kind) {
  A.label = labelOf(kind);
  document.querySelectorAll("#verdict button").forEach(b => b.classList.toggle("on", b.dataset.v === kind));
  changed();
}
function selection() {
  const a = $("start").valueAsNumber, b = $("end").valueAsNumber;
  return a >= 0 && a < b && b <= current().limit ? [a, b] : null;
}
function draw() {
  $("spec").querySelectorAll(".region").forEach(el => el.remove());
  function region([a, b, label], draft) {
    const div = document.createElement("div");
    div.className = draft ? "region draft" : "region " + label;
    div.style.left = `${100 * a / current().duration}%`;
    div.style.width = `${100 * (b - a) / current().duration}%`;
    $("spec").append(div);
  }
  $("spans").replaceChildren();
  A.spans.forEach((span, i) => {
    region(span, false);
    const listen = document.createElement("button"), remove = document.createElement("button");
    listen.textContent = `▶ ${span[0]} – ${span[1]} s`;
    listen.onclick = () => play(span[0], span[1]);
    const group = document.createElement("div"), select = document.createElement("select");
    group.className = "segment";
    select.setAttribute("aria-label", "Nhãn đoạn " + (i + 1));
    for (const [key, text] of Object.entries(spanNames)) select.add(new Option(text, key));
    select.value = span[2];
    select.className = "v-" + (span[2] === "glass_break" ? "keep" : span[2]);
    select.onchange = () => { span[2] = select.value; changed(); draw(); };
    remove.textContent = "×";
    remove.title = "Xóa đoạn này";
    remove.onclick = () => { A.spans.splice(i, 1); changed(); draw(); };
    group.append(listen, select, remove);
    $("spans").append(group);
  });
  if (selection()) region(selection(), true);
}
function draft(a = "", b = "") {
  $("start").value = a; $("end").value = b;
  draw();
}
function auditOpen(c) {
  const saved = S.verdicts[c.fname];
  A.spans = (saved?.segments ?? []).map(span => [...span]);
  auditLabel(c.label === "glass_break" ? "keep" : c.label);
  A.dirty = false;
  $("feedback").textContent = "";
  $("save").textContent = legacy(c) ? "Chờ xác nhận" : saved ? "Đã lưu" : "";
  $("legacy-warning").hidden = !legacy(c);
  $("commit").textContent = legacy(c) ? "Xác nhận và tiếp tục ↵" : "Lưu và tiếp tục ↵";
  $("start").max = $("end").max = c.limit;
  $("c-kicker").textContent = `${c.source} · ${c.reason || "Đã phân loại"} · ${c.split}`;
  $("whole").hidden = c.limit > 5;
  $("c-links").textContent = `${c.duration.toFixed(2)} s · Nhãn ban đầu: ${S.doc.text[c.label === "glass_break" ? "keep" : c.label] || "Bình thường"}`;
  if (c.limit < c.duration) $("c-links").textContent += ` · Chỉ dùng đến ${c.limit} s`;
  $("c-meta").insertAdjacentHTML("afterbegin", `<dt>Strix 3.6 báo kính vỡ</dt><dd>Home: ${esc(c.home || "—")} · Hospital: ${esc(c.hospital || "—")} (giây cuối cửa sổ, chỉ để tham khảo)</dd>`);
  draft();
}
function addSpan() {
  const span = selection();
  if (!span || A.spans.some(([a,b]) => a < span[1] && b > span[0])) {
    $("feedback").textContent = `Chọn đoạn không chồng lấn trong khoảng 0 – ${current().limit} s.`;
    return false;
  }
  A.spans.push([...span, A.label]);
  A.spans.sort((a,b) => a[0]-b[0]);
  changed(); draft();
  return true;
}
async function auditCommit() {
  if (A.saving) return;
  const c = current(), name = c.fname;
  if (($("start").value || $("end").value) && !addSpan()) return;
  if (!A.spans.length && A.label !== "drop") {
    $("feedback").textContent = "Kéo trên phổ để chọn đoạn âm thanh trước khi lưu.";
    return;
  }
  const body = {format: 2, label: A.label, note: $("note").value, segments: A.spans,
                version: S.verdicts[name]?.version ?? 0};
  A.saving = true;
  $("save").textContent = "Đang lưu…";
  $("clip").inert = true;
  try {
    const r = await fetch("/api/segments/" + encodeURIComponent(name), {method: "PUT", body: JSON.stringify(body)});
    if (!r.ok) throw Error(r.status === 409 ? "Clip đã thay đổi ở tab khác. Tải lại trang." : "Không lưu được đoạn đã chọn.");
    S.verdicts[name] = await r.json();
  } catch (err) {
    $("feedback").textContent = err.message;
    $("save").textContent = "Lỗi lưu";
    return;
  } finally {
    A.saving = false;
    $("clip").inert = false;
  }
  A.dirty = false;
  const next = S.view[S.view.indexOf(c) + 1];
  renderList();
  if ($("auto").checked && S.view.length && (next || !S.view.includes(c))) {
    openClip(S.clips.indexOf(next || S.view[0]));
    $("save").textContent = "Đã lưu clip trước";
  } else {
    renderClip();
    if (!S.view.length) $("feedback").textContent = "Đã xong nhóm này. Chọn nhóm khác ở bộ lọc.";
  }
}
function auditSetup() {
  document.body.classList.add("audit");
  // After mouse selection keep Enter available for saving. Keyboard focus still works.
  document.addEventListener("click", e => {
    if (e.detail && e.target.closest("button")) e.target.closest("button").blur();
  }, true);
  document.querySelector(".top .kicker").textContent = "DataSED · FSDKaggle2019 · FSD50K";
  $("title").textContent = "Kính vỡ · Đánh dấu thời gian";
  $("timing").hidden = $("confirm").hidden = false;
  $("hint").textContent = "Kéo chọn → chọn nhãn (1–4) → Thêm đoạn. Sửa nhãn từng đoạn ngay cạnh nút nghe. R nghe đoạn chọn, Space nghe cả clip, Enter lưu.";
  $("verdict").querySelector("span").textContent = "Nhãn cho đoạn mới";
  $("timing").querySelector(".bounds").before($("verdict"));
  $("timing").prepend($("hint"));
  const filter = $("f-verdict");
  filter.replaceChildren();
  for (const [k,v] of [["legacy","Xác nhận nhãn cũ"],["focus","Ưu tiên chưa xong"],["pending","Tất cả cần kiểm tra"],["done","Đã lưu mốc"],["","Tất cả clip"]]) {
    filter.add(new Option(v, k));
  }
  for (const reason of new Set(S.clips.map(c => c.reason).filter(Boolean))) filter.add(new Option(reason, reason));
  const target = S.clips.find(c => c.fname === location.hash.slice(1));
  let previous = ["legacy","focus","pending",""].find(k => target ? auditFilter(k).includes(target) : auditFilter(k).length);
  filter.value = previous;
  filter.onchange = () => {
    if (!auditLeave()) { filter.value = previous; return; }
    previous = filter.value;
    A.dirty = false;
    renderList();
    if (S.view.length) openClip(S.clips.indexOf(S.view[0]));
    else { audio.pause(); renderClip(); $("feedback").textContent = "Nhóm trống. Chọn nhóm khác."; }
  };
  $("note").onchange = null;
  $("note").oninput = changed;
  $("start").oninput = $("end").oninput = () => { changed(); draw(); };
  $("preview").onclick = () => {
    if (selection()) play(...selection());
    else $("feedback").textContent = "Chọn đoạn hợp lệ để nghe.";
  };
  $("add").onclick = addSpan;
  $("whole").onclick = () => { changed(); draft(0, current().limit); };
  $("reset").onclick = () => { changed(); draft(); };
  $("undo").onclick = () => { if (auditLeave()) renderClip(); };
  $("commit").onclick = auditCommit;
  window.addEventListener("beforeunload", e => {
    if (A.dirty || A.saving) { e.preventDefault(); e.returnValue = ""; }
  });
  const spec = $("spec");
  let anchor = null;
  const time = x => Math.min(current().limit, Math.max(0, Math.round(1000 * current().duration *
    (x - spec.getBoundingClientRect().left) / spec.getBoundingClientRect().width) / 1000));
  spec.onclick = null;
  spec.onpointerdown = e => {
    if (e.button !== 0) return;
    audio.pause(); anchor = e.clientX; spec.setPointerCapture(e.pointerId);
  };
  spec.onpointermove = e => {
    if (anchor === null || Math.abs(anchor-e.clientX) < 3) return;
    changed(); draft(time(Math.min(anchor,e.clientX)), time(Math.max(anchor,e.clientX)));
  };
  spec.onpointerup = e => {
    if (anchor === null) return;
    if (Math.abs(anchor-e.clientX) < 3) play(time(e.clientX), null);
    else spec.onpointermove(e);
    anchor = null;
  };
  spec.onpointercancel = () => { anchor = null; };
}
