"""Window-length sweep + top-k decision rule, PyTorch fp32 vs int8 TFLite, streaming / memory-capped.

    .venv-export/bin/python -m rsed.export.window_sweep --models mn01 mn02 mn04 --windows 1 2 3 4 5

Needs `exports/<model>_w<W>s_audioset_int8.tflite` for every window (made by `python -m rsed.export`).
ESC-50 clips are 5 s, so 5 s is the longest window that can be tested without zero padding (the
models were trained on 10 s AudioSet clips; 10 s cannot be evaluated on ESC-50).

Windows tile the whole clip: n = ceil((5 - W) / (W / 2)) + 1 windows with evenly spaced starts
(~50 % overlap, last window ends at the clip end). Clip score = max over windows of each AudioSet
probability, mapped to ESC-50 classes (max over mapped labels). Evaluated on the eval fold only, so
no clip used for int8 calibration (other folds) is in the test set.

Outputs per (model, window, precision): mAP, top-k accuracy k = 1..5 over the 46 supported
classes, and for hazard-relevant classes the recall and false-alarm count of the rule
"alert if class c is among the top-k".
"""
from __future__ import annotations

import argparse
import json
import math
import resource
from pathlib import Path

import numpy as np
import torch

from ..audio import load_audio, pad_or_truncate
from ..datasets import esc50
from ..evaluation import evaluate
from ..evaluation.esc50_mapping import esc50_scores
from ..memguard import start_memory_guard
from ..models import EfficientATExtractor

HAZARD = ["glass_breaking", "siren", "crying_baby", "clock_alarm", "fireworks", "door_wood_knock", "coughing"]
SR, CLIP = 32000, 5 * 32000


def window_starts(win: int) -> np.ndarray:
    if win >= CLIP:
        return np.array([0])
    n = math.ceil((CLIP - win) / (win / 2)) + 1
    return np.round(np.linspace(0, CLIP - win, n)).astype(int)


@torch.inference_mode()
def clip_probs(model, runner, wavs: np.ndarray, win: int, chunk: int = 16) -> tuple[np.ndarray, np.ndarray]:
    """Per-clip max-over-windows AudioSet probabilities for fp32 PyTorch and the int8 TFLite runner."""
    starts = window_starts(win)
    p32, p8 = [], []
    for c0 in range(0, len(wavs), chunk):
        w = torch.from_numpy(np.stack([wavs[c0:c0 + chunk, s:s + win] for s in starts], axis=1))  # (n, k, win)
        n, k, _ = w.shape
        mel = model.frontend(w.reshape(n * k, win))  # (n*k, mels, frames)
        logits, _ = model.net(mel.unsqueeze(1))
        p32.append(torch.sigmoid(logits).reshape(n, k, -1).amax(1).numpy())
        l8 = np.stack([runner(m)["logits"] for m in mel.numpy()])
        p8.append((1 / (1 + np.exp(-l8.astype(np.float64)))).reshape(n, k, -1).max(1))
    return np.concatenate(p32), np.concatenate(p8)


def analyse(probs: np.ndarray, y: np.ndarray, folds: np.ndarray, names: list[str]) -> dict:
    p = probs.clip(1e-7, 1 - 1e-7)
    res = evaluate(np.log(p / (1 - p)), y, folds, names)["aggregate"]["all_supported"]
    s, sup = esc50_scores(probs, names)
    sup = np.array(sup)
    rank = np.argsort(-s[:, sup], axis=1)
    m = np.isin(y, sup)
    out = {"mAP": res["mAP"], "macro_f1": res["macro_f1"],
           "topk_acc": [float((sup[rank[m, :k]] == y[m, None]).any(1).mean()) for k in range(1, 6)], "hazard": {}}
    tp = np.zeros(5)
    fa = np.zeros(5)
    npos = 0
    for c in HAZARD:
        ci = names.index(c)
        pos = np.where(rank == np.where(sup == ci)[0][0])[1]  # rank position of class c per clip
        rec = [float((pos[y == ci] < k).mean()) for k in range(1, 6)]
        fal = [int((pos[y != ci] < k).sum()) for k in range(1, 6)]
        out["hazard"][c] = {"recall": rec, "false_alarms": fal, "n_pos": int((y == ci).sum())}
        tp += np.array(rec) * (y == ci).sum()
        fa += np.array(fal)
        npos += int((y == ci).sum())
    out["hazard_pooled"] = {"recall": (tp / npos).tolist(), "false_alarms": fa.astype(int).tolist(),
                            "false_alarms_per_class": (fa / len(HAZARD)).tolist(),
                            "n_pos": npos, "n_neg_per_class": int(len(y) - npos / len(HAZARD))}
    return out


def main(argv=None):
    from .tflite import TFLiteRunner

    ap = argparse.ArgumentParser(prog="python -m rsed.export.window_sweep")
    ap.add_argument("--models", nargs="+", default=["mn01", "mn02", "mn04"])
    ap.add_argument("--windows", nargs="+", type=float, default=[1, 2, 3, 4, 5])
    ap.add_argument("--data-root", default="data")
    ap.add_argument("--exports", default="exports")
    ap.add_argument("--eval-fold", type=int, default=1)
    ap.add_argument("--limit-clips", type=int, default=None, help="smoke test on the first N eval clips")
    ap.add_argument("--out", default="results/window_sweep/summary.json")
    ap.add_argument("--max-rss-mb", type=float, default=2500)
    args = ap.parse_args(argv)
    start_memory_guard(args.max_rss_mb)
    torch.set_num_threads(4)

    clips = esc50.load_meta(args.data_root)
    names = esc50.class_names(clips)
    ev = [c for c in clips if c.fold == args.eval_fold][: args.limit_clips]
    adir = esc50.dataset_dir(args.data_root) / "audio"
    wavs = np.stack([pad_or_truncate(load_audio(adir / c.filename), CLIP) for c in ev])
    y = np.array([c.target for c in ev])
    folds = np.array([c.fold for c in ev])

    summary = {"eval_fold": args.eval_fold, "n_clips": len(ev), "hazard_classes": HAZARD, "results": {}}
    for name in args.models:
        model = EfficientATExtractor.from_pretrained(name, device="cpu")
        for wsec in args.windows:
            win = int(wsec * SR)
            path = Path(args.exports) / f"{name}_w{wsec:g}s_audioset_int8.tflite"
            if not path.exists():
                print(f"skip {name} {wsec:g}s: {path} missing")
                continue
            runner = TFLiteRunner(path.read_bytes(), num_threads=4)
            p32, p8 = clip_probs(model, runner, wavs, win)
            key = f"{name}_w{wsec:g}s"
            summary["results"][key] = {"model": name, "window_s": wsec, "n_windows_per_clip": len(window_starts(win)),
                                       "fp32": analyse(p32, y, folds, names), "int8": analyse(p8, y, folds, names)}
            r = summary["results"][key]
            print(f"{key:10s} fp32 mAP={r['fp32']['mAP']:.3f} top1..5={[round(x, 3) for x in r['fp32']['topk_acc']]} | "
                  f"int8 mAP={r['int8']['mAP']:.3f} top1..5={[round(x, 3) for x in r['int8']['topk_acc']]} | "
                  f"peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB", flush=True)
            del runner
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
