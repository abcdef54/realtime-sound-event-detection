"""Markdown summary of a contextual-anomaly run (matrix + ASC CV + TUT Rare evaluation)."""
from __future__ import annotations

from .evaluate import RARE_SCORES
from .matrix import SceneEventMatrix


def matrix_section(mat: SceneEventMatrix, label_names: list[str], k: int = 6) -> str:
    m = mat.meta
    lines = [f"## Scene-event matrix ({mat.estimator}, threshold {mat.threshold:g}, alpha {mat.alpha:g})", "",
             f"Tagger `{m.get('tagger')}`, windows {m.get('window_seconds'):g} s (hop {m.get('hop_seconds'):g} s), "
             f"{m.get('n_clips')} clips, {m.get('n_windows')} windows "
             f"({m.get('dropped_error_windows', 0)} dropped for annotated recording errors). "
             f"Built from: {', '.join(m.get('sources', []))}; excluded recordings: {m.get('n_excluded_clips', 0)} clips.",
             "", "Most scene-typical events (lift = P(e|c) / P(e), among events seen in >= 5% of the scene's windows):",
             "", "| scene | top events (P(e\\|c), lift) |", "|---|---|"]
    for scene, evs in mat.top_events(label_names, k=k).items():
        lines.append(f"| {scene} | " + "; ".join(f"{e['label']} ({e['p']:.2f}, x{e['lift']:.1f})" for e in evs) + " |")
    return "\n".join(lines)


def asc_section(cv: dict) -> str:
    lines = ["## Sanity check: naive-Bayes scene classification from the matrix (TUT ASC 2016 dev, 4 folds)", "",
             f"Accuracy **{cv['accuracy']:.3f}** (chance {cv['chance']:.3f}); per fold "
             + ", ".join(f"{k}: {v:.3f}" for k, v in cv["per_fold"].items()) + ".", "",
             "| scene | accuracy |", "|---|---|"]
    lines += [f"| {s} | {a:.2f} |" for s, a in cv["per_scene"].items()]
    return "\n".join(lines)


def tag_section(th: dict, label_names: list[str]) -> str:
    """Does the tagger tag the TUT Rare events (`context.evaluate.tag_hits`)?"""
    ts = [f"{t:g}" for t in th["thresholds"]]
    t_mid = ts[min(1, len(ts) - 1)]
    lines = [f"### Does the tagger tag the event? ({th['window_seconds']:g} s windows)", "",
             "hit@t: event mixtures whose mapped AudioSet p reaches t in a window overlapping the event. "
             "top1/top5: rank of that class among all 527 in that window. bg/h@t: background-only windows "
             "reaching t per hour of background audio.", "",
             "| class | mapping | median p | " + " | ".join(f"hit@{t}" for t in ts) + " | top1 | top5 | "
             + " | ".join(f"bg/h@{t}" for t in ts) + " |", "|---|---|---|" + "---|" * (2 * len(ts) + 2)]
    for c, e in th["classes"].items():
        for name, m in e["mappings"].items():
            lines.append(f"| {c} | {name} | {m['median_p']:.3f} | " + " | ".join(f"{m['hit'][t]:.1%}" for t in ts)
                         + f" | {m['top1']:.1%} | {m['top5']:.1%} | "
                         + " | ".join(f"{m['bg_per_hour'][t]:.1f}" for t in ts) + " |")
    lines += ["", f"hit@{t_mid} by EBR:", "", "| class | mapping | " + " | ".join(
        next(iter(th["classes"].values()))["mappings"]["strict"]["hit_by_ebr"]) + " |", "|---|---|---|---|---|"]
    for c, e in th["classes"].items():
        for name, m in e["mappings"].items():
            lines.append(f"| {c} | {name} | " + " | ".join(f"{v:.1%}" for v in m["hit_by_ebr"].values()) + " |")
    lines += ["", f"Tags (p >= {t_mid}) that rise most with the event (event windows vs background windows):", ""]
    for c, e in th["classes"].items():
        lines.append(f"- {c}: " + "; ".join(f"{label_names[r['index']]} {r['event']:.0%} vs {r['background']:.0%}"
                                             for r in e["rising_tags"]))
    return "\n".join(lines)


