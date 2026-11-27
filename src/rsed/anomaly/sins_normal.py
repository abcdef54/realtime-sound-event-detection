"""Measure normal-only GMM false alerts on chronological SINS Node 1 splits."""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from sklearn.mixture import GaussianMixture
from threadpoolctl import threadpool_limits

from ..memguard import start_memory_guard
from .knn import Normalizer
from .sins_data import EPOCH, HOP_US, US, WINDOW_US, DayWindows, Interval, cache_path, plan_days, read_labels

# Keep the original single-home protocol and existing validation thresholds.
SPLITS = {
    "train": tuple(map(date.fromisoformat, ("2017-01-30", "2017-01-31", "2017-02-01"))),
    "validation": (date(2017, 2, 2),),
    "test": (date(2017, 2, 3), date(2017, 2, 4), date(2017, 2, 5)),
}
MAX_VALIDATION_ACTIVE_FRACTION = 0.01


def alarm_mask(scores: np.ndarray, connections: np.ndarray, threshold: float) -> np.ndarray:
    active = scores > threshold
    return active & ~(connections & np.r_[False, active[:-1]])


def calibrate(scores: np.ndarray, connections: np.ndarray, hours: float, budget: float) -> float:
    """Lower the threshold from a quiet state until the first constraint violation."""
    levels, counts = np.unique(scores, return_counts=True)
    active = np.cumsum(counts[::-1])[::-1]
    # Each active edge on the chronological path joins two active windows.
    edges = np.sort(np.minimum(scores[:-1], scores[1:])[connections[1:]])
    runs = active - (len(edges) - np.searchsorted(edges, levels))
    violates = (runs > budget * hours) | (active > MAX_VALIDATION_ACTIVE_FRACTION * len(scores))
    # With a strict comparison this score level is excluded. At even lower
    # thresholds adjacent runs could merge and misleadingly meet the budget.
    return float(levels[np.flatnonzero(violates)[-1]])


def merged_intervals(labels: list[Interval]) -> dict[str, np.ndarray]:
    activities = {}
    for label in sorted({row.label for row in labels} - {"dont use"}):
        merged = []
        for row in sorted((row for row in labels if row.label == label), key=lambda row: row.start):
            if merged and row.start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], row.stop)
            else:
                merged.append([row.start, row.stop])
        activities[label] = np.array(merged, dtype=np.int64)
    return activities


def activity_coverage(day: DayWindows, intervals: dict[str, np.ndarray]) -> dict[str, float]:
    left, right = day.coverage
    prefix = np.r_[0, np.cumsum(right - left)]

    def covered_before(times: np.ndarray) -> np.ndarray:
        complete = np.searchsorted(right, times, side="right")
        next_index = np.minimum(complete, len(left) - 1)
        partial = np.clip(times - left[next_index], 0, right[next_index] - left[next_index])
        return prefix[complete] + np.where(complete < len(left), partial, 0)

    return {label: float((covered_before(rows[:, 1]) - covered_before(rows[:, 0])).sum()) / (3600 * US)
            for label, rows in intervals.items()}


