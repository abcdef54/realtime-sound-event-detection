"""Loudness ladders for judging whether the far / near test levels are fair to the model: one hazard test event
over one background, rendered (render v3, as in the benchmark) at every level of that hazard, for ASC (full band)
and the SINS home (8 kHz). Each clip shows the deployed model's score and whether it alerts at the operating point:
  ASC   generic thresholds tuned on ASC dev (3/h system budget, n-shots)
  SINS  classes/rules from ASC dev 8 kHz, thresholds re-chosen on the first 24 h at the home (1/h budget)
Model: MN04 int8 (neutral calibration), 5 s windows, hop 2.5 s.

    python scripts/label_review/far_near_ladder.py        # -> results/hazard_review/far_near_ladder/
    python scripts/label_review/review_server.py results/hazard_review/far_near_ladder --port 8770
"""
import argparse
import dataclasses
import json
import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rsed.hazard_eval import (choose_threshold_rule, keep_hazards, load_condition, scores, stream_hours,  # noqa: E402
                              tune_detector)
from rsed.hazard_mix import SR, EventAudio, HazardWindows, band_limit, render  # noqa: E402
from rsed.hazards import by_key, enabled_hazards  # noqa: E402

OPTIONS = ["should_alert", "miss_ok", "inaudible", "broken", "unsure"]
CACHE, TAG, WIN, HOP = ROOT / "cache/v3", "mn04-int8", 5.0, 2.5


def detectors():
    """{"asc": {hazard: detector}, "sins": {hazard: detector}} at the operating points described above."""
    hz = enabled_hazards()
    keys = [h.key for h in hz]
    tm, ts, _, _ = load_condition(CACHE, TAG, "asc_full", WIN, HOP)
    tm = keep_hazards(tm, keys)
    asc = {h.key: tune_detector(h, tm, ts, 3.0 / len(hz), "n-shots") for h in hz}
    L = lambda n: HazardWindows.load(CACHE / f"hazards_{TAG}_{n}_w5_h2.5.npz")  # noqa: E731
    gm, gs = keep_hazards(L("asc_8k_tune_mix"), keys), L("asc_8k_tune_stream")
    site = HazardWindows.load(CACHE / f"hazards_{TAG}_sins_8k_tune_stream_w5_h2.5_first24h.npz")
    rh = stream_hours(site)
    keep = np.flatnonzero(np.cumsum(rh) <= 24 + 1e-6)
    m, hrs, per = np.isin(site.row, keep), float(rh[keep].sum()), 1.0 / len(hz)
    sins = {}
    for h in hz:
        d = tune_detector(h, gm, gs, per, "n-shots")
        t = choose_threshold_rule(scores(site, d["classes"])[m], site.row[m], hrs, per, tuple(d["rule"]))
        sins[h.key] = {**d, "threshold": t}
    return {"asc": asc, "sins": sins}


class Scorer:
    def __init__(self):
        import torch
        from rsed.config import MODEL_SPECS
        from rsed.context.windows import tile_starts
        from rsed.models.frontend import LogMelFrontend
        from rsed.runtime.litert import LiteRTRunner
        self.torch, self.tile = torch, tile_starts
        self.runner = LiteRTRunner(ROOT / "exports/calib_neutral/mn04_w5s_audioset_int8.tflite", num_threads=4)
        self.frontend = LogMelFrontend(MODEL_SPECS["mn04"].frontend).eval()
        self.win, self.hop = int(WIN * SR), int(HOP * SR)

    def __call__(self, y, on, off, det):
        """(max score over windows overlapping the event, alert?) with the detector's k-of-n rule."""
        st = self.tile(len(y), self.win, self.hop)
        with self.torch.inference_mode():
            mel = self.frontend(self.torch.from_numpy(np.stack([y[a:a + self.win] for a in st]))).numpy()
        lg = np.stack([self.runner(m)["logits"] for m in mel])
        p = (1 / (1 + np.exp(-lg[:, det["classes"]].astype(np.float64)))).max(1)
        ov = np.array([a / SR < off and (a + self.win) / SR > on for a in st])
        k, n = det["rule"]
        hit = p >= det["threshold"]
        alert = any(hit[i:i + n].sum() >= k and ov[i:i + n].any() for i in range(len(hit) - n + 1))
        return float(p[ov].max()), bool(alert)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hazards", nargs="+", default=["glass_break", "dog_bark", "baby_cry", "scream"])
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", default="results/hazard_review/far_near_ladder")
    args = ap.parse_args()
    out, rng = ROOT / args.out, random.Random(args.seed)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    dets, scorer = detectors(), Scorer()
    events = EventAudio({k: str(ROOT / v) for k, v in
                         {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}.items()})
    items = []
    for hz in args.hazards:
        for src, cond in (("asc", "asc_full"), ("sins", "sins_8k")):
            _, _, xm, _ = load_condition(CACHE, TAG, cond, WIN, HOP)
            cand = [r for r in xm.rows if r.hazard == hz and r.mix_id.endswith("/0")]
            base = rng.choice(cand)
            det = dets[src][hz]
            for ebr in by_key()[hz].ebrs:
                row = dataclasses.replace(base, ebr=float(ebr))
                y, on, off = render(row, events)
                if src == "sins":
                    y = band_limit(y)
                sc, alert = scorer(y, on, off, det)
                band = "cần báo" if ebr >= by_key()[hz].alert_min_ebr else "rất xa (tham khảo)"
                name = f"{hz}_{src}_{ebr:+.0f}dB.wav".replace("+", "p").replace("-", "m")
                sf.write(out / "audio" / name, y, SR)
                where = f"ASC · {base.scene} (nơi lạ)" if src == "asc" else "nhà SINS (8 kHz)"
                items.append({
                    "id": name.removesuffix(".wav"), "audio": name, "suggested": "", "labels": [base.event_ref],
                    "title": f"[{hz} · {where}] {band} {ebr:+.0f} dB · âm thanh ở {on:.1f}–{off:.1f} s · "
                             f"model: {'BÁO ĐỘNG' if alert else 'không báo'} (điểm {sc:.3f}, ngưỡng {det['threshold']:.3f})",
                    "tags": [f"cùng âm thanh, cùng nền; chỉ khác mức to", f"luật {det['rule'][0]}-of-{det['rule'][1]}"],
                    "description": f"nền {base.bg_key}, offset {base.bg_offset:.1f} s; sự kiện {base.event_source} {base.event_ref}",
                    "license": "", "uploader": ""})
                print(f"{hz:<11} {src:<4} {ebr:+5.0f} dB score {sc:.3f} thr {det['threshold']:.3f} -> {'ALERT' if alert else '-'}",
                      flush=True)
    (out / "items.json").write_text(json.dumps({"title": "Mức to (đo theo cảm nhận của tai): mức nào thì hệ thống nên báo động?",
                                                "options": OPTIONS, "items": items}, indent=1, ensure_ascii=False))
    print(f"{len(items)} clips -> {out}")


if __name__ == "__main__":
    main()
