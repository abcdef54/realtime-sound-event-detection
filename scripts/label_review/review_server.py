"""Tiny local listening app for reviewing audio labels (standard library only).

A review folder holds `items.json` ({"title", "options": [...], "items": [{"id", "audio", ...}]}) and
`audio/`. Decisions are written to `labels.csv` in the same folder on every click, so the page can be
closed and reopened at any time. Optionally, a segment (start/end in seconds) marks where in the clip the
sound actually is (empty = the whole clip). Items may carry a "todo" text, shown and filterable as "to review".

    python scripts/label_review/review_server.py results/hazard_review/fsd50k_alarm [--port 8765]

then open http://localhost:8765 in the Windows browser. Keys: 1-9 label the selected clip and move to the
next one, Space play/pause, J/K next/previous, U jump to the next unlabelled clip, [ and ] set the segment
start / end at the current playback position.
"""
import argparse
import csv
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

NAMES = {  # display names (Vietnamese) for known option keys; unknown keys are shown as they are
    "smoke_fire_alarm": "Báo khói / báo cháy",
    "car_alarm": "Báo động xe",
    "security_alarm": "Báo động chống trộm",
    "siren": "Còi (cứu thương, cảnh sát, cứu hỏa, phòng không)",
    "other_alarm": "Báo động khác (không phải hazard)",
    "not_alarm": "Không phải báo động",
    "unsure": "Không chắc",
    "use_hospital_like": "Dùng được — giống bệnh viện / trong nhà (đã dùng cho đợt duyệt CochlScene 26/11)",
    "use_hospital": "Dùng được — giống bệnh viện",
    "use_home": "Dùng được — giống trong nhà (căn nhà)",
    "use_other": "Dùng được — môi trường khác",
    "not_use": "Không nên dùng",
    "gunshot": "Tiếng súng",
    "explosion": "Tiếng nổ (bom, mìn, nổ lớn)",
    "fireworks": "Pháo hoa / pháo nổ",
    "other_impact": "Va đập khác (đóng cửa, rơi đồ, xoong nồi…)",
    "not_blast": "Không phải tiếng nổ / súng (sai nhãn)",
    "clear": "Nghe rõ tiếng súng",
    "faint": "Nghe thấy nhưng nhỏ / lẫn vào nền",
    "inaudible": "Không nghe thấy tiếng súng",
    "broken": "Mẫu trộn lỗi (méo, rè, chạm trần, sai)",
    "too_quiet": "Quá nhỏ so với thực tế",
    "realistic": "Mức to hợp lý",
    "too_loud": "Quá to so với thực tế",
    "should_alert": "Nghe rõ: hệ thống NÊN báo động",
    "miss_ok": "Quá nhỏ / mơ hồ: bỏ sót cũng chấp nhận được",
    "correct_label": "Đúng loại (đúng là tiếng lửa / tiếng la hét)",
    "wrong_label": "Sai nhãn (không phải loại này)",
    "ambiguous": "Có nhưng lẫn / không rõ ràng",
    "adult_cry": "Người lớn khóc (loại nguy hiểm mới)",
    "baby_cry": "Trẻ em / trẻ sơ sinh khóc (dữ liệu cho baby cry)",
    "not_crying": "Không phải tiếng khóc",
    "scream": "Tiếng hét (không khóc)",
    "speech_distress": "Nói / kêu hoảng loạn (không khóc, không hét)",
}

