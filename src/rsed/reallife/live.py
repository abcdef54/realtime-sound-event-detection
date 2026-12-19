"""Live detection on the PC or the ESP32, with the same windows, calibration and results as a file run."""
from __future__ import annotations

from contextlib import closing, suppress
from dataclasses import dataclass, replace
from datetime import datetime
from threading import Event, Lock
from typing import Callable

import numpy as np
import soundfile as sf

from ..adapters import load_builtin
from ..adapters.builtin import DecisionWindow
from ..sdk import Audio, Prediction
from ..recordings import SR, RecordingStore
from ..runtime.board import DetectBoard
from . import microphone
from .board import LiveBoard, WrongFirmware as WrongFirmware, board_document, board_model, save_board
from .board_mic import BoardMicrophone, LiveBoardMic
from .drafts import Draft, Transfers, pc_result
from .monitor import AlertLog, Clips
from .run import run, run_external

RETRY_S = 5.0  # Before the microphone is opened again
LOST = "ESP32 stopped responding. Listening continues on the PC."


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

    def __init__(self, stream, model: str, board: DetectBoard | BoardMicrophone | None = None):
        self.stream, self.model = stream, model
        spec = stream.adapter.detector.spec
        self.window, self.hop = spec.window_seconds, spec.hop_seconds
        self.history = (stream.history - 1) * self.hop + self.window
        self.remote = (None if board is None else
                       (LiveBoardMic if isinstance(board, BoardMicrophone) else LiveBoard)(stream.adapter.detector, board))
        self.before = 0  # samples heard before the last reset
        self.lock = Lock()  # The interpreters are shared with clips that are being saved.
        self.notice = lambda message: None

    @property
    def elapsed(self) -> float:
        return (self.before + self.stream.samples) / SR

    @property
    def decided(self) -> float:
        """The end of the audio that has its decision. The board needs a moment with its own microphone."""
        done = self.remote.decided if isinstance(self.remote, LiveBoardMic) else self.stream.samples
        return (self.before + done) / SR

    @property
    def device(self) -> str:
        return "PC" if self.remote is None else "ESP32"

    def reset(self) -> None:
        self.before += self.stream.samples
        self.stream.reset()
        if self.remote is not None:
            self._board(self.remote.reset)

    def _board(self, work, *args):
        """Losing the board costs its result, not the audio."""
        try:
            return work(*args)
        except OSError:
            self.remote = None
            self.notice(LOST)
            return None

    def push(self, pcm) -> list[Window]:
        with self.lock:
            rows = updates(self.stream.push(Audio(pcm, SR))) if len(pcm) else []
        remote = self.remote
        new = self._board(remote.push, pcm) if remote is not None else None
        if new is not None:
            det, sites = remote.det, remote.det.spec.sites
            first = remote.dropped + len(remote.windows) - len(new)
            rows = [Window(self.window + i * self.hop,
                           {site: tuple(k for k, on in zip(det.keys, w.fired[s]) if on) for s, site in enumerate(sites)},
                           {site for s, site in enumerate(sites) if w.onset[s]}) for i, w in enumerate(new, first)]
            if not self.stream.retain_features:
                remote.forget(round((Clips.LONGEST + self.history) / self.hop) + 8)
        return [replace(row, end=row.end + self.before / SR) for row in rows]

    def save(self, staging: RecordingStore, store: RecordingStore, slug: str) -> Transfers:
        self.stream.finish()
        self.stream.save_cache(staging, slug, self.model)
        run(staging, slug, self.model, extract=False)
        models = [self.model]
        if self.remote is not None:
            with suppress(OSError):  # A board lost at the very end must not cost the recording.
                self.remote.finish()
                self.remote.save(staging, slug, self.model)
                models.append(board_model(self.model))
        return [(staging.features_file(slug, self.model), store.features_file(slug, self.model)),
                *((staging.model_file(slug, m), store.model_file(slug, m)) for m in models)]

    def board_windows(self, first: int, samples: int):
        """The decisions that the board made inside a clip, which starts at hop `first`."""
        if self.remote is None:
            return None
        start = first - self.remote.dropped
        count = round((samples / SR - self.window) / self.hop) + 1
        return (self.remote.windows[start:start + count], samples, self.remote.det, self.remote.info,
                self.remote.busy_s * 1000 * count / max(1, self.remote.dropped + len(self.remote.windows)))

    def save_clip(self, staging: RecordingStore, store: RecordingStore, slug: str, remote) -> Transfers:
        with self.lock:
            files = pc_result(staging, store, slug, self.model)
            if remote:
                windows, samples, det, info, busy_ms = remote
                save_board(staging, slug, det, self.model, *board_document(windows, samples, det, slug, info, busy_ms))
                name = board_model(self.model)
                files.append((staging.model_file(slug, name), store.model_file(slug, name)))
        return files


