"""Download FSD50K and the mono SINS Node 1 audio for anomaly benchmarks."""

import argparse
import fcntl
import hashlib
import io
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from zipfile import BadZipFile, ZipFile

import soundfile as sf

from range_download import fetch_ranges, request_range


SINS_RECORD = 2546677
FSD_RECORD = 4060432
SINS_HASHES = (
    "6437b32bf46e9d553b741b8edbe1c6d3", "99b96246195541de2783243cd4a63112",
    "cca25434e84532776c131bd31d6eab2c", "e81cbd892463fee6758e9699cb154281",
    "2d44f95a9acdb5609cca25aa7431a5fc", "4997ba15acec605652ecd5e671269d72",
    "896ab69be83297b947aea3339503e6a4",
)
SINS_WAV_COUNTS = (1381, 1385, 1377, 1386, 1389, 1382, 636)
FSD_HASHES = {
    "FSD50K.ground_truth.zip": "ca27382c195e37d2269c4c866dd73485",
    "FSD50K.metadata.zip": "b9ea0c829a411c1d42adb9da539ed237",
    "FSD50K.doc.zip": "3516162b82dc2945d3e7feba0904e800",
    "FSD50K.dev_audio.z01": "faa7cf4cc076fc34a44a479a5ed862a3",
    "FSD50K.dev_audio.z02": "8f9b66153e68571164fb1315d00bc7bc",
    "FSD50K.dev_audio.z03": "1196ef47d267a993d30fa98af54b7159",
    "FSD50K.dev_audio.z04": "d088ac4e11ba53daf9f7574c11cccac9",
    "FSD50K.dev_audio.z05": "81356521aa159accd3c35de22da28c7f",
    "FSD50K.dev_audio.zip": "c480d119b8f7a7e32fdb58f3ea4d6c5a",
    "FSD50K.eval_audio.z01": "3090670eaeecc013ca1ff84fe4442aeb",
    "FSD50K.eval_audio.zip": "6fa47636c3a3ad5c7dfeba99f2637982",
}

def md5(path):
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def urls(record, name):
    return (
        f"https://zenodo.org/records/{record}/files/{name}?download=1",
        f"https://zenodo.org/api/records/{record}/files/{name}/content",
        f"https://zenodo.org/record/{record}/files/{name}",
    )


def fetch(destination, sources, checksum=None, ranged=False):
    if destination.is_file():
        if checksum and md5(destination) != checksum:
            raise ValueError(f"Existing file has a different checksum: {destination}")
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".partial")
    if ranged:
        state_path = fetch_ranges(partial, sources, workers=16)
        if md5(partial) != checksum:
            raise ValueError(f"Checksum mismatch for {partial}")
        partial.replace(destination)
        state_path.unlink()
        print(f"Downloaded and checked {destination.name} ({destination.stat().st_size:,} bytes)", flush=True)
        return destination
    for url in sources:
        if checksum and partial.is_file() and md5(partial) == checksum:
            partial.replace(destination)
            return destination
        print(f"Downloading {destination.name}", flush=True)
        command = [
            "curl", "--location", "--fail", "--silent", "--show-error",
            "--connect-timeout", "20", "--speed-time", "60", "--speed-limit", "65536",
            "--retry", "3", "--retry-delay", "5", "--continue-at", "-",
            "--output", str(partial), url,
        ]
        if subprocess.run(command).returncode == 0:
            if checksum and md5(partial) != checksum:
                raise ValueError(f"Checksum mismatch for {partial}")
            partial.replace(destination)
            print(f"Downloaded and checked {destination.name} ({destination.stat().st_size:,} bytes)", flush=True)
            return destination
    raise RuntimeError(f"Download failed for {destination.name}; partial download is available for resume")


def write_json(path, value):
    partial = path.with_suffix(f".json.{os.getpid()}.partial")
    partial.write_text(json.dumps(value, indent=2) + "\n")
    partial.replace(path)


