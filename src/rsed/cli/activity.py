"""One moving line at the bottom of the terminal, so that a long command does not look frozen.

The line goes to stderr, and only when stderr is a terminal. Scripts and saved output never contain it. While it is
active, everything that a command prints passes through `_Through`, which clears the line first. A command turns it on
with `working` in its class and may add detail with `WORK.percent` or `WORK.progress`.
"""
from __future__ import annotations

import os
import shutil
import sys
from contextlib import contextmanager
from threading import Event, RLock, Thread
from time import monotonic

DELAY = 0.4  # Fast commands stay quiet.


def clock(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes}:{seconds:02}"


class _Through:
    """A terminal stream that removes the moving line before it prints."""
    def __init__(self, stream, work):
        self._stream, self._work = stream, work

    def write(self, text):
        return self._work.write(self._stream, text)

    def __getattr__(self, name):
        return getattr(self._stream, name)


class Activity:
    """Call it with the name of a step. Without a terminal it prints the step and nothing moves."""
    def __init__(self):
        self.lock = RLock()  # A Ctrl+C handler may print while the main thread holds it.
        self.on = self.asking = False
        self.text = self.step = ""
        self.done = None
        self.width = 0
        self.at_start = True

    @contextmanager
    def running(self, text: str):
        out, err = sys.stdout, sys.stderr
        if not text or not err.isatty() or os.getenv("TERM") == "dumb":
            yield
            return
        self.err, self.text, self.step, self.done, self.at_start = err, text, "", None, True
        self.started = self.step_started = monotonic()
        try:
            "⠋".encode(err.encoding or "ascii")
            self.frames = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
        except (UnicodeEncodeError, LookupError):
            self.frames = "|/-\\"
        self.on, stop = True, Event()
        thread = Thread(target=self._spin, args=(stop,), daemon=True)
        sys.stderr = _Through(err, self)
        if out.isatty():
            sys.stdout = _Through(out, self)
        thread.start()
        try:
            yield
        finally:
            stop.set()
            thread.join()
            self._finish_step()
            with self.lock:
                self._clear()
                self.on = False
            sys.stdout, sys.stderr = out, err

    def __call__(self, step: str) -> None:
        """Start a step. A terminal keeps the finished steps with their times above the moving line."""
        if not self.on:
            print("  ·", step, flush=True)
            return
        self._finish_step()
        with self.lock:
            self.step, self.done, self.step_started = step, None, monotonic()

    def percent(self, value: int | None) -> None:
        self.done = None if value is None else f"{value}%"

    def progress(self, done: int, total: int) -> None:
        if total:
            self.percent(100 * done // total)

    def count(self, number: int, total: int) -> None:
        self.done = f"{number}/{total}"

    def ask(self, question: str, read=None) -> str:
        """`input` writes past `sys.stdout`, so the moving line must stop until the user answers."""
        with self.lock:
            self._finish_step()
            self._clear()
            self.asking = True
        try:
            return (read or input)(question)
        finally:
            self.asking = False

    def write(self, stream, text: str) -> int:
        with self.lock:
            self._finish_step()  # A result belongs below the step that led to it.
            self._clear()
            if text:
                self.at_start = text.endswith("\n")
            return stream.write(text)

    def _finish_step(self) -> None:
        with self.lock:
            step, self.step, self.done = self.step, "", None
        if step:
            seconds = monotonic() - self.step_started
            print("  ·", step, *([clock(seconds)] if seconds >= 1 else []), flush=True)

    def _clear(self) -> None:
        if self.width:
            self.err.write("\r" + " " * self.width + "\r")
            self.err.flush()
            self.width = 0

    def _spin(self, stop) -> None:
        turn = 0
        while not stop.wait(0.1):
            now = monotonic()
            with self.lock:
                if now - self.started < DELAY or not self.at_start or self.asking:
                    continue
                since = self.step_started if self.step else self.started
                parts = ["  " + self.frames[turn % len(self.frames)], self.step or self.text, self.done, clock(now - since)]
                line = " ".join(filter(None, parts))[:shutil.get_terminal_size().columns - 1]
                self.err.write("\r" + line.ljust(self.width))
                self.err.flush()
                self.width = max(self.width, len(line))
            turn += 1


WORK = Activity()
