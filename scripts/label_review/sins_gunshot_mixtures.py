"""SINS test mixtures with a gunshot, for listening with review_server.py: the version the model was scored on
(render version 2: the +0.52 DC offset of SINS was counted as background level, so events landed 25-50 dB above
the real background) and the corrected one (render version 3), same event, onset and EBR, both band-limited to
8 kHz as the model hears them. The v2 file has its DC removed for playback only (levels are unchanged).

    python scripts/label_review/sins_gunshot_mixtures.py     # -> results/hazard_review/sins_gunshot_mix/
    python scripts/label_review/review_server.py results/hazard_review/sins_gunshot_mix --port 8768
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
from rsed.hazard_eval import load_condition, scores  # noqa: E402
from rsed.hazard_mix import (MAX_EVENT_SECONDS, MIX_SECONDS, SR, EventAudio, _rms, band_limit,  # noqa: E402
                             load_segment, prepare_event, render)

OPTIONS = ["clear", "faint", "inaudible", "broken", "unsure"]
GUN = [427, 428, 429, 430]


def render_v2(row, events):
    """The rendering the cached SINS results were computed with (no DC removal)."""
    n = int(MIX_SECONDS * SR)
    bg = load_segment(row.bg_path, row.bg_offset, MIX_SECONDS)[:n]
    bg = np.pad(bg, (0, n - len(bg))) if len(bg) < n else bg
    ev = prepare_event(events.load(row.event_source, row.event_ref), row.event_start, row.event_end, MAX_EVENT_SECONDS)
    ev = ev[:n - SR]
    o = int(0.5 * SR + row.onset_u * max(n - len(ev) - SR, 0))
    gain = 10 ** (row.ebr / 20) * _rms(bg[o:o + len(ev)]) / _rms(ev)
    bg = bg.copy()
    bg[o:o + len(ev)] += gain * ev
    peak = float(np.abs(bg).max())
    return (bg * (0.99 / peak) if peak > 0.99 else bg).astype(np.float32), o / SR, (o + len(ev)) / SR


class Int8Scorer:
    """Gunshot score of the deployed int8 model (5 s windows, hop 2.5 s), exactly as in extraction."""

    def __init__(self, tflite: Path, win: float = 5.0, hop: float = 2.5):
        import torch
        from rsed.config import MODEL_SPECS
        from rsed.context.windows import tile_starts
        from rsed.models.frontend import LogMelFrontend
        from rsed.runtime.litert import LiteRTRunner
        self.torch, self.tile = torch, tile_starts
        self.runner = LiteRTRunner(tflite, num_threads=4)
        self.frontend = LogMelFrontend(MODEL_SPECS["mn04"].frontend).eval()
        self.win, self.hop = int(win * SR), int(hop * SR)

    def __call__(self, y: np.ndarray, on: float, off: float) -> float:
        st = self.tile(len(y), self.win, self.hop)
        st = [a for a in st if a / SR < off and (a + self.win) / SR > on]  # windows overlapping the event
        with self.torch.inference_mode():
            mel = self.frontend(self.torch.from_numpy(np.stack([y[a:a + self.win] for a in st]))).numpy()
        logits = np.stack([self.runner(m)["logits"] for m in mel])
        return float((1 / (1 + np.exp(-logits[:, GUN].astype(np.float64)))).max())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--per-ebr", type=int, default=4)
    ap.add_argument("--threshold", type=float, default=0.169, help="gunshot threshold (generic, ASC 8 kHz, 1/h)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/hazard_review/sins_gunshot_mix")
    args = ap.parse_args()
    out, rng = ROOT / args.out, random.Random(args.seed)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    _, _, xm, _ = load_condition(ROOT / "cache/calib_neutral", "mn04-int8", "sins_8k", 5.0, 2.5)
    s = scores(xm, GUN)
    events = EventAudio({k: str(ROOT / v) for k, v in
                         {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}.items()})
    scorer = Int8Scorer(ROOT / "exports/calib_neutral/mn04_w5s_audioset_int8.tflite")
    items, summary = [], []
    for ebr in (-6.0, 0.0, 6.0):
        rows = [i for i, r in enumerate(xm.rows) if r.hazard == "gunshot" and r.ebr == ebr]
        rng.shuffle(rows)
        det = lambda i: float(s[xm.row == i].max())  # noqa: E731
        hit = [i for i in rows if det(i) >= args.threshold][:args.per_ebr // 2]
        miss = [i for i in rows if det(i) < args.threshold][:args.per_ebr - len(hit)]
        for i in hit + miss:
            r, sc = xm.rows[i], det(i)
            y2, on, off = render_v2(r, events)
            y3, on3, off3 = render(r, events)
            assert abs(on - on3) < 1e-6
            y2b, y3b = band_limit(y2), band_limit(y3)
            sc2, sc3 = scorer(y2b, on, off), scorer(y3b, on, off)
            assert abs(sc2 - sc) < 0.02, (sc2, sc)  # v2 re-rendered = what the cache holds
            summary.append({"row": i, "ebr": ebr, "score_v2": sc2, "score_v3": sc3})
            for tag, y, scx in (("v2", y2b - y2b.mean(), sc2), ("v3", y3b, sc3)):
                name = f"gun_{i}_{tag}.wav"
                sf.write(out / "audio" / name, y, SR)
                what = ("bản model đã nghe (lỗi DC)" if tag == "v2" else "bản đã sửa (đúng tỉ lệ)")
                items.append({"id": name.removesuffix(".wav"), "audio": name, "suggested": "", "labels": [r.event_clip, r.event_source],
                              "title": f"mẫu {i} · EBR {ebr:+.0f} dB · {what} · súng ở {on:.1f}–{off:.1f} s · "
                                       f"điểm model {scx:.3f} ({'bắt được' if scx >= args.threshold else 'bỏ sót'})",
                              "tags": [], "description": f"SINS {r.bg_key}, offset {r.bg_offset:.1f} s; event {r.event_ref}",
                              "license": "", "uploader": ""})
    (out / "items.json").write_text(json.dumps({"title": "SINS + tiếng súng: nghe mẫu trộn", "options": OPTIONS,
                                                "items": items}, indent=1, ensure_ascii=False))
    (out / "scores.json").write_text(json.dumps(summary, indent=1))
    for r in summary:
        print(f"row {r['row']:>5} EBR {r['ebr']:+.0f}: score v2 {r['score_v2']:.3f} -> v3 {r['score_v3']:.3f}")
    print(f"{len(items)} clips -> {out}")


if __name__ == "__main__":
    main()
