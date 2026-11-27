"""Evaluate branch A (labelled hazards from AudioSet logits) on the cached hazard windows (`hazard_mix`).

Protocol (same alert logic as the TUT Rare anomaly benchmark and `context.alerts`):
  * one detector per enabled hazard; score of a window = max sigmoid over the hazard's AudioSet classes
  * consecutive windows above a detector's threshold form one alert episode; the system alarm is the union
  * thresholds: per hazard, the lowest threshold whose episodes on the TUNE background streams stay within
    `budget / n_hazards` per hour (system budgets 3 / 6 / 12 per hour); fixed on test
  * optional classes (`Hazard.audioset_optional`) are added greedily when they raise the TUNE recall of
    that hazard at its budget; never chosen on test
  * an event is detected when an episode of the hazard's own detector STARTS in a window overlapping it
    (`recall`); `recall_any` accepts any detector; delay = end of that window - event onset
  * false alarms per hour on the TEST background streams (whole ASC clips / SINS minutes), overall and per
    scene, with episode counts and a Poisson 95 % upper bound (few hours per scene)
  * decision rules ("shots"): one-shot = a window above threshold alerts; N-shots k-of-n = at least k of the
    last n windows (of the same stream) are above threshold. Impulsive hazards may use one-shot or 2-of-2 (the
    two overlapping windows that contain a short event); continuous hazards choose among RULES["continuous"].
    Each rule gets its own threshold under the same budget; the rule with the best TUNE recall is kept
    ("n-shots"), or a fixed rule per kind is used without tuning ("fixed", see fixed_rule).
    With N-shots an event counts as detected when the confirming episode starts within (n-1) hops after the
    event; the delay is measured up to the confirming window.
  * clip-level accuracy / precision / recall / F1 on the 50/50 test mixtures: event mixture = TP if its own
    detector fires on the event; background-only mixture = FP if any detector fires. Precision depends on the
    50 % prevalence; the alert-level numbers are the ones that matter for deployment.
"""
from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

import numpy as np

from .context.alerts import episode_starts
from .hazard_mix import HazardWindows
from .hazards import HAZARDS, Hazard, canonical_key, enabled_hazards

BUDGETS = (3.0, 6.0, 12.0)
BUDGETS_LOW = (0.5, 1.0)
ONE_SHOT = (1, 1)
_CANDIDATES = {"impulsive": ((1, 1), (2, 2), (2, 3)),
               "continuous": ((1, 1), (2, 2), (2, 3), (3, 4), (4, 6), (6, 8), (8, 10))}
MAX_CONFIRM_SECONDS = 4.5  # longest confirmation span (n - 1) * hop of a candidate rule
SHOTS = ("one-shot", "n-shots", "fixed")


def rules(kind: str, hop: float) -> tuple[tuple[int, int], ...]:
    """Candidate k-of-n rules of a hazard kind whose confirmation span fits MAX_CONFIRM_SECONDS."""
    return tuple(r for r in _CANDIDATES[kind] if (r[1] - 1) * hop <= MAX_CONFIRM_SECONDS + 1e-9)


def fixed_rule(kind: str, hop: float) -> tuple[int, int]:
    """Rule used without tuning: impulsive -> 2-of-2 (the two overlapping windows of a short event);
    continuous -> about 2 s of confirmation, one window may miss (hop 0.5 s: 4-of-5, 1 s: 2-of-3, 1.5 s: 2-of-2)."""
    if kind == "impulsive":
        return (2, 2)
    n = 1 + round(2.0 / hop)
    return (max(2, n - 1), max(2, n))


def poisson_upper(k: int, conf: float = 0.95) -> float:
    """Upper confidence bound of a Poisson mean given k observed events (exact, by bisection in log space)."""
    from math import lgamma, log
    def cdf(mu):  # P(X <= k; mu)
        terms = [-mu + j * log(mu) - lgamma(j + 1) for j in range(k + 1)]
        m = max(terms)
        return math.exp(m) * sum(math.exp(x - m) for x in terms)
    lo, hi = float(k), float(k) + 10 + 5 * math.sqrt(k + 1)
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) > 1 - conf else (lo, mid)
    return hi


