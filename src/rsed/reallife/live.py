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


def _capture(store, model, mic, stop, discard, update, interrupted, live, *, adapter=None, source="pc"):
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
                    windows = (live.preview(pcm) if adapter else updates(live.push(Audio(pcm, SR))))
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
        if adapter:
            from ..adapters.external import output_path
            from .run import run_external
            path = output_path(staging, slug, adapter.doc, source)
            # Finalize using the same resampling, tail policy and scores as a file run.
            run_external(staging, slug, adapter, out=path)
            transfers = [(path, output_path(store, slug, adapter.doc, source))]
        else:
            live.finish()
            live.save_cache(staging, slug, model)
            run(staging, slug, model, extract=False)
            transfers = [(staging.features_file(slug, model), store.features_file(slug, model)),
                         (staging.model_file(slug, model), store.model_file(slug, model))]
        if store.project:
            for file, target in transfers:
                target.parent.mkdir(parents=True, exist_ok=True)
                file.rename(target)
        folder.rename(store.path(slug))
    return slug


class WaveformPreview:
    """Send only complete live windows. Keep overlap between input chunks."""

    def __init__(self, adapter):
        import soxr
        self.adapter = adapter
        self.rate = adapter.info.audio.sample_rate
        self.resampler = soxr.ResampleStream(SR, self.rate, 1, dtype="float32") if SR != self.rate else None
        self.buffer = np.empty(0, np.int16)
        self.samples = self.offset = 0
        self.active = set()
        adapter.times, adapter.errors = [], 0

    def preview(self, pcm):
        from ..audio import to_int16
        self.samples += len(pcm)
        if self.resampler:
            pcm = to_int16(self.resampler.resample_chunk(pcm.astype(np.float32) / 32768))
        self.buffer = np.concatenate((self.buffer, pcm))
        plan = self.adapter.info.windowing
        profile = next(iter(self.adapter.info.profiles), "")
        rows = []
        start = 0
        while start + plan.window_frames <= len(self.buffer):
            piece = self.buffer[start:start + plan.window_frames]
            result = self.adapter.predict(Audio(piece, self.rate))
            labels = tuple(e.label for e in result.events)
            onset = {profile} if set(labels) - self.active else set()
            self.active = set(labels)
            end = (self.offset + start + plan.window_frames) / self.rate
            rows.append(Window(end, {profile: labels}, onset))
            start += plan.hop_frames
        self.offset += start
        self.buffer = self.buffer[start:]
        return rows


def record_waveform(store, model, mic, stop, discard, update, interrupted, *, board=None):
    from ..adapters.external import load_external
    from ..adapters.waveform_board import BoardWaveform
    with closing(BoardWaveform(model, board) if board is not None else load_external(model)) as adapter:
        if stop.is_set():
            return None
        return _capture(store, model, mic, stop, discard, update, interrupted, WaveformPreview(adapter),
                        adapter=adapter, source="board" if board is not None else "pc")
