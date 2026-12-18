"""Streaming PC detection with the same windows, calibration and cache as a file run."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from typing import Callable

import numpy as np
import soundfile as sf

from ..adapters import load_builtin
from ..adapters.builtin import DecisionWindow
from ..sdk import Audio, Prediction
from ..recordings import SR, RecordingStore, write_json
from . import microphone
from .run import run


@dataclass(frozen=True)
class Window:
    end: float
    fired: dict[str, tuple[str, ...]]
    onsets: set[str]


def updates(result: Prediction) -> list[Window]:
    """Collate per-profile SDK windows into simultaneous microphone display rows."""
    rows = {}
    for item in result.windows:
        if isinstance(item, DecisionWindow):
            row = rows.setdefault(item.end_s, Window(item.end_s, {}, set()))
            row.fired[item.profile] = item.fired
            if item.onset:
                row.onsets.add(item.profile)
    return list(rows.values())


def record(store: RecordingStore, model: str, mic: microphone.Microphone, stop: Event, discard: Event,
           update: Callable[[float, int, list[Window]], None], interrupted: Callable[[str], None]) -> str | None:
    """Open the mic only after model loading. Publish audio and results together on stop."""
    with closing(load_builtin(model)) as adapter, closing(adapter.open_stream(retain_features=True)) as live:
        adapter.warm_up()
        if stop.is_set():
            return None
        return _capture(store, model, mic, stop, discard, update, interrupted, live)


def _capture(store, model, mic, stop, discard, update, interrupted, live):
    store.root.mkdir(parents=True, exist_ok=True)
    slug = datetime.now().strftime("mic_%Y%m%d_%H%M%S_%f")
    with TemporaryDirectory(dir=store.root) as tmp:
        staging = RecordingStore(store.name, Path(tmp), store.labels)
        folder = staging.path(slug)
        folder.mkdir()
        wav = folder / "microphone.wav"
        try:
            with (sf.SoundFile(wav, "w", SR, 1, subtype="PCM_16") as audio,
                  closing(microphone.blocks(mic, stop)) as stream):
                for pcm in stream:
                    audio.write(pcm)
                    windows = updates(live.push(Audio(pcm, SR)))
                    update(live.samples / SR, int(np.abs(pcm.astype(np.int32)).max()), windows)
        except microphone.InputStopped as exc:
            if not live.samples:
                raise
            interrupted(str(exc))
            stop.wait()  # Let the user save the captured part or discard it.
        if discard.is_set() or not live.samples:
            return None
        parts = 1 + live.samples // (60 * SR)
        staging.prepare(wav, parts=parts, slug=slug, title=f"Microphone · {mic.name}")
        meta = staging.meta(slug)
        meta["source_file"] = str(store.path(slug) / wav.name)
        write_json(folder / "meta.json", meta)
        live.finish()
        live.save_cache(staging, slug, model)
        # Replay the small cached features to save the full trace without extracting audio twice.
        run(staging, slug, model, extract=False)
        if store.project:
            for file, target in ((staging.features_file(slug, model), store.features_file(slug, model)),
                                 (staging.model_file(slug, model), store.model_file(slug, model))):
                target.parent.mkdir(parents=True, exist_ok=True)
                file.rename(target)
        folder.rename(store.path(slug))
    return slug