def window_seconds(hw: HazardWindows) -> float:
    return float(hw.meta["window_seconds"])


def stream_hours(hw: HazardWindows) -> np.ndarray:
    """(N,) duration of every stream row in hours (last window end)."""
    end = np.zeros(len(hw.rows))
    np.maximum.at(end, hw.row, hw.start_s + window_seconds(hw))
    return end / 3600.0


def scores(hw: HazardWindows, classes) -> np.ndarray:
    return hw.probs(classes) if len(classes) else np.zeros(len(hw.row), np.float32)


def episode_counts(s: np.ndarray, row: np.ndarray, thresholds: np.ndarray) -> np.ndarray:
    """Number of alert episodes for every threshold at once (exact):
    episodes(t) = #{windows with s >= t} - #{consecutive window pairs of one row with both s >= t}."""
    same = np.r_[False, row[1:] == row[:-1]]
    pair_min = np.minimum(s[1:], s[:-1])[same[1:]]
    a, b = np.sort(s), np.sort(pair_min)
    return (len(a) - np.searchsorted(a, thresholds, "left")) - (len(b) - np.searchsorted(b, thresholds, "left"))


def kofn(above: np.ndarray, row: np.ndarray, rule: tuple[int, int]) -> np.ndarray:
    """(W,) bool: at least k of the last n windows of the same row are above threshold."""
    k, n = rule
    if rule == ONE_SHOT:
        return above
    cs = np.r_[0, np.cumsum(above, dtype=np.int64)]
    idx = np.arange(len(above))
    first = np.r_[True, row[1:] != row[:-1]]
    row_start = np.maximum.accumulate(np.where(first, idx, 0))
    lo = np.maximum(idx - n + 1, row_start)
    return (cs[idx + 1] - cs[lo]) >= k


def choose_threshold_rule(s: np.ndarray, row: np.ndarray, hours: float, budget: float, rule) -> float:
    """Threshold of a k-of-n rule under the budget: bisection over the distinct scores (episode counts are
    nearly monotone), then the smallest feasible candidate around the bisection point."""
    if tuple(rule) == ONE_SHOT:
        return choose_threshold(s, row, hours, budget)
    cand = np.r_[np.unique(s), np.nextafter(np.float32(s.max()), np.float32(np.inf))]
    fits = lambda i: episode_starts(kofn(s >= cand[i], row, rule), row).sum() / hours <= budget  # noqa: E731
    lo, hi = 0, len(cand) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if fits(mid) else (mid + 1, hi)
    i = lo
    for j in range(max(0, i - 50), i):  # non-monotone neighbourhood
        if fits(j):
            return float(cand[j])
    return float(cand[i])


def choose_threshold(s: np.ndarray, row: np.ndarray, hours: float, budget: float) -> float:
    """Lowest threshold with <= budget episodes per hour on background streams. Episode counts are not
    monotone in the threshold, so every distinct score is a candidate and the lowest one that fits is taken."""
    cand = np.r_[np.unique(s), np.nextafter(np.float32(s.max()), np.float32(np.inf))]
    ok = np.flatnonzero(episode_counts(s, row, cand) / hours <= budget)
    return float(cand[ok[0]])


def event_hits(s: np.ndarray, thr: float, hw: HazardWindows, rule=ONE_SHOT) -> tuple[np.ndarray, np.ndarray]:
    """Per row: (detected, delay s) - an episode starting in a window that overlaps the row's event (with
    N-shots: up to n-1 hops after the event, when the confirmation arrives)."""
    st = episode_starts(kofn(s >= thr, hw.row, tuple(rule)), hw.row)
    win, hop = window_seconds(hw), float(hw.meta["hop_seconds"])
    on, off = hw.onset[hw.row], hw.offset[hw.row]
    hit_w = st & (hw.start_s < off + (rule[1] - 1) * hop) & (hw.start_s + win > on)
    det = np.zeros(len(hw.rows), bool)
    delay = np.full(len(hw.rows), np.nan)
    idx = np.flatnonzero(hit_w)
    for w in idx[::-1]:  # keep the earliest window per row
        det[hw.row[w]] = True
        delay[hw.row[w]] = hw.start_s[w] + win - hw.onset[hw.row[w]]
    return det, delay


