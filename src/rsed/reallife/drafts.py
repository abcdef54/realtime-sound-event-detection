"""Microphone audio that has no place in the library yet. It survives a crash."""
from __future__ import annotations

import json
import struct
import time
from contextlib import closing, suppress
from pathlib import Path
from shutil import rmtree
from tempfile import mkdtemp
from typing import Callable

import soundfile as sf

from ..recordings import SR, RecordingStore, write_json

WAV, NOTE = "microphone.wav", "draft.json"
Transfers = list[tuple[Path, Path]]


class Draft:
    def __init__(self, target: RecordingStore, folder: Path):
        self.target, self.folder, self.slug = target, folder, folder.name
        self.staging = RecordingStore(target.name, folder.parent, target.labels)
        self.audio = None

    @classmethod
    def create(cls, target: RecordingStore, slug: str, title: str, model: str) -> Draft:
        target.root.mkdir(parents=True, exist_ok=True)
        draft = cls(target, Path(mkdtemp(prefix="unsaved-", dir=target.root)) / slug)
        draft.folder.mkdir()
        write_json(draft.folder / NOTE, {"title": title, "model": model})
        draft.audio = sf.SoundFile(draft.folder / WAV, "w", SR, 1, subtype="PCM_16")
        return draft

    def close(self) -> None:
        if self.audio is not None:
            self.audio.close()

    def drop(self) -> None:
        self.close()
        rmtree(self.folder.parent, ignore_errors=True)

    def touch(self) -> None:
        """Tell other windows of the app that this draft is still in use."""
        with suppress(OSError):
            (self.folder / WAV).touch()

    def publish(self, save: Callable[[RecordingStore, str], Transfers]) -> str:
        """Prepare the audio, let `save` add the results, then move everything into the library."""
        self.close()
        note = json.loads((self.folder / NOTE).read_text(encoding="utf-8"))
        wav = self.folder / WAV
        parts = 1 + sf.info(wav).frames // (60 * SR)
        self.staging.prepare(wav, parts=parts, slug=self.slug, title=note["title"])
        meta = self.staging.meta(self.slug)
        meta["source_file"] = str(self.target.path(self.slug) / WAV)
        write_json(self.folder / "meta.json", meta)
        transfers = save(self.staging, self.slug)
        (self.folder / NOTE).unlink()
        if self.target.project:
            for file, place in transfers:
                place.parent.mkdir(parents=True, exist_ok=True)
                file.rename(place)
        self.folder.rename(self.target.path(self.slug))
        self.drop()
        return self.slug


def unfinished(store: RecordingStore, *, idle_s: float = 60) -> list[Draft]:
    """Drafts of a session that ended without saving. A running session writes all the time."""
    found = []
    for wav in sorted(store.root.glob(f"*/*/{WAV}")):
        with suppress(OSError):
            if time.time() - wav.stat().st_mtime > idle_s and (wav.parent / NOTE).is_file() and wav.stat().st_size > 1000:
                found.append(Draft(store, wav.parent))
    return found


def seconds(draft: Draft) -> float:
    return (draft.folder / WAV).stat().st_size / (2 * SR)


def repair(draft: Draft) -> None:
    """Complete the WAV header, which still describes an empty file after a crash."""
    path = draft.folder / WAV
    size = path.stat().st_size
    with path.open("r+b") as f:
        start = f.read(4096).index(b"data") + 8
        length = (size - start) // 2 * 2
        f.truncate(start + length)
        f.seek(4)
        f.write(struct.pack("<I", start + length - 8))
        f.seek(start - 4)
        f.write(struct.pack("<I", length))


def pc_result(staging: RecordingStore, target: RecordingStore, slug: str, model: str) -> Transfers:
    """Run a prepared draft on the PC. Return where its result files belong."""
    from ..adapters.external import load_external, output_path
    from ..detector import bundle_names
    from .run import run, run_external
    if model in bundle_names():
        run(staging, slug, model, progress=lambda done, count: None)
        return [(staging.features_file(slug, model), target.features_file(slug, model)),
                (staging.model_file(slug, model), target.model_file(slug, model))]
    with closing(load_external(model)) as adapter:
        path = output_path(staging, slug, adapter.doc)
        run_external(staging, slug, adapter, out=path)
        return [(path, output_path(target, slug, adapter.doc))]


def recover(draft: Draft, model: str) -> str:
    """Save an unfinished recording with the detector that listened, or with `model` if that one is gone."""
    from ..packages import detector_names
    wanted = json.loads((draft.folder / NOTE).read_text(encoding="utf-8")).get("model")
    repair(draft)
    return draft.publish(lambda staging, slug: pc_result(staging, draft.target, slug,
                                                         wanted if wanted in detector_names() else model))