def save_mono(archive, member, audio_dir):
    with sf.SoundFile(io.BytesIO(archive.read(member))) as waveform:
        if (waveform.samplerate, waveform.channels, waveform.subtype) != (16000, 4, "PCM_16"):
            raise ValueError(f"Expected 16 kHz four-channel PCM16 in {member}")
        mono = waveform.read(dtype="int16", always_2d=True)[:, 0]

    out = audio_dir / Path(member).with_suffix(".flac").name
    transient = out.with_name(f"{out.name}.partial")
    sf.write(transient, mono, 16000, format="FLAC", subtype="PCM_16")
    with sf.SoundFile(transient) as decoded:
        if decoded.channels != 1 or decoded.frames != len(mono):
            raise ValueError(f"Unexpected output layout for {out}")
    transient.replace(out)
    return {"file": out.name, "source": member, "frames": len(mono), "sample_rate": 16000}


class RemoteZipFooter(io.BytesIO):
    def __init__(self, tail, total_size):
        super().__init__(tail)
        self.offset = total_size - len(tail)

    def seek(self, pos, whence=os.SEEK_SET):
        if whence == os.SEEK_SET:
            pos -= self.offset
        try:
            return super().seek(pos, whence) + self.offset
        except ValueError as error:
            raise BadZipFile("The remote ZIP directory is larger than the downloaded footer") from error

    def tell(self):
        return super().tell() + self.offset


def read_sins_zip_footer(name):
    for endpoint in urls(SINS_RECORD, name) * 2:
        try:
            response, total_size = request_range(endpoint, 0, 1)
            response.close()
            for size in (512 * 1024, 2 * 1024 * 1024):
                start = max(0, total_size - size)
                response, expected_size = request_range(endpoint, start, total_size)
                with response:
                    tail = response.read()
                if expected_size != total_size or len(tail) != total_size - start:
                    raise EOFError(f"Truncated footer for {name}")
                try:
                    with ZipFile(RemoteZipFooter(tail, total_size)) as archive:
                        return (total_size, start, tail, archive.infolist())
                except BadZipFile:
                    continue
        except (OSError, EOFError, HTTPException, ValueError) as error:
            print(f"{name} directory retry: {error}", flush=True)
    raise RuntimeError(f"Could not check ZIP directory for {name}")


def sins_mixed_part(base, number, download_dir):
    name = f"Node1_audio_{number:02d}.zip"
    total_size, footer_start, footer, items = read_sins_zip_footer(name)
    waves = sorted((entry for entry in items if entry.filename.lower().endswith(".wav")), key=lambda item: item.header_offset)
    if len(waves) != SINS_WAV_COUNTS[number - 1] or any(entry._end_offset is None for entry in waves):
        raise BadZipFile(f"Could not locate WAV entries in {name}")
    regions = []
    for wave in waves:
        start, stop = wave.header_offset, min(wave._end_offset, footer_start)
        if start >= stop:
            continue
        if regions and start == regions[-1][1]:
            regions[-1] = regions[-1][0], stop
        else:
            regions.append((start, stop))

    download_dir.mkdir(parents=True, exist_ok=True)
    workspace = download_dir / (name + ".wav-only.partial")
    with workspace.open("r+b" if workspace.exists() else "w+b") as local:
        local.truncate(total_size)
        local.seek(footer_start)
        local.write(footer)
    checkpoint_file = fetch_ranges(workspace, urls(SINS_RECORD, name), workers=16, total=total_size, regions=regions)
    with ZipFile(workspace) as archive:
        clips = [save_mono(archive, entry.filename, base / "audio") for entry in waves]
    saved = {
        "archive": name, "md5": SINS_HASHES[number - 1], "channel_index": 0, "clips": clips,
        "archive_verified_locally": False, "all_wav_crcs_verified": True,
    }
    write_json(base / f"part_{number:02d}.json", saved)
    workspace.unlink()
    checkpoint_file.unlink()
    print(f"SINS archive {number:02d} processed: {len(clips)} WAV entries verified individually", flush=True)
    return saved


