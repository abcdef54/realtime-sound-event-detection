"""The scream and adult crying training clips, prepared for listening (`rsed review training`; user request
2026-12-01: is the training data noisy?).

Clips: the FSD50K event clips the heads train on: the scream events of the hazard training mixtures and the adult
crying events of the crying mixtures (reviewed FSD50K dev clips). Per clip: the whole clip (peak-normalised MP3), its
log-mel image and the segment the mixtures use (rsed.hazards.mixtures.event_bounds), with FSD50K's labels, the Freesound title /
tags / licence, the present-and-predominant ratings and whether the clip is in the hold-out.
Written to results/training_audio_review/ (local only: some FSD50K licences are non-commercial).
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
SR = 32000
WATCH = {"scream": ["Screaming"], "adult_cry": ["Crying_and_sobbing"]}


def clips() -> list[dict]:
    out, seen = [], set()
    rows = data.manifest(data.TRAIN_MIX).rows
    count = Counter(r.event_ref for r in rows if r.hazard == "scream")
    for r in rows:
        if r.hazard == "scream" and r.event_ref not in seen:
            seen.add(r.event_ref)
            out.append({"hazard": "scream", "source": r.event_source, "clip": r.event_clip, "ref": r.event_ref,
                        "start": r.event_start, "end": r.event_end, "mixtures": count[r.event_ref]})
    rows = json.loads((data.CRYING / "train_rows.json").read_text())
    count = Counter(r["event_ref"] for r in rows)
    with open(data.CRYING_REVIEW) as f:
        review = {f"dev/{r['fname']}": r for r in csv.DictReader(f)}
    for r in rows:
        if ("adult_cry", r["event_ref"]) not in seen:  # a clip can be in both sets
            seen.add(("adult_cry", r["event_ref"]))
            rv = review.get(r["event_clip"], {})
            out.append({"hazard": "adult_cry", "source": r["event_source"], "clip": r["event_clip"], "ref": r["event_ref"],
                        "start": r["event_start"], "end": r["event_end"], "mixtures": count[r["event_ref"]],
                        "review_note": rv.get("note", ""), "reviewed": rv.get("reviewed", "")})
    return out


def prepare(out: Path = OUT) -> list[dict]:
    import soundfile as sf
    import torch

    from ..hazards.mixtures import MAX_EVENT_SECONDS, MAX_EVENT_SECONDS_CONTINUOUS, EventAudio, event_bounds
    from ..hazards import by_key
    from ..models.frontend import LogMelFrontend
    from ..reallife.spectrogram import spectrogram_png
    vocab = {r[1]: r[2] for r in csv.reader(open(FSD / "FSD50K.ground_truth/vocabulary.csv")) if r}
    labels = {r["fname"]: r["labels"].split(",") for r in csv.DictReader(open(FSD / "FSD50K.ground_truth/dev.csv"))}
    info = json.loads((FSD / "FSD50K.metadata/dev_clips_info_FSD50K.json").read_text())
    pp = json.loads((FSD / "FSD50K.metadata/pp_pnp_ratings_FSD50K.json").read_text())
    ev = EventAudio({"fsd50k": str(FSD)})
    fe = LogMelFrontend().eval()
    items = clips()
    for c in items:
        if c["source"] != "fsd50k" or not c["clip"].startswith("dev/"):
            raise ValueError(f"not an FSD50K dev clip: {c}")
        fname = c["clip"].split("/")[1]
        d = out / c["hazard"]
        d.mkdir(parents=True, exist_ok=True)
        y = ev.load(c["source"], c["ref"])
        cap = MAX_EVENT_SECONDS_CONTINUOUS if by_key()[c["hazard"]].kind == "continuous" else MAX_EVENT_SECONDS
        a, b = event_bounds(y, c["start"], c["end"], cap)
        if not (d / f"{fname}.mp3").exists():
            sf.write(d / f"{fname}.mp3", y * (0.89 / max(float(np.abs(y).max()), 1e-6)), SR, format="MP3")
            with torch.inference_mode():
                spectrogram_png(d / f"{fname}.png", fe(torch.from_numpy(y)[None]).numpy()[0])
        meta = info.get(fname, {})
        c.update({"fname": fname, "duration": len(y) / SR, "used": [a / SR, b / SR], "audio": f"{c['hazard']}/{fname}.mp3",
                  "image": f"{c['hazard']}/{fname}.png", "labels": labels.get(fname, []),
                  "ratings": {lab: pp.get(fname, {}).get(vocab[lab]) for lab in WATCH[c["hazard"]] if lab in vocab},
                  "title": meta.get("title", ""), "tags": meta.get("tags", []), "description": meta.get("description", ""),
                  "license": meta.get("license", ""), "uploader": meta.get("uploader", ""),
                  "freesound": f"https://freesound.org/s/{fname}/", "hold_out": bool(held(c["clip"]))})
    (out / "manifest.json").write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n")
    return items
