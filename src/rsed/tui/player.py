"""In-terminal transport. Stream only the requested range of the local PCM to ffplay."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryFile
from threading import Thread
from time import monotonic

import numpy as np
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from .. import ffmpeg
from ..recordings import SR


def ffplay():
    override = os.getenv("RSED_FFPLAY")
    if override:
        return shutil.which(override)
    return ffmpeg.find("ffplay")


def stamp(seconds):
    minutes, tenths = divmod(round(seconds * 10), 600)
    return f"{minutes:02d}:{tenths / 10:04.1f}"


def _feed(pipe, samples):
    try:
        with pipe:
            for offset in range(0, len(samples), SR):
                pipe.write(samples[offset:offset + SR].astype("<i2", copy=False).tobytes())
    except OSError:
        pass  # The reader closes the pipe on pause, seek or early exit.


def play_command(exe, volume, speed=1.0):
    return [exe, "-hide_banner", "-loglevel", "error", "-nodisp", "-nostats", "-autoexit",
            "-volume", str(volume), "-f", "s16le", "-ar", str(SR), "-ch_layout", "mono",
            "-af", f"atempo={speed}", "-i", "pipe:0"]


class Playback:
    """A bounded, restartable PCM stream. No temporary audio files or shell commands."""
    def __init__(self, path: Path, volume: int):
        self.exe = ffplay()
        if not self.exe:
            raise FileNotFoundError("Install FFmpeg with F2 to play audio, or set RSED_FFPLAY.")
        if path.suffix == ".mp3":
            from ..audio import load_audio, to_int16
            self.samples = to_int16(load_audio(path, SR))
        else:
            self.samples = np.load(path, mmap_mode="r", allow_pickle=False)
        if self.samples.ndim != 1 or self.samples.dtype != np.int16 or not self.samples.size:
            raise ValueError("Invalid recording audio.")
        self.duration = len(self.samples) / SR
        self.volume = volume
        self.speed = 1.0
        self.process = None
        self.offset = 0.0
        self.end = self.duration

    @property
    def position(self):
        if self.process is None:
            return self.offset
        return min(self.end, self.offset + (monotonic() - self.started) * self.speed)

    def play(self, start, end):
        self.pause()
        self.end = min(end, self.duration)
        self.offset = max(0.0, min(start, self.end - 1 / SR))
        cmd = play_command(self.exe, self.volume, self.speed)
        self.errors = TemporaryFile()
        try:
            self.process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self.errors)
        except OSError:
            self.errors.close()
            raise
        self.started = monotonic()
        chunk = self.samples[round(self.offset * SR):round(self.end * SR)]
        self.writer = Thread(target=_feed, args=(self.process.stdin, chunk), daemon=True)
        self.writer.start()

    def pause(self):
        if self.process is None:
            return
        self.offset = self.position
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=0.4)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.writer.join(timeout=0.5)
        self.errors.close()
        self.process = None

    def finished(self):
        if self.process is None or self.process.poll() is None:
            return False
        self.errors.seek(0)
        error = self.errors.read(500).decode(errors="replace").strip()
        failed = self.process.returncode != 0 or bool(error)
        self.pause()
        if failed:
            raise OSError(error or "Audio output unavailable.")
        self.offset = self.end
        return True


class PlaybackScreen(ModalScreen):
    """Shared transport for the standalone player and in-place timeline preview."""
    audio: Playback | None = None
    center: float | None = None
    looping = False

    def paint(self):
        raise NotImplementedError

    def on_unmount(self):
        if self.audio is None:
            return
        self.audio.pause()
        if self.audio.volume != self.app.state.prefs.volume:
            self.app.remember(volume=self.audio.volume)

    def start_range(self, *, autoplay=True):
        if self.center is None:
            self.lo, self.hi = 0, self.audio.duration
        else:
            self.lo, self.hi = max(0, self.center - 3), min(self.audio.duration, self.center + 3)
        if autoplay:
            self.play(self.lo)
        else:
            self.audio.pause()
            self.audio.offset = self.lo
            self.paint()

    def play(self, position):
        try:
            self.audio.play(position, self.hi)
        except OSError as exc:
            self.error(exc)
        self.paint()

    def error(self, exc):
        self.looping = False
        self.app.log_message(str(exc))
        self.notify(self.app.tr.error(str(exc)), severity="error", markup=False, timeout=6)

    def tick(self):
        if self.audio.process is None:
            return
        try:
            if self.audio.finished() and self.looping:
                self.play(self.lo)
        except OSError as exc:
            self.error(exc)
        self.paint()

    def action_toggle(self):
        if self.audio.process is not None:
            self.audio.pause()
            self.paint()
        else:
            self.play(self.lo if self.audio.position >= self.hi else self.audio.position)

    def action_seek(self, delta):
        target = max(self.lo, min(self.hi, self.audio.position + delta))
        if self.audio.process is not None and target < self.hi:
            self.play(target)
        else:
            self.audio.pause()
            self.audio.offset = target
            self.paint()

    def action_full(self):
        self.center = None
        self.start_range()

    def action_loop(self):
        self.looping = not self.looping
        self.paint()

    def action_volume(self, delta):
        self.audio.volume = min(100, max(0, self.audio.volume + delta))
        if self.audio.process is not None:
            self.play(self.audio.position)
        else:
            self.paint()

    def action_speed(self):
        speeds = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0)
        playing = self.audio.process is not None
        self.audio.pause()
        self.audio.speed = speeds[(speeds.index(self.audio.speed) + 1) % len(speeds)]
        if playing:
            self.play(self.audio.position)
        else:
            self.paint()


class Player(PlaybackScreen):
    BINDINGS = [
        Binding("space", "toggle", "Play", priority=True),
        ("left", "seek(-2)", "Back"), ("right", "seek(2)", "Forward"),
        ("left_square_bracket", "jump(-1)", "Previous"), ("right_square_bracket", "jump(1)", "Next"),
        ("minus", "volume(-5)", "Quieter"), ("plus,equals", "volume(5)", "Louder"),
        ("l", "loop", "Loop"), ("s", "speed", "Speed"), ("f", "full", "Full recording"),
        ("escape", "dismiss", "Close"),
    ]

    def __init__(self, audio, title, points, selected):
        super().__init__()
        self.audio, self.title_text = audio, title
        self.points = sorted(set(min(audio.duration, t) for t in points))
        self.center = min(audio.duration, selected) if selected is not None else None
        self.looping = False

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="player"):
            yield Static(self.title_text, markup=False, classes="heading")
            yield Static(id="play-time", markup=False)
            yield Static(id="play-bar", markup=False)
            yield Static(id="play-info", markup=False)
            with Horizontal(classes="dialog-actions"):
                yield Button(id="toggle", action="screen.toggle", classes="primary", flat=True)
                yield Button("←  2s", action="screen.seek(-2)", flat=True)
                yield Button("2s  →", action="screen.seek(2)", flat=True)
                yield Button("−", action="screen.volume(-5)", flat=True)
                yield Button("+", action="screen.volume(5)", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("[  " + tr("Previous"), action="screen.jump(-1)", disabled=not self.points, flat=True)
                yield Button("]  " + tr("Next"), action="screen.jump(1)", disabled=not self.points, flat=True)
                yield Button("F  " + tr("Full clip"), action="screen.full", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("L  " + tr("Loop"), action="screen.loop", flat=True)
                yield Button("S  " + tr("Speed"), action="screen.speed", flat=True)
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True)

    def on_mount(self):
        self.set_interval(0.1, self.tick)
        self.call_after_refresh(self.paint)
        self.start_range()

    def paint(self):
        audio, tr = self.audio, self.app.tr
        pos = audio.position
        label = tr("Pause") if audio.process is not None else tr("Play")
        control = self.query_one("#toggle", Button)
        if control.label.plain != "Space  " + label:
            control.label = "Space  " + label
            control.refresh(layout=True)
        scope = tr("Full clip") if self.center is None else tr("Alert") + " " + stamp(self.center)
        self.query_one("#play-time", Static).update(f"{stamp(pos)} / {stamp(audio.duration)}     {scope}")
        width = max(10, self.query_one("#play-bar").size.width - 1)
        n = round(width * pos / audio.duration)
        self.query_one("#play-bar", Static).update("━" * n + "●" + "─" * (width - n))
        loop = "   ·   " + tr("Loop on") if self.looping else ""
        self.query_one("#play-info", Static).update(f"{audio.speed:g}×   ·   {tr('Volume')} {audio.volume}%{loop}")

    def action_jump(self, direction):
        if self.points:
            current = self.center if self.center is not None else self.audio.position
            candidates = [t for t in self.points if (t - current) * direction > 0]
            self.center = (candidates or self.points)[0 if direction > 0 else -1]
            self.start_range()
