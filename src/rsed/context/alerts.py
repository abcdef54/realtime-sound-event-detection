"""Streaming-style detection of the TUT Rare 2017 events from AudioSet tagger outputs, with the protocol of
the TUT Rare anomaly benchmark (research/benchmark_results/tut_rare2017_anomaly), so the numbers compare
with its kNN/GMM and supervised heads:

  * windows tile each 30 s mixture (e.g. 1 s, hop 0.5 s); one score per window and target class
    (max p of the class's AudioSet mapping, `RARE_TO_AUDIOSET_SELECTED`)
  * one detector for the three classes: a window alerts if any class score reaches its threshold;
    consecutive alerting windows of a clip form one alert episode
  * thresholds: per class, the lowest threshold whose episodes on the background-only mixtures of the
    tuning set (devtest) stay within budget / n_classes per hour; then fixed on the test set
  * an event is detected if an episode *starts* in a window overlapping its annotation; the delay runs
    from the onset to the end of that window (when the window is complete)
  * false alarms per hour = episodes on background-only mixtures / hours of those mixtures

Clip-level accuracy / precision / recall / F1: an event mixture is a TP if its event is detected, a
background-only mixture is an FP if it has any episode.
"""
from __future__ import annotations

import numpy as np

from ..datasets.tut_rare2017 import CLASSES, Mixture
from .evaluate import RARE_TO_AUDIOSET_SELECTED
from .windows import WindowTable

BUDGETS = (3.0, 6.0, 12.0)


def class_scores(table: WindowTable, mapping=RARE_TO_AUDIOSET_SELECTED) -> dict[str, np.ndarray]:
    """(W,) score per window for each class (max probability over its mapped AudioSet classes)."""
    logits = table.logits
    return {c: 1.0 / (1.0 + np.exp(-logits[:, list(mapping[c])].astype(np.float64).max(1))) for c in CLASSES}


def episode_starts(alert: np.ndarray, clip: np.ndarray) -> np.ndarray:
    """(W,) bool: window starts an alert episode (alerting, and the previous window of the clip is not).
    Windows must be ordered by clip, then time."""
    prev = np.r_[False, alert[:-1]] & np.r_[False, clip[1:] == clip[:-1]]
    return alert & ~prev


def _background(table: WindowTable, mixtures: list[Mixture]) -> tuple[np.ndarray, float]:
    """(W,) mask of windows of background-only mixtures, and the nominal duration of those mixtures in hours."""
    bg = np.array([not m.event_present for m in mixtures])
    return bg[table.clip], bg.sum() * float(table.meta["clip_seconds"]) / 3600.0


def choose_thresholds(scores: dict[str, np.ndarray], table: WindowTable, mixtures: list[Mixture],
                      budget: float) -> dict[str, float]:
    """Per class, the lowest threshold with <= budget / n_classes episodes per hour on background-only mixtures."""
    bg_w, hours = _background(table, mixtures)
    clip = table.clip[bg_w]
    out = {}
    for c, s in scores.items():
        sb = s[bg_w]
        # every distinct score among the highest 20000 background windows (episode counts are not monotone
        # in the threshold, so scan upwards and keep the first that fits), plus one above the maximum
        cand = np.r_[np.unique(sb)[-20000:], np.nextafter(sb.max(), np.inf)]
        thr = cand[-1]
        for t in cand:
            if episode_starts(sb >= t, clip).sum() / hours <= budget / len(scores):
                thr = t
                break
        out[c] = float(thr)
    return out


