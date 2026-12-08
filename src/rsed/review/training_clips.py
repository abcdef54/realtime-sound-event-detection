"""A hazard's FSD50K training clips, prepared for listening and sorting (`rsed review training --hazard glass_break`).

Clips: the distinct FSD50K event clips of the hazard in the head-training mixtures (rsed.build.data.TRAIN_MIX), or a
candidate set (`--set`):
  glass_like  the glass-like negatives labelled only Glass and / or Dishes (rsed.build.augmented), which may hold
              breaking FSD50K did not label: those the FP32 mn05 AudioSet tagger scores at least CANDIDATE_MIN_SCORE
              for Shatter / Breaking / Smash in some 2 s window, highest first (at 0.01, 3 of the 155 clips heard as
              real breaking score lower). Verdicts: glass_break (breaking: out of the negatives), negative (kept), drop
Per clip: the whole clip (peak-normalised MP3), its log-mel image and the segment the mixtures use
(rsed.hazards.mixtures.event_bounds), with FSD50K's labels and present-and-predominant ratings, the Freesound title,
tags and licence, and whether the clip is in the hold-out. Written to results/training_audio_review/<hazard>/ (local
only: some FSD50K licences are non-commercial).

The verdicts are a CSV next to the other FSD50K reviews (rsed/metadata/fsd50k_<hazard>_review.csv, same columns), so
the build can read them:
  label = <hazard>    the clip is the hazard: kept as a positive
  label = negative    it is not the hazard but sounds like it (glass: glass or dishes that clink without breaking):
                      a hard negative
  label = drop        unusable (sound effect, music, unclear): left out
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

from ..build import data
from ..build.splits import held

OUT = Path("results/training_audio_review")
FSD = Path("data/fsd50k")
METADATA = Path(__file__).resolve().parents[1] / "metadata"
SR = 32000
COLUMNS = ("split", "fname", "label", "start", "end", "duration", "note", "title", "license", "reviewed")
OTHER_LABELS = ("negative", "drop")
# What the three verdicts mean for a hazard, as the app shows them (Vietnamese UI)
VERDICT_TEXT = {
    "glass_break": {"name": "Kính vỡ", "keep": "Kính vỡ thật",
                    "negative": "Không vỡ: thủy tinh / cốc chén / dao nĩa va chạm",
                    "drop": "Bỏ: hiệu ứng, nhạc, không rõ"},
    "glass_like": {"name": "Mẫu âm giống kính (có thể lẫn tiếng vỡ)", "keep": "Có tiếng vỡ thật",
                   "negative": "Không vỡ: giữ làm mẫu âm", "drop": "Bỏ: không rõ, không dùng được"},
}
CANDIDATE_SETS = {"glass_like": "glass_break"}  # candidate set -> the hazard its clips may be
CANDIDATE_TAGGER, CANDIDATE_CLASSES, CANDIDATE_MIN_SCORE = "mn05", (443, 470, 469), 0.01  # Shatter, Breaking, Smash
DEFAULT_TEXT = {"keep": "Đúng loại", "negative": "Không phải, nhưng nghe giống (mẫu âm)", "drop": "Bỏ: không dùng được"}


def review_csv(hazard: str) -> Path:
    return METADATA / f"fsd50k_{hazard}_review.csv"


def clips(hazard: str) -> list[dict]:
    """The hazard's distinct training event clips (FSD50K dev), in mixture order, with their mixture counts."""
    rows = [r for r in data.manifest(data.TRAIN_MIX).rows if r.hazard == hazard]
    count = Counter(r.event_ref for r in rows)
    out, seen = [], set()
    for r in rows:
        if r.event_ref in seen:
            continue
        seen.add(r.event_ref)
        if r.event_source != "fsd50k" or not r.event_clip.startswith("dev/"):
            raise ValueError(f"{hazard}: not an FSD50K dev clip: {r.event_clip}")
        out.append({"clip": r.event_clip, "ref": r.event_ref, "start": r.event_start, "end": r.event_end,
                    "mixtures": count[r.event_ref], "hold_out": bool(held(r.event_clip))})
    return out


def candidate_clips(name: str) -> list[dict]:
    """The clips of a candidate set, highest score first (see the module doc)."""
    import torch

    from ..build import augmented
    from ..build.splits import held
    from ..hazards.mixtures import EVENT_ROOTS, EventAudio
    from ..taggers import load_tagger
    if name != "glass_like":
        raise ValueError(f"unknown candidate set {name}")
    pool = [f for f, labels in augmented.glass_like_clips(apply_review=False)
            if set(labels) <= {"Glass", "Dishes_and_pots_and_pans"}]
    tagger, events, out = load_tagger(CANDIDATE_TAGGER), EventAudio(EVENT_ROOTS), []
    win, hop = 2 * SR, SR
    for f in pool:
        ref = f"FSD50K.dev_audio/{f}.wav"
        y = events.load("fsd50k", ref)
        y = np.pad(y, (0, max(0, win - len(y))))
        x = torch.from_numpy(np.stack([y[s:s + win] for s in range(0, len(y) - win + 1, hop)]))
        with torch.inference_mode():
            score = float(torch.sigmoid(tagger.logits(x.to(tagger.device)))[:, list(CANDIDATE_CLASSES)].max())
        if score >= CANDIDATE_MIN_SCORE:
            out.append({"clip": f"dev/{f}", "ref": ref, "start": None, "end": None, "score": round(score, 4),
                        "mixtures": len(augmented.A.KINDS), "hold_out": bool(held(f"dev/{f}"))})
    return sorted(out, key=lambda c: -c["score"])


