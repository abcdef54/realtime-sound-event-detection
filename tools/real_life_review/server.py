"""Local review app for real-world recordings: listen, see Strix 2's decisions, label the hazards.

    python3 tools/real_life_review/server.py            # then open http://127.0.0.1:8765

Serves the app (this folder), the prepared recordings (results/real_life/<slug>/, written by
scripts/real_life_run.py) and reads/writes the labels in research/real_life_labels/<slug>.json.
Standard library only; listens on 127.0.0.1.

Removing a recording (too noisy, or not used for another reason) does not delete anything: its folder
results/real_life/<slug>/, its source audio (data/real_life/...), its Generation 3 features
(results/gen3/feat_real_life__<slug>.npz) and its labels are moved to results/real_life_removed/<slug>/, so the
app, `real_life_run.py ... all` and the scripts that loop over the real-life features no longer see it. The reason is
kept in research/real_life_removed.json. Restoring moves everything back. A clip cut from a long video
(scripts/real_life_video.py) takes its clip audio and sidecar along; the long video itself stays.

Video: results/real_life/<slug>/video.mp4 (scripts/real_life_video.py), silent and on the recording's timeline; the app
plays it muted in step with the audio. Files are served with byte ranges so the browser can seek in it.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import shutil
import tempfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = Path(__file__).resolve().parent
# RSED_REVIEW_SET=false_alarms: the false-alarm review (scripts/false_alarm_review.py), with its own folders, so it
# never mixes with the real-life recordings (run it on another port, e.g. --port 8767)
_SET = os.environ.get("RSED_REVIEW_SET", "real_life")
DATA = ROOT / f"results/{_SET if _SET != 'false_alarms' else 'false_alarm_review'}"
LABELS = ROOT / f"research/{_SET if _SET != 'false_alarms' else 'false_alarm_review'}_labels"
REMOVED = ROOT / f"results/{_SET if _SET != 'false_alarms' else 'false_alarm_review'}_removed"
REMOVED_LOG = ROOT / f"research/{_SET if _SET != 'false_alarms' else 'false_alarm_review'}_removed.json"
GEN3 = ROOT / "results/gen3"
SLUG = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


def write_json(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, suffix=".tmp", delete=False, encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(f.name, path)


def removed_log() -> list:
    return json.loads(REMOVED_LOG.read_text()) if REMOVED_LOG.exists() else []


def files_of(slug: str) -> list[tuple[Path, str]]:
    """(current path, name inside results/real_life_removed/<slug>/) of everything that belongs to one recording."""
    out = [(DATA / slug, "results"), (LABELS / f"{slug}.json", "labels.json"),
           (GEN3 / f"feat_real_life__{slug}.npz", f"feat_real_life__{slug}.npz")]
    meta = DATA / slug / "meta.json"
    if meta.exists():
        src = ROOT / json.loads(meta.read_text())["source_file"]
        out += [(src, "source/" + src.name), (src.with_name(src.name + ":Zone.Identifier"), "source/" + src.name + ":Zone.Identifier")]
        if src.parent.name == "clips":  # a clip of a long video: its sidecar (source video, start, end)
            out.append((src.with_suffix(".json"), "source/" + src.with_suffix(".json").name))
    return out


def remove(slug: str, reason: str) -> dict:
    meta = json.loads((DATA / slug / "meta.json").read_text())
    dest = REMOVED / slug
    if dest.exists():
        raise FileExistsError(f"{dest.relative_to(ROOT)} already exists")
    moved = []
    for src, name in files_of(slug):
        if src.exists():
            (dest / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dest / name))
            moved.append({"from": str(src.relative_to(ROOT)), "to": str((dest / name).relative_to(ROOT))})
    entry = {"slug": slug, "title": meta["title"], "youtube": meta.get("youtube"), "reason": reason,
             "removed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "moved": moved}
    write_json(REMOVED_LOG, [e for e in removed_log() if e["slug"] != slug] + [entry])
    return entry


def restore(slug: str) -> None:
    log = removed_log()
    entry = next(e for e in log if e["slug"] == slug)
    for m in entry["moved"]:
        src, dst = ROOT / m["to"], ROOT / m["from"]
        if dst.exists():
            raise FileExistsError(f"{m['from']} exists again; restore by hand")
    for m in entry["moved"]:
        (ROOT / m["from"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(ROOT / m["to"]), str(ROOT / m["from"]))
    shutil.rmtree(REMOVED / slug, ignore_errors=True)  # only empty folders are left
    write_json(REMOVED_LOG, [e for e in log if e["slug"] != slug])


def progress(slug: str, n_parts: int) -> dict:
    f = LABELS / f"{slug}.json"
    if not f.exists():
        return {"labelled": False, "parts_done": 0, "events": 0}
    d = json.loads(f.read_text())
    return {"labelled": True, "parts_done": sum(bool(v.get("done")) for v in d.get("parts", {}).values()),
            "events": len(d.get("events", []))}
CHUNK = 4 << 20  # an open range ("bytes=N-") is answered with at most this many bytes; the browser asks for more


def a_max(start: str, size: int) -> int:
    return min(size - 1, int(start) + CHUNK - 1)


mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("video/mp4", ".mp4")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet: only errors
        if args and str(args[1])[:1] in "45":
            super().log_message(fmt, *args)

    def send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def file(self, path: Path, base: Path) -> None:
        try:
            path = path.resolve()
            path.relative_to(base.resolve())
        except ValueError:
            return self.send(403, b"{}")
        if not path.is_file():
            return self.send(404, b"{}")
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        rng = re.match(r"^bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
        if rng and (rng[1] or rng[2]):  # byte ranges: the browser needs them to seek in a video
            size = path.stat().st_size
            a, b = (int(rng[1]), int(rng[2] or a_max(rng[1], size))) if rng[1] else (max(0, size - int(rng[2])), size - 1)
            b = min(b, size - 1)
            if a > b:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            with path.open("rb") as f:
                f.seek(a)
                body = f.read(b - a + 1)
            self.send_response(206)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Range", f"bytes {a}-{b}/{size}")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):  # the browser dropped a range it no longer needs
                pass
            return
        self.send(200, path.read_bytes(), ctype)

    def do_GET(self) -> None:
        p = self.path.split("?")[0]
        if p == "/api/recordings":
            out = []
            for d in sorted(DATA.glob("*/meta.json")):
                m = json.loads(d.read_text())
                out.append({"slug": m["slug"], "title": m["title"], "duration": m["duration"], "parts": m["parts"],
                            "sources": [s for s in ("board", "pc") if (d.parent / f"model_{s}.json").exists()],
                            **progress(m["slug"], m["parts"])})
            return self.send(200, json.dumps(out).encode())
        if p == "/api/removed":
            return self.send(200, json.dumps([{k: e[k] for k in ("slug", "title", "reason", "removed_at")}
                                              for e in removed_log()]).encode())
        if p.startswith("/api/labels/"):
            slug = p.rsplit("/", 1)[1]
            if not SLUG.match(slug):
                return self.send(400, b"{}")
            f = LABELS / f"{slug}.json"
            return self.send(200, f.read_bytes() if f.exists() else b"null")
        if p.startswith("/data/"):
            return self.file(DATA / p[len("/data/"):], DATA)
        return self.file(APP / ("index.html" if p == "/" else p.lstrip("/")), APP)

    def do_PUT(self) -> None:
        p = self.path.split("?")[0]
        if not p.startswith("/api/labels/") or not SLUG.match(slug := p.rsplit("/", 1)[1]):
            return self.send(404, b"{}")
        if not (DATA / slug / "meta.json").exists():  # removed (or never prepared): do not recreate its labels
            return self.send(404, b'{"error": "no such recording"}')
        try:
            doc = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            assert isinstance(doc, dict) and doc.get("slug") == slug
        except (ValueError, AssertionError):
            return self.send(400, b'{"error": "bad labels document"}')
        LABELS.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=LABELS, suffix=".tmp", delete=False, encoding="utf-8") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False)
            f.write("\n")
        os.replace(f.name, LABELS / f"{slug}.json")
        self.send(200, b'{"ok": true}')

    def do_POST(self) -> None:
        p = self.path.split("?")[0]
        m = re.match(r"^/api/(remove|restore)/([^/]+)$", p)
        if not m or not SLUG.match(slug := m[2]):
            return self.send(404, b"{}")
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if m[1] == "remove":
                if not (DATA / slug / "meta.json").exists():
                    return self.send(404, b'{"error": "no such recording"}')
                entry = remove(slug, str(body.get("reason", "")).strip())
                print(f"removed {slug}: {entry['reason'] or '(no reason)'} -> {REMOVED.relative_to(ROOT)}/{slug}/", flush=True)
            else:
                if not any(e["slug"] == slug for e in removed_log()):
                    return self.send(404, b'{"error": "not removed"}')
                restore(slug)
                print(f"restored {slug}", flush=True)
        except (OSError, ValueError, StopIteration) as e:
            return self.send(409, json.dumps({"error": str(e)}).encode())
        self.send(200, b'{"ok": true}')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"Real-life review app: http://127.0.0.1:{a.port}  (labels -> {LABELS.relative_to(ROOT)}/)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