def _recall(hz: Hazard, classes, thr, mix: HazardWindows, rule=ONE_SHOT) -> float:
    rows = np.array([canonical_key(r.hazard) == hz.key for r in mix.rows])
    if not rows.any():
        return float("nan")
    det, _ = event_hits(scores(mix, classes), thr, mix, rule)
    return float(det[rows].mean())


def tune_detector(hz: Hazard, tune_mix: HazardWindows, tune_stream: HazardWindows, budget: float,
                  shots: str = "one-shot") -> dict:
    """Threshold on tune streams; optional classes kept if they raise tune recall at the budget (one-shot);
    with shots="n-shots" the decision rule of the hazard's kind with the best tune recall is then chosen."""
    hours = float(stream_hours(tune_stream).sum())
    classes = list(hz.indices)
    thr = choose_threshold(scores(tune_stream, classes), tune_stream.row, hours, budget)
    rec = _recall(hz, classes, thr, tune_mix)
    added = []
    for c in hz.optional_indices:
        if math.isnan(rec):
            break  # no tuning events (e.g. baby cry): keep the fixed classes
        trial = classes + [c]
        t2 = choose_threshold(scores(tune_stream, trial), tune_stream.row, hours, budget)
        r2 = _recall(hz, trial, t2, tune_mix)
        if r2 > rec + 0.01:
            classes, thr, rec = trial, t2, r2
            added.append(c)
    rule = ONE_SHOT
    hop = float(tune_stream.meta["hop_seconds"])
    s_tune = scores(tune_stream, classes)
    if shots == "fixed" or (shots == "n-shots" and math.isnan(rec)):
        rule = fixed_rule(hz.kind, hop)
        thr = choose_threshold_rule(s_tune, tune_stream.row, hours, budget, rule)
        rec = _recall(hz, classes, thr, tune_mix, rule)
    elif shots == "n-shots":
        for r in rules(hz.kind, hop)[1:]:
            t2 = choose_threshold_rule(s_tune, tune_stream.row, hours, budget, r)
            r2 = _recall(hz, classes, t2, tune_mix, r)
            if r2 > rec + 0.005:
                rule, thr, rec = r, t2, r2
    return {"classes": classes, "added_optional": added, "threshold": thr, "tune_recall": rec, "rule": list(rule)}


