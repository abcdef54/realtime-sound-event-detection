"""Run the three-level SINS hazard listening review at http://localhost:8777."""
import argparse
import json
import shutil
from dataclasses import replace
from http.server import ThreadingHTTPServer
from pathlib import Path

from review_server import Review, handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8777)
    args = parser.parse_args()
    root = Path("results/hazard_review")
    source = root / "far_near_ladder_v4"
    folder = root / "dog_bark_context"
    folder.mkdir(exist_ok=True)
    audio_dir = folder / "audio"
    audio_dir.mkdir(exist_ok=True)
    sounds = {"glass_break": "Kính vỡ", "baby_cry": "Em bé khóc", "scream": "Tiếng hét",
              "alarm": "Chuông báo động", "siren": "Còi khẩn cấp", "explosion": "Tiếng nổ",
              "fireworks": "Pháo hoa", "fire": "Tiếng lửa", "dog_bark": "Chó sủa"}
    from rsed.hazard_mix import SR, EventAudio, MixRow, band_limit, render
    import numpy as np
    import soundfile as sf

    with np.load("cache/v6/hazards_mn04_sins_8k_test_mix_w2_h1.npz") as cache:
        rows = [MixRow(**r) for r in json.loads(str(cache["rows_json"]))]
    events = EventAudio({"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"})
    clips = []
    for key, name in sounds.items():
        base = next(row for row in rows if row.hazard == key)
        for level in (6, 10, 20):
            item_id = f"{key}_sins_p{level}dB"
            path = audio_dir / f"{item_id}.wav"
            original = source / "audio" / path.name
            if original.exists():
                shutil.copyfile(original, path)
            else:
                samples, _, _ = render(replace(base, ebr=float(level)), events)
                sf.write(path, band_limit(samples), SR)
            clips.append({"id": item_id, "audio": path.name, "sound": name, "level": level})
    data = {"title": "Âm thanh trong nền nhà SINS", "items": clips,
            "options": ["no_alert", "borderline", "alert"]}
    (folder / "items.json").write_text(json.dumps(data, ensure_ascii=False))
    review = Review(folder, folder / "labels.csv")
    page = Path(__file__).with_suffix(".html").read_text()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler(review, page))
    print(f"Open http://localhost:{args.port} | Ratings: {review.labels_file}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
