"""Import audio and video into a recording workspace."""
from __future__ import annotations

from pathlib import Path, PureWindowsPath
from tempfile import TemporaryDirectory

from ..reallife.video import FFmpeg, MediaTracks
from ..samples import SAMPLES
from .store import RecordingStore, slug_of, write_json


CONTAINERS = {".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".flv", ".wmv", ".mpg",
              ".mpeg", ".ts", ".mts", ".m2ts", ".3gp", ".ogv", ".m4a", ".aac", ".wma"}


def import_media(store: RecordingStore, path: Path, *, ffmpeg=FFmpeg, keep_video: bool = False,
                 tracks: MediaTracks | None = None, unique: bool = False, parts: int | None = None) -> str:
    path = path.expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Audio file not found: {path}")
    slug = slug_of(path)
    if unique and (not slug or slug == "all" or PureWindowsPath(slug).is_reserved()):
        slug = "clip_" + slug
    if not slug or slug == "all":
        raise ValueError("Choose a filename with a unique recording ID other than 'all'.")
    sample = path in SAMPLES.values()
    base, index = slug, 1
    while (store.path(slug).exists() or (store.labels / f"{slug}.json").exists()
           or (store.root / ".removed" / slug).exists()):
        if sample and (store.path(slug) / "pcm.npy").is_file() and (store.path(slug) / "meta.json").is_file():
            meta = store.meta(slug)
            if meta.get("sample") == path.stem or Path(meta.get("source_file") or "").resolve() == path.resolve():
                return slug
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
            ff = ffmpeg()
            ff.extract(path, audio, preview, tracks or ff.tracks(path))
        if parts is None:
            parts = 1 + int(sf.info(audio).duration // 60)
        staging.prepare(audio, parts=parts, slug=slug, title=path.stem if index == 1 else f"{path.stem} ({index})")
        if sample:
            write_json(staging.path(slug) / "meta.json", dict(staging.meta(slug), sample=path.stem))
        if media:
            meta = staging.meta(slug)
            meta["source_file"] = str(path.resolve())
            if preview is not None:
                preview.rename(staging.path(slug) / preview.name)
                meta["video"] = {"file": preview.name, "source": meta["source_file"], "start_in_source_s": 0}
            write_json(staging.path(slug) / "meta.json", meta)
        staging.path(slug).rename(store.path(slug))
    return slug
