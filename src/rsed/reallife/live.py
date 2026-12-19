"""Live detection on the PC or the ESP32, with the same windows, calibration and results as a file run."""
from __future__ import annotations

from contextlib import closing, contextmanager, nullcontext, suppress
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
from ..runtime.board import DetectBoard
from . import microphone
from .board import LiveBoard, WrongFirmware, board_model
from .run import run, run_external


@dataclass(frozen=True)
class Window:
    end: float
    fired: dict[str, tuple[str, ...]]
    onsets: set[str]


class NewSounds:
    """Sounds that start, for one profile. An onset only marks the first sound of an episode, so a window that breaks
    while a dog barks has none. A pause under `REPEAT` seconds continues the same sound."""
    REPEAT = 10.0

    def __init__(self):
        self.heard = {}

    def __call__(self, window: Window, profile: str) -> tuple[str, ...]:
        sounds = window.fired.get(profile, next(iter(window.fired.values()), ()))
        new = tuple(s for s in sounds if window.end - self.heard.get(s, -self.REPEAT) >= self.REPEAT)
        self.heard.update(dict.fromkeys(sounds, window.end))
        return new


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


class BuiltinLive:
    """A built-in detector. The PC always listens too, so that a board result can be compared with it."""

    def __init__(self, stream, model: str, board: DetectBoard | None = None):
        self.stream, self.model = stream, model
        self.remote = LiveBoard(stream.adapter.detector, board) if board is not None else None

    @property
    def samples(self) -> int:
        return self.stream.samples

    def push(self, pcm) -> list[Window]:
        rows = updates(self.stream.push(Audio(pcm, SR)))
        if self.remote is None:
            return rows
        det = self.remote.det
        done = len(self.remote.windows)
        with board_input():
            new = self.remote.push(pcm)
        return [Window(det.spec.window_seconds + i * det.spec.hop_seconds,
                       {site: tuple(k for k, on in zip(det.keys, w.fired[s]) if on) for s, site in enumerate(det.spec.sites)},
                       {site for s, site in enumerate(det.spec.sites) if w.onset[s]})
                for i, w in enumerate(new, done)]

    def save(self, staging: RecordingStore, store: RecordingStore, slug: str, *, on_board: bool) -> list[tuple[Path, Path]]:
        self.stream.finish()
        self.stream.save_cache(staging, slug, self.model)
        run(staging, slug, self.model, extract=False)
        models = [self.model]
        if self.remote is not None and on_board:
            with suppress(OSError):  # A board lost at the very end must not cost the recording.
                self.remote.finish()
                self.remote.save(staging, slug, self.model)
                models.append(board_model(self.model))
        return [(staging.features_file(slug, self.model), store.features_file(slug, self.model)),
                *((staging.model_file(slug, m), store.model_file(slug, m)) for m in models)]


@contextmanager
def board_input():
    """A lost USB connection stops the microphone. The audio so far stays usable."""
    try:
        yield
    except OSError as exc:
        raise BoardStopped("ESP32 stopped responding. Check the USB cable.") from exc


class BoardStopped(microphone.InputStopped):
    """The audio has no complete result from the board."""


def record(store: RecordingStore, model: str, mic: microphone.Microphone, stop: Event, discard: Event,
           update: Callable[[float, int, list[Window]], None], interrupted: Callable[[str], None],
           *, board: DetectBoard | None = None) -> str | None:
    """Open the mic only after model loading. Publish audio and results together on stop."""
    with closing(load_builtin(model)) as adapter, closing(adapter.open_stream(retain_features=True)) as stream:
        live = BuiltinLive(stream, model, board)
        adapter.warm_up()
        if stop.is_set():
            return None
        return _capture(store, mic, stop, discard, update, interrupted, live)


def _capture(store, mic, stop, discard, update, interrupted, live):
    store.root.mkdir(parents=True, exist_ok=True)
    slug = datetime.now().strftime("mic_%Y%m%d_%H%M%S_%f")
    on_board = True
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
                    windows = live.push(pcm)
                    update(live.samples / SR, int(np.abs(pcm.astype(np.int32)).max()), windows)
        except microphone.InputStopped as exc:
            on_board = not isinstance(exc, BoardStopped)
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
        transfers = live.save(staging, store, slug, on_board=on_board)
        if store.project:
            for file, target in transfers:
                target.parent.mkdir(parents=True, exist_ok=True)
                file.rename(target)
        folder.rename(store.path(slug))
    return slug


class WaveformLive:
    """Send only complete live windows. Keep overlap between input chunks."""

    def __init__(self, adapter, model: str, *, on_board: bool):
        import soxr
        self.adapter, self.model, self.on_board = adapter, model, on_board
        self.rate = adapter.info.audio.sample_rate
        self.resampler = soxr.ResampleStream(SR, self.rate, 1, dtype="float32") if SR != self.rate else None
        self.buffer = np.empty(0, np.int16)
        self.samples = self.offset = 0
        self.active = set()
        adapter.times, adapter.errors = [], 0

    def push(self, pcm):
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
            with board_input() if self.on_board else nullcontext():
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

    def save(self, staging, store, slug, *, on_board):
        """Run the recording again with the resampling, tail policy and scores of a file run."""
        from ..adapters.external import load_external, output_path

        def finalize(adapter, source):
            path = output_path(staging, slug, adapter.doc, source)
            run_external(staging, slug, adapter, out=path)
            return [(path, output_path(store, slug, adapter.doc, source))]

        if not self.on_board:
            return finalize(self.adapter, "pc")
        if on_board:
            with suppress(OSError):
                return finalize(self.adapter, "board")
        with closing(load_external(self.model)) as adapter:
            return finalize(adapter, "pc")


def record_waveform(store, model, mic, stop, discard, update, interrupted, *, board=None):
    from ..adapters.external import load_external
    from ..adapters.waveform_board import BoardWaveform
    with closing(BoardWaveform(model, board) if board is not None else load_external(model)) as adapter:
        if stop.is_set():
            return None
        return _capture(store, mic, stop, discard, update, interrupted,
                        WaveformLive(adapter, model, on_board=board is not None))
