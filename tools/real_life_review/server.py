"""Local review app for real-world recordings: listen, see Strix 2's decisions, label the hazards.

    python3 tools/real_life_review/server.py            # then open http://127.0.0.1:8765

Serves the app (this folder), the prepared recordings (results/real_life/<slug>/, written by
scripts/real_life_run.py) and reads/writes the labels in research/real_life_labels/<slug>.json.
Standard library only; listens on 127.0.0.1.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = Path(__file__).resolve().parent
DATA = ROOT / "results/real_life"
LABELS = ROOT / "research/real_life_labels"
SLUG = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("text/javascript", ".js")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # quiet: only errors
        if args and str(args[1])[:1] in "45":
            super().log_message(fmt, *args)

    def send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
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
        self.send(200, path.read_bytes(), ctype)

    def do_GET(self) -> None:
        p = self.path.split("?")[0]
        if p == "/api/recordings":
            out = []
            for d in sorted(DATA.glob("*/meta.json")):
                m = json.loads(d.read_text())
                out.append({"slug": m["slug"], "title": m["title"], "duration": m["duration"],
                            "sources": [s for s in ("board", "pc") if (d.parent / f"model_{s}.json").exists()],
                            "labelled": (LABELS / f"{m['slug']}.json").exists()})
            return self.send(200, json.dumps(out).encode())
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"Real-life review app: http://127.0.0.1:{a.port}  (labels -> {LABELS.relative_to(ROOT)}/)", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
