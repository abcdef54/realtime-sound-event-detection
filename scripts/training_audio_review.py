"""Prepare the training clips of scream and adult crying for listening (tools/training_audio_review; user request
2026-12-01: check whether the training data is noisy).

Clips: the FSD50K event clips the frozen heads were trained on.
  scream     the scream mixtures of the Generation 2 training set (hazard_heads_int8_experiment.TRAIN[0]); the
             Strix 2.1 / 3 heads and the baby cry head (as a negative) train on them
  adult_cry  the adult crying training mixtures (results/adult_cry/train_rows.json, the reviewed FSD50K dev clips);
             the adult crying head trains on them, the other heads (baby cry included) use them as negatives
For each clip: the full clip (32 kHz mono, peak-normalised MP3), its log-mel image, and the segment the mixtures
actually use (hazard_mix.prepare_event: the reviewed segment, silence trimmed, cropped to the loudest 8 s for these
continuous hazards; checked against prepare_event). With FSD50K's labels, Freesound title / tags / licence, the
present-and-predominant ratings and whether the clip is in the hold-out (embedding_head_experiment.held).
Output (local only, not committed: FSD50K licences include non-commercial ones): results/training_audio_review/.

    PYTHONPATH=src .venv/bin/python scripts/training_audio_review.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
OUT = ROOT / "results/training_audio_review"
FSD = ROOT / "data/fsd50k"
SR = 32000
WATCH = {"scream": ["Screaming"], "adult_cry": ["Crying_and_sobbing"]}


def segment(y: np.ndarray, start, end, cap: float) -> tuple[int, int]:
    """[a, b) samples of the clip that hazard_mix.prepare_event keeps (same steps, with the offsets)."""
    from rsed.hazard_mix import TRIM_DB, prepare_event
    o = int((start or 0) * SR) if (start is not None or end is not None) else 0
    z = y[o: None if end is None else int(end * SR)] if (start is not None or end is not None) else y
    frame, hop = int(0.02 * SR), int(0.01 * SR)
    a1, b1 = 0, len(z)
    if len(z) > frame:
        n = 1 + (len(z) - frame) // hop
        e = np.array([np.mean(z[i * hop:i * hop + frame] ** 2) for i in range(n)]) + 1e-12
        act = np.flatnonzero(10 * np.log10(e / e.max()) > -TRIM_DB)
        a1, b1 = max(act[0] * hop - hop, 0), min(act[-1] * hop + frame + hop, len(z))
    z2 = z[a1:b1]
    m = int(cap * SR)
    s = 0
    if len(z2) > m:
        c = np.concatenate([[0.0], np.cumsum(z2.astype(np.float64) ** 2)])
        s = int(np.argmax(c[m:] - c[:-m]))
    a = o + a1 + s
    b = a + min(len(z2), m)
    assert np.array_equal(y[a:b].astype(np.float32), prepare_event(y, start, end, cap)), "segment differs from prepare_event"
    return a, b


def clips() -> list[dict]:
    import adult_cry_head as A
    import hazard_heads_int8_experiment as E
    out = []
    count = Counter((r.hazard, r.event_ref) for r in E.manifest(E.TRAIN[0]).rows if r.hazard == "scream")
    seen = set()
    for r in E.manifest(E.TRAIN[0]).rows:
        if r.hazard == "scream" and r.event_ref not in seen:
            seen.add(r.event_ref)
            out.append({"hazard": "scream", "source": r.event_source, "clip": r.event_clip, "ref": r.event_ref,
                        "start": r.event_start, "end": r.event_end, "mixtures": count[("scream", r.event_ref)]})
    rows = json.loads((A.OUT / "train_rows.json").read_text())
    count = Counter(r["event_ref"] for r in rows)
    review = {f"dev/{r['fname']}": r for r in A._review()}
    for r in rows:
        if ("adult_cry", r["event_ref"]) not in seen:  # a clip can be in both sets
            seen.add(("adult_cry", r["event_ref"]))
            rv = review.get(r["event_clip"], {})
            out.append({"hazard": "adult_cry", "source": r["event_source"], "clip": r["event_clip"], "ref": r["event_ref"],
                        "start": r["event_start"], "end": r["event_end"], "mixtures": count[r["event_ref"]],
                        "review_note": rv.get("note", ""), "reviewed": rv.get("reviewed", "")})
    return out


def main() -> None:
    import soundfile as sf
    import torch
    from embedding_head_experiment import held
    from report_2026_11_30_examples import spectrogram_png
    from rsed.hazard_mix import EventAudio
    from rsed.hazards import by_key
    from rsed.models.frontend import LogMelFrontend
    vocab = {r[1]: r[2] for r in csv.reader(open(FSD / "FSD50K.ground_truth/vocabulary.csv")) if r}
    labels = {r["fname"]: r["labels"].split(",") for r in csv.DictReader(open(FSD / "FSD50K.ground_truth/dev.csv"))}
    info = json.loads((FSD / "FSD50K.metadata/dev_clips_info_FSD50K.json").read_text())
    pp = json.loads((FSD / "FSD50K.metadata/pp_pnp_ratings_FSD50K.json").read_text())
    ev = EventAudio({"fsd50k": str(FSD)})
    fe = LogMelFrontend().eval()
    items = clips()
    for n, c in enumerate(items):
        assert c["source"] == "fsd50k" and c["clip"].startswith("dev/"), c
        fname = c["clip"].split("/")[1]
        d = OUT / c["hazard"]
        d.mkdir(parents=True, exist_ok=True)
        y = ev.load(c["source"], c["ref"])
        cap = 8.0 if by_key()[c["hazard"]].kind == "continuous" else 4.0
        a, b = segment(y, c["start"], c["end"], cap)
        if not (d / f"{fname}.mp3").exists():
            sf.write(d / f"{fname}.mp3", y * (0.89 / max(float(np.abs(y).max()), 1e-6)), SR, format="MP3")
            with torch.inference_mode():
                spectrogram_png(d / f"{fname}.png", fe(torch.from_numpy(y)[None]).numpy()[0])
        meta = info.get(fname, {})
        c.update({"fname": fname, "duration": len(y) / SR, "used": [a / SR, b / SR], "audio": f"{c['hazard']}/{fname}.mp3",
                  "image": f"{c['hazard']}/{fname}.png", "labels": labels.get(fname, []),
                  "ratings": {l: pp.get(fname, {}).get(vocab[l]) for l in WATCH[c["hazard"]] if l in vocab},
                  "title": meta.get("title", ""), "tags": meta.get("tags", []), "description": meta.get("description", ""),
                  "license": meta.get("license", ""), "uploader": meta.get("uploader", ""),
                  "freesound": f"https://freesound.org/s/{fname}/", "hold_out": bool(held(c["clip"]))})
        if n % 20 == 0:
            print(f"{n + 1}/{len(items)} {c['hazard']} {fname}: {len(y) / SR:.1f} s, used {a / SR:.1f}-{b / SR:.1f} s", flush=True)
    (OUT / "manifest.json").write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}/manifest.json: " + ", ".join(f"{k} {v}" for k, v in Counter(c['hazard'] for c in items).items()))


if __name__ == "__main__":
    main()
