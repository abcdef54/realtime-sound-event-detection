"""Compare one-shot and global N-shot rules on paired SINS and FSD50K audio."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from numpy.lib.stride_tricks import sliding_window_view
from threadpoolctl import threadpool_limits
from tqdm import tqdm

from rsed.anomaly.sins_data import US, cache_path, plan_days, read_labels
from rsed.anomaly.sins_normal import SPLITS, alarm_mask, calibrate, fit_gmm, score_windows
from rsed.hazard_eval import ONE_SHOT, rules
from rsed.memguard import rss_mb, start_memory_guard
from rsed.models import EfficientATExtractor

from benchmark_sins_fsd50k import (CLIP_SECONDS, NATIVE_RATE, Event, Outcome, infer_scores, load_foreground, metrics,
                                    mix_at_snr, read_test_events)
from split_zip import SplitZip, VolumeReader

BUDGETS = (1, 3, 12)
SNR_LEVELS = (-6, 0, 6)


@dataclass(frozen=True)
class Mix:
    key: str
    snr: int
    actual_snr: float


@dataclass(frozen=True)
class Case:
    event: Event
    background: str
    background_offset: float
    onset: float
    offset: float
    control_key: str
    mixes: tuple[Mix, ...]


def load_cases(events: list[Event], manifest: Path) -> list[Case]:
    groups = defaultdict(list)
    with manifest.open(newline="") as handle:
        for row in csv.DictReader(handle):
            groups[row["fsd50k_id"]].append(row)
    if set(groups) != {event.source_id for event in events}:
        raise ValueError("FSD50K IDs disagree between the event and mixture manifests")
    cases = []
    for event in events:
        rows = sorted(groups[event.source_id], key=lambda row: float(row["snr_db"]))
        geometry = {(r["background"], r["background_offset_s"], r["insert_start_s"], r["insert_end_s"], r["control_clip"])
                    for r in rows}
        if len(geometry) != 1 or tuple(float(r["snr_db"]) for r in rows) != SNR_LEVELS:
            raise ValueError(f"Inconsistent paired geometry or SNR levels for {event.source_id}")
        background, bg_offset, onset, offset, control = geometry.pop()
        if Path(background).name != background:
            raise ValueError(f"Expected a SINS filename, got {background}")
        mixes = tuple(Mix(row["clip"], int(float(row["snr_db"])), float(row["actual_snr_db"])) for row in rows)
        cases.append(Case(event, background, float(bg_offset), float(onset), float(offset), control, mixes))
    return cases


def confirmation_scores(scores: np.ndarray, connections: np.ndarray, rule: tuple[int, int]) -> np.ndarray:
    """k-th largest score among the last n eligible windows, reset at a stream break."""
    if rule == ONE_SHOT:
        return scores
    k, n = rule
    history = np.maximum.accumulate(np.where(connections, 0, np.arange(len(scores))))
    prior = np.arange(len(scores))[:, None] - np.arange(n - 1, -1, -1)
    windows = sliding_window_view(np.r_[np.full(n - 1, -np.inf, dtype=scores.dtype), scores], n)
    windows = np.where(prior >= history[:, None], windows, -np.inf)
    return np.partition(windows, n - k, axis=1)[:, n - k]


def load_base_mix_scores(path: Path, cases: list[Case], count: int) -> np.ndarray:
    with path.open(newline="") as handle:
        scores = {key: np.array([float(row["score"]) for row in group])
                  for key, group in groupby(csv.DictReader(handle), key=lambda row: row["clip"])}
    keys = [[case.control_key, *(mix.key for mix in case.mixes)] for case in cases]
    profile = np.array([[scores[key] for key in members] for members in keys])
    if profile.shape != (len(cases), 1 + len(SNR_LEVELS), count):
        raise ValueError("The existing one-second points do not match the expected clip grid")
    return profile


def inference_profiles(args, cases: list[Case], detectors: dict, window_us: int, hop_us: int) -> dict:
    stem = args.fsd_root / "downloads" / "FSD50K.eval_audio"
    volumes = [Path(f"{stem}.z01"), Path(f"{stem}.zip")]
    backbones = {name: EfficientATExtractor.from_pretrained(name, device=args.device, checkpoint_dir=args.checkpoint_dir)
                 for name in args.models}
    profiles = {name: [] for name in args.models}
    with VolumeReader(volumes) as reader, SplitZip(reader) as archive:
        for case in tqdm(cases, unit="event", mininterval=5, desc=f"Paired audio {window_us / US:g} s"):
            path = args.sins_root / "audio" / case.background
            with sf.SoundFile(path) as audio:
                audio.seek(round(case.background_offset * NATIVE_RATE))
                background = audio.read(CLIP_SECONDS * NATIVE_RATE, dtype="float32")
            foreground = load_foreground(archive, case.event)
            onset = round(case.onset * NATIVE_RATE)
            if (background.shape != (CLIP_SECONDS * NATIVE_RATE,)
                    or onset + len(foreground) != round(case.offset * NATIVE_RATE)):
                raise ValueError(f"Audio and paired manifest disagree for {case.event.source_id}")
            signals = [background]
            for mix in case.mixes:
                data, actual = mix_at_snr(background, foreground, onset, mix.snr)
                if abs(actual - mix.actual_snr) > 1e-6:
                    raise ValueError(f"SNR changed for {mix.key}")
                signals.append(data)
            for name, backbone in backbones.items():
                normalizer, detector = detectors[name]
                profiles[name].append([infer_scores(signal, backbone, normalizer, detector, args.batch_size,
                                                    window_us, hop_us) for signal in signals])
    return {name: np.array(rows) for name, rows in profiles.items()}


def score_streams(args, days, cache_dir: Path) -> tuple[dict, dict]:
    gmm, streams = {}, {}
    for name in args.models:
        normalizer, model, samples = fit_gmm(days, cache_dir, name, 24_000, 12, 42)
        gmm[name] = (normalizer, model)
        streams[name] = {}
        for day in SPLITS["validation"] + SPLITS["test"]:
            features = np.load(cache_path(cache_dir, name, days[day]), mmap_mode="r")
            streams[name][day] = score_windows(features, normalizer, model)
        print(f"{name}: fitted from {samples:,} train windows, RSS {rss_mb():.0f} MiB", flush=True)
    return gmm, streams


def measure_pairs(profiles, cases, threshold, rule, starts, window, hop) -> dict:
    ends = starts + window
    connections = np.r_[False, np.ones(len(starts) - 1, dtype=bool)]
    allowed = (rule[1] - 1) * hop
    rows = defaultdict(list)
    strict_hits = defaultdict(int)
    for case, signals in zip(cases, profiles, strict=True):
        matching = (starts < case.offset + allowed) & (ends > case.onset)
        control = bool((alarm_mask(signals[0], connections, threshold) & matching).any())
        for snr, values in zip(SNR_LEVELS, signals[1:], strict=True):
            hits = np.flatnonzero(alarm_mask(values, connections, threshold) & matching)
            delay = float(ends[hits[0]] - case.onset) if hits.size else None
            strict_hits[snr] += bool(hits.size and starts[hits[0]] < case.offset)
            rows[snr].append(Outcome(case.event, delay, control))
    result = {}
    for snr, outcomes in rows.items():
        hazards = sorted({name for case in cases for name in case.event.hazards})
        result[str(snr)] = {**metrics(outcomes), "detected_without_confirmation_extension": strict_hits[snr],
                            "by_hazard": {h: metrics([row for row in outcomes if h in row.event.hazards])
                                          for h in hazards}}
    return result


def evaluate_window(args, width: int, cases: list[Case], fingerprint: str) -> None:
    window_us, hop_us = width * US, width * US // 2
    window, hop = window_us / US, hop_us / US
    starts = np.arange(0, CLIP_SECONDS * US - window_us + 1, hop_us) / US
    path = args.out_dir / f"w{width}.json"
    if path.is_file():
        previous = json.loads(path.read_text())
        if previous.get("paired_input_sha256") == fingerprint and list(previous["models"]) == args.models:
            print(f"Using earlier completed {path}", flush=True)
            return
    days = plan_days(args.sins_root, read_labels(args.sins_root), window_us, hop_us)
    cache_dir = args.base_cache if width == 1 else args.cache_dir
    detectors, streams = score_streams(args, days, cache_dir)
    if width == 1:
        profiles = {name: load_base_mix_scores(args.paired / f"{name}_scores.csv", cases, len(starts))
                    for name in args.models}
    else:
        profiles = inference_profiles(args, cases, detectors, window_us, hop_us)
    test_days = SPLITS["test"]
    val_days = SPLITS["validation"]
    hours = {split: sum(days[day].hours for day in dates) for split, dates in SPLITS.items()}
    connections = np.concatenate([days[day].connections for day in val_days])
    mix_connections = np.r_[False, np.ones(len(starts) - 1, dtype=bool)]
    result = {"window_seconds": window, "hop_seconds": hop, "scored_hours": hours, "events": len(cases),
              "paired_input_sha256": fingerprint, "models": {}}
    for name in args.models:
        result["models"][name] = {}
        for rule in rules("continuous", hop):
            transformed = {date: confirmation_scores(raw, days[date].connections, rule)
                           for date, raw in streams[name].items()}
            val = np.concatenate([transformed[day] for day in val_days])
            profile = np.array([[confirmation_scores(series, mix_connections, rule) for series in case]
                                for case in profiles[name]])
            rule_results = {}
            for budget in BUDGETS:
                threshold = calibrate(val, connections, hours["validation"], budget)
                val_alerts = int(alarm_mask(val, connections, threshold).sum())
                daily = {day.isoformat(): {"alerts": int(alarm_mask(transformed[day], days[day].connections,
                                                                     threshold).sum()), "hours": days[day].hours}
                         for day in test_days}
                rule_results[str(budget)] = {
                    "threshold": threshold, "validation_alerts": val_alerts,
                    "validation_alerts_per_hour": val_alerts / hours["validation"],
                    "test_alerts_per_hour": sum(item["alerts"] for item in daily.values()) / hours["test"],
                    "worst_test_day_alerts_per_hour": max(item["alerts"] / item["hours"] for item in daily.values()),
                    "test_by_day": daily,
                    "by_snr": measure_pairs(profile, cases, threshold, rule, starts, window, hop),
                }
            result["models"][name][f"{rule[0]}-of-{rule[1]}"] = rule_results

    pending = path.with_suffix(".json.partial")
    pending.write_text(json.dumps(result, indent=2) + "\n")
    pending.replace(path)
    print(f"Published {path}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("events", "paired", "sins-root", "fsd-root", "base-cache", "cache-dir", "checkpoint-dir", "out-dir"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--models", nargs="+", choices=("mn02", "mn04"), default=["mn02", "mn04"])
    parser.add_argument("--windows", nargs="+", type=int, choices=range(1, 6), default=[1, 2, 3, 4, 5])
    parser.add_argument("--device", default="auto")
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--max-rss-mb", type=int, default=2000)
    args = parser.parse_args()
    if min(args.batch_size, args.max_rss_mb) <= 0:
        parser.error("batch size and RSS limit must be positive")
    start_memory_guard(args.max_rss_mb)
    torch.set_num_threads(2)
    manifest = args.paired / "mixtures.csv"
    fingerprint = hashlib.sha256(args.events.read_bytes() + manifest.read_bytes()).hexdigest()
    cases = load_cases(read_test_events(args.events), manifest)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with threadpool_limits(limits=4):
        for width in args.windows:
            evaluate_window(args, width, cases, fingerprint)


if __name__ == "__main__":
    main()
