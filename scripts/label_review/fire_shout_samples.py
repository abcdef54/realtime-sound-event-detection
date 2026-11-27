"""Fire and shout/yell, the two hazards the AudioSet head barely detects, for listening with review_server.py:
  1. example clips from results/hazards/events.csv (as mixed: reviewed segment, silence trimmed), each with the
     three AudioSet classes MN04 (fp32, 2 s windows) scores highest, to see what it hears instead;
  2. SINS home test mixtures at +20 dB ("near"), as the model hears them (8 kHz), with its decision at the
     site-calibrated operating point: 2 s windows, N-shots, thresholds from the first 24 h at the home, 1/h.

    python scripts/label_review/fire_shout_samples.py     # -> results/hazard_review/fire_shout/
    python scripts/label_review/review_server.py results/hazard_review/fire_shout --port 8772
"""
import argparse
import csv
import json
import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from rsed.hazard_eval import (choose_threshold_rule, event_hits, keep_hazards, scores, stream_hours,  # noqa: E402
                              tune_detector)
from rsed.hazard_mix import (MAX_EVENT_SECONDS, MAX_EVENT_SECONDS_CONTINUOUS, SR, EventAudio, HazardWindows,  # noqa: E402
                             band_limit, prepare_event, render)
from rsed.hazards import by_key, enabled_hazards  # noqa: E402
from rsed.labels import audioset_names  # noqa: E402
from rsed.taggers import load_tagger  # noqa: E402

OPTIONS = ["correct_label", "wrong_label", "ambiguous", "unsure"]
CACHE, TAG, WIN, HOP = ROOT / "cache/v5", "mn04", 2.0, 1.0


def site_detectors():
    hz = enabled_hazards()
    L = lambda n: HazardWindows.load(CACHE / f"hazards_{TAG}_{n}_w2_h1.npz")  # noqa: E731
    gm, gs = keep_hazards(L("asc_8k_tune_mix"), [h.key for h in hz]), L("asc_8k_tune_stream")
    site = HazardWindows.load(CACHE / f"hazards_{TAG}_sins_8k_tune_stream_w2_h1_first24h.npz")
    rh = stream_hours(site)
    keep = np.flatnonzero(np.cumsum(rh) <= 24 + 1e-6)
    m, hrs, per = np.isin(site.row, keep), float(rh[keep].sum()), 1.0 / len(hz)
    out = {}
    for h in hz:
        d = tune_detector(h, gm, gs, per, "n-shots")
        out[h.key] = {**d, "threshold": choose_threshold_rule(scores(site, d["classes"])[m], site.row[m], hrs, per,
                                                              tuple(d["rule"]))}
    return out


@torch.inference_mode()
def top_classes(tagger, y, names, classes, k=3):
    win, hop = int(WIN * SR), int(HOP * SR)
    if len(y) < win:
        y = np.pad(y, (0, win - len(y)))
    st = range(0, len(y) - win + 1, hop)
    x = torch.from_numpy(np.stack([y[a:a + win] for a in st])).to(tagger.device)
    p = torch.sigmoid(tagger.logits(x)).float().cpu().numpy().max(0)
    top = np.argsort(-p)[:k]
    return ", ".join(f"{names[i]} {p[i]:.2f}" for i in top), float(p[classes].max())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hazards", nargs="+", default=["fire", "shout_yell"])
    ap.add_argument("--tune", type=int, default=10)
    ap.add_argument("--test", type=int, default=6)
    ap.add_argument("--mixes", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results/hazard_review/fire_shout")
    args = ap.parse_args()
    out, rng = ROOT / args.out, random.Random(args.seed)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    names = audioset_names()
    tagger = load_tagger("mn04", "auto")
    events = EventAudio({k: str(ROOT / v) for k, v in
                         {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}.items()})
    ev_rows = list(csv.DictReader(open(ROOT / "results/hazards/events.csv")))
    dets = site_detectors()
    xm = HazardWindows.load(CACHE / f"hazards_{TAG}_sins_8k_test_mix_w2_h1.npz")
    items = []
    for hz in args.hazards:
        h = by_key()[hz]
        classes = list(h.indices)
        cap = MAX_EVENT_SECONDS_CONTINUOUS if h.kind == "continuous" else MAX_EVENT_SECONDS
        rows = [r for r in ev_rows if r["hazard"] == hz]
        chosen = (rng.sample([r for r in rows if r["split"] == "tune"], args.tune)
                  + rng.sample([r for r in rows if r["split"] == "test"], args.test))
        for r in chosen:
            st = float(r["start"]) if r["start"] else None
            en = float(r["end"]) if r["end"] else None
            y = prepare_event(events.load(r["source"], r["ref"]), st, en, cap)
            y = y / max(1e-6, float(np.abs(y).max())) * 0.5  # listening level only
            name = f"{hz}_{r['source']}_{r['split']}_{Path(r['ref']).stem}.wav"
            sf.write(out / "audio" / name, y, SR)
            top, own = top_classes(tagger, y, names, classes)
            items.append({"id": name.removesuffix(".wav"), "audio": name, "suggested": "correct_label",
                          "title": f"[{hz} · clip gốc · {r['source']} · {r['split']}] model nghe thấy: {top}",
                          "labels": [r["origin"], r["clip_id"]],
                          "tags": [f"điểm cao nhất của class {hz}: {own:.2f}",
                                   "class của hazard: " + ", ".join(names[c] for c in classes)],
                          "description": f"{r['source']} {r['ref']}", "license": "", "uploader": ""})
        d = dets[hz]
        hit, _ = event_hits(scores(xm, d["classes"]), d["threshold"], xm, tuple(d["rule"]))
        mix = [i for i, r in enumerate(xm.rows) if r.hazard == hz and r.ebr == 20.0]
        for i in rng.sample(mix, args.mixes):
            r = xm.rows[i]
            y, on, off = render(r, events)
            name = f"{hz}_sins_mix_{i}.wav"
            sf.write(out / "audio" / name, band_limit(y), SR)
            p = float((1 / (1 + np.exp(-xm.logits[xm.row == i][:, d["classes"]].astype(np.float64)))).max())
            items.append({"id": name.removesuffix(".wav"), "audio": name, "suggested": "correct_label",
                          "title": f"[{hz} · nhà SINS · +20 dB (gần)] âm thanh ở {on:.1f}–{off:.1f} s · model: "
                                   f"{'BÁO ĐỘNG' if hit[i] else 'không báo'} (điểm {p:.3f}, ngưỡng {d['threshold']:.3f})",
                          "labels": [r.event_ref], "tags": ["2 s, N-shots, ngưỡng sau hiệu chỉnh 24 giờ, 1/h"],
                          "description": f"nền {r.bg_key}; sự kiện {r.event_source} {r.event_ref}",
                          "license": "", "uploader": ""})
        print(f"{hz}: {args.tune + args.test} clips + {args.mixes} mixtures", flush=True)
    (out / "items.json").write_text(json.dumps({"title": "Fire và shout/yell: nhãn có đúng không, model nghe thấy gì?",
                                                "options": OPTIONS, "items": items}, indent=1, ensure_ascii=False))
    print(f"{len(items)} clips -> {out}")


if __name__ == "__main__":
    main()