def prepare(hazard: str, out: Path = OUT, candidates: str | None = None) -> dict:
    """Writes the clips' audio, images and manifest.json under out/<hazard or candidate set>/; returns the manifest."""
    import soundfile as sf
    import torch

    from ..hazards import by_key
    from ..hazards.mixtures import MAX_EVENT_SECONDS, MAX_EVENT_SECONDS_CONTINUOUS, EventAudio, event_bounds
    from ..models.frontend import LogMelFrontend
    from ..recordings.spectrogram import spectrogram_png
    hz = by_key()[hazard]
    with open(FSD / "FSD50K.ground_truth/vocabulary.csv") as f:
        vocab = {r[1]: r[2] for r in csv.reader(f) if r}
    with open(FSD / "FSD50K.ground_truth/dev.csv") as f:
        labels = {r["fname"]: r["labels"].split(",") for r in csv.DictReader(f)}
    info = json.loads((FSD / "FSD50K.metadata/dev_clips_info_FSD50K.json").read_text())
    pp = json.loads((FSD / "FSD50K.metadata/pp_pnp_ratings_FSD50K.json").read_text())
    events, fe = EventAudio({"fsd50k": str(FSD)}), LogMelFrontend().eval()
    cap = MAX_EVENT_SECONDS_CONTINUOUS if hz.kind == "continuous" else MAX_EVENT_SECONDS
    d = out / (candidates or hazard)
    d.mkdir(parents=True, exist_ok=True)
    items = candidate_clips(candidates) if candidates else clips(hazard)
    watch = ["Glass", "Dishes_and_pots_and_pans"] if candidates else list(hz.fsd50k)  # labels the app highlights
    for c in items:
        fname = c["clip"].split("/")[1]
        y = events.load("fsd50k", c["ref"])
        a, b = event_bounds(y, c["start"], c["end"], cap)
        if not (d / f"{fname}.mp3").exists():
            sf.write(d / f"{fname}.mp3", y * (0.89 / max(float(np.abs(y).max()), 1e-6)), SR, format="MP3")
            with torch.inference_mode():
                spectrogram_png(d / f"{fname}.png", fe(torch.from_numpy(y)[None]).numpy()[0])
        meta = info.get(fname, {})
        c.update({"fname": fname, "duration": len(y) / SR, "used": [a / SR, b / SR], "audio": f"{fname}.mp3",
                  "image": f"{fname}.png", "labels": labels.get(fname, []),
                  "ratings": {lab: pp.get(fname, {}).get(vocab[lab]) for lab in watch if lab in vocab},
                  "title": meta.get("title", ""), "tags": meta.get("tags", []),
                  "description": meta.get("description", ""), "license": meta.get("license", ""),
                  "uploader": meta.get("uploader", ""), "freesound": f"https://freesound.org/s/{fname}/"})
    doc = {"hazard": hazard, "watch": watch, "cap_seconds": cap,
           "text": {**DEFAULT_TEXT, "name": hz.name, **VERDICT_TEXT.get(candidates or hazard, {})}, "clips": items}
    (d / "manifest.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return doc


class ReviewCSVAPI:
    """The app's API (rsed.review.server): GET / PUT /api/verdicts = {fname: {label, note, reviewed}}, kept in the
    hazard's review CSV."""

    def __init__(self, hazard: str, manifest: dict, file: Path | None = None):
        self.hazard, self.file = hazard, file or review_csv(hazard)
        self.clips = {c["fname"]: c for c in manifest["clips"]}

    def get(self, path: str):
        from .server import Reply
        if path != "verdicts":
            raise Reply(404)
        if not self.file.exists():
            return {}
        with open(self.file) as f:
            return {r["fname"]: {"label": r["label"], "note": r["note"], "reviewed": r["reviewed"]}
                    for r in csv.DictReader(f)}

    def put(self, path: str, doc):
        from .server import Reply
        if path != "verdicts" or not isinstance(doc, dict):
            raise Reply(404 if path != "verdicts" else 400)
        allowed = {self.hazard, *OTHER_LABELS}
        rows = []
        for fname, c in self.clips.items():  # manifest order; clips without a verdict or note are not written
            v = doc.get(fname) or {}
            label, note = v.get("label") or "", str(v.get("note") or "").strip()
            if label and label not in allowed:
                raise Reply(400, {"error": f"label {label!r} not in {sorted(allowed)}"})
            if label or note:
                rows.append({"split": "dev", "fname": fname, "label": label, "start": c["start"] or "",
                             "end": c["end"] or "", "duration": f"{c['duration']:.2f}", "note": note,
                             "title": c["title"], "license": c["license"], "reviewed": v.get("reviewed", "")})
        tmp = self.file.with_suffix(".tmp")
        with open(tmp, "w", newline="") as f:
            w = csv.DictWriter(f, COLUMNS)
            w.writeheader()
            w.writerows(rows)
        tmp.replace(self.file)
        return {"ok": True, "written": len(rows)}
