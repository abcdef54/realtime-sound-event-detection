"""Hazard mixtures of the benchmark, for judging by ear whether the event loudness is realistic:
  ASC (full band, as the model heard it; no DC problem) at the three EBRs, over different scenes;
  SINS (8 kHz as the model hears it): the version all SINS results so far were scored on (render v2: +0.52 DC offset
  counted as background level, events 37-50 dB louder than requested) and the corrected one (render v3).

    python scripts/label_review/hazard_mix_loudness.py      # -> results/hazard_review/hazard_loudness/
    python scripts/label_review/review_server.py results/hazard_review/hazard_loudness --port 8769
"""
import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rsed.hazard_eval import load_condition  # noqa: E402
from rsed.hazard_mix import SR, EventAudio, band_limit, render  # noqa: E402
from rsed.hazards import by_key  # noqa: E402
from sins_gunshot_mixtures import render_v2  # noqa: E402

OPTIONS = ["too_quiet", "realistic", "too_loud", "inaudible", "broken", "unsure"]


def levels(y, on, off):
    """(event-to-background ratio dB measured on the clip, background RMS dBFS, event peak dBFS)."""
    y = y - y.mean()
    a, b = int(on * SR), int(off * SR)
    bg = np.concatenate([y[:a], y[b:]])
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)  # noqa: E731
    return 20 * np.log10(rms(y[a:b]) / rms(bg)), 20 * np.log10(rms(bg)), 20 * np.log10(float(np.abs(y[a:b]).max()) + 1e-9)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hazards", nargs="+", default=["glass_break", "dog_bark", "baby_cry", "scream"])
    ap.add_argument("--sins-rows", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="results/hazard_review/hazard_loudness")
    args = ap.parse_args()
    out, rng = ROOT / args.out, random.Random(args.seed)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    events = EventAudio({k: str(ROOT / v) for k, v in
                         {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}.items()})
    cache = ROOT / "cache/calib_neutral"
    _, _, asc, _ = load_condition(cache, "mn04-int8", "asc_full", 5.0, 2.5)
    _, _, sins, _ = load_condition(cache, "mn04-int8", "sins_8k", 5.0, 2.5)

    def score(hw, i, classes):
        p = 1 / (1 + np.exp(-hw.logits[hw.row == i][:, classes].astype(np.float64)))
        return float(p.max())

    items = []

    def add(name, y, on, off, title, desc, sug=""):
        sf.write(out / "audio" / name, y, SR)
        e, bgl, pk = levels(y, on, off)
        items.append({"id": name.removesuffix(".wav"), "audio": name, "suggested": sug, "labels": [],
                      "title": title + f" · âm thanh ở {on:.1f}–{off:.1f} s",
                      "tags": [f"sự kiện/nền đo được {e:+.0f} dB", f"nền {bgl:.0f} dBFS", f"đỉnh sự kiện {pk:.0f} dBFS"],
                      "description": desc, "license": "", "uploader": ""})

    for hz in args.hazards:
        classes = list(by_key()[hz].indices)
        rows = [i for i, r in enumerate(asc.rows) if r.hazard == hz]
        scenes_used = set()
        for ebr in (-6.0, 0.0, 6.0):
            cand = [i for i in rows if asc.rows[i].ebr == ebr and asc.rows[i].scene not in scenes_used]
            i = rng.choice(cand)
            r = asc.rows[i]
            scenes_used.add(r.scene)
            y, on, off = render(r, events)
            add(f"{hz}_asc_{i}.wav", y, on, off,
                f"[{hz} · ASC · {r.scene}] EBR {ebr:+.0f} dB (model đã nghe, đủ dải) · điểm model {score(asc, i, classes):.2f}",
                f"ASC {r.bg_key}; event {r.event_source} {r.event_ref}")
        srows = [i for i, r in enumerate(sins.rows) if r.hazard == hz]
        for i in rng.sample(srows, args.sins_rows):
            r = sins.rows[i]
            y2, on, off = render_v2(r, events)
            y3, _, _ = render(r, events)
            y2 = band_limit(y2)
            add(f"{hz}_sins_{i}_v2.wav", y2 - y2.mean(), on, off,
                f"[{hz} · SINS · nhà] EBR yêu cầu {r.ebr:+.0f} dB · BẢN MODEL ĐÃ NGHE (lỗi DC) · điểm model "
                f"{score(sins, i, classes):.2f}", f"SINS {r.bg_key}; event {r.event_source} {r.event_ref}")
            add(f"{hz}_sins_{i}_v3.wav", band_limit(y3), on, off,
                f"[{hz} · SINS · nhà] EBR {r.ebr:+.0f} dB · BẢN ĐÃ SỬA (đúng tỉ lệ)",
                f"SINS {r.bg_key}; event {r.event_source} {r.event_ref}")
    (out / "items.json").write_text(json.dumps({"title": "Glass break, dog bark, baby cry, scream: mức to có thực tế không?",
                                                "options": OPTIONS, "items": items}, indent=1, ensure_ascii=False))
    print(f"{len(items)} clips -> {out}")


if __name__ == "__main__":
    main()