def rare_section(res: dict, split: str, label_names: list[str] | None = None) -> str:
    head = "| class | n (event) | " + " | ".join(RARE_SCORES) + " |"
    lines = [f"## TUT Rare 2017 {split}: AUC event-present vs background-only (oracle background scene)", "",
             head, "|---|---|" + "---|" * len(RARE_SCORES)]
    for c, e in res["classes"].items():
        lines.append(f"| {c} | {e['n']} ({e['n_event']}) | " +
                     " | ".join(f"{e['auc'][s]:.3f}" for s in RARE_SCORES) + " |")
    lines.append("| **mean** | | " + " | ".join(f"**{res['mean_auc'][s]:.3f}**" for s in RARE_SCORES) + " |")
    lines += ["", "By event-to-background ratio:", "", "| class | EBR | " + " | ".join(RARE_SCORES) + " |",
              "|---|---|" + "---|" * len(RARE_SCORES)]
    for c, e in res["classes"].items():
        for ebr, v in e["auc_by_ebr"].items():
            lines.append(f"| {c} | {ebr} | " + " | ".join(f"{v[s]:.3f}" for s in RARE_SCORES) + " |")
    if "detection" in res:
        lines += ["", detection_section(res["detection"], res["detection"].get("tune_set", "tune set"), split)]
    if label_names is not None and "tag_hits" in res:
        lines += ["", tag_section(res["tag_hits"], label_names)]
    return "\n".join(lines)