class WaveformLive:
    """A custom waveform model. Send only complete windows and keep the overlap between input chunks."""
    history = 0.0

    def __init__(self, adapter, model: str, *, on_board: bool):
        self.adapter, self.model, self.on_board = adapter, model, on_board
        self.rate = adapter.info.audio.sample_rate
        plan = adapter.info.windowing
        self.window, self.hop = plan.window_frames / self.rate, plan.hop_frames / self.rate
        self.before = self.samples = 0
        self.notice = lambda message: None
        self.reset()

    @property
    def elapsed(self) -> float:
        return (self.before + self.samples) / SR

    decided = elapsed

    @property
    def device(self) -> str:
        return "ESP32" if self.on_board else "PC"

    def reset(self) -> None:
        import soxr
        self.before += self.samples
        self.resampler = soxr.ResampleStream(SR, self.rate, 1, dtype="float32") if SR != self.rate else None
        self.buffer = np.empty(0, np.int16)
        self.samples = self.offset = 0
        self.active = set()
        self.adapter.times, self.adapter.errors = [], 0

    def _predict(self, audio):
        try:
            return self.adapter.predict(audio)
        except OSError:
            if not self.on_board:
                raise
            from ..adapters.external import load_external
            self.on_board = False
            self.adapter = load_external(self.model)
            self.notice(LOST)
            return self.adapter.predict(audio)

    def push(self, pcm) -> list[Window]:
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
            result = self._predict(Audio(piece, self.rate))
            labels = tuple(e.label for e in result.events)
            onset = {profile} if set(labels) - self.active else set()
            self.active = set(labels)
            end = (self.offset + start + plan.window_frames) / self.rate
            rows.append(Window(end + self.before / SR, {profile: labels}, onset))
            start += plan.hop_frames
        self.offset += start
        self.buffer = self.buffer[start:]
        return rows

    def save(self, staging: RecordingStore, store: RecordingStore, slug: str) -> Transfers:
        """Run the recording again with the resampling, tail policy and scores of a file run."""
        from ..adapters.external import output_path
        if self.on_board:
            with suppress(OSError):
                path = output_path(staging, slug, self.adapter.doc, "board")
                run_external(staging, slug, self.adapter, out=path)
                return [(path, output_path(store, slug, self.adapter.doc, "board"))]
        return pc_result(staging, store, slug, self.model)

    def board_windows(self, first: int, samples: int):
        return None

    def save_clip(self, staging: RecordingStore, store: RecordingStore, slug: str, remote) -> Transfers:
        """The board is busy with the microphone, so the PC runs the clip."""
        return pc_result(staging, store, slug, self.model)


def record(store: RecordingStore, model: str, mic: microphone.Microphone | BoardMicrophone, stop: Event, discard: Event,
           update: Callable, interrupted: Callable[[str], None], *, board: DetectBoard | BoardMicrophone | None = None,
           keep: str = "all", **callbacks) -> str | None:
    """Open the mic only after model loading. Publish audio and results together on stop."""
    with closing(load_builtin(model)) as adapter, closing(adapter.open_stream(retain_features=keep == "all")) as stream:
        live = BuiltinLive(stream, model, board)
        adapter.warm_up()
        return _listen(store, mic, stop, discard, update, interrupted, live, keep, **callbacks)


def record_waveform(store, model, mic, stop, discard, update, interrupted, *, board=None, keep="all", **callbacks):
    from ..adapters.external import load_external
    from ..adapters.waveform_board import BoardWaveform
    with closing(BoardWaveform(model, board) if board is not None else load_external(model)) as adapter:
        return _listen(store, mic, stop, discard, update, interrupted,
                       WaveformLive(adapter, model, on_board=board is not None), keep, **callbacks)


def _ignore(*args) -> None:
    pass


def _listen(store, mic, stop, discard, update, interrupted, live, keep, *, notice=_ignore, published=_ignore):
    """`update` returns the alerts of its windows. `interrupted` asks the user to save or discard."""
    if stop.is_set():
        return None
    live.notice = notice
    if keep == "all":
        return _capture(store, mic, stop, discard, update, interrupted, live)
    return _monitor(store, mic, stop, update, live, keep, notice, published)


def _blocks(mic, stop, live, update, write):
    """Run every block of one microphone connection."""
    with closing(mic.blocks(stop) if isinstance(mic, BoardMicrophone) else microphone.blocks(mic, stop)) as stream:
        for pcm in stream:
            rows = live.push(pcm)
            alerts = update(live.elapsed, int(np.abs(pcm.astype(np.int32)).max(initial=0)), rows) or ()
            write(pcm, rows, alerts)


def _capture(store, mic, stop, discard, update, interrupted, live):
    draft = Draft.create(store, datetime.now().strftime("mic_%Y%m%d_%H%M%S_%f"), f"Microphone · {mic.name}", live.model)

    def write(pcm, rows, alerts):
        draft.audio.write(pcm)

    try:
        _blocks(mic, stop, live, update, write)
    except (microphone.InputStopped, sf.LibsndfileError) as exc:
        if not live.elapsed:
            draft.drop()
            raise
        interrupted(str(exc))
        while not stop.wait(20):  # Let the user save the captured part or discard it.
            draft.touch()
    except BaseException:
        if not live.elapsed:
            draft.drop()
        raise
    if discard.is_set() or not live.elapsed:
        draft.drop()
        return None
    return draft.publish(lambda staging, slug: live.save(staging, store, slug))


def _monitor(store, mic, stop, update, live, keep, notice, published):
    """Listen until the user stops. Open a lost microphone again."""
    log = AlertLog(store.alert_log, live.model)
    clips = Clips(store, live, published, notice) if keep == "alerts" else None
    waiting = heard = False

    def write(pcm, rows, alerts):
        nonlocal waiting, heard
        if waiting or not heard:
            log.write("resumed" if waiting else "started", device=live.device, note=mic.name)
            if waiting:
                notice("Listening again.")
        waiting, heard = False, True
        slug = clips.push(pcm, rows, alerts) if clips else ""
        for alert in alerts:
            log.alert(alert, live.device, slug if alert.loud else "")

    try:
        while not stop.is_set():
            try:
                _blocks(mic, stop, live, update, write)
                break
            except microphone.InputStopped as exc:
                if not heard:
                    raise
                if not waiting:
                    log.write("interrupted", note=str(exc))
                    notice(str(exc), "Trying again every few seconds.")
                waiting = True
                if clips:
                    clips.finish()
                live.reset()
                if clips:
                    clips.reset()
                stop.wait(RETRY_S)
    finally:
        if clips:
            clips.close()
        if heard:
            log.write("stopped")
    return None
