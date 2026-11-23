"""Zero-shot evaluation of the pretrained AudioSet head on ESC-50 (no training, no fine-tuning).

Two complementary views, both computed from cached AudioSet logits:

1. Detection / ranking (per-class AP): for each *supported* ESC-50 class c, all evaluated clips are
   ranked by score_c (positives = clips of class c, negatives = every other clip, including clips of
   unsupported classes). Reports AP per class and macro mAP. Threshold-free.

2. Closed-set classification (single-label, ESC-50 protocol restricted to supported classes):
   among clips whose true class is supported, predict argmax over the supported classes' scores.
   Reports top-1 / top-5 accuracy and per-class precision / recall / F1 (+ macro F1). Argmax is
   used instead of a probability threshold because no threshold can be tuned without training
   data; AudioSet sigmoid outputs are not calibrated for ESC-50.

Clips of unsupported classes are never counted as correct/incorrect predictions; for them the
report lists the AudioSet labels the model actually predicts (diagnostic only).
"""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_fscore_support

from ..labels import audioset_names
from .esc50_mapping import DIRECT, RELATED, UNSUPPORTED, esc50_scores, mapping_by_name


def sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _mean(xs) -> float | None:
    xs = [x for x in xs if x is not None and not np.isnan(x)]
    return float(np.mean(xs)) if xs else None


def evaluate(logits: np.ndarray, targets: np.ndarray, folds: np.ndarray, class_names: list[str],
             top_k_unsupported: int = 3, mapping=None) -> dict:
    """`mapping`: tuple of ClassMapping for the target dataset (default: ESC-50)."""
    probs = sigmoid(logits.astype(np.float64))
    scores, supported = esc50_scores(probs, class_names, mapping)
    mp = mapping_by_name(mapping)
    sup_set = set(supported)
    n_classes = len(class_names)

    # ---- 1. per-class AP over all evaluated clips
    ap = {}
    for c in supported:
        y = (targets == c).astype(int)
        ap[c] = float(average_precision_score(y, scores[:, c])) if y.sum() > 0 else None

    # ---- 2. closed-set classification on clips whose class is supported
    sup_cols = np.array(supported)
    cls_mask = np.isin(targets, sup_cols)
    s = scores[cls_mask][:, sup_cols]
    y_true = targets[cls_mask]
    order = np.argsort(-s, axis=1)
    y_pred = sup_cols[order[:, 0]]
    top5 = sup_cols[order[:, :5]]
    acc = float((y_pred == y_true).mean()) if len(y_true) else None
    acc5 = float((top5 == y_true[:, None]).any(axis=1).mean()) if len(y_true) else None
    p, r, f1, n = precision_recall_fscore_support(y_true, y_pred, labels=sup_cols, zero_division=0)
    confusion = confusion_matrix(y_true, y_pred, labels=sup_cols)
    prf = {int(c): (float(p[i]), float(r[i]), float(f1[i]), int(n[i])) for i, c in enumerate(sup_cols)}

    # ---- unsupported classes: what does the AudioSet head predict instead?
    names = audioset_names()
    unsupported_report = {}
    for c in range(n_classes):
        if c in sup_set:
            continue
        m = targets == c
        if not m.any():
            continue
        top1 = Counter(names[i] for i in probs[m].argmax(axis=1))
        unsupported_report[class_names[c]] = {
            "n_clips": int(m.sum()),
            "most_frequent_audioset_top1": top1.most_common(top_k_unsupported),
            "note": mp[class_names[c]].note,
        }

    # ---- per-class table
    per_class = []
    for c, name in enumerate(class_names):
        m = mp[name]
        row = {"class": name, "tier": m.tier, "n_clips": int((targets == c).sum()),
               "audioset_labels": "; ".join(n for _, n in m.audioset), "ap": None,
               "precision": None, "recall": None, "f1": None, "note": m.note}
        if c in sup_set:
            row["ap"] = ap[c]
            row["precision"], row["recall"], row["f1"], _ = prf[c]
        per_class.append(row)

    def agg(tiers):
        cs = [c for c in supported if mp[class_names[c]].tier in tiers]
        sel = np.isin(y_true, cs)
        return {
            "n_classes": len(cs),
            "mAP": _mean(ap[c] for c in cs),
            "macro_f1": _mean(prf[c][2] for c in cs if prf[c][3] > 0),
            # accuracy of clips from these classes (prediction still over all supported classes)
            "top1_acc": float((y_pred[sel] == y_true[sel]).mean()) if sel.any() else None,
        }

    per_fold = {}
    for f in sorted(set(folds.tolist())):
        fm = folds == f
        fc = fm[cls_mask]
        per_fold[int(f)] = {
            "n_clips": int(fm.sum()),
            "mAP": _mean(float(average_precision_score((targets[fm] == c).astype(int), scores[fm, c]))
                         for c in supported if (targets[fm] == c).any()),
            "top1_acc": float((y_pred[fc] == y_true[fc]).mean()) if fc.any() else None,
        }

    return {
        "protocol": {
            "model_head": "pretrained AudioSet classifier (527 sigmoid outputs), no training",
            "esc50_score": "max sigmoid prob over mapped AudioSet classes",
            "ap": "per supported class, ranking over all evaluated clips",
            "classification": "argmax over supported classes, clips of supported classes only",
        },
        "n_clips_total": int(len(targets)),
        "n_clips_supported": int(cls_mask.sum()),
        "n_supported_classes": len(supported),
        "unsupported_classes": [class_names[c] for c in range(n_classes) if c not in sup_set],
        "aggregate": {
            "all_supported": {**agg((DIRECT, RELATED)), "top1_acc": acc, "top5_acc": acc5},
            "direct_only": agg((DIRECT,)),
            "related_only": agg((RELATED,)),
        },
        "per_fold": per_fold,
        "per_class": per_class,
        "confusion": {"labels": [class_names[c] for c in sup_cols], "matrix": confusion.tolist(),
                      "rows": "true class", "cols": "predicted class"},
        "unsupported_predictions": unsupported_report,
    }


