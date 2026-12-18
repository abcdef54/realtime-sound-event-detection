"""Local data for the terminal UI. No Textual imports or device access at import time."""
from __future__ import annotations

import json
import sys
from pathlib import Path, PureWindowsPath

from ..detector import Detector, bundle_path
from ..reallife import run
from ..reallife.board import check_board, run_board
from ..reallife.run import features
from ..reallife.video import FFmpeg, MediaTracks
from ..recordings.store import RecordingStore
from ..recordings.media import CONTAINERS, import_media
from ..samples import SAMPLES
from .connection import connected, probe as probe

REPORTS = Path("benchmarks")
SAMPLE = SAMPLES["glass_break"]
PROFILES = {"home": "Quiet", "hospital": "Hospital"}


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def audio_path(value: str) -> Path:
    """Accept a path pasted from a file manager, including Windows paths under WSL."""
    value = value.strip()
    if len(value) > 1 and value[0] in ("'", '"') and value[-1] == value[0]:
        value = value[1:-1]
    win = PureWindowsPath(value)
    if sys.platform == "linux" and Path("/mnt").is_dir() and win.is_absolute() and len(win.drive) == 2:
        return Path("/mnt", win.drive[0].lower(), *win.parts[1:])
    return Path(value).expanduser()


def import_audio(store, path, **options):
    return import_media(store, path, ffmpeg=FFmpeg, **options)


def detect(store: RecordingStore, slug: str, model: str, progress=None) -> dict:
    return run(store, slug, model, progress=progress)


def replay(store: RecordingStore, slug: str, model: str, port: str, progress=None) -> tuple[dict, dict]:
    from ..detector import bundle_names
    if model not in bundle_names():
        from contextlib import closing
        from ..adapters.external import output_path
        from ..adapters.waveform_board import BoardWaveform
        from ..reallife.run import run_external
        with connected(port) as (device, board), closing(BoardWaveform(model, board)) as adapter:
            doc = run_external(store, slug, adapter, progress=progress,
                               out=output_path(store, slug, adapter.doc, "board"))
            return dict(adapter.identity, serial_port=device), doc
    detector = Detector.load(bundle_path(model))
    try:
        features(store, slug, detector, model, extract=False)
    except FileNotFoundError as exc:
        raise ValueError("Run this recording on the PC with the selected detector first.") from exc
    with connected(port) as (device, board):
        try:
            info = check_board(board, detector)
        except RuntimeError as exc:
            raise ValueError(f"Check the board firmware. It must match {detector.spec.name}.") from exc
        doc = run_board(store, slug, detector, model, board, progress=progress, info=info)
        return dict(info, serial_port=device), doc
