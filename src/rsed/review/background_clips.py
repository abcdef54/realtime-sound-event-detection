"""Background clips that may hold a real hazard, prepared for listening (`rsed review background`).

The site backgrounds (CochlScene, SINS) are labelled by place only, yet every alert on them counts as a false alarm and
raises the site's thresholds. `prepare` renders the suspected clips (audio peak-normalised, log-mel image, manifest);
the verdicts are kept in results/reviews/background_review.csv, one row per clip, keyed by background file and start:
  result = hazard    `hazards` (space-separated keys) are heard in the clip
  result = none      no hazard is heard
  result = unsure
"""
from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path

import numpy as np

from . import BACKGROUND_REVIEW as REVIEW_CSV

OUT = Path("results/background_review")
COLUMNS = ("bg_key", "start", "end", "result", "hazards", "suspects", "group", "note", "reviewed")
RESULTS = ("", "hazard", "none", "unsure")
SR, SECONDS = 32000, 10.0
# As the app shows them (Vietnamese UI), in the order of its number keys
HAZARDS = {"baby_cry": "Trẻ khóc", "adult_cry": "Người lớn khóc", "scream": "La hét", "glass_break": "Vỡ kính",
           "siren": "Còi hú (xe ưu tiên)", "alarm": "Chuông báo động", "dog_bark": "Chó sủa", "explosion": "Nổ / pháo hoa"}
GROUPS = {"hospital_calibration": "Bệnh viện: đặt ngưỡng", "hospital_false_alarms": "Bệnh viện: đếm báo nhầm",
          "home_calibration": "Nhà: đặt ngưỡng", "home_false_alarms": "Nhà: đếm báo nhầm"}


def prepare(items: list[dict], out: Path = OUT, first_id: int = 1) -> dict:
    """items, in listening order: {row (MixRow fields), start (s), group, suspects {hazard: s from the clip start}}.
    first_id: a later round, in a folder of its own, goes on counting where the last one stopped."""
    import soundfile as sf
    import torch

    from ..hazards.mixtures import EVENT_ROOTS, EventAudio, MixRow, render
    from ..models.frontend import LogMelFrontend
    from ..recordings.spectrogram import spectrogram_png
    out.mkdir(parents=True, exist_ok=True)
    events, fe, clips = EventAudio(EVENT_ROOTS), LogMelFrontend().eval(), []
    for i, q in enumerate(items, first_id):
        y, _, _ = render(MixRow(**q["row"]), events)
        a = round(q["start"] * SR)
        y = np.asarray(y[a:a + round(SECONDS * SR)], np.float32)
        cid = f"{i:03d}"
        sf.write(out / f"{cid}.mp3", y * (0.89 / max(float(np.abs(y).max()), 1e-6)), SR, format="MP3")
        with torch.inference_mode():
            spectrogram_png(out / f"{cid}.png", fe(torch.from_numpy(y)[None]).numpy()[0])
        clips.append({"id": cid, "bg_key": q["row"]["bg_key"], "start": q["start"], "duration": len(y) / SR,
                      "group": q["group"], "suspects": q["suspects"]})
    doc = {"hazards": HAZARDS, "groups": GROUPS, "clips": clips}
    (out / "manifest.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return doc


class BackgroundReviewAPI:
    """The app's API (rsed.review.server): GET /api/verdicts = {clip id: {result, hazards, note}}, PUT
    /api/verdicts/<clip id> = one of them. Verdicts of clips outside the manifest stay in the CSV."""

    def __init__(self, manifest: dict, file: Path = REVIEW_CSV):
        import threading
        self.file, self.lock = file, threading.Lock()
        self.clips = {c["id"]: c for c in manifest["clips"]}

    @staticmethod
    def _key(c: dict) -> tuple[str, str]:
        return c["bg_key"], f"{float(c['start']):g}"

    def _rows(self) -> dict[tuple[str, str], dict]:
        if not self.file.exists():
            return {}
        with open(self.file, encoding="utf-8", newline="") as f:
            return {self._key(r): r for r in csv.DictReader(f)}

    def get(self, path: str):
        from .server import Reply
        if path != "verdicts":
            raise Reply(404)
        rows = self._rows()
        return {i: {"result": r["result"], "hazards": r["hazards"].split(), "note": r["note"]}
                for i, c in self.clips.items() if (r := rows.get(self._key(c)))}

    def put(self, path: str, doc):
        from .server import Reply
        c = self.clips.get(path.removeprefix("verdicts/"))
        if c is None:
            raise Reply(404)
        if not isinstance(doc, dict):
            raise Reply(400, {"error": "bad verdict"})
        result, hazards, note = doc.get("result", ""), doc.get("hazards", []), str(doc.get("note") or "").strip()
        if result not in RESULTS or not set(hazards) <= set(HAZARDS) or (result == "hazard") != bool(hazards):
            raise Reply(400, {"error": "bad verdict"})
        with self.lock:  # the server answers in threads
            rows = self._rows()
            rows.pop(self._key(c), None)
            if result or note:
                rows[self._key(c)] = dict(zip(COLUMNS, (
                    *self._key(c), f"{c['start'] + c['duration']:g}", result, " ".join(k for k in HAZARDS if k in hazards),
                    " ".join(c["suspects"]), c["group"], note, date.today().isoformat())))
            self.file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.file.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, COLUMNS)
                w.writeheader()
                w.writerows(rows[k] for k in sorted(rows, key=lambda k: (k[0], float(k[1]))))
            tmp.replace(self.file)
        return {"ok": True}
