"""Compare KNN, LOF and GMM on frozen EfficientAT windows of TUT Rare Sound Events 2017."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors
from threadpoolctl import threadpool_limits

from ..config import get_spec
from .knn import NORMALIZATIONS, Normalizer
from .rare2017_data import CLASSES, CLIP_SECONDS, SPLITS, Mixture, embeddings, load_split, unique_backgrounds


def alert_starts(scores: np.ndarray, threshold: float) -> np.ndarray:
    """One alert per contiguous run above the threshold in a clip."""
    active = scores > threshold
    starts = active.copy()
    starts[:, 1:] &= ~active[:, :-1]
    return starts


def alarm_rate(scores: np.ndarray, threshold: float) -> float:
    return float(alert_starts(scores, threshold).sum() * 3600 / (len(scores) * CLIP_SECONDS))


def calibrate(scores: np.ndarray, target: float) -> float:
    """Choose the lowest candidate threshold meeting the normal validation alerts/hour budget."""
    candidates = np.unique(np.quantile(scores, 1 - np.geomspace(1 / scores.size, 1, 401)))
    return next(float(c) for c in np.append(candidates, scores.max()) if alarm_rate(scores, c) <= target)


def evaluate(clips: list[Mixture], scores: np.ndarray, starts: np.ndarray, window: float,
             threshold: float) -> dict:
    positive = np.array([c.positive for c in clips])
    onset = np.array([c.onset if c.positive else np.inf for c in clips])
    offset = np.array([c.offset if c.positive else -np.inf for c in clips])
    ends = starts + window
    overlaps = (ends[None, :] > onset[:, None]) & (starts[None, :] < offset[:, None])
    # An alert can only be sent at the end of its window. A run that starts before the
    # annotated event does not get credited simply for staying active into the event.
    matches = alert_starts(scores, threshold) & overlaps
    detected = matches.any(axis=1)
    latencies = ends[matches[detected].argmax(axis=1)] - onset[detected]
    maxima = scores.max(axis=1)
    by_class = {}
    for target in CLASSES:
        mask = np.array([c.target == target for c in clips])
        event_mask = mask & positive
        by_ebr = {}
        for ebr in (-6, 0, 6):
            subset = event_mask & np.array([c.ebr == ebr for c in clips])
            by_ebr[str(ebr)] = {
                "detected": int(detected[subset].sum()),
                "events": int(subset.sum()),
            }
        by_class[target] = {
            "detected": int(detected[event_mask].sum()),
            "events": int(event_mask.sum()),
            "background_alarms_per_hour": alarm_rate(scores[mask & ~positive], threshold),
            "by_ebr_db": by_ebr,
        }
    by_scene = {}
    for scene in sorted({c.scene for c in clips}):
        mask = np.array([c.scene == scene for c in clips])
        by_scene[scene] = {
            "detected": int(detected[mask].sum()),
            "events": int((mask & positive).sum()),
            "background_alarms_per_hour": alarm_rate(scores[mask & ~positive], threshold)
            if (mask & ~positive).any() else None,
        }
    return {
        "event_recall": float(detected[positive].mean()),
        "detected_events": int(detected.sum()),
        "events": int(positive.sum()),
        "background_alarms_per_hour": alarm_rate(scores[~positive], threshold),
        "median_detection_delay_seconds": float(np.median(latencies)) if len(latencies) else None,
        "event_recall_by_max_delay_seconds": {
            str(seconds): float((latencies <= seconds).sum() / positive.sum()) for seconds in (1, 2, 5)
        },
        "clip_auroc": float(roc_auc_score(positive, maxima)),
        "clip_average_precision": float(average_precision_score(positive, maxima)),
        "by_class": by_class,
        "by_scene": by_scene,
    }


def normal_bank(train: np.ndarray, max_windows: int, seed: int) -> np.ndarray:
    """Uniformly sample from nonoverlapping training windows after deduplicating source clips."""
    samples = train.reshape(-1, train.shape[-1])
    if len(samples) <= max_windows:
        return samples
    indices = np.sort(np.random.default_rng(seed).choice(len(samples), max_windows, replace=False))
    return samples[indices]


def fit_models(bank: np.ndarray, k: int, components: int, seed: int, *, norm: str = "zscore_l2"):
    normalizer = Normalizer(norm).fit(bank)
    normal = normalizer.transform(bank)
    if k >= len(normal) or components > len(normal):
        raise ValueError("The training bank needs more samples than k and at least one per GMM component")
    # KNN and LOF measure Euclidean distances in the selected feature space.
    neighbors = NearestNeighbors(n_neighbors=k, algorithm="brute").fit(normal)
    lof = LocalOutlierFactor(n_neighbors=k, algorithm="brute", novelty=True).fit(normal)
    gmm = GaussianMixture(n_components=components, covariance_type="diag",
                          reg_covar=1e-5, n_init=2, max_iter=500, random_state=seed).fit(normal)
    if not gmm.converged_:
        raise RuntimeError("GMM did not converge")
    models = {
        "knn": lambda x: neighbors.kneighbors(x)[0].mean(axis=1),
        "lof": lambda x: -lof.score_samples(x),
        "gmm": lambda x: -gmm.score_samples(x),
    }
    return normalizer, models


def score_embeddings(data: np.ndarray, normalizer: Normalizer, models: dict) -> dict[str, np.ndarray]:
    flat = data.reshape(-1, data.shape[-1])
    result = {name: np.empty(len(flat), dtype=np.float64) for name in models}
    for start in range(0, len(flat), 512):
        slc = slice(start, start + 512)
        transformed = normalizer.transform(flat[slc])
        for name, scorer in models.items():
            result[name][slc] = scorer(transformed)
    return {name: scores.reshape(data.shape[:2]) for name, scores in result.items()}


def _check_recording_split(splits: dict[str, list[Mixture]]) -> None:
    recordings = {name: {c.recording for c in clips} for name, clips in splits.items()}
    for index, split in enumerate(SPLITS):
        for other in SPLITS[:index]:
            if recordings[split] & recordings[other]:
                raise ValueError(f"Source recordings overlap between {split} and {other}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/tut_rare2017"))
    parser.add_argument("--checkpoint-dir", type=Path, default=Path("checkpoints"))
    parser.add_argument("--cache-dir", type=Path, default=Path("cache/tut_rare2017"))
    parser.add_argument("--out-dir", type=Path, default=Path("results/tut_rare2017"))
    parser.add_argument("--model", default="mn01")
    parser.add_argument("--features", choices=("hear", "blocks"), default="hear",
                        help="full HEAR vector or only the pooled backbone blocks")
    parser.add_argument("--norm", choices=NORMALIZATIONS, default="zscore_l2",
                        help="feature normalization learned on the background bank")
    parser.add_argument("--device", default="auto")
    parser.add_argument("--window", type=float, default=1.0)
    parser.add_argument("--hop", type=float, default=0.5)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--max-bank-windows", type=int, default=8192)
    parser.add_argument("--neighbors", type=int, default=20)
    parser.add_argument("--gmm-components", type=int, default=12)
    parser.add_argument("--target-alarms-per-hour", type=float, default=12)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)
    if not 0 < args.hop <= args.window <= CLIP_SECONDS / 2:
        parser.error("require 0 < hop <= window <= 15")
    if min(args.threads, args.batch_size, args.neighbors, args.gmm_components, args.max_bank_windows) < 1:
        parser.error("threads, batch size, neighbors, GMM components and bank limit must be positive")
    if not np.isfinite(args.target_alarms_per_hour) or args.target_alarms_per_hour < 0:
        parser.error("target alarms per hour must be finite and nonnegative")

    spec = get_spec(args.model)
    sample_rate = spec.frontend.sample_rate
    first_feature = spec.frontend.n_mels if args.features == "blocks" else 0
    width, step = round(args.window * sample_rate), round(args.hop * sample_rate)
    if (step < 1 or abs(args.window * sample_rate - width) > 1e-7
            or abs(args.hop * sample_rate - step) > 1e-7):
        parser.error("window and hop must be whole numbers of samples at the model sample rate")
    torch.set_num_threads(args.threads)
    starts = np.arange(0, CLIP_SECONDS * sample_rate - width + 1, step) / sample_rate
    splits = {split: load_split(args.root, split) for split in SPLITS}
    _check_recording_split(splits)
    train = unique_backgrounds(splits["devtrain"])
    audio_options = dict(model_name=args.model, device=args.device, checkpoint_dir=args.checkpoint_dir,
                         cache_dir=args.cache_dir, window=args.window, batch_size=args.batch_size)
    print(f"Training on {len(train)} unique backgrounds", flush=True)
    features_train = embeddings(train, starts, **audio_options)
    stride = int(np.ceil(args.window / args.hop - 1e-9))
    bank = normal_bank(features_train[:, ::stride, first_feature:], args.max_bank_windows, args.seed)

    with threadpool_limits(limits=args.threads):
        normalizer, models = fit_models(bank, args.neighbors, args.gmm_components, args.seed, norm=args.norm)
        print(f"Fitted {len(models)} models on {len(bank)} windows", flush=True)
        results = {name: {} for name in models}
        for split in ("devtest", "evaltest"):
            clips = splits[split]
            positive = np.array([c.positive for c in clips])
            features = embeddings(clips, starts, **audio_options)[:, :, first_feature:]
            print(f"Scoring {split}: {len(clips)} clips x {len(starts)} windows", flush=True)
            for name, scores in score_embeddings(features, normalizer, models).items():
                if split == "devtest":
                    # Calibration counts every negative test mixture, consistent with official mixture evaluation.
                    results[name]["threshold"] = calibrate(scores[~positive], args.target_alarms_per_hour)
                metrics = evaluate(clips, scores, starts, args.window, results[name]["threshold"])
                results[name][split] = metrics
                print(f"{split:8} {name:3}: recall {metrics['event_recall']:.1%} | "
                      f"{metrics['background_alarms_per_hour']:.2f} background alerts/h | "
                      f"clip AUROC {metrics['clip_auroc']:.3f}", flush=True)
    report = {
        "model": args.model, "checkpoint_sha256": spec.sha256,
        "features": args.features, "feature_dimensions": bank.shape[1],
        "window_seconds": args.window, "hop_seconds": args.hop, "windows_per_clip": len(starts),
        "train_unique_backgrounds": len(train), "bank_windows": len(bank), "seed": args.seed,
        "normalization": normalizer.mode, "neighbors": args.neighbors, "gmm_components": args.gmm_components,
        "target_background_alarms_per_hour": args.target_alarms_per_hour, "models": results,
    }
    args.out_dir.mkdir(parents=True, exist_ok=True)
    output = args.out_dir / "summary.json"
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
