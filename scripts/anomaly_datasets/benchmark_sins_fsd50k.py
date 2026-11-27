"""Score paired SINS backgrounds and curated FSD50K insertions with the SINS-only GMM."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf
import soxr
import torch
from threadpoolctl import threadpool_limits
from tqdm import tqdm

from rsed.anomaly.sins_data import HOP_US, US, WINDOW_US, DayWindows, cache_path, plan_days, read_labels
from rsed.anomaly.sins_normal import SPLITS, alarm_mask, fit_gmm, score_windows
from rsed.hazard_data import read_events
from rsed.memguard import rss_mb, start_memory_guard
from rsed.models import EfficientATExtractor

from split_zip import SplitZip, VolumeReader

NATIVE_RATE = 16000
MODEL_RATE = 32000
CLIP_SECONDS = 45
MARGIN_SECONDS = 5
STARTS = np.arange(0, CLIP_SECONDS * US - WINDOW_US + 1, HOP_US) / US
WINDOW_SECONDS = WINDOW_US / US
CONNECTED = np.r_[False, np.ones(len(STARTS) - 1, dtype=bool)]


@dataclass(frozen=True)
class Event:
    source_id: str
    ref: str
    hazards: tuple[str, ...]
    crop: tuple[float | None, float | None]


@dataclass(frozen=True)
class Background:
    path: Path
    day: str
    offset_us: int


@dataclass(frozen=True)
class Outcome:
    event: Event
    delay_seconds: float | None
    control_alert: bool


def read_test_events(path: Path) -> list[Event]:
    groups = defaultdict(list)
    for row in read_events(path):
        if row.source == "fsd50k" and row.split == "test":
            groups[row.freesound_id].append(row)
    events = []
    for source_id, rows in sorted(groups.items()):
        refs = {row.ref for row in rows}
        crops = {(row.start, row.end) for row in rows if row.start is not None or row.end is not None}
        ref = f"FSD50K.eval_audio/{source_id}.wav"
        if not source_id.isdecimal() or refs != {ref} or len(crops) > 1:
            raise ValueError(f"Inconsistent FSD50K eval source or crop for {source_id}")
        events.append(Event(source_id, ref, tuple(sorted({row.hazard for row in rows})),
                            next(iter(crops), (None, None))))
    if not events:
        raise ValueError("The supplied manifest has no FSD50K eval events")
    return events


def choose_backgrounds(days: list[DayWindows], count: int, rng: np.random.Generator) -> list[Background]:
    candidates = {}
    for day in days:
        for clip in day.clips:
            splits = np.flatnonzero(np.diff(clip.offsets) != HOP_US) + 1
            for run in np.split(clip.offsets, splits):
                if len(run) >= len(STARTS):
                    candidates.setdefault(clip.path, (day.day.isoformat(), run[:len(run) - len(STARTS) + 1]))
    available = sorted(candidates)
    if len(available) < count:
        raise ValueError("Not enough distinct SINS test recordings for the foregrounds")
    selected = rng.choice(len(available), count, replace=False)
    return [Background(available[i], candidates[available[i]][0], int(rng.choice(candidates[available[i]][1])))
            for i in selected]


def load_foreground(archive: SplitZip, event: Event) -> np.ndarray:
    wave, rate = sf.read(io.BytesIO(archive.read(event.ref)), dtype="float32", always_2d=True)
    start, stop = event.crop
    left = 0 if start is None else round(start * rate)
    right = len(wave) if stop is None else round(stop * rate)
    if not 0 <= left < right <= len(wave):
        raise ValueError(f"Invalid review crop for {event.source_id}: {event.crop}")
    audio = wave[left:right].mean(axis=1)
    if rate != NATIVE_RATE:
        audio = soxr.resample(audio, rate, NATIVE_RATE, quality="HQ")
    audio -= np.float32(audio.mean(dtype=np.float64))
    fade_frames = min(round(0.005 * NATIVE_RATE), len(audio) // 2)
    if fade_frames:
        fade = np.sin(np.linspace(0, np.pi / 2, fade_frames, dtype=np.float32)) ** 2
        audio[:fade_frames] *= fade
        audio[-fade_frames:] *= fade[::-1]
    return audio


def mix_at_snr(background: np.ndarray, foreground: np.ndarray, onset: int, snr_db: float) -> tuple[np.ndarray, float]:
    offset = onset + len(foreground)
    if not 0 <= onset < offset <= len(background):
        raise ValueError("Foreground must fit inside the background segment")
    bed = background[onset:offset]
    # SINS contains recorder DC. The original samples stay untouched, while its
    # acoustic variance, without DC, sets the foreground level.
    background_power = bed.var(dtype=np.float64)
    foreground_power = foreground.var(dtype=np.float64)
    if min(background_power, foreground_power) <= 0:
        raise ValueError("SNR mixing requires nonzero foreground and background AC power")
    amplitude = np.sqrt(background_power / foreground_power) * 10 ** (snr_db / 20)
    event = foreground.astype(np.float64)
    band = bed + amplitude * event
    if np.max(np.abs(band)) > 1.0:
        nonzero = event != 0
        levels = event[nonzero]
        headroom = (1.0 - np.sign(levels) * bed[nonzero]) / np.abs(levels)
        amplitude = min(amplitude, float(headroom.min()))
        band = bed + amplitude * event
    if amplitude <= 0:
        raise ValueError("No ADC headroom for a nonzero foreground at this insertion")
    mixed = background.copy()
    mixed[onset:offset] = band
    achieved = 20 * np.log10(amplitude) + 10 * np.log10(foreground_power / background_power)
    return mixed, float(achieved)


def evaluate_pair(event: Event, control: np.ndarray, positive: np.ndarray, threshold: float,
                  onset: float, offset: float) -> Outcome:
    ends = STARTS + WINDOW_SECONDS
    overlaps = (STARTS < offset) & (ends > onset)
    matches = np.flatnonzero(alarm_mask(positive, CONNECTED, threshold) & overlaps)
    control_alert = bool((alarm_mask(control, CONNECTED, threshold) & overlaps).any())
    delay = float(ends[matches[0]] - onset) if matches.size else None
    return Outcome(event, delay, control_alert)


def metrics(rows: list[Outcome]) -> dict:
    delays = [row.delay_seconds for row in rows if row.delay_seconds is not None]
    clean = sum(row.delay_seconds is not None and not row.control_alert for row in rows)
    return {"events": len(rows), "detected": len(delays), "recall": len(delays) / len(rows),
            "control_with_alert": sum(row.control_alert for row in rows), "detected_without_control_alert": clean,
            "recall_without_control_alert": clean / len(rows),
            "median_delay_from_insertion_s": float(np.median(delays)) if delays else None,
            "recall_within_1s": sum(delay <= 1 for delay in delays) / len(rows)}


def infer_scores(wave: np.ndarray, model, normalizer, detector, batch_size: int,
                 window_us: int = WINDOW_US, hop_us: int = HOP_US) -> np.ndarray:
    audio = torch.from_numpy(soxr.resample(wave, NATIVE_RATE, MODEL_RATE, quality="HQ"))
    windows = audio.unfold(0, MODEL_RATE * window_us // US, MODEL_RATE * hop_us // US)
    features = [model(batch)["embedding"][:, model.spec.frontend.n_mels:].cpu().numpy()
                for batch in windows.split(batch_size)]
    return score_windows(np.concatenate(features), normalizer, detector)


def restore_gmms(args, baseline, days):
    models = {}
    validation = [days[day] for day in SPLITS["validation"]]
    connections = np.concatenate([day.connections for day in validation])
    for name in args.models:
        config = baseline["models"][name]
        normalizer, detector, _ = fit_gmm(days, args.cache_dir, name, config["bank_windows"],
                                          baseline["components"], baseline["seed"])
        scores = np.concatenate([score_windows(np.load(cache_path(args.cache_dir, name, day), mmap_mode="r"),
                                               normalizer, detector) for day in validation])
        for row in config["budgets"].values():
            if int(alarm_mask(scores, connections, row["threshold"]).sum()) != row["validation"]["alerts"]:
                raise RuntimeError(f"The re-created {name} GMM differs from the baseline validation counts")
        backbone = EfficientATExtractor.from_pretrained(name, device=args.device, checkpoint_dir=args.checkpoint_dir)
        models[name] = (backbone, normalizer, detector)
        print(f"{name}: original validation counts reproduced, RSS {rss_mb():.0f} MiB", flush=True)
    return models


def benchmark(args, target: Path) -> None:
    events = read_test_events(args.events)
    baseline = json.loads(args.baseline.read_text())
    days = plan_days(args.sins_root, read_labels(args.sins_root))
    rng = np.random.default_rng(args.seed)
    backgrounds = choose_backgrounds([days[day] for day in SPLITS["test"]], len(events), rng)
    pairs = list(zip(events, backgrounds, strict=True))[:args.limit_events]
    models = restore_gmms(args, baseline, days)
    stem = args.fsd_root / "downloads" / "FSD50K.eval_audio"
    volumes = [Path(f"{stem}.z01"), Path(f"{stem}.zip")]
    outcomes = defaultdict(list)

    with ExitStack() as stack:
        archive = stack.enter_context(SplitZip(stack.enter_context(VolumeReader(volumes))))
        mixtures = csv.writer(stack.enter_context((target / "mixtures.csv").open("w", newline="")))
        mixtures.writerow(("clip", "control_clip", "fsd50k_id", "hazards", "background", "background_day",
                           "background_offset_s", "snr_db", "actual_snr_db", "insert_start_s", "insert_end_s"))
        writers = {name: csv.writer(stack.enter_context((target / f"{name}_scores.csv").open("w", newline="")))
                   for name in models}
        for writer in writers.values():
            writer.writerow(("clip", "start_s", "score"))

        for event, bg in tqdm(pairs, unit="event", mininterval=2):
            foreground = load_foreground(archive, event)
            with sf.SoundFile(bg.path) as audio:
                audio.seek(bg.offset_us * NATIVE_RATE // US)
                background = audio.read(CLIP_SECONDS * NATIVE_RATE, dtype="float32")
            if background.shape != (CLIP_SECONDS * NATIVE_RATE,):
                raise ValueError(f"Background is not a complete mono excerpt: {bg.path}")
            margin = MARGIN_SECONDS * NATIVE_RATE
            onset = int(rng.integers(margin, len(background) - len(foreground) - margin + 1))
            start, stop = onset / NATIVE_RATE, (onset + len(foreground)) / NATIVE_RATE
            control_key = f"fsd50k/{event.source_id}/control"
            controls = {name: infer_scores(background, *scorer, args.batch_size) for name, scorer in models.items()}
            for name, series in controls.items():
                writers[name].writerows((control_key, t, float(score)) for t, score in zip(STARTS, series, strict=True))
            for snr in args.snr_db:
                mixed, achieved = mix_at_snr(background, foreground, onset, snr)
                key = f"fsd50k/{event.source_id}/{snr:+g}dB"
                mixtures.writerow((key, control_key, event.source_id, ";".join(event.hazards), bg.path.name, bg.day,
                                   bg.offset_us / US, snr, achieved, start, stop))
                for name, scorer in models.items():
                    scores = infer_scores(mixed, *scorer, args.batch_size)
                    writers[name].writerows((key, t, float(score)) for t, score in zip(STARTS, scores, strict=True))
                    for budget, row in baseline["models"][name]["budgets"].items():
                        hit = evaluate_pair(event, controls[name], scores, row["threshold"], start, stop)
                        outcomes[name, budget, snr].append(hit)

    summary = {"events_sha256": hashlib.sha256(args.events.read_bytes()).hexdigest(), "seed": args.seed,
               "source_events": len(pairs), "window_s": WINDOW_SECONDS, "hop_s": HOP_US / US,
               "native_sample_rate": NATIVE_RATE, "mix_power": "ac_variance", "models": {}}
    for (name, budget, snr), rows in outcomes.items():
        config = baseline["models"][name]["budgets"][budget]
        section = summary["models"].setdefault(name, {}).setdefault(budget, {
            "threshold": config["threshold"], "sins_test_alerts_per_hour": config["test"]["alerts_per_hour"], "by_snr": {},
        })
        hazards = sorted({hazard for row in rows for hazard in row.event.hazards})
        section["by_snr"][f"{snr:g}"] = {
            **metrics(rows), "by_hazard": {hazard: metrics([row for row in rows if hazard in row.event.hazards])
                                          for hazard in hazards},
        }
    (target / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("events", "baseline", "sins-root", "fsd-root", "cache-dir", "checkpoint-dir", "out-dir"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--models", nargs="+", choices=("mn02", "mn04"), default=["mn02", "mn04"])
    parser.add_argument("--device", default="auto")
    parser.add_argument("--snr-db", type=float, nargs="+", default=[-6.0, 0.0, 6.0])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--max-rss-mb", type=int, default=2000)
    parser.add_argument("--limit-events", type=int, help="process only the first N events for a smoke test")
    args = parser.parse_args()
    if min(args.batch_size, args.max_rss_mb) <= 0 or (args.limit_events is not None and args.limit_events <= 0):
        parser.error("batch size, RSS limit and an optional event limit must be positive")
    if not all(np.isfinite(args.snr_db)) or len(set(args.snr_db)) != len(args.snr_db):
        parser.error("SNR values must be finite and distinct")
    start_memory_guard(args.max_rss_mb)
    torch.set_num_threads(2)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".run-", dir=args.out_dir) as staging, threadpool_limits(limits=4):
        target = Path(staging)
        benchmark(args, target)
        for path in sorted(target.iterdir(), key=lambda entry: entry.name == "summary.json"):
            path.replace(args.out_dir / path.name)
    print(f"Published complete benchmark to {args.out_dir}, RSS {rss_mb():.0f} MiB", flush=True)


if __name__ == "__main__":
    main()