def activity_at(times: np.ndarray, intervals: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    labels = {}
    for name, rows in intervals.items():
        position = np.searchsorted(rows[:, 0], times, side="right") - 1
        labels[name] = (position >= 0) & (times < rows[np.maximum(position, 0), 1])
    return labels


def _stats(alerts: int, hours: float) -> dict:
    return {"alerts": alerts, "scored_hours": hours, "alerts_per_hour": alerts / hours if hours else None}


def measure(days: list[DayWindows], scores: dict[date, np.ndarray], activities: dict[str, np.ndarray],
            coverage: dict[date, dict[str, float]], threshold: float, writer, budget: float, split: str) -> dict:
    counts = {label: 0 for label in activities}
    daily = {}
    active_count = 0
    for day in days:
        values = scores[day.day]
        active_count += int((values > threshold).sum())
        alerts = alarm_mask(values, day.connections, threshold)
        daily[day.day.isoformat()] = _stats(int(alerts.sum()), day.hours)
        matches = activity_at(day.stops[alerts] - 1, activities)
        for label, flags in matches.items():
            counts[label] += int(flags.sum())
        for index, (start, score) in enumerate(zip(day.starts[alerts], values[alerts], strict=True)):
            emission = (EPOCH + timedelta(microseconds=int(start) + WINDOW_US)).isoformat()
            writer.writerow((budget, split, emission, float(score),
                             ";".join(label for label, mask in matches.items() if mask[index])))

    result = _stats(sum(row["alerts"] for row in daily.values()), sum(day.hours for day in days))
    result["active_window_fraction"] = active_count / sum(len(day.starts) for day in days)
    result["by_day"] = daily
    result["by_activity"] = {
        label: _stats(counts[label], sum(coverage[day.day][label] for day in days)) for label in activities
    }
    result["worst_day"] = max(daily, key=lambda name: daily[name]["alerts_per_hour"])
    return result


def fit_gmm(days: dict[date, DayWindows], cache_dir: Path, model: str, max_bank: int,
            components: int, seed: int) -> tuple[Normalizer, GaussianMixture, int]:
    train = SPLITS["train"]
    eligible = [np.flatnonzero(np.concatenate([clip.offsets % days[day].window_us == 0 for clip in days[day].clips]))
                for day in train]
    offsets = np.r_[0, np.cumsum([len(indices) for indices in eligible])]
    selected = np.sort(np.random.default_rng(seed).choice(offsets[-1], min(max_bank, offsets[-1]), replace=False))
    chunks = []
    for day, indices, left, right in zip(train, eligible, offsets[:-1], offsets[1:], strict=True):
        local = selected[(selected >= left) & (selected < right)] - left
        features = np.load(cache_path(cache_dir, model, days[day]), mmap_mode="r")
        chunks.append(features[indices[local]])
    bank = np.concatenate(chunks)
    normalizer = Normalizer("zscore").fit(bank)
    detector = GaussianMixture(n_components=components, covariance_type="diag", reg_covar=1e-5,
                               n_init=2, max_iter=500, random_state=seed).fit(normalizer.transform(bank))
    if not detector.converged_:
        raise RuntimeError(f"{model}: the SINS GMM did not converge")
    return normalizer, detector, len(bank)


def score_windows(features: np.ndarray, normalizer: Normalizer, detector: GaussianMixture) -> np.ndarray:
    return np.concatenate([
        -detector.score_samples(normalizer.transform(features[i:i + 8192])) for i in range(0, len(features), 8192)
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "cache-dir", "out-dir"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--models", nargs="+", choices=("mn02", "mn04"), default=["mn02", "mn04"])
    parser.add_argument("--budgets", type=float, nargs="+", default=[1, 3, 12])
    parser.add_argument("--max-bank", type=int, default=24_000)
    parser.add_argument("--components", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--max-rss-mb", type=int, default=2200)
    args = parser.parse_args()
    if not all(np.isfinite(budget) and budget >= 0 for budget in args.budgets):
        parser.error("alert budgets must be finite and nonnegative")
    if not 0 < args.components <= args.max_bank or min(args.threads, args.max_rss_mb) < 1:
        parser.error("require 0 < components <= max bank and positive thread/RSS limits")
    start_memory_guard(args.max_rss_mb)

    labels = read_labels(args.root)
    days = plan_days(args.root, labels)
    splits = {split: [days[day] for day in dates] for split, dates in SPLITS.items()}
    activities = merged_intervals(labels)
    coverage = {day: activity_coverage(windows, activities) for day, windows in days.items()}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "method": "zscore_diagonal_gmm", "node": 1, "native_sample_rate": 16000,
        "window_seconds": WINDOW_US / US, "hop_seconds": HOP_US / US,
        "components": args.components, "seed": args.seed,
        "splits": {split: {
            "hours": sum(day.hours for day in group),
            "days": {day.day.isoformat(): {"hours": day.hours, "windows": len(day.starts)} for day in group},
            "activity_hours": {label: sum(coverage[day.day][label] for day in group) for label in activities},
        } for split, group in splits.items()},
        "models": {},
    }
    with threadpool_limits(limits=args.threads):
        for model in args.models:
            normalizer, detector, bank_size = fit_gmm(days, args.cache_dir, model, args.max_bank,
                                                      args.components, args.seed)
            scores = {}
            for day in SPLITS["validation"] + SPLITS["test"]:
                features = np.load(cache_path(args.cache_dir, model, days[day]), mmap_mode="r")
                scores[day] = score_windows(features, normalizer, detector)
            validation = splits["validation"]
            validation_scores = np.concatenate([scores[day.day] for day in validation])
            connections = np.concatenate([day.connections for day in validation])
            model_results = {"bank_windows": bank_size, "budgets": {}}
            with (args.out_dir / f"{model}_alerts.csv").open("w", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(("budget_alerts_per_hour", "split", "alert_timestamp", "score", "activities"))
                for budget in args.budgets:
                    cutoff = calibrate(validation_scores, connections, result["splits"]["validation"]["hours"], budget)
                    model_results["budgets"][f"{budget:g}"] = {
                        "threshold": cutoff,
                        **{split: measure(splits[split], scores, activities, coverage, cutoff, writer, budget, split)
                           for split in ("validation", "test")},
                    }
            result["models"][model] = model_results
    path = args.out_dir / "summary.json"
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Wrote {path}", flush=True)


if __name__ == "__main__":
    main()
