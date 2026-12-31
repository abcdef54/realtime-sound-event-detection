"""The microphone on the ESP32. This computer reads its audio and the decisions that the board made from it."""
from __future__ import annotations

from contextlib import suppress
from dataclasses import replace
from datetime import datetime, timedelta
from threading import Event
from time import monotonic, sleep
from typing import Callable, Iterator

import numpy as np

from ..recordings import SR
from ..runtime.board import BLOCK, DetectBoard
from .board import board_document, check_board, save_board
from .microphone import InputStopped, Microphone
from .monitor import NO_TIME, AlertLog

NAME = "ESP32 microphone"
ESP32 = Microphone(NAME, "", ())  # The entry in the list of inputs
NO_MIC = "Choose the ESP32 microphone and its pins first."
NO_SUPPORT = "This ESP32 firmware cannot use a microphone. On page 2 select a built-in detector and press F."
BAD_PINS = "The ESP32 cannot start its microphone. Check its pins."
POLL_S = 0.1
# Common wiring. The PDM pins are those of the microphone on a Seeed XIAO ESP32S3 Sense.
WIRING = {"i2s": dict(clk=4, ws=5, din=6, gain_db=20), "pdm": dict(clk=42, ws=-1, din=41, gain_db=10)}
WIRING_ESP32 = {"i2s": dict(clk=26, ws=25, din=33, gain_db=20), "pdm": dict(clk=26, ws=-1, din=33, gain_db=10)}


def wiring(source: str, info: dict) -> dict:
    """The usual pins of this type of microphone on the board that sent `info`"""
    return (WIRING_ESP32 if info.get("chip") == "esp32" else WIRING).get(source, {})


