"""Listen for hours. Write every alert down at once and keep only the audio around it."""
from __future__ import annotations

import csv
import math
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np

from ..recordings import SR, RecordingStore
from .drafts import Draft

# The note of an alert that the ESP32 heard before it knew the time. The row then has the time of the reading.
NO_TIME = "Heard without the PC at an unknown time before this"
COLUMNS = ("time", "event", "sound", "profile", "detector", "device", "silenced", "recording", "note")


@dataclass(frozen=True)
class Alert:
    """Sounds that start in one window. Only `loud` sounds interrupt the user and keep audio."""
    end: float
    time: datetime
    profile: str
    sounds: tuple[str, ...]
    loud: tuple[str, ...]
    title: str


class AlertLog:
    """One CSV file for each workspace. A row reaches the disk before the next window."""

    def __init__(self, path: Path, model: str):
        self.path, self.model = path, model

    def write(self, event: str, *, when: datetime | None = None, **values) -> None:
        when = (when or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
        with suppress(OSError):  # A full disk must not stop the detection.
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # Excel needs the mark at the start to read Vietnamese names.
            new = not self.path.exists() or not self.path.stat().st_size
            with self.path.open("a", newline="", encoding="utf-8-sig" if new else "utf-8") as f:
                rows = csv.DictWriter(f, COLUMNS, restval="")
                if new:
                    rows.writeheader()
                rows.writerow(dict(values, time=when, event=event, detector=self.model))
                f.flush()
                os.fsync(f.fileno())

    def alert(self, alert: Alert, device: str, recording: str) -> None:
        for sound in alert.sounds:
            self.write("alert", when=alert.time, sound=sound, profile=alert.profile, device=device,
                       silenced="" if sound in alert.loud else "yes", recording=recording)


def read_log(path: Path, limit: int = 500) -> list[dict]:
    """The newest rows first."""
    try:
        with path.open(newline="", encoding="utf-8-sig") as f:
            return [row for row in csv.DictReader(f) if row.get("time")][-limit:][::-1]
    except FileNotFoundError:
        return []


class Clips:
    """Cut the stream at whole hops, with enough audio before an alert to reach the same decision again."""
    BEFORE, AFTER, LONGEST = 10.0, 5.0, 60.0

    def __init__(self, store: RecordingStore, live, published, notice):
        self.store, self.live, self.published, self.notice = store, live, published, notice
        self.hop = round(live.hop * SR)
        self.before = math.ceil(max(self.BEFORE, live.history) * SR / self.hop) * self.hop
        self.pool = ThreadPoolExecutor(1, "clips")  # Saving takes longer than the microphone can wait.
        self.draft = None
        self.saved = 0
        self.reset()

    def reset(self) -> None:
        """Start again after a gap in the audio."""
        self.tail = np.empty(0, np.int16)
        self.base = self.end = round(self.live.elapsed * SR)

    def push(self, pcm, rows, alerts) -> str:
        self.tail = np.concatenate((self.tail, pcm))
        self.end += len(pcm)
        loud = next((a for a in alerts if a.loud), None)
        if loud and self.draft is None:
            self._open(loud)
        if self.draft is None:
            self.tail = self.tail[-(self.before + 2 * self.hop + round(self.live.window * SR)):]
            return ""
        slug = self.draft.slug
        if loud or any(w.fired.get(self.profile, next(iter(w.fired.values()), ())) for w in rows):
            self.until = self.end + round(self.AFTER * SR)
        self._write()
        if self.written >= min(self.until, self.start + round(self.LONGEST * SR)):
            self.finish()
        return slug

    def _open(self, alert: Alert) -> None:
        first = self.end - len(self.tail)
        hops = (round(alert.end * SR) - self.before - self.base) // self.hop
        oldest = math.ceil((first - self.base) / self.hop)
        self.start = self.written = self.base + max(0, hops, oldest) * self.hop
        self.profile = alert.profile
        self.draft = Draft.create(self.store, alert.time.strftime("alert_%Y%m%d_%H%M%S_%f"), alert.title, self.live.model)

    def _write(self) -> None:
        new = max(0, min(self.end, round(self.live.decided * SR)) - self.written) // self.hop * self.hop
        at = len(self.tail) - (self.end - self.written)
        if new:
            self.draft.audio.write(self.tail[at:at + new])
            self.draft.audio.flush()
        self.written += new
        self.tail = self.tail[-max(self.before + 2 * self.hop, self.end - self.written):]

    def finish(self) -> None:
        if self.draft is None:
            return
        draft, self.draft = self.draft, None
        draft.close()
        remote = self.live.board_windows((self.start - self.base) // self.hop, self.written - self.start)

        def publish():
            try:
                slug = draft.publish(lambda staging, slug: self.live.save_clip(staging, self.store, slug, remote))
            except Exception as exc:  # The draft stays on disk, and the app offers it on the next start.
                self.notice("Could not save the audio of an alert.", str(exc))
            else:
                self.saved += 1
                self.published(slug)

        self.pool.submit(publish)

    def close(self) -> None:
        self.finish()
        self.pool.shutdown(wait=True)