def evaluate_condition(tune_mix, tune_stream, test_mix, test_stream, budgets=BUDGETS,
                       hazards: tuple[Hazard, ...] | None = None, shots: str = "one-shot") -> dict:
    hazards = enabled_hazards(HAZARDS) if hazards is None else hazards
    keys = [h.key for h in hazards]
    tune_mix = keep_hazards(tune_mix, keys)
    test_mix = keep_hazards(test_mix, [h.key for h in hazards if h.recall_scored])  # unscored: false alarms only
    test_hours = stream_hours(test_stream)
    scenes = np.array([r.scene for r in test_stream.rows])
    out = {"tune_hours": float(stream_hours(tune_stream).sum()), "test_hours": float(test_hours.sum()),
           "n_test_events": int(sum(bool(r.hazard) for r in test_mix.rows)), "budgets": {}}
    for b in budgets:
        per = b / len(hazards)
        dets = {h.key: tune_detector(h, tune_mix, tune_stream, per, shots) for h in hazards}
        sys_alert_stream = np.zeros(len(test_stream.row), bool)
        sys_alert_mix = np.zeros(len(test_mix.row), bool)
        fired: dict[str, np.ndarray] = {}
        res_h = {}
        required = _required(test_mix)
        for h in hazards:
            d = dets[h.key]
            s_st, s_mx = scores(test_stream, d["classes"]), scores(test_mix, d["classes"])
            rule = tuple(d["rule"])
            a_st = kofn(s_st >= d["threshold"], test_stream.row, rule)
            ep = episode_starts(a_st, test_stream.row)
            sys_alert_stream |= a_st
            sys_alert_mix |= kofn(s_mx >= d["threshold"], test_mix.row, rule)
            det, delay = event_hits(s_mx, d["threshold"], test_mix, rule)
            fired[h.key] = det
            rows = np.array([canonical_key(r.hazard) == h.key for r in test_mix.rows])
            n = int(rows.sum())
            res_h[h.key] = {**d, "classes": [int(c) for c in d["classes"]], "added_optional": [int(c) for c in d["added_optional"]],
                            "n_events": n, "detected": int(det[rows].sum()),
                            "recall": float(det[rows].mean()) if n else float("nan"),
                            "recall_within_1s": float((det[rows] & (delay[rows] <= 1.0)).mean()) if n else float("nan"),
                            "median_delay_s": float(np.nanmedian(delay[rows & det])) if (rows & det).any() else float("nan"),
                            "fa_episodes": int(ep.sum()), "fa_per_hour": float(ep.sum() / test_hours.sum()),
                            **_levels(det, rows, required, test_mix)}
        # any detector on each event, and confusions
        any_det = np.zeros(len(test_mix.rows), bool)
        for v in fired.values():
            any_det |= v
        for h in hazards:
            rows = np.array([canonical_key(r.hazard) == h.key for r in test_mix.rows])
            if rows.any():
                res_h[h.key]["recall_any"] = float(any_det[rows].mean())
                conf = {k: float(v[rows].mean()) for k, v in fired.items() if k != h.key and v[rows].any()}
                res_h[h.key]["confused_with"] = dict(sorted(conf.items(), key=lambda kv: -kv[1])[:3])
        # system false alarms, per scene
        sys_ep = episode_starts(sys_alert_stream, test_stream.row)
        per_scene = {}
        for sc in sorted(set(scenes)):
            m = scenes[test_stream.row] == sc
            hrs = float(test_hours[scenes == sc].sum())
            k = int(sys_ep[m].sum())
            per_scene[sc] = {"episodes": k, "hours": hrs, "fa_per_hour": k / hrs, "upper95_per_hour": poisson_upper(k) / hrs}
        worst = max(per_scene.items(), key=lambda kv: kv[1]["fa_per_hour"])
        # clip level 50/50
        is_ev = np.array([bool(r.hazard) for r in test_mix.rows])
        own = np.zeros(len(test_mix.rows), bool)
        for h in hazards:
            rows = np.array([canonical_key(r.hazard) == h.key for r in test_mix.rows])
            own |= rows & fired[h.key]
        bg_fire = np.zeros(len(test_mix.rows), bool)
        np.logical_or.at(bg_fire, test_mix.row, sys_alert_mix)
        tp, fn = int((is_ev & own).sum()), int((is_ev & ~own).sum())
        fp, tn = int((~is_ev & bg_fire).sum()), int((~is_ev & ~bg_fire).sum())
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        macro = [v["recall"] for v in res_h.values() if not math.isnan(v["recall"])]
        out["budgets"][f"{b:g}"] = {
            "per_hazard": res_h,
            "system": {"recall_micro": float(own[is_ev].mean()), "recall_macro": float(np.mean(macro)),
                       **_levels(own, is_ev, required, test_mix),
                       "recall_any_micro": float(any_det[is_ev].mean()),
                       "fa_episodes": int(sys_ep.sum()), "fa_per_hour": float(sys_ep.sum() / test_hours.sum()),
                       "worst_scene": worst[0], "worst_scene_fa_per_hour": worst[1]["fa_per_hour"],
                       "worst_scene_upper95": worst[1]["upper95_per_hour"], "per_scene": per_scene},
            "clip": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "accuracy": (tp + tn) / len(is_ev), "precision": prec,
                     "recall": rec, "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0}}
    return out


def keep_hazards(hw, keys) -> "HazardWindows":
    """Drop the event rows (and their windows) of hazards not in `keys`, e.g. a disabled hazard such as gunshot:
    they must count neither as missed events nor as background. Background-only rows are kept."""
    import dataclasses
    keys = set(keys)
    keep = np.array([not r.hazard or canonical_key(r.hazard) in keys for r in hw.rows])
    if keep.all():
        return hw
    new = -np.ones(len(keep), dtype=np.int64)
    new[keep] = np.arange(int(keep.sum()))
    w = keep[hw.row]
    return dataclasses.replace(hw, logits=hw.logits[w], row=new[hw.row[w]], start_s=hw.start_s[w],
                               onset=hw.onset[keep], offset=hw.offset[keep],
                               rows=[r for r, k in zip(hw.rows, keep) if k])


def _required(test_mix) -> np.ndarray:
    """Event rows mixed at a level where an alert is required (EBR >= the hazard's alert_min_ebr)."""
    from .hazards import by_key
    hz = by_key()
    return np.array([bool(r.hazard) and r.ebr is not None and r.ebr >= hz[canonical_key(r.hazard)].alert_min_ebr
                     for r in test_mix.rows])


def _levels(det: np.ndarray, rows: np.ndarray, required: np.ndarray, test_mix) -> dict:
    """Recall where an alert is required (the main number) and recall at each mixing level."""
    ebr = np.array([np.nan if r.ebr is None else r.ebr for r in test_mix.rows])
    req = rows & required
    by = {f"{e:+g}": float(det[rows & (ebr == e)].mean()) for e in sorted(set(ebr[rows].tolist()))}
    return {"recall_required": float(det[req].mean()) if req.any() else float("nan"), "n_required": int(req.sum()),
            "recall_by_ebr": by}


def load_condition(cache_dir: str | Path, tagger: str, condition: str, window: float = 1.0, hop: float = 0.5):
    p = lambda split, kind: Path(cache_dir) / f"hazards_{tagger}_{condition}_{split}_{kind}_w{window:g}_h{hop:g}.npz"  # noqa: E731
    return tuple(HazardWindows.load(p(s, k)) for s, k in (("tune", "mix"), ("tune", "stream"), ("test", "mix"),
                                                          ("test", "stream")))


def report(results: dict, budgets=BUDGETS, focus: str = "6") -> str:
    """results: {(tagger, condition, shots): evaluate_condition(...)} -> markdown."""
    from .labels import audioset_names
    names = audioset_names()
    lines = ["# Branch A: labelled hazards from the AudioSet head (no context)", "",
             __doc__.split("\n\n", 1)[1].strip(), "",
             "## System: all enabled hazards together (test)", "",
             "| model | condition | shots | budget (tune) | recall own | recall any | FA/h test (episodes) | worst scene FA/h "
             "(95 % upper) | clip acc | clip prec | clip F1 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (tg, cond, shots), r in results.items():
        for b in budgets:
            s, c = r["budgets"][f"{b:g}"]["system"], r["budgets"][f"{b:g}"]["clip"]
            lines.append(f"| {tg} | {cond} | {shots} | {b:g}/h | {s['recall_micro']:.1%} | {s['recall_any_micro']:.1%} | "
                         f"{s['fa_per_hour']:.1f} ({s['fa_episodes']}) | {s['worst_scene']} {s['worst_scene_fa_per_hour']:.1f} "
                         f"({s['worst_scene_upper95']:.1f}) | {c['accuracy']:.1%} | {c['precision']:.1%} | {c['f1']:.3f} |")
    lines += ["", "## Decision rules compared (system recall own / FA per hour on test)", "",
              "| model | condition | budget (tune) | one-shot | n-shots (rule tuned) | fixed rule per kind |",
              "|---|---|---|---|---|---|"]
    combos = sorted({(tg, cond) for tg, cond, _ in results}, key=lambda x: (x[0], x[1]))
    for tg, cond in combos:
        for b in budgets:
            cells = []
            for shots in ("one-shot", "n-shots", "fixed"):
                r = results.get((tg, cond, shots))
                if r is None:
                    cells.append("-")
                    continue
                s = r["budgets"][f"{b:g}"]["system"]
                cells.append(f"{s['recall_micro']:.1%} / {s['fa_per_hour']:.1f}")
            lines.append(f"| {tg} | {cond} | {b:g}/h | " + " | ".join(cells) + " |")
    lines += ["", f"## Per hazard at a system budget of {focus}/h (test)", ""]
    for (tg, cond, shots), r in results.items():
        per = r["budgets"][focus]["per_hazard"]
        lines += [f"### {tg}, {cond}, {shots} ({r['test_hours']:.1f} h test streams, {r['n_test_events']} test events)", "",
                  "| hazard | rule k-of-n | events | recall | recall any | ≤1 s | delay | FA/h (episodes) | optional classes "
                  "added on tune | most confused with |", "|---|---|---|---|---|---|---|---|---|---|"]
        for k, v in per.items():
            add = ", ".join(names[c] for c in v["added_optional"]) or "-"
            conf = ", ".join(f"{a} {x:.0%}" for a, x in v.get("confused_with", {}).items()) or "-"
            rec = "-" if math.isnan(v["recall"]) else f"{v['recall']:.1%}"
            rule = v.get("rule", [1, 1])
            lines.append(f"| {k} | {rule[0]}-of-{rule[1]} | {v['n_events']} | {rec} | {v.get('recall_any', float('nan')):.1%} | "
                         f"{v['recall_within_1s']:.1%} | {v['median_delay_s']:.2f} s | {v['fa_per_hour']:.2f} "
                         f"({v['fa_episodes']}) | {add} | {conf} |")
        lines.append("")
    return "\n".join(lines)


def window_comparison(by_window: dict[float, dict], budgets=(1.0, 3.0, 6.0)) -> str:
    """{window seconds: {(tagger, condition, shots): evaluate_condition(...)}} -> markdown table comparing window
    lengths: system recall (own detector) / test false alarms per hour / median delay over detected events."""
    def delay(r, b):
        d = [v["median_delay_s"] for v in r["budgets"][f"{b:g}"]["per_hazard"].values() if v["median_delay_s"] == v["median_delay_s"]]
        return float(np.median(d)) if d else float("nan")
    keys = sorted({k for res in by_window.values() for k in res}, key=lambda k: (k[0], k[1], SHOTS.index(k[2])))
    wins = sorted(by_window)
    lines = ["# Window length compared (1 / 2 / 3 s, hop = half the window)", "",
             "Each cell: system recall (own detector) / false alarms per hour on test / median of the per-hazard median "
             "delays. Thresholds and N-shots rules are chosen on tune for each window length separately.", "",
             "| model | condition | shots | budget (tune) | " + " | ".join(f"{w:g} s" for w in wins) + " |",
             "|---|---|---|---|" + "---|" * len(wins)]
    for k in keys:
        for b in budgets:
            cells = []
            for w in wins:
                r = by_window[w].get(k)
                if r is None or f"{b:g}" not in r["budgets"]:
                    cells.append("-")
                    continue
                s = r["budgets"][f"{b:g}"]["system"]
                cells.append(f"{s['recall_micro']:.1%} / {s['fa_per_hour']:.1f} / {delay(r, b):.1f} s")
            lines.append(f"| {k[0]} | {k[1]} | {k[2]} | {b:g}/h | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def freeze_baseline(tagger: str, condition: str, window: float, budget: float, shots: str, cache_dir="cache",
                    validation: dict | None = None, hazards: tuple[Hazard, ...] | None = None) -> dict:
    """Frozen branch-A detector: per hazard the AudioSet classes, threshold and k-of-n rule chosen on the TUNE
    split (exactly as in `evaluate_condition`), plus the model/window it belongs to and, optionally, its
    validation metrics. This is what a device (or a later experiment) must reproduce."""
    from .labels import audioset_names
    hazards = enabled_hazards(HAZARDS) if hazards is None else hazards
    names = audioset_names()
    tm, ts, _, _ = load_condition(cache_dir, tagger, condition, window, window / 2)
    per = budget / len(hazards)
    out = {"model": tagger, "window_seconds": window, "hop_seconds": window / 2, "condition": condition,
           "system_budget_per_hour": budget, "per_hazard_budget_per_hour": per, "shots": shots,
           "model_meta": {k: ts.meta.get(k) for k in ("tagger", "checkpoint_sha256", "precision", "tflite")},
           "tuned_on": {"background_hours": float(stream_hours(ts).sum()), "event_mixtures": len(tm.rows)},
           "score": "max sigmoid of the listed AudioSet logits per window; alert when the k-of-n rule holds",
           "hazards": {}}
    for h in hazards:
        d = tune_detector(h, tm, ts, per, shots)
        out["hazards"][h.key] = {"kind": h.kind, "tier": h.tier,
                                 "audioset": [{"index": int(c), "name": names[c]} for c in d["classes"]],
                                 "threshold": d["threshold"], "rule_k_of_n": d["rule"],
                                 "tune_recall": None if math.isnan(d["tune_recall"]) else d["tune_recall"]}
    if validation is not None:
        out["validation"] = validation
    return out


# ---------------------------------------------------------------------------- site calibration
def apply_detectors(dets: dict[str, dict], test_mix: HazardWindows, test_stream: HazardWindows,
                    hazards: tuple[Hazard, ...]) -> dict:
    """System metrics of fixed detectors ({hazard: classes/threshold/rule}) on a test split."""
    test_mix = keep_hazards(test_mix, [h.key for h in hazards if h.recall_scored])  # unscored: false alarms only
    hours = float(stream_hours(test_stream).sum())
    sys_alert = np.zeros(len(test_stream.row), bool)
    own = np.zeros(len(test_mix.rows), bool)
    per = {}
    required = _required(test_mix)
    for h in hazards:
        d = dets[h.key]
        rule = tuple(d["rule"])
        a = kofn(scores(test_stream, d["classes"]) >= d["threshold"], test_stream.row, rule)
        sys_alert |= a
        det, _ = event_hits(scores(test_mix, d["classes"]), d["threshold"], test_mix, rule)
        rows = np.array([canonical_key(r.hazard) == h.key for r in test_mix.rows])
        own |= rows & det
        per[h.key] = {"recall": float(det[rows].mean()) if rows.any() else float("nan"),
                      "fa_episodes": int(episode_starts(a, test_stream.row).sum()), **_levels(det, rows, required, test_mix)}
    is_ev = np.array([bool(r.hazard) for r in test_mix.rows])
    eps = int(episode_starts(sys_alert, test_stream.row).sum())
    macro = [v["recall"] for v in per.values() if not math.isnan(v["recall"])]
    return {"recall_micro": float(own[is_ev].mean()), "recall_macro": float(np.mean(macro)), **_levels(own, is_ev, required, test_mix),
            "fa_episodes": eps,
            "fa_per_hour": eps / hours, "test_hours": hours, "per_hazard": per}


def site_calibration(global_tune_mix, global_tune_stream, site_stream, test_mix, test_stream,
                     hours_list=(1, 3, 6, 12, 24), budgets=(3.0, 1.0, 0.5), shots: str = "n-shots",
                     hazards: tuple[Hazard, ...] | None = None) -> dict:
    """Thresholds from another place (global) vs from the first N hours at the site (site) vs the higher of
    the two (max: never more sensitive than the global detector). Classes and k-of-n rules stay those chosen
    globally; only the thresholds adapt. `site_stream` rows must be in time order."""
    hazards = enabled_hazards(HAZARDS) if hazards is None else hazards
    global_tune_mix = keep_hazards(global_tune_mix, [h.key for h in hazards])
    row_hours = stream_hours(site_stream)
    cum = np.cumsum(row_hours)
    out = {"site_hours_available": float(cum[-1]), "budgets": {}}
    for b in budgets:
        per_budget = b / len(hazards)
        glob = {h.key: tune_detector(h, global_tune_mix, global_tune_stream, per_budget, shots) for h in hazards}
        res = {"global": apply_detectors(glob, test_mix, test_stream, hazards)}
        for n in hours_list:
            keep = np.flatnonzero(cum <= n + 1e-6)
            mask = np.isin(site_stream.row, keep)
            hrs = float(row_hours[keep].sum())
            site, both = {}, {}
            for k, d in glob.items():
                s = scores(site_stream, d["classes"])[mask]
                t = choose_threshold_rule(s, site_stream.row[mask], hrs, per_budget, tuple(d["rule"]))
                site[k] = {**d, "threshold": t}
                both[k] = {**d, "threshold": max(t, d["threshold"])}
            res[f"site {n:g}h"] = apply_detectors(site, test_mix, test_stream, hazards)
            res[f"max {n:g}h"] = apply_detectors(both, test_mix, test_stream, hazards)
        out["budgets"][f"{b:g}"] = res
    return out