PAGE = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nghe và gán nhãn</title>
<style>
:root{color-scheme:light dark;--bg:#fafafa;--card:#fff;--fg:#1d1d1f;--mut:#6b6b70;--line:#ddd;--acc:#2563eb;--ok:#15803d}
@media (prefers-color-scheme:dark){:root{--bg:#161618;--card:#1f1f22;--fg:#ececf0;--mut:#9a9aa2;--line:#333;--acc:#60a5fa;--ok:#4ade80}}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,sans-serif;background:var(--bg);color:var(--fg)}
header{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
h1{font-size:17px;margin:0}.mut{color:var(--mut)}main{max-width:980px;margin:0 auto;padding:12px 16px 80px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}
.card.sel{outline:2px solid var(--acc)}.card.done{border-left:5px solid var(--ok)}
.todo{margin:6px 0;padding:4px 8px;border-radius:6px;background:rgba(234,179,8,.18);font-size:13px}
.reg{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px;font-size:13px}.reg b{min-width:110px}
.top{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.t{font-weight:600}
.badge{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 8px;color:var(--mut)}
audio{width:100%;margin:8px 0}.opts{display:flex;flex-wrap:wrap;gap:6px}
button{font:inherit;border:1px solid var(--line);background:transparent;color:var(--fg);border-radius:8px;padding:5px 10px;cursor:pointer}
button.on{background:var(--acc);border-color:var(--acc);color:#fff}input.note{width:100%;margin-top:8px;padding:5px 8px;border:1px solid var(--line);border-radius:8px;background:transparent;color:var(--fg)}
details{margin-top:6px}.small{font-size:13px}kbd{border:1px solid var(--line);border-radius:4px;padding:0 4px;font-size:12px}
</style></head><body>
<header><h1 id="title"></h1><span id="prog" class="mut"></span>
<label class="mut"><input type="checkbox" id="onlyopen"> chỉ hiện clip chưa gán</label>
<label class="mut"><input type="checkbox" id="onlytodo"> chỉ hiện clip cần xem lại</label>
<span class="mut small"><kbd>1</kbd>–<kbd>9</kbd> gán nhãn · <kbd>Space</kbd> nghe · <kbd>J</kbd>/<kbd>K</kbd> chuyển · <kbd>U</kbd> clip chưa gán · <kbd>[</kbd>/<kbd>]</kbd> đầu/cuối đoạn</span></header>
<main id="list"></main>
<script>
let D, sel = 0;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function load(){ D = await (await fetch("api/items")).json(); $("#title").textContent = D.title; render(); }
function visible(){ return D.items.filter(it => (!$("#onlyopen").checked || !(D.labels[it.id] || {}).label)
                                              && (!$("#onlytodo").checked || it.todo)); }
const fmt = x => (x === null || x === undefined || x === "") ? null : (+x).toFixed(2);
function regText(lab){ const s = fmt(lab.start), e = fmt(lab.end);
  return (s === null && e === null) ? "cả clip" : `${s ?? "0.00"} – ${e ?? "hết"} s`; }
function render(){
  const n = D.items.filter(it => (D.labels[it.id] || {}).label).length;
  $("#prog").textContent = `${n}/${D.items.length} đã gán`;
  $("#list").innerHTML = visible().map((it, i) => {
    const lab = D.labels[it.id] || {};
    return `<div class="card ${lab.label ? "done" : ""}" data-id="${esc(it.id)}" data-i="${i}">
      ${it.todo ? `<div class="todo">Cần xem lại: ${esc(it.todo)}</div>` : ""}
      <div class="top"><span class="t">${i + 1}. ${esc(it.title) || esc(it.id)}</span>
      <span class="badge">gợi ý: ${esc(D.names[it.suggested] || it.suggested || "")}</span></div>
      <div class="small mut">${esc(it.id)} · ${esc((it.labels || []).join(", "))}</div>
      <audio controls preload="none" src="audio/${encodeURIComponent(it.audio)}"></audio>
      <div class="opts">${D.options.map((o, k) => `<button data-o="${esc(o)}" class="${lab.label === o ? "on" : ""}">${k + 1}. ${esc(D.names[o] || o)}</button>`).join("")}</div>
      <div class="reg"><b>Đoạn có âm thanh: ${regText(lab)}</b>
        <button data-r="start">[ Đặt đầu</button><button data-r="end">] Đặt cuối</button>
        <button data-r="clear">Cả clip</button><button data-r="play">▶ Nghe đoạn</button></div>
      <input class="note" placeholder="ghi chú (không bắt buộc)" value="${esc(lab.note || "")}">
      <details class="small"><summary class="mut">tag và mô tả</summary>
        <div>${esc((it.tags || []).join(", "))}</div><p>${esc(it.description)}</p>
        <div class="mut">license: ${esc(it.license)} · uploader: ${esc(it.uploader)}</div></details></div>`;
  }).join("");
  select(Math.min(sel, visible().length - 1), false);
}
function cards(){ return [...document.querySelectorAll(".card")]; }
function select(i, scroll = true){
  const cs = cards(); if (!cs.length) return; sel = Math.max(0, Math.min(i, cs.length - 1));
  cs.forEach((c, k) => c.classList.toggle("sel", k === sel));
  if (scroll) cs[sel].scrollIntoView({block: "center", behavior: "smooth"});
}
async function save(id, label, note){
  const r = await fetch("api/label", {method: "POST", headers: {"Content-Type": "application/json"},
                                       body: JSON.stringify({id, label, note})});
  if (!r.ok) { alert("Lưu thất bại: " + await r.text()); return false; }
  D.labels = (await r.json()).labels; return true;
}
async function region(c, what){
  const id = c.dataset.id, a = c.querySelector("audio"), lab = D.labels[id] || {};
  let s = lab.start === "" || lab.start === undefined ? null : +lab.start, en = lab.end === "" || lab.end === undefined ? null : +lab.end;
  if (what === "play") { a.currentTime = s ?? 0; a.play(); const stop = () => { if (en !== null && a.currentTime >= en) { a.pause(); a.removeEventListener("timeupdate", stop); } };
    a.addEventListener("timeupdate", stop); return; }
  const t = Math.round(a.currentTime * 100) / 100;
  if (what === "start") { s = t; if (en !== null && en <= s) en = null; }
  if (what === "end") { en = t; if (s !== null && s >= en) s = null; }
  if (what === "clear") { s = null; en = null; }
  const r = await fetch("api/region", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({id, start: s, end: en})});
  if (!r.ok) { alert("Lưu thất bại: " + await r.text()); return; }
  D.labels = (await r.json()).labels; const i = +c.dataset.i; render(); select(i, false);
}
document.addEventListener("click", async e => {
  const rb = e.target.closest("button[data-r]"); if (rb) { await region(rb.closest(".card"), rb.dataset.r); return; }
  const b = e.target.closest("button[data-o]"); if (!b) { const c = e.target.closest(".card"); if (c) select(+c.dataset.i, false); return; }
  const c = b.closest(".card"); const note = c.querySelector(".note").value;
  if (await save(c.dataset.id, b.dataset.o, note)) { const i = +c.dataset.i; render(); select($("#onlyopen").checked || $("#onlytodo").checked ? i : i + 1); }
});
document.addEventListener("change", async e => {
  if (e.target.id === "onlyopen" || e.target.id === "onlytodo") { sel = 0; render(); return; }
  if (e.target.classList.contains("note")) { const c = e.target.closest(".card"); const lab = D.labels[c.dataset.id];
    if (lab && lab.label) await save(c.dataset.id, lab.label, e.target.value); }
});
document.addEventListener("keydown", async e => {
  if (e.target.tagName === "INPUT" && e.target.type !== "checkbox") return;
  const c = cards()[sel]; if (!c) return;
  if (e.key === " ") { e.preventDefault(); const a = c.querySelector("audio"); document.querySelectorAll("audio").forEach(x => x !== a && x.pause()); a.paused ? a.play() : a.pause(); }
  else if (e.key === "j" || e.key === "J") select(sel + 1);
  else if (e.key === "k" || e.key === "K") select(sel - 1);
  else if (e.key === "u" || e.key === "U") { const i = cards().findIndex((x, k) => k > sel && !(D.labels[x.dataset.id] || {}).label); if (i >= 0) select(i); }
  else if (e.key === "[") region(c, "start");
  else if (e.key === "]") region(c, "end");
  else if (/^[1-9]$/.test(e.key) && +e.key <= D.options.length) {
    const b = c.querySelectorAll("button[data-o]")[+e.key - 1]; b.click();
  }
});
load();
</script></body></html>"""


class Review:
    def __init__(self, folder: Path, labels_file: Path):
        data = json.loads((folder / "items.json").read_text())
        self.title, self.options, self.items = data.get("title", folder.name), data["options"], data["items"]
        self.ids = {it["id"] for it in self.items}
        self.audio = (folder / "audio").resolve()
        self.labels_file = labels_file
        self.lock = threading.Lock()
        self.labels = {}
        if labels_file.exists():
            with open(labels_file, newline="") as f:
                self.labels = {r["id"]: {"label": r["label"], "note": r["note"], "start": r.get("start", ""),
                                         "end": r.get("end", ""), "updated": r["updated"]}
                               for r in csv.DictReader(f)}

    def _entry(self, item_id: str) -> dict:
        if item_id not in self.ids:
            raise ValueError("unknown id")
        return self.labels.setdefault(item_id, {"label": "", "note": "", "start": "", "end": "", "updated": ""})

    def set(self, item_id: str, label: str, note: str):
        if label not in self.options:
            raise ValueError("unknown label")
        with self.lock:
            self._entry(item_id).update(label=label, note=note.strip(), updated=time.strftime("%Y-%m-%d %H:%M:%S"))
            self._write()

    def set_region(self, item_id: str, start, end):
        s = "" if start is None else f"{float(start):.2f}"
        e = "" if end is None else f"{float(end):.2f}"
        if s and e and float(s) >= float(e):
            raise ValueError("start must be before end")
        with self.lock:
            self._entry(item_id).update(start=s, end=e, updated=time.strftime("%Y-%m-%d %H:%M:%S"))
            self._write()

    def _write(self):
        tmp = self.labels_file.with_suffix(".csv.tmp")
        with open(tmp, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "label", "note", "start", "end", "updated"])
            for it in self.items:  # keep the item order
                lab = self.labels.get(it["id"])
                if lab and (lab["label"] or lab["start"] or lab["end"]):
                    w.writerow([it["id"], lab["label"], lab["note"], lab["start"], lab["end"], lab["updated"]])
        os.replace(tmp, self.labels_file)


def handler(review: Review, page: str = PAGE):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def send(self, code, body: bytes, ctype: str, extra=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self.send(200, page.encode(), "text/html; charset=utf-8")
            if path == "/api/items":
                body = {"title": review.title, "options": review.options, "items": review.items,
                        "labels": review.labels, "names": NAMES}
                return self.send(200, json.dumps(body, ensure_ascii=False).encode(), "application/json")
            if path.startswith("/audio/"):
                from urllib.parse import unquote
                f = (review.audio / unquote(path[len("/audio/"):])).resolve()
                if f.parent != review.audio or not f.is_file():
                    return self.send(404, b"not found", "text/plain")
                data = f.read_bytes()
                m = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
                if m and (m.group(1) or m.group(2)):
                    start = int(m.group(1)) if m.group(1) else len(data) - int(m.group(2))
                    end = int(m.group(2)) if m.group(1) and m.group(2) else len(data) - 1
                    end = min(end, len(data) - 1)
                    return self.send(206, data[start:end + 1], "audio/wav",
                                     {"Accept-Ranges": "bytes", "Content-Range": f"bytes {start}-{end}/{len(data)}"})
                return self.send(200, data, "audio/wav", {"Accept-Ranges": "bytes"})
            return self.send(404, b"not found", "text/plain")

        def do_POST(self):
            if self.path not in ("/api/label", "/api/region"):
                return self.send(404, b"not found", "text/plain")
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                if self.path == "/api/label":
                    review.set(str(body["id"]), str(body["label"]), str(body.get("note", "")))
                else:
                    review.set_region(str(body["id"]), body.get("start"), body.get("end"))
            except (ValueError, KeyError) as e:
                return self.send(400, str(e).encode(), "text/plain")
            return self.send(200, json.dumps({"labels": review.labels}, ensure_ascii=False).encode(), "application/json")
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path, help="folder with items.json and audio/")
    ap.add_argument("--labels", type=Path, default=None, help="default: <folder>/labels.csv")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    review = Review(args.folder, args.labels or args.folder / "labels.csv")
    server = ThreadingHTTPServer((args.host, args.port), handler(review))
    print(f"{len(review.items)} clips, {len(review.labels)} already labelled -> {review.labels_file}")
    print(f"open http://localhost:{args.port}  (Ctrl+C to stop)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
