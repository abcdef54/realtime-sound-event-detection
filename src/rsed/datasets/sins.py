"""SINS Node 1 (Dekkers et al. 2017, https://zenodo.org/records/2546677): one week of continuous audio in a
home, first microphone channel, 16 kHz FLAC, one file per minute: <root>/Node1/audio/Node1_<YYYYMMDD>_<HHMMSS>_<ms>_audio.flac
(downloaded by scripts/anomaly_datasets/download.py).

Because the audio is 16 kHz, it only holds content up to 8 kHz: use it in band-limited (8 kHz) conditions only.

SPLIT_DAYS is shared by every branch of the project: the labelled-hazard branch (A) chooses thresholds on the
`tune` days and reports on the `test` days; the unlabelled-anomaly branch (B) must train only on `tune` days,
so that fused A+B results on `test` days stay clean.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SAMPLE_RATE = 16000
FILE_SECONDS = 60.0
SPLIT_DAYS = {"tune": ("20170130", "20170131", "20170201"), "test": ("20170202", "20170203", "20170204", "20170205")}
_NAME = re.compile(r"Node1_(\d{8})_(\d{6})_\d+_audio\.flac$")


@dataclass(frozen=True)
class SinsFile:
    path: Path
    day: str
    time: str  # HHMMSS

    @property
    def key(self) -> str:
        return f"sins/{self.day}_{self.time}"


def list_files(root: str | Path = "data/sins", split: str | None = None, stride: int = 1,
               first_hours: float | None = None) -> list[SinsFile]:
    """Minute files in time order, optionally only the days of `split`, the first `first_hours` hours of them
    (contiguous, as after installing a device) and every `stride`-th file."""
    audio = Path(root) / "Node1" / "audio"
    if not audio.is_dir():
        raise FileNotFoundError(f"{audio} not found - run scripts/anomaly_datasets/download.py sins")
    days = None if split is None else set(SPLIT_DAYS[split])
    files = []
    for p in sorted(audio.glob("Node1_*_audio.flac")):
        m = _NAME.search(p.name)
        if m and (days is None or m.group(1) in days):
            files.append(SinsFile(p, m.group(1), m.group(2)))
    if first_hours is not None:
        files = files[:int(round(first_hours * 3600 / FILE_SECONDS))]
    return files[::stride]