def quality_section(res: dict, label_names: list[str], title: str) -> str:
    """Held-out quality of the matrix as a "how rare is e in scene c" estimator (`context.quality`)."""
    fa, ooo, hop = res["false_alarms"], res["out_of_place"], res["hop_seconds"]
    lines = [f"## Matrix quality on held-out normal audio: {title}", "",
             f"{res['setup']}; threshold {res['threshold']:g}, alpha {res['alpha']:g}, {res['estimator']}. "
             f"{res['n_test_windows']} test windows ({hop:g} s hop), "
             f"{res['n_train_windows']:.0f} training windows per matrix.", "",
             "### False alarms on normal audio (true scene known)", "",
             "Fraction of held-out windows of ordinary scene audio in which some detected event (p >= tau) "
             "is called rare. Every one of these would be a false alarm of a pure contextual-rarity detector.", "",
             "| rule | windows flagged | per hour |", "|---|---|---|"]
    names = {"unseen": "event never detected in the training windows of this scene",
             "never_seen": "event never detected in any training scene"}
    for k, v in fa.items():
        lines.append(f"| {names.get(k, k.replace('scene_p', 'P(e|c) ').replace('global_p', 'P(e) '))} | "
                     f"{v['rate']:.1%} | {v['per_hour']:.0f} |")
    lines += ["", "Per scene (unseen rule / P(e|c) < 0.01):", "", "| scene | unseen | P(e\\|c) < 0.01 |", "|---|---|---|"]
    q = fa.get("scene_p<0.01", {}).get("per_scene", {})
    lines += [f"| {s} | {r:.1%} | {q.get(s, float('nan')):.1%} |" for s, r in fa["unseen"]["per_scene"].items()]
    lines += ["", "Most frequent (scene, event) pairs behind the unseen flags:", "",
              "| scene | event | flagged windows |", "|---|---|---|"]
    lines += [f"| {p['scene']} | {label_names[p['event']]} | {p['windows']} |" for p in fa["unseen"]["top_pairs"][:10]]

    lines += ["", "### Out of place: own scene row vs another scene's row", "",
              "AUC of the novelty score max_j p_j * -log P(e_j|c) when a window is scored under a wrong scene b "
              "vs its true scene a. 0.5 = rows a and b say the same thing about this audio.", "",
              f"Macro AUC over all (a, b) pairs: **{ooo['macro_auc']:.3f}**", "",
              "| true scene a | mean AUC over b |", "|---|---|"]
    lines += [f"| {s} | {v:.3f} |" for s, v in ooo["per_true_scene"].items()]
    lines += ["", "Hardest pairs (a scored as b): " + "; ".join(f"{a} as {b} {v:.2f}" for v, a, b in ooo["hardest"][:6]),
              "", "Easiest pairs: " + "; ".join(f"{a} as {b} {v:.2f}" for v, a, b in ooo["easiest"][:6])]

    lines += ["", "### Held-out log-likelihood (nats per window, 527 events)", "",
              "| alpha | P(.\\|true scene) | pooled P(.) | gain | windows where scene row is better |",
              "|---|---|---|---|---|"]
    lines += [f"| {a} | {v['scene']:.2f} | {v['pooled']:.2f} | {v['gain']:+.2f} | {v['windows_better']:.1%} |"
              for a, v in res["loglik"].items()]
    lines += ["", "### Reliability of the entries", "",
              "Matrix entries binned by predicted P(e|c) (`count 0` = never detected in that scene's training "
              "windows); held-out rate = detections / held-out windows of the scene.", "",
              "| bin | entries | mean predicted | held-out rate | held-out detections |", "|---|---|---|---|---|"]
    lines += [f"| {b['bin']} | {b['entries']} | {b['mean_pred']:.4f} | {b['heldout_rate']:.4f} | "
              f"{b['heldout_detections']} |" for b in res["reliability"]]
    if "learning_curve" in res:
        a = f"{res['alpha']:g}"
        lines += ["", "### Learning curve (matrix from 1-3 training folds, same test folds)", "",
                  "| training folds | training windows | unseen flags | P(e\\|c) < 0.01 flags | out-of-place AUC "
                  "| loglik gain |", "|---|---|---|---|---|---|"]
        for r, v in res["learning_curve"].items():
            lines.append(f"| {r} | {v['n_train_windows']:.0f} | {v['false_alarms']['unseen']['rate']:.1%} | "
                         f"{v['false_alarms']['scene_p<0.01']['rate']:.1%} | {v['out_of_place']['macro_auc']:.3f} | "
                         f"{v['loglik'][a]['gain']:+.2f} |")
    return "\n".join(lines)


def detection_section(det: dict, tune: str, test: str) -> str:
    """Accuracy / precision / recall / F1 (`context.evaluate.detection_eval`)."""
    lines = [f"### Detection metrics on {test} ({det['window_seconds']:g} s windows, thresholds chosen on {tune})", "",
             "Per class, 50% of the mixtures contain the event. TP = an event mixture with a window overlapping the "
             "event at or above the threshold; FP = a background-only mixture with any window above it. "
             "FA/h = background windows above the threshold per hour of background audio. `dev F1` = threshold "
             f"that maximises F1 on {tune}; `p>=t` = fixed threshold on the tagger probability. "
             "Mapping: " + "; ".join(f"{c} {v}" for c, v in det["mapping"].items()) + ".", "",
             "| class | score | threshold rule | threshold | accuracy | precision | recall | F1 | FA/h |",
             "|---|---|---|---|---|---|---|---|---|"]
    for c, e in list(det["classes"].items()) + [("**macro**", None)]:
        for name in e or det["macro"]:
            rules = e[name] if e else det["macro"][name]
            for rule, m in rules.items():
                thr = f"{m['threshold']:.3g}" if "threshold" in m else ""
                lines.append(f"| {c} | {name} | {'dev F1' if rule == 'dev_tuned' else rule} | {thr} | "
                             f"{m['accuracy']:.1%} | {m['precision']:.1%} | {m['recall']:.1%} | {m['f1']:.3f} | "
                             f"{m['false_alarms_per_hour']:.1f} |")
    return "\n".join(lines)