def sins(data):
    base = data / "sins" / "Node1"
    audio_dir = base / "audio"
    downloads = base / "downloads"
    audio_dir.mkdir(parents=True, exist_ok=True)
    fetch(base / "license.pdf", urls(SINS_RECORD, "license.pdf"), "d58ac3c2cd4994162f79811659862aff")
    fetch(base / "labels.csv", (
        "https://raw.githubusercontent.com/KULeuvenADVISE/SINS_database/master/annotation/labels.csv",
    ))

    parts = []
    for number, count in enumerate(SINS_WAV_COUNTS, 1):
        name = f"Node1_audio_{number:02d}.zip"
        checkpoint = base / f"part_{number:02d}.json"
        checksum = SINS_HASHES[number - 1]
        if checkpoint.is_file():
            saved = json.loads(checkpoint.read_text())
            clips = saved["clips"]
            if saved["md5"] == checksum and len(clips) == count and all(
                (audio_dir / clip["file"]).is_file() for clip in clips
            ):
                parts.append(saved)
                continue
        if number == 7:
            parts.append(sins_mixed_part(base, number, downloads))
            continue
        bundle = fetch(downloads / name, urls(SINS_RECORD, name), checksum, ranged=True)
        with ZipFile(bundle) as archive:
            waves = sorted(member for member in archive.namelist() if member.lower().endswith(".wav"))
            if len(waves) != count:
                raise ValueError(f"{bundle} has {len(waves)} WAV files, expected {count}")
            clips = [save_mono(archive, member, audio_dir) for member in waves]
        saved = {"archive": name, "md5": checksum, "channel_index": 0, "clips": clips}
        write_json(checkpoint, saved)
        parts.append(saved)
        bundle.unlink()
        print(f"SINS {number}/{len(SINS_WAV_COUNTS)} processed: {len(clips)} audio chunks", flush=True)

    clips = [clip for part in parts for clip in part["clips"]]
    if len({clip["file"] for clip in clips}) != sum(SINS_WAV_COUNTS):
        raise ValueError("SINS output has missing or duplicate filenames")
    hours = sum(clip["frames"] / clip["sample_rate"] for clip in clips) / 3600
    write_json(base / "manifest.json", {
        "zenodo_record": SINS_RECORD, "node": 1, "channel_index": 0,
        "files": len(clips), "duration_hours": hours, "parts": [part["archive"] for part in parts],
    })
    print(f"SINS completed: {len(clips)} mono files, {hours:.3f} recorded hours", flush=True)


def fsd(data):
    base = data / "fsd50k"
    for name, checksum in FSD_HASHES.items():
        bundle = fetch(base / "downloads" / name, urls(FSD_RECORD, name), checksum, ranged="_audio." in name)
        if name in ("FSD50K.ground_truth.zip", "FSD50K.metadata.zip", "FSD50K.doc.zip"):
            with ZipFile(bundle) as archive:
                for member in archive.infolist():
                    dest = (base / member.filename).resolve()
                    if not dest.is_relative_to(base.resolve()):
                        raise ValueError(f"Invalid member: {member.filename}")
                archive.extractall(base)
    write_json(base / "download_manifest.json", {"zenodo_record": FSD_RECORD, "archives_md5": FSD_HASHES})
    print("FSD50K completed: 11 official archive files, release documentation and labels extracted", flush=True)


def download_locked(job, data):
    data.mkdir(parents=True, exist_ok=True)
    with (data / f".{job.__name__}.download.lock").open("a") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f"A {job.__name__} download is already running in {data}") from error
        job(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=("sins", "fsd50k", "all"), nargs="?", default="all")
    parser.add_argument("--data-root", type=Path, default=Path("data"))
    args = parser.parse_args()
    selected = {"sins": sins, "fsd50k": fsd}
    jobs = selected.values() if args.dataset == "all" else [selected[args.dataset]]
    with ThreadPoolExecutor(max_workers=len(jobs)) as executor:
        futures = [executor.submit(download_locked, job, args.data_root) for job in jobs]
        for future in futures:
            future.result()


if __name__ == "__main__":
    main()
