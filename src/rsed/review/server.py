"""Local listening / labelling apps (standard library HTTP server on 127.0.0.1).

One server serves a static app (a folder of this package), the data folder it reviews (with byte ranges, so the
browser can seek in audio and video) and the app's JSON API, a strategy object with get / put:
  RecordingsAPI  the prepared recordings of a RecordingStore, their list and labels
  ReviewCSVAPI   a hazard's training-clip verdicts, kept in its review CSV (rsed.review.training_clips)
  BackgroundReviewAPI  the hazards heard in background clips, kept in a review CSV (rsed.review.background_clips)
"""
from __future__ import annotations

import json
import mimetypes
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from ..recordings import SLUG, RecordingStore, write_json

APPS = Path(__file__).resolve().parent
HOST = re.compile(r"(127\.0\.0\.1|localhost)(:\d+)?", re.IGNORECASE)
CHUNK = 4 << 20  # an open range ("bytes=N-") is answered with at most this many bytes; the browser asks for more
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("video/mp4", ".mp4")


class Reply(Exception):
    def __init__(self, code: int, doc=None):
        self.code, self.body = code, json.dumps({} if doc is None else doc).encode()


class RecordingsAPI:
    def __init__(self, store: RecordingStore):
        from ..reallife.video import LateVideos
        self.store, self.videos = store, LateVideos(store)

    def _progress(self, slug: str) -> dict:
        d = self.store.labels_of(slug)
        if d is None:
            return {"labelled": False, "parts_done": 0, "events": 0}
        return {"labelled": True, "parts_done": sum(bool(v.get("done")) for v in d.get("parts", {}).values()),
                "events": len(d.get("events", []))}

    def get(self, path: str):
        if path == "recordings":
            from ..recordings.results import saved_results
            return [{**{k: m[k] for k in ("slug", "title", "duration", "parts")}, "sources": self.store.models(m["slug"]),
                     "results": [file.name for file in saved_results(self.store, m["slug"])
                                 if not file.is_symlink() and not file.parent.is_symlink()],
                     **self._progress(m["slug"])} for m in map(self.store.meta, self.store.slugs())]
        if m := re.fullmatch(r"events/([^/]+)/([^/]+)", path):
            from ..recordings.results import read_result, saved_results
            slug, name = m.groups()
            if SLUG.fullmatch(slug):
                for file in saved_results(self.store, slug):
                    if file.name == name and not file.is_symlink() and not file.parent.is_symlink():
                        doc = read_result(file, slug, self.store.meta(slug)["duration"], legacy=name.startswith("model_"))
                        return {k: doc[k] for k in ("detector", "events", "score_kind", "profiles", "classes",
                                                    "windows", "performance", "hardware", "runtime") if k in doc}
            raise Reply(404)
        if (m := re.match(r"^labels/([^/]+)$", path)) and SLUG.match(m[1]):
            return self.store.labels_of(m[1])
        if (m := re.fullmatch(r"video/([^/]+)", path)) and SLUG.fullmatch(m[1]):
            if not (self.store.path(m[1]) / "meta.json").is_file():
                raise Reply(404)
            return self.videos.state(m[1])
        raise Reply(404)

    def put(self, path: str, doc):
        m = re.match(r"^labels/([^/]+)$", path)
        if not m or not SLUG.match(slug := m[1]):
            raise Reply(404)
        if not (self.store.path(slug) / "meta.json").exists():  # never prepared: no labels
            raise Reply(404, {"error": "no such recording"})
        if not isinstance(doc, dict) or doc.get("slug") != slug:
            raise Reply(400, {"error": "bad labels document"})
        write_json(self.store.labels / f"{slug}.json", doc)
        return {"ok": True}


def make_handler(app: Path, data: Path, api) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet: only errors
            if len(args) > 1 and str(args[1])[:1] in "45":
                super().log_message(fmt, *args)

        def send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8", headers=None) -> None:
            self.send_response(code)
            for k, v in {"Content-Type": ctype, "Content-Length": str(len(body)), "Accept-Ranges": "bytes",
                         "Cache-Control": "no-store", **(headers or {})}.items():
                self.send_header(k, v)
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):  # the browser dropped a range it no longer needs
                pass

        def file(self, path: Path, base: Path) -> None:
            try:
                path = path.resolve()
                path.relative_to(base.resolve())
            except ValueError:
                return self.send(403, b"{}")
            if not path.is_file():
                return self.send(404, b"{}")
            ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith(("javascript", "json")):
                ctype += "; charset=utf-8"
            rng = re.match(r"^bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
            if not (rng and (rng[1] or rng[2])):
                return self.send(200, path.read_bytes(), ctype)
            size = path.stat().st_size
            if size == 0 or len(rng[1]) > 18 or len(rng[2]) > 18:
                return self.send(416, b"", ctype, {"Content-Range": f"bytes */{size}"})
            a, b = ((int(rng[1]), int(rng[2]) if rng[2] else min(size - 1, int(rng[1]) + CHUNK - 1)) if rng[1]
                    else (max(0, size - int(rng[2])), size - 1))
            b = min(b, size - 1)
            if a > b:
                return self.send(416, b"", ctype, {"Content-Range": f"bytes */{size}"})
            with path.open("rb") as f:
                f.seek(a)
                body = f.read(b - a + 1)
            self.send(206, body, ctype, {"Content-Range": f"bytes {a}-{b}/{size}"})

        def api(self, method: str) -> None:
            path = unquote(self.path.split("?")[0][len("/api/"):])
            try:
                if method == "get":
                    doc = api.get(path)
                else:
                    try:
                        n = int(self.headers.get("Content-Length", 0))
                    except ValueError:
                        raise Reply(400, {"error": "bad Content-Length"}) from None
                    if n < 0:
                        raise Reply(400, {"error": "bad Content-Length"})
                    if n > 16 << 20:
                        raise Reply(413, {"error": "request too large"})
                    try:
                        body = json.loads(self.rfile.read(n) or b"null")
                    except ValueError:
                        raise Reply(400, {"error": "bad JSON"}) from None
                    doc = getattr(api, method)(path, body)
                self.send(200, json.dumps(doc).encode())
            except Reply as r:
                self.send(r.code, r.body)
            except Exception:
                self.send(500, b'{"error": "internal error"}')

        def parse_request(self) -> bool:
            # Another website can point its own name at 127.0.0.1 and read the recordings through the browser.
            if not super().parse_request():
                return False
            if HOST.fullmatch(self.headers.get("Host", "")):
                return True
            self.close_connection = True
            self.send(403, b'{"error": "unknown host"}')
            return False

        def do_GET(self) -> None:
            p = unquote(self.path.split("?")[0])
            if p.startswith("/api/"):
                return self.api("get")
            if isinstance(api, RecordingsAPI) and (m := re.fullmatch(r"/data/([A-Za-z0-9_-]+)/model_([A-Za-z0-9_.-]+)\.json", p)):
                return self.file(api.store.model_file(m[1], m[2]), api.store.predictions(m[1]))
            if p.startswith("/data/"):
                return self.file(data / p[len("/data/"):], data)
            return self.file(app / ("index.html" if p == "/" else p.lstrip("/")), app)

        def do_PUT(self) -> None:
            return self.api("put") if self.path.startswith("/api/") else self.send(404, b"{}")
    return Handler


def serve(app: str, data: Path, api, port: int) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(APPS / app, data, api))
    print(f"Review app: http://127.0.0.1:{port}  (data {data})", flush=True)
    srv.serve_forever()
