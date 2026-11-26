"""Validate SINS Node 1 and FSD50K source data and report usable counts."""

import argparse
import csv
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import soundfile as sf

from download import SINS_WAV_COUNTS
from split_zip import verify_split


def verify_sins(base):
    manifest = json.loads((base / "manifest.json").read_text())
    parts = [json.loads((base / f"part_{number:02d}.json").read_text())
             for number in range(1, len(SINS_WAV_COUNTS) + 1)]
    if tuple(len(part["clips"]) for part in parts) != SINS_WAV_COUNTS:
        raise ValueError("Some SINS packages have a different audio count than their source ZIP")
    clips = [clip for part in parts for clip in part["clips"]]
    audio_folder = base / "audio"
    audio_files = {item.name for item in audio_folder.iterdir() if item.suffix == ".flac"}
    if len(audio_files) != len(clips) or audio_files != {item["file"] for item in clips}:
        raise ValueError("SINS files do not match the completed manifests")

    intervals = []
    for clip in clips:
        start_string = "_".join(clip["file"].split("_")[1:4])
        start = datetime.strptime(start_string, "%Y%m%d_%H%M%S_%f")
        intervals.append((start, start + timedelta(seconds=clip["frames"] / clip["sample_rate"])))
    intervals.sort()
    end = intervals[0][0]
    covered_seconds = 0
    for start, stop in intervals:
        if stop > max(start, end):
            covered_seconds += (stop - max(start, end)).total_seconds()
        end = max(end, stop)

    for part in parts:
        if not part["clips"]:
            continue
        sample = part["clips"][0]
        info = sf.info(audio_folder / sample["file"])
        if (info.channels, info.samplerate, info.frames) != (1, sample["sample_rate"], sample["frames"]):
            raise ValueError(f"Invalid SINS FLAC: {sample['file']}")
    with (base / "labels.csv").open(newline="") as handle:
        annotations = sum(1 for _ in csv.DictReader(handle, delimiter=";"))
    if annotations == 0 or manifest["files"] != len(clips):
        raise ValueError("Missing SINS annotations or inconsistent manifest")

    return {
        "files": len(clips), "audio_hours": manifest["duration_hours"],
        "wall_clock_covered_hours": covered_seconds / 3600,
        "first_clip": intervals[0][0].isoformat(), "last_clip_end": end.isoformat(),
        "annotations": annotations,
    }


def verify_fsd(base):
    contents = json.loads((base / "download_manifest.json").read_text())
    if len(contents["archives_md5"]) != 11 or not all((base / "downloads" / name).is_file()
                                                     for name in contents["archives_md5"]):
        raise ValueError("Missing official FSD50K parts")
    results = [verify_split(base, "dev", 6), verify_split(base, "eval", 2)]
    return {"archive_files": 11, "clips": sum(item["clips"] for item in results), "splits": results}


def signature(folders):
    status = []
    for folder in folders:
        if not folder.is_dir():
            continue
        status.append((str(folder), folder.stat().st_mtime_ns))
        if folder.name == "audio":
            continue
        for entry in folder.glob("*.partial"):
            try:
                state = entry.stat()
            except FileNotFoundError:
                continue
            status.append((str(entry), state.st_mtime_ns, state.st_blocks))
    return sorted(status)


def verify_datasets(data, wait):
    sins = data / "sins" / "Node1"
    fsd = data / "fsd50k"
    tasks = {
        "SINS": (sins, "manifest.json", verify_sins, [sins / part for part in ("audio", "downloads", "prefetch")]),
        "FSD50K": (fsd, "download_manifest.json", verify_fsd, [fsd / "downloads"]),
    }
    recent = {}
    results = {}
    while len(results) < len(tasks):
        for name, (folder, filename, verify, monitored) in tasks.items():
            if name in results:
                continue
            if (folder / filename).is_file():
                results[name] = verify(folder)
                print(f"{name} verified: {json.dumps(results[name])}", flush=True)
                continue
            if not wait:
                raise FileNotFoundError(f"No completed download manifest for {name}")
            current = signature(monitored)
            previous, last_change = recent.get(name, (None, 0))
            if previous != current:
                recent[name] = current, time.monotonic()
            elif time.monotonic() - last_change > 420:
                raise TimeoutError(f"{name} has stopped writing for 7 minutes; inspect download logs")
        if len(results) < len(tasks):
            time.sleep(20)
    print("Both datasets downloaded and verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    parser.add_argument("--wait", action="store_true", help="wait for both download manifests")
    args = parser.parse_args()
    verify_datasets(args.data_root, args.wait)
