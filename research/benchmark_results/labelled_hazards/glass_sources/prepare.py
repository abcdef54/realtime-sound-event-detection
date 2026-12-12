"""Extract glass candidates from the complete pinned Zenodo releases."""
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import soundfile as sf

from rsed.datasets.zipvolumes import SplitZip, VolumeReader

ROOT = Path("data/glass_sources")
OUT = Path("data/glass_review")
KAGGLE = "FSDKaggle2019"


def verify(root):
    for record in ("15346092", "3612637"):
        for item in json.loads((root / f"{record}.json").read_text())["files"]:
            path = root / item["key"]
            digest = hashlib.md5()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(4 << 20), b""):
                    digest.update(chunk)
            if path.stat().st_size != item["size"] or "md5:" + digest.hexdigest() != item["checksum"]:
                raise ValueError(f"Invalid download {path}")
            print("Verified", path, flush=True)


def table(archive, name):
    member, = [m for m in archive.namelist() if Path(m).name == name]
    return csv.DictReader(io.StringIO(archive.read(member).decode("utf-8-sig")))


def save(relative, raw, start=None, end=None):
    path = OUT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with sf.SoundFile(io.BytesIO(raw)) as audio:
        if start is None:
            path.write_bytes(raw)
        else:
            first = round(start * audio.samplerate)
            audio.seek(first)
            samples = audio.read(round(end * audio.samplerate) - first, dtype="float64")
            sf.write(path, samples, audio.samplerate, subtype=audio.subtype)
    info = sf.info(path)
    if not info.frames:
        raise ValueError(path)
    return relative, round(info.duration, 4)


def datased():
    path, = ROOT.glob("DataSED*.zip")
    with ZipFile(path) as archive:
        files = {Path(m).name: m for m in archive.namelist() if m.endswith(".wav")}
        for mode in ("Polyphonic", "Monophonic"):
            for row in table(archive, f"{mode}_sound_detection.csv"):
                name = row["sound_name"]
                if row["class_name"] != "Glass breaking":
                    continue
                # Only the disputed S-0026 is missing from the polyphonic sources.
                if mode == "Monophonic" and name != "S-0026.wav":
                    continue
                folder = "review" if mode == "Polyphonic" else "conflict"
                start, end = float(row["start_time"]), float(row["end_time"])
                relative = f"{folder}/datased/{name[:-4]}_{start:.2f}_{end:.2f}.wav"
                yield (*save(relative, archive.read(files[name]), start, end),
                       mode, name, start, end, row["class_name"], "15346092", "see record")


def kaggle(split, archive, metadata):
    files = {Path(m).name: m for m in archive.namelist() if m.endswith(".wav")}
    rows = list(table(metadata, f"{split}_post_competition.csv"))
    if set(files) != {r["fname"] for r in rows}:
        raise ValueError(f"Audio/metadata mismatch for {split}")
    folder = {"train_noisy": "review", "train_curated": "fsd50k_overlap", "test": "held_out"}[split]
    for row in rows:
        if "Shatter" not in row["labels"].split(","):
            continue
        name = row["fname"]
        relative = f"{folder}/{split}/{name}"
        yield (*save(relative, archive.read(files[name])), split, name, "", "",
               row["labels"], row.get("freesound_id") or row["flickr_video_URL"], row["license"])


def main():
    verify(ROOT)
    rows = list(datased())
    with ZipFile(ROOT / f"{KAGGLE}.meta.zip") as metadata:
        for split in ("train_curated", "test"):
            with ZipFile(ROOT / f"{KAGGLE}.audio_{split}.zip") as archive:
                rows.extend(kaggle(split, archive, metadata))
        volumes = [ROOT / f"{KAGGLE}.audio_train_noisy.{ext}"
                   for ext in ("z01", "z02", "z03", "z04", "z05", "z06", "zip")]
        with VolumeReader(volumes) as joined, SplitZip(joined) as archive:
            rows.extend(kaggle("train_noisy", archive, metadata))
    if len(rows) != 559 or len({r[0] for r in rows}) != len(rows):
        raise ValueError("Unexpected glass candidate count or duplicate filenames")
    with (OUT / "manifest.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow("path duration_s split recording start_s end_s labels source license".split())
        writer.writerows(rows)
    print("Verified", len(rows), "glass candidate files")


if __name__ == "__main__":
    main()
