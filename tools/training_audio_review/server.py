"""Local app for listening to the scream and adult crying training clips and marking noisy or mislabelled ones.

    PYTHONPATH=src .venv/bin/python scripts/training_audio_review.py     # once: extracts the clips
    python3 tools/training_audio_review/server.py                         # then open http://127.0.0.1:8766

Serves the app (this folder) and results/training_audio_review/ (clips, images, manifest.json), and reads / writes
the verdicts in research/training_clip_review.json. Standard library only; listens on 127.0.0.1.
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
DATA = ROOT / "results/training_audio_review"
VERDICTS = ROOT / "research/training_clip_review.json"
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("text/javascript", ".js")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        if args and str(args[1])[:1] in "45":
            super().log_message(fmt, *args)

    def send(self, code: int, body: bytes, ctype: str = "application/json; charset=utf-8", extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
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
        if ctype.startswith("text/") or ctype.endswith("javascript") or ctype.endswith("json"):
            ctype += "; charset=utf-8"
        data = path.read_bytes()
        rng = re.match(r"^bytes=(\d*)-(\d*)$", self.headers.get("Range", ""))
        if rng and (rng[1] or rng[2]):  # byte ranges: the browser needs them to seek in the audio
            n = len(data)
            a, b = (int(rng[1]), int(rng[2] or n - 1)) if rng[1] else (max(0, n - int(rng[2])), n - 1)
            b = min(b, n - 1)
            if a > b:
                return self.send(416, b"", ctype, {"Content-Range": f"bytes */{n}"})
            return self.send(206, data[a:b + 1], ctype, {"Content-Range": f"bytes {a}-{b}/{n}"})
        self.send(200, data, ctype)

    def do_GET(self) -> None:
        p = self.path.split("?")[0]
        if p == "/api/verdicts":
            return self.send(200, VERDICTS.read_bytes() if VERDICTS.exists() else b"{}")
        if p.startswith("/data/"):
            return self.file(DATA / p[len("/data/"):], DATA)
        return self.file(APP / ("index.html" if p == "/" else p.lstrip("/")), APP)

    def do_PUT(self) -> None:
        if self.path.split("?")[0] != "/api/verdicts":
            return self.send(404, b"{}")
        try:
            doc = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            assert isinstance(doc, dict)
        except (ValueError, AssertionError):
            return self.send(400, b'{"error": "bad document"}')
        VERDICTS.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=VERDICTS.parent, suffix=".tmp", delete=False, encoding="utf-8") as f:
            json.dump(doc, f, indent=1, ensure_ascii=False, sort_keys=True)
            f.write("\n")
        os.replace(f.name, VERDICTS)
        self.send(200, b'{"ok": true}')


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8766)
    a = ap.parse_args()
    if not (DATA / "manifest.json").exists():
        raise SystemExit("run scripts/training_audio_review.py first")
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    print(f"Training audio review: http://127.0.0.1:{a.port}  (verdicts -> {VERDICTS.relative_to(ROOT)})", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