def evaluate_alerts(scores: dict[str, np.ndarray], thresholds: dict[str, float], table: WindowTable,
                    mixtures: list[Mixture]) -> dict:
    if [m.key for m in mixtures] != table.keys.tolist():
        raise ValueError("window table does not match the mixture list")
    alert = np.zeros(len(table.clip), bool)
    for c, s in scores.items():
        alert |= s >= thresholds[c]
    starts = episode_starts(alert, table.clip)
    bg_w, hours = _background(table, mixtures)
    win = table.window_seconds
    detected, delays, tp_cls = [], [], {c: [0, 0] for c in CLASSES}
    fp_clips = 0
    for i, m in enumerate(mixtures):
        w = np.flatnonzero(table.clip == i)
        if not m.event_present:
            fp_clips += bool(starts[w].any())
            continue
        s0 = table.start_s[w]
        hit = starts[w] & (s0 < m.offset) & (s0 + win > m.onset)
        ok = bool(hit.any())
        detected.append(ok)
        tp_cls[m.target_class][1] += 1
        if ok:
            tp_cls[m.target_class][0] += 1
            delays.append(float(s0[hit][0] + win - m.onset))
    detected = np.array(detected)
    delays = np.array(delays)
    n_ev, n_bg = len(detected), sum(not m.event_present for m in mixtures)
    tp = int(detected.sum())
    fn, fp, tn = n_ev - tp, fp_clips, n_bg - fp_clips
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / n_ev if n_ev else 0.0
    return {"thresholds": thresholds, "n_events": n_ev, "n_background": n_bg, "background_hours": hours,
            "detected": tp, "recall": rec, "false_alarms_per_hour": float(starts[bg_w].sum() / hours),
            "recall_within": {f"{d:g}s": float((delays <= d).sum() / n_ev) for d in (1, 2, 5)},
            "median_delay_s": float(np.median(delays)) if len(delays) else float("nan"),
            "per_class": {c: {"detected": a, "events": n} for c, (a, n) in tp_cls.items()},
            "clip": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "accuracy": (tp + tn) / (n_ev + n_bg),
                     "precision": prec, "recall": rec, "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0}}


def alert_benchmark(tune: tuple[WindowTable, list[Mixture]], test: tuple[WindowTable, list[Mixture]],
                    budgets=BUDGETS) -> dict:
    """Thresholds from `tune` (per budget), results on `tune` and `test`."""
    s_tune, s_test = class_scores(tune[0]), class_scores(test[0])
    res = {"window_seconds": test[0].window_seconds,
           "hop_seconds": float(test[0].meta.get("hop_seconds") or test[0].window_seconds),
           "mapping": {c: list(v) for c, v in RARE_TO_AUDIOSET_SELECTED.items()}, "budgets": {}}
    for b in budgets:
        thr = choose_thresholds(s_tune, *tune, budget=b)
        res["budgets"][f"{b:g}"] = {"tune": evaluate_alerts(s_tune, thr, *tune),
                                    "test": evaluate_alerts(s_test, thr, *test)}
    return res


def alert_section(results: dict[str, dict], tune: str, test: str) -> str:
    """Markdown table over taggers: {tagger: alert_benchmark result}."""
    first = next(iter(results.values()))
    lines = [f"## Tagger-only detection, benchmark protocol ({first['window_seconds']:g} s windows, "
             f"hop {first['hop_seconds']:g} s)", "",
             f"Thresholds per class from the background-only mixtures of {tune} (budget split equally over the "
             f"three classes), fixed on {test}. Events = detected events / all events (alert episode starting in "
             "a window overlapping the event). FA/h = alert episodes per hour of background-only audio. "
             "Clip-level accuracy / precision / F1: event mixture TP if detected, background-only mixture FP "
             "if it has any alert. Mapping: " + "; ".join(f"{c} {v}" for c, v in first["mapping"].items()) + ".",
             "", "| tagger | budget (dev) | events | recall | recall <=1 s | FA/h | accuracy | precision | F1 | "
             "babycry | glassbreak | gunshot | median delay |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for tagger, r in results.items():
        for b, v in r["budgets"].items():
            t = v["test"]
            pc = t["per_class"]
            lines.append(f"| {tagger} | {b}/h | {t['detected']}/{t['n_events']} | {t['recall']:.1%} | "
                         f"{t['recall_within']['1s']:.1%} | {t['false_alarms_per_hour']:.2f} | "
                         f"{t['clip']['accuracy']:.1%} | {t['clip']['precision']:.1%} | {t['clip']['f1']:.3f} | "
                         + " | ".join(f"{pc[c]['detected']}/{pc[c]['events']}" for c in CLASSES)
                         + f" | {t['median_delay_s']:.2f} s |")
    return "\n".join(lines)