class BoardMicrophone:
    """Gives the same blocks as a microphone of this computer. `find` names the port again after a lost connection."""
    name = NAME

    def __init__(self, board: DetectBoard, find: Callable[[], str]):
        self.board, self.find = board, find
        self.info = board.info()
        if "mic" not in self.info:  # Older firmware does not answer the new requests.
            raise ValueError(NO_SUPPORT)
        self.lost = False
        self.hop = self.window = 0  # Samples. Set when the decisions of the board count.
        self.decided = []

    def blocks(self, stop: Event) -> Iterator[np.ndarray]:
        try:
            if self.lost:
                self.board.reopen(self.find())
                if self.board.info().get("bundle_sha256") != self.info.get("bundle_sha256"):
                    raise InputStopped("The ESP32 runs another model.")
                self.lost = False
            yield from self._listen(stop)
        except InputStopped:
            raise
        except (OSError, RuntimeError) as exc:
            self.lost = True
            raise InputStopped("ESP32 stopped responding.") from exc

    def _listen(self, stop):
        reply = self.board.live(restart=True)
        if reply.state != 1:
            raise InputStopped(BAD_PINS if reply.state else NO_MIC)
        stream, block, windows, samples = reply.stream, reply.block, 0, 0
        self.decided = []
        progress = monotonic()
        while not stop.is_set() or self._unfinished(samples, windows):
            reply = self.board.live(windows, block, audio=True)
            if reply.state != 1:
                raise InputStopped(BAD_PINS if reply.state else NO_MIC)
            if reply.stream != stream or reply.block != block or (reply.windows and reply.window != windows):
                raise InputStopped("Detection fell behind the microphone. Close other busy apps and retry.")
            windows += len(reply.windows)
            self.decided += reply.windows
            pcm = reply.pcm
            if stop.is_set() and self.hop:
                # End on a whole hop, as the board only decides there.
                goal = max(self.window, -(-samples // self.hop) * self.hop)
                pcm = pcm[:goal - samples]
                if len(pcm) or reply.windows:
                    progress = monotonic()
                elif monotonic() - progress > 5:
                    raise InputStopped("ESP32 stopped responding.")
            block = (block + len(pcm) // BLOCK) % 2**32
            samples += len(pcm)
            if len(pcm) or (self.hop and reply.windows):
                yield pcm
            if len(pcm) < SR:
                sleep(POLL_S)

    def _unfinished(self, samples, windows) -> bool:
        return bool(self.hop) and (samples < self.window or samples % self.hop != 0
                                   or windows < (samples - self.window) // self.hop + 1)


class LiveBoardMic:
    """The decisions that the board made from its own microphone, in the form of `LiveBoard`."""

    def __init__(self, det, mic: BoardMicrophone):
        self.det, self.mic = det, mic
        self.info = check_board(mic.board, det)
        mic.hop, mic.window = int(det.spec.hop_seconds * SR), int(det.spec.window_seconds * SR)
        self.busy_s = 0.0
        self.reset()

    def reset(self) -> None:
        self.samples = self.dropped = 0
        self.windows = []

    def forget(self, keep: int) -> None:
        extra = max(0, len(self.windows) - keep)
        del self.windows[:extra]
        self.dropped += extra

    @property
    def decided(self) -> int:
        """Samples that the board has decided on."""
        count = self.dropped + len(self.windows)
        return self.mic.window + (count - 1) * self.mic.hop if count else 0

    def push(self, pcm) -> list:
        self.samples += len(pcm)
        new = []
        # A window can arrive before all of its audio.
        while self.mic.decided and self.decided + (self.mic.hop if self.decided else self.mic.window) <= self.samples:
            window = self.mic.decided.pop(0)
            self.windows.append(window)
            self.busy_s += (window.mel_us + window.invoke_us + window.detector_us) / 1e6
            new.append(window)
        return new

    def finish(self) -> None:
        if self.decided != self.samples:  # The connection broke before the last window.
            raise OSError("incomplete board result")

    def save(self, store, slug: str, model: str) -> dict:
        doc, feats, by_site = board_document(self.windows, self.samples, self.det, slug, self.info, self.busy_s * 1000)
        return save_board(store, slug, self.det, model, doc, feats, by_site)


def follow_rule(board: DetectBoard, sites: list[str], sounds: list[str], profile: str, muted) -> None:
    """Alerts of the board use the profile and the silenced sounds of this computer. Write its flash only on a change."""
    settings = board.settings()
    wanted = replace(settings, site=sites.index(profile) if profile in sites else 0,
                     muted=sum(1 << i for i, sound in enumerate(sounds) if sound in muted))
    if wanted != settings:
        board.apply(wanted, save=True)


def _take_alerts(board: DetectBoard, info: dict):
    """Each alert that the board kept, with its time or None. The board forgets them only after the caller used them."""
    if "alert_log" not in info:  # Older firmware keeps them in RAM.
        uptime, first, events = board.events()
        for event in events:
            yield event, datetime.now() - timedelta(seconds=uptime - event.seconds)
        board.events(keep=first + len(events))
        return
    uptime, boot, done, events = board.alert_log()
    while events:
        for event in events:
            if event.time:
                yield event, datetime.fromtimestamp(event.time)
            else:
                yield event, datetime.now() - timedelta(seconds=uptime - event.seconds) if event.boot == boot else None
        uptime, boot, done, events = board.alert_log(done)


def collect_alerts(board: DetectBoard, path) -> int:
    """Move the alerts that the board heard on its own into the alert log."""
    info, count = board.info(), 0
    if "mic" not in info:
        return 0
    log = AlertLog(path, info["detector"])
    for event, when in _take_alerts(board, info):
        count += 1
        for i, sound in enumerate(info["hazards"]):
            if event.sounds >> i & 1:
                log.write("alert", when=when, sound=sound, profile=info["sites"][event.site], device="ESP32",
                          silenced="" if event.loud >> i & 1 else "yes", note="Heard without the PC" if when else NO_TIME)
    return count


def forget_alerts(board: DetectBoard) -> None:
    """This computer heard them too."""
    for _ in _take_alerts(board, board.info()):
        pass


def keep_alerts(port: str, path) -> int:
    """A flash operation can clear the alerts that the board heard on its own, so save them first."""
    from ..tui.connection import connected
    with suppress(OSError, RuntimeError, ValueError, IndexError), connected(port, timeout=3) as (_, board):
        return collect_alerts(board, path)
    return 0


def level(board: DetectBoard, settings, seconds: float = 3.0) -> int:
    """The highest sample that the board hears with these settings."""
    board.apply(settings)
    reply = board.live(restart=True)
    block, peak, end = reply.block, 0, monotonic() + seconds
    while monotonic() < end:
        reply = board.live(0, block, audio=True)
        block = reply.block + len(reply.pcm) // BLOCK
        peak = max(peak, int(np.abs(reply.pcm.astype(np.int32)).max(initial=0)))
        sleep(0.1)
    return peak
