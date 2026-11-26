"""Fit and evaluate binary detectors using only the home scene of TUT Rare 2017."""
from __future__ import annotations

import argparse
from collections.abc import Iterator
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from torch import nn

from .rare2017 import _check_recording_split, alarm_rate, alert_starts, calibrate, evaluate, fit_models, score_embeddings
from .rare2017_data import CLASSES, SPLITS, Mixture, embeddings, load_split, unique_backgrounds

WINDOW = 1.0
STARTS = np.arange(59) * 0.5
SEED = 42
BUDGETS = (3, 12)


def event_training_rows(clips: list[Mixture], features: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    onset = np.array([clip.onset for clip in clips])
    offset = np.array([clip.offset for clip in clips])
    overlap = np.minimum(STARTS[None, :] + WINDOW, offset[:, None]) - np.maximum(STARTS[None, :], onset[:, None])
    event_windows = overlap >= 0.15
    targets = np.broadcast_to(np.array([clip.target for clip in clips])[:, None], event_windows.shape)
    return features[event_windows], targets[event_windows]


def unique_negative_indices(clips: list[Mixture]) -> np.ndarray:
    by_file = {}
    for i, clip in enumerate(clips):
        if not clip.positive:
            by_file.setdefault(clip.background, i)
    return np.array(list(by_file.values()), dtype=np.int64)


def binary_scores(normals: np.ndarray, events: np.ndarray, held: dict[str, np.ndarray]
                  ) -> Iterator[tuple[str, dict[str, np.ndarray]]]:
    raw = np.concatenate((normals, events))
    y = np.concatenate((np.zeros(len(normals), np.float32), np.ones(len(events), np.float32)))
    scaler = StandardScaler().fit(raw)
    x = scaler.transform(raw)
    test = {split: scaler.transform(data.reshape(-1, data.shape[-1])) for split, data in held.items()}

    linear = LogisticRegression(class_weight="balanced", max_iter=1000).fit(x, y)
    yield "binary_linear", {split: linear.decision_function(data).reshape(held[split].shape[:2])
                            for split, data in test.items()}

    torch.manual_seed(SEED)
    model = nn.Sequential(nn.Linear(x.shape[1], 32), nn.ReLU(), nn.Linear(32, 1))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(len(normals) / len(events)))
    xx, yy = torch.from_numpy(x).float(), torch.from_numpy(y)
    for _ in range(30):
        for indices in torch.randperm(len(x)).split(128):
            optimizer.zero_grad(set_to_none=True)
            loss(model(xx[indices]).squeeze(-1), yy[indices]).backward()
            optimizer.step()
    model.eval()
    with torch.inference_mode():
        mlp = {split: model(torch.from_numpy(data).float()).numpy().reshape(held[split].shape[:2])
               for split, data in test.items()}
    yield "binary_mlp32", mlp


def measure(clips: dict[str, list[Mixture]], scores: dict[str, np.ndarray], held_out: str | None) -> dict:
    unique_negatives = {split: unique_negative_indices(clips[split]) for split in scores}
    dev_background = scores["devtest"][unique_negatives["devtest"]]
    results = {}
    for budget in BUDGETS:
        threshold = calibrate(dev_background, budget)
        evaluations = {}
        for split, values in scores.items():
            backgrounds = values[unique_negatives[split]]
            metrics = evaluate(clips[split], values, STARTS, WINDOW, threshold)
            metrics["unique_background_clips"] = len(backgrounds)
            metrics["unique_background_alerts"] = int(alert_starts(backgrounds, threshold).sum())
            metrics["unique_background_alarms_per_hour"] = alarm_rate(backgrounds, threshold)
            if held_out:
                metrics["held_out_class"] = metrics["by_class"][held_out]
            evaluations[split] = metrics
        results[str(budget)] = {"threshold": threshold, **evaluations}
    return results


def compare(args, name: str, clips: dict[str, list[Mixture]]) -> dict:
    background = unique_backgrounds(clips["devtrain"])
    positives = [clip for clip in clips["devtrain"] if clip.positive]

    def extract(items: list[Mixture]) -> np.ndarray:
        return embeddings(items, STARTS, model_name=name, device=args.device, checkpoint_dir=args.checkpoint_dir,
                          cache_dir=args.cache_dir, window=WINDOW, batch_size=64)[:, :, 128:]

    bank = extract(background)[:, ::2, :].reshape(len(background) * len(STARTS[::2]), -1)
    events, targets = event_training_rows(positives, extract(positives))
    held = {split: extract(clips[split]) for split in ("devtest", "evaltest")}
    normalizer, models = fit_models(bank, 20, 12, SEED, norm="zscore")
    gmm_scores = {split: score_embeddings(data, normalizer, {"gmm": models["gmm"]})["gmm"]
                  for split, data in held.items()}
    results = {
        "model": name,
        "normal_windows": len(bank),
        "event_windows_by_class": {c: int((targets == c).sum()) for c in CLASSES},
        "gmm_normal_only": measure(clips, gmm_scores, None),
        "binary": {},
    }
    for held_out in (None, *CLASSES):
        mask = np.ones(len(targets), dtype=bool) if held_out is None else targets != held_out
        results["binary"][held_out or "all_seen"] = {
            "training_event_windows": int(mask.sum()),
            "methods": {method: measure(clips, scores, held_out)
                        for method, scores in binary_scores(bank, events[mask], held)},
        }
    return results


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/tut_rare2017"))
    parser.add_argument("--checkpoint-dir", type=Path, default=Path("checkpoints"))
    parser.add_argument("--cache-dir", type=Path, default=Path("cache/tut_rare2017_home"))
    parser.add_argument("--out-dir", type=Path, default=Path("results/tut_rare2017_home"))
    parser.add_argument("--models", nargs="+", choices=("mn02", "mn04"), default=("mn02", "mn04"))
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args(argv)

    torch.set_num_threads(4)
    clips = {split: [c for c in load_split(args.root, split) if c.scene == "home"] for split in SPLITS}
    _check_recording_split(clips)
    split_counts = {
        split: {"clips": len(items), "positive": sum(c.positive for c in items),
                "unique_negative": len(unique_negative_indices(items)),
                "recordings": len({c.recording for c in items}),
                "positive_by_class": {target: sum(c.positive and c.target == target for c in items)
                                      for target in CLASSES}}
        for split, items in clips.items()
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=4):
        for name in args.models:
            results = {"scene": "home", "splits": split_counts, **compare(args, name, clips)}
            path = args.out_dir / f"{name}.json"
            path.write_text(json.dumps(results, indent=2) + "\n")
            print(f"Wrote {path}", flush=True)


if __name__ == "__main__":
    main()
