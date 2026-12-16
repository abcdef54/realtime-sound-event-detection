"""Local data for the terminal UI. No Textual imports or device access at import time."""
from __future__ import annotations

import json
import sys
from contextlib import closing
from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

from ..detector import Detector, bundle_path
from ..reallife import run
from ..reallife.board import check_board, run_board
from ..reallife.run import features
from ..reallife.video import FFmpeg, MediaTracks
from ..recordings.store import RecordingStore, slug_of, write_json
from ..runtime.board import DetectBoard

REPORTS = Path("research/benchmark_results")
SAMPLE = Path("research/model_timeline/web-reports/2026-11-30/audio/01-home-hit-glass_break.mp3")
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


CONTAINERS = {".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".flv", ".wmv", ".mpg",
              ".mpeg", ".ts", ".mts", ".m2ts", ".3gp", ".ogv", ".m4a", ".aac", ".wma"}


def import_audio(store: RecordingStore, path: Path, *, keep_video: bool = False,
                 tracks: MediaTracks | None = None, unique: bool = False) -> str:
    path = path.expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")
    slug = slug_of(path)
    if unique and (not slug or slug == "all" or PureWindowsPath(slug).is_reserved()):
        slug = "clip_" + slug
    if not slug or slug == "all":
        raise ValueError("Choose a filename with a unique recording ID other than 'all'.")
    if (path == SAMPLE and (store.path(slug) / "pcm.npy").is_file()
            and store.meta(slug).get("source_file") == str(path)):
        return slug
    base, index = slug, 1
    while (store.path(slug).exists() or (store.labels / f"{slug}.json").exists()
           or (store.root / ".removed" / slug).exists()):
        if not unique:
            raise ValueError(f"Recording ID {slug} already exists. Select it or rename the input file.")
        index += 1
        suffix = f"_{index}"
        slug = base[:80 - len(suffix)] + suffix
    # A failed decode must leave the ID available for a retry.
    import soundfile as sf
    store.root.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=store.root) as tmp:
        staging = RecordingStore(store.name, Path(tmp), store.labels)
        media = path.suffix.lower() in CONTAINERS
        audio = Path(tmp) / "track.wav" if media else path
        preview = Path(tmp) / "video.mp4" if media and keep_video else None
        if media:
            ff = FFmpeg()
            ff.extract(path, audio, preview, tracks or ff.tracks(path))
        parts = 1 + int(sf.info(audio).duration // 60)
        staging.prepare(audio, parts=parts, slug=slug, title=path.stem if index == 1 else f"{path.stem} ({index})")
        if media:
            meta = staging.meta(slug)
            meta["source_file"] = str(path.resolve())
            if preview is not None:
                preview.rename(staging.path(slug) / preview.name)
                meta["video"] = {"file": preview.name, "source": meta["source_file"], "start_in_source_s": 0}
            write_json(staging.path(slug) / "meta.json", meta)
        staging.path(slug).rename(store.path(slug))
    return slug


def detect(store: RecordingStore, slug: str, model: str, progress=None) -> dict:
    return run(store, slug, Detector.load(bundle_path(model)), model, progress=progress)


def probe(port: str) -> dict:
    with closing(DetectBoard(port, timeout=3)) as board:
        return board.info()


def replay(store: RecordingStore, slug: str, model: str, port: str, progress=None) -> tuple[dict, dict]:
    detector = Detector.load(bundle_path(model))
    try:
        features(store, slug, detector, model, extract=False)
    except FileNotFoundError as exc:
        raise ValueError("Run this recording on the PC with the selected detector first.") from exc
    with closing(DetectBoard(port)) as board:
        try:
            info = check_board(board, detector)
        except RuntimeError as exc:
            raise ValueError(f"Check the board firmware. It must match {detector.spec.name}.") from exc
        doc = run_board(store, slug, detector, model, board, progress=progress)
        return info, doc
