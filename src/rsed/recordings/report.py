"""Build a portable recording report from saved predictions and prepared media."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
from importlib.resources import files
import json
import math
from pathlib import Path
import re

from .. import __version__
from .results import read_result, saved_results
from .store import RecordingStore


def _runs(store, slug, duration, model, run):
    if run:
        names = [Path(run).name]
    else:
        names = [f"model_{model}.json", f"model_{model}_board.json"]
    paths = {p.name: p for p in saved_results(store, slug) if p.name in names}
    if not paths:
        raise ValueError("No saved results for this recording. Run the detector first.")
    for name in names:
        if name not in paths:
            continue
        path = paths[name]
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError("Invalid result path.")
        native = name.startswith("model_")
        doc = read_result(path, slug, duration, legacy=native)
        detector = doc["detector"]
        device = "ESP32" if native and name.endswith("_board.json") else "PC" if native else doc["hardware"]
        # Never copy arbitrary fields, traces, recording paths or annotation files.
        events = []
        for e in doc["events"]:
            event = {k: e[k] for k in ("label", "start_s", "end_s", "alert_s", "profile", "score")
                     if e.get(k) is not None}
            if not (isinstance(event["label"], str) and 0 <= event["start_s"] < event["end_s"]
                    and event.get("alert_s", 0) >= 0):
                raise ValueError("Invalid event in saved result.")
            events.append(event)
        yield dict(device=device, detector=detector["id"], version=detector["version"],
                   runtime=doc.get("runtime", ""), profiles=doc.get("profiles", []),
                   score_kind=doc.get("score_kind", ""), events=events)


def _asset(folder, part, key, suffix):
    name = part.get(key, "")
    if not re.fullmatch(r"part_\d+\." + suffix, name):
        raise ValueError("Invalid media name in the recording.")
    path = folder / name
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or invalid recording part: {name}")
    return path


def _parts(folder, meta, audio):
    end = 0
    for part in meta["parts"]:
        start, stop = part["start"], part["end"]
        if abs(start - end) > .001 or not 0 <= start < stop:
            raise ValueError("Invalid recording segment times.")
        yield (_asset(folder, part, "image", "png"), _asset(folder, part, "audio", "mp3") if audio else None)
        end = stop
    if not end or abs(end - meta["duration"]) > .001:
        raise ValueError("Missing recording segments. Prepare the recording again.")


def _embed(out, path):
    with path.open("rb") as media:
        # Keep each block a multiple of three to avoid internal base64 padding.
        while chunk := media.read(3 * 65536):
            out.write(base64.b64encode(chunk).decode("ascii"))


def export_report(store: RecordingStore, slug: str, *, model: str = "", run: str | None = None,
                  out: Path | None = None, include_audio: bool = False, lang: str = "en") -> Path:
    """Write one offline HTML file. Audio requires explicit opt-in on every export."""
    folder = store.path(slug)
    if folder.is_symlink() or lang not in ("en", "vi"):
        raise ValueError("Invalid recording or language.")
    meta = store.meta(slug)
    duration = meta["duration"]
    if not math.isfinite(duration) or duration <= 0 or meta.get("slug", slug) != slug:
        raise ValueError("Invalid recording metadata.")
    runs = list(_runs(store, slug, duration, model, run))
    assets = list(_parts(folder, meta, include_audio))
    now = datetime.now(timezone.utc)
    data = dict(title=meta.get("title") or slug, duration=duration, lang=lang, version=__version__,
                date=now.date().isoformat(), runs=runs, audio=include_audio,
                parts=[[p["start"], p["end"]] for p in meta["parts"]])
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    resources = files("rsed.review").joinpath("report")
    template = resources.joinpath("index.html").read_text(encoding="utf-8")
    head, tail = template.split("<!--MEDIA-->")
    head = head.replace("/*STYLE*/", resources.joinpath("style.css").read_text(encoding="utf-8"))
    tail = tail.replace("/*SCRIPT*/", resources.joinpath("report.js").read_text(encoding="utf-8"))
    dest = out or store.reports(slug) / now.strftime("report_%Y%m%d_%H%M%S_%f.html")
    if dest.suffix.lower() != ".html":
        raise ValueError("Choose an output file ending in .html.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    stream = dest.open("x", encoding="utf-8", newline="\n")
    try:
        with stream:
            stream.write(head.replace("<!--DATA-->", payload))
            for image, audio in assets:
                stream.write('<img alt="" src="data:image/png;base64,')
                _embed(stream, image)
                stream.write('">')
                if audio:
                    stream.write('<audio preload="none" src="data:audio/mpeg;base64,')
                    _embed(stream, audio)
                    stream.write('"></audio>')
            stream.write(tail)
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
    return dest