def write_report(result: dict, out_dir: str | Path, extra: dict | None = None,
                 name: str = "esc50_audioset_head") -> tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    js = out_dir / f"{name}.json"
    js.write_text(json.dumps({**result, **(extra or {})}, indent=2))
    cs = out_dir / f"{name}_per_class.csv"
    with open(cs, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(result["per_class"][0]))
        w.writeheader()
        w.writerows(result["per_class"])
    return js, cs


def format_report(result: dict) -> str:
    def fmt(x):
        return "  -  " if x is None else f"{x:.3f}"

    lines = [f"{'class':<18}{'tier':<12}{'n':>4}{'AP':>8}{'P':>8}{'R':>8}{'F1':>8}  AudioSet labels"]
    for r in sorted(result["per_class"], key=lambda r: (r["tier"] == UNSUPPORTED, -(r["ap"] or 0))):
        lines.append(f"{r['class']:<18}{r['tier']:<12}{r['n_clips']:>4}{fmt(r['ap']):>8}{fmt(r['precision']):>8}"
                     f"{fmt(r['recall']):>8}{fmt(r['f1']):>8}  {r['audioset_labels'] or r['note']}")
    lines.append("")
    for k, a in result["aggregate"].items():
        extra = f"  top5_acc={fmt(a['top5_acc'])}" if "top5_acc" in a else ""
        lines.append(f"[{k:<13}] classes={a['n_classes']:>2}  mAP={fmt(a['mAP'])}  macroF1={fmt(a['macro_f1'])}"
                     f"  top1_acc={fmt(a['top1_acc'])}{extra}")
    for f, a in result["per_fold"].items():
        lines.append(f"[fold {f}] clips={a['n_clips']:>4}  mAP={fmt(a['mAP'])}  top1_acc={fmt(a['top1_acc'])}")
    lines.append(f"clips: {result['n_clips_total']} total, {result['n_clips_supported']} of supported classes")
    lines.append(f"UNSUPPORTED ({len(result['unsupported_classes'])}): {', '.join(result['unsupported_classes'])}")
    for name, u in result["unsupported_predictions"].items():
        top = ", ".join(f"{n} x{c}" for n, c in u["most_frequent_audioset_top1"])
        lines.append(f"  {name:<18} model top-1 AudioSet labels: {top}")
    return "\n".join(lines)
