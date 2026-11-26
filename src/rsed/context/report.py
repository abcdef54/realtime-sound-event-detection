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


def rare_section(res: dict, split: str) -> str:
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
