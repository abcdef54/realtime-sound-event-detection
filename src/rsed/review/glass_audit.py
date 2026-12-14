"""Clip-local glass annotations, kept apart from both original review CSVs."""
import csv
import json
import math
from pathlib import Path
from threading import Lock

from ..recordings import write_json
from .server import Reply


class GlassAuditAPI:
    def __init__(self, manifest: dict, directory: Path):
        self.clips = {c["fname"]: c for c in manifest["clips"]}
        self.file = directory / "reviews.json"
        self.lock = Lock()
        directory.mkdir(parents=True, exist_ok=True)
        self.reviews = json.loads(self.file.read_text()) if self.file.exists() else {}
        for name, review in self.reviews.items():
            if "format" not in review:
                # The old UI only persisted the last label selected for the clip.
                spans = review["segments"]
                review["segments"] = [[a, b, review["label"]] for a, b in spans]
                review.update(format=2, needs_confirmation=len(spans) > 1)
            self.validate(self.clips[name], review)
        self.export()

    def get(self, path):
        if path != "verdicts":
            raise Reply(404)
        return self.reviews.copy()

    @staticmethod
    def validate(clip, doc):
        if not isinstance(doc, dict) or not isinstance(doc.get("note", ""), str):
            raise Reply(400)
        if doc.get("format") != 2:
            raise Reply(400, {"error": "Reload the page for per-segment labels"})
        labels = ("glass_break", "negative", "normal", "drop")
        spans = doc.get("segments")
        if not isinstance(spans, list):
            raise Reply(400)
        if not spans and doc.get("label") != "drop":
            raise Reply(400)
        last = 0
        for span in spans:
            if not isinstance(span, list) or len(span) != 3 or span[2] not in labels:
                raise Reply(400)
            if not all(type(x) in (int, float) and math.isfinite(x) for x in span[:2]):
                raise Reply(400)
            a, b, _ = span
            if not last <= a < b <= clip["limit"]:
                raise Reply(400)
            last = b

    def put(self, path, doc):
        name = path.removeprefix("segments/")
        if not path.startswith("segments/") or name not in self.clips:
            raise Reply(404)
        self.validate(self.clips[name], doc)
        with self.lock:
            version = self.reviews.get(name, {}).get("version", 0)
            if version != doc.get("version", 0):
                raise Reply(409)
            labels = {s[2] for s in doc["segments"]}
            summary = "mixed" if len(labels) > 1 else next(iter(labels), "drop")
            row = dict(format=2, label=summary, segments=doc["segments"], note=doc.get("note", "").strip(),
                       version=version + 1)
            updated = {**self.reviews, name: row}
            write_json(self.file, updated)
            self.reviews = updated
            self.export()
            return row

    def export(self):
        """Only accepted intervals, with both WAV and original recording coordinates."""
        path = self.file.with_name("segments.csv")
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow("fname split label path start end recording source_start source_end status".split())
            for name, c in self.clips.items():
                saved = self.reviews.get(name)
                if saved is None and c["reason"]:
                    continue
                if saved and saved.get("needs_confirmation"):
                    continue
                spans = saved["segments"] if saved else [[0, c["limit"], c["label"]]]
                for a, b, label in spans:
                    if label == "drop":
                        continue
                    w.writerow([name, c["split"], label, c["path"], a, b, c["recording"],
                                round(a + c["offset"], 8), round(b + c["offset"], 8),
                                "manual" if saved else "original"])
        tmp.replace(path)
