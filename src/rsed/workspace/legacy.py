"""Copy explicitly selected libraries. Never modify the original recordings."""
import json
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory

from ..recordings import RecordingStore, SLUG


def import_library(project, source: Path, labels: Path | None = None) -> int:
    if not source.is_dir() or (labels is not None and not labels.is_dir()):
        raise ValueError("Choose existing recording and label directories.")
    store = RecordingStore.from_project(project)
    count = 0
    for meta in sorted(source.glob("*/meta.json")):
        folder, slug = meta.parent, meta.parent.name
        if not SLUG.fullmatch(slug) or folder.is_symlink() or meta.is_symlink():
            continue
        if not (folder / "pcm.npy").is_file() or (folder / "pcm.npy").is_symlink():
            continue
        if any((project.path / d / slug).exists() for d in ("recordings", "predictions", "cache")) or (
                store.labels / (slug + ".json")).exists():
            continue
        if json.loads(meta.read_text(encoding="utf-8")).get("slug") != slug:
            raise ValueError(f"Recording ID does not match {folder}")
        with TemporaryDirectory(dir=project.path) as tmp:
            staging = Path(tmp)
            for name in ("recordings", "predictions", "cache"):
                (staging / name).mkdir()
            for path in folder.iterdir():
                if path.is_symlink():
                    continue
                if path.name == "predictions" and path.is_dir():
                    for run in path.glob("*.json"):
                        if run.is_file() and not run.is_symlink():
                            copy2(run, staging / "predictions" / run.name)
                elif path.is_file():
                    if path.match("model_*.json"):
                        group = "predictions"
                    elif path.match("features_*.npz"):
                        group = "cache"
                    elif path.name in ("meta.json", "pcm.npy", "video.mp4", "microphone.wav") or path.match("part_*"):
                        group = "recordings"
                    else:
                        continue
                    copy2(path, staging / group / path.name)
            label = labels / (slug + ".json") if labels else None
            if label and label.is_file() and not label.is_symlink():
                doc = json.loads(label.read_text(encoding="utf-8"))
                if not isinstance(doc, dict) or doc.get("slug", slug) != slug:
                    raise ValueError(f"Invalid annotations for {slug}")
                copy2(label, store.labels / label.name)
            for name in ("predictions", "cache", "recordings"):
                (staging / name).rename(project.path / name / slug)
            count += 1
    return count
