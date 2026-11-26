"""How normal is each class of another vocabulary (e.g. FSD50K's 200 AudioSet-ontology classes) in one
scene, according to a scene-event matrix. Meant for choosing which classes may serve as "anomalous"
examples when training a normal-vs-anomalous head (outlier exposure): a class the tagger often hears in
ordinary audio of the scene should not be labelled anomalous there.

Categories (from the raw count of the scene's matrix windows in which the tagger detected the class):
  normal          detected in >= `normal_share` of the scene's windows
  occasional      detected at least once, below that share
  unseen_here     never in this scene, detected in other scenes
  never_seen      never detected in any scene: no evidence either way (the scene audio is small)
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from ..labels import audioset_classes
from .matrix import SceneEventMatrix


def read_vocabulary(path: str | Path) -> list[tuple[int, str, str]]:
    """FSD50K vocabulary.csv rows: (index, label, mid)."""
    with open(path, newline="") as f:
        return [(int(r[0]), r[1], r[2]) for r in csv.reader(f) if r]


def label_counts_and_ancestors(ground_truth: str | Path) -> tuple[dict[str, dict[str, int]], set[str]]:
    """Per label the number of dev/eval clips, and the labels that are ancestors of another label
    (every clip of the other label also carries it: FSD50K labels are propagated up the ontology)."""
    clips: dict[str, set[str]] = {}
    counts: dict[str, dict[str, int]] = {}
    for split in ("dev", "eval"):
        p = Path(ground_truth) / f"{split}.csv"
        if not p.exists():
            continue
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                for lab in r["labels"].split(","):
                    clips.setdefault(lab, set()).add(f"{split}/{r['fname']}")
                    counts.setdefault(lab, {"dev": 0, "eval": 0})[split] += 1
    ancestors = {a for a in clips for b in clips if a != b and clips[b] <= clips[a]}
    return counts, ancestors


def vocab_normality(mat: SceneEventMatrix, scene: str, vocab: list[tuple[int, str, str]],
                    counts: dict[str, dict[str, int]] | None = None, ancestors: set[str] | None = None,
                    normal_share: float = 0.01) -> list[dict]:
    by_mid = {c.mid: c for c in audioset_classes()}
    i = mat.scenes.index(scene)
    det = np.rint(mat.occurrence * mat.n_windows[:, None])  # windows with p >= threshold, per scene
    rows = []
    for idx, label, mid in vocab:
        a = by_mid.get(mid)
        row = {"fsd_index": idx, "label": label, "mid": mid, "audioset_index": a.index if a else None,
               "audioset_name": a.name if a else "", "intermediate": label in (ancestors or set()),
               "dev_clips": (counts or {}).get(label, {}).get("dev", 0),
               "eval_clips": (counts or {}).get(label, {}).get("eval", 0)}
        if a is None:
            rows.append(row | {"category": "not_in_tagger"})
            continue
        j = a.index
        here, total = int(det[i, j]), int(det[:, j].sum())
        share = here / mat.n_windows[i]
        p_scene, p_pooled = float(mat.prob[i, j]), float(mat.pooled[j])
        cat = ("normal" if share >= normal_share else "occasional" if here else
               "unseen_here" if total else "never_seen")
        others = [k for k in range(len(mat.scenes)) if k != i]
        top = max(others, key=lambda k: mat.occurrence[k, j])
        rows.append(row | {"windows_here": here, "windows_scene": int(mat.n_windows[i]), "share_here": share,
                           "windows_all_scenes": total, "p_scene": p_scene, "p_pooled": p_pooled,
                           "lift": p_scene / p_pooled, "top_other_scene": mat.scenes[top] if total - here else "",
                           "category": cat})
    order = {"normal": 0, "occasional": 1, "unseen_here": 2, "never_seen": 3, "not_in_tagger": 4}
    return sorted(rows, key=lambda r: (order[r["category"]], -r.get("share_here", 0), -r.get("windows_all_scenes", 0)))


def write_rows(rows: list[dict], path: str | Path) -> Path:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    return Path(path)


def vocab_section(rows: list[dict], scene: str, meta: dict, normal_share: float) -> str:
    cats = {}
    for r in rows:
        cats.setdefault(r["category"], []).append(r)
    lines = [f"# FSD50K classes: how normal in `{scene}`", "",
             f"Matrix: tagger `{meta.get('tagger')}`, {meta.get('window_seconds'):g} s windows, built from "
             f"{', '.join(meta.get('sources', []))} ({meta.get('n_windows')} windows; "
             f"{rows[0].get('windows_scene', '?')} in `{scene}`), detection threshold {meta.get('threshold', 0.2):g}. "
             f"`normal` = detected in >= {normal_share:.0%} of the `{scene}` windows.", "",
             "| category | classes | meaning |", "|---|---|---|"]
    meaning = {"normal": "ordinary here: do not label as anomalous",
               "occasional": "heard here a few times: weak evidence of normal",
               "unseen_here": "not heard here, heard in other scenes",
               "never_seen": "never heard in any scene: unknown, NOT evidence of anomaly",
               "not_in_tagger": "MID not among the tagger's 527 classes"}
    for c, rs in cats.items():
        lines.append(f"| {c} | {len(rs)} | {meaning[c]} |")
    for c in ("normal", "occasional", "unseen_here"):
        if c in cats:
            lines += ["", f"## {c}", "", "| FSD50K label | windows here | share | lift vs all scenes | intermediate | "
                      "dev clips | most common in |", "|---|---|---|---|---|---|---|"]
            lines += [f"| {r['label']} | {r['windows_here']} | {r['share_here']:.1%} | x{r['lift']:.1f} | "
                      f"{'yes' if r['intermediate'] else ''} | {r['dev_clips']} | {r['top_other_scene']} |"
                      for r in cats[c]]
    if "never_seen" in cats:
        lines += ["", "## never_seen", "", ", ".join(r["label"] for r in cats["never_seen"])]
    return "\n".join(lines) + "\n"
