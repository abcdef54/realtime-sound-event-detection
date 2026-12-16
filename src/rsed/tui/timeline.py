"""Zoomable, keyboard and mouse driven timeline of saved alert episodes."""
from __future__ import annotations

from math import ceil
from pathlib import Path

import numpy as np
from rich.text import Text
from textual import events, on
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from .events import Event, evidence
from .player import stamp
from .services import PROFILES
from .views import sound


def waveform(path: Path, bins: int = 4096):
    """Peak magnitude envelope. Bound temporary memory independently of recording length."""
    try:
        samples = np.load(path, mmap_mode="r", allow_pickle=False)
        if samples.ndim != 1 or not samples.size or samples.dtype != np.int16:
            return None
        step = (len(samples) + bins - 1) // bins
        peaks = []
        for start in range(0, len(samples), 128 * step):
            block = samples[start:start + 128 * step]
            indices = np.arange(0, len(block), step)
            peaks.extend(np.maximum(np.maximum.reduceat(block, indices),
                                    -np.minimum.reduceat(block, indices).astype(np.int32)))
        return np.array(peaks, dtype=float)
    except (OSError, ValueError, EOFError):
        return None


def envelope(peaks, start, end, width):
    if peaks is None or not peaks.size:
        return "─" * width
    edges = np.linspace(start * len(peaks), end * len(peaks), width + 1).astype(int)
    edges[:-1] = np.minimum(edges[:-1], len(peaks) - 1)
    scale = max(1, peaks.max())
    return "".join(" ▁▂▃▄▅▆▇█"[round(8 * np.sqrt(peaks[a:max(a + 1, b)].max() / scale))]
                   for a, b in zip(edges, edges[1:]))


def describe(doc, event, hit, tr):
    body = Text()
    for key in event.sounds:
        item = evidence(doc, hit.profile, event.time, key)
        body.append(tr(sound(key)), "bold")
        if not item:
            body.append("   ·   " + tr("Window data unavailable.") + "\n")
            continue
        start, end = item.window
        body.append(f"   ·   {tr('Window')} {start:.2f} – {end:.2f} s\n")
        primary, fallback = item.thresholds
        k, n = item.rule
        body.append(f"{tr('Score')} {item.history[-1][1]:.6g}   ")
        body.append(tr("Threshold {value}   ·   {k} of {n} windows", value=f"{primary:.6g}", k=k, n=n) + "\n")
        reasons = []
        if item.primary:
            reasons.append(tr("Primary rule"))
        if item.fallback:
            reasons.append(tr("Accumulated evidence · {count} windows · threshold {value}",
                              count=item.fallback_windows, value=f"{fallback:.6g}"))
        if item.early:
            reasons.append(tr("Early rule · adjusted logit {value} > {limit}",
                              value=f"{item.early_rule['value']:.6g}", limit=f"{item.early_rule['threshold']:.6g}"))
        for change in item.moved:
            reasons.append(tr("Relabeled from {source} at threshold {value}",
                              source=tr(sound(change["from"])), value=change["threshold"]))
        body.append("✓  " + ("  +  ".join(reasons) or tr("Fired · rule details unavailable")) + "\n", "bold")
        for when, score in item.history:
            cells = max(0, min(16, round(score * 16)))
            body.append(f"  {when:7.2f}s   " + "━" * cells + "─" * (16 - cells) + f"   {score:.6g}\n")
        body.append("\n")
    return body


class Timeline(ModalScreen):
    BINDINGS = [
        ("escape", "dismiss", "Close"),
        Binding("left", "move(-1)", "Previous", priority=True),
        Binding("right", "move(1)", "Next", priority=True),
        ("minus", "zoom(0.5)", "Zoom out"), ("plus,equals", "zoom(2)", "Zoom in"),
        ("p", "cycle", "Profile"), ("w", "web", "Web review"),
        Binding("space", "listen", "Listen", priority=True),
    ]

    def __init__(self, points: list[Event], docs, folder, seconds, row, profile):
        super().__init__()
        self.points, self.docs, self.folder = points, docs, folder
        self.duration = max(seconds, points[-1].time, 0.001)
        self.index = next((i for i, p in enumerate(points) if any(h.row == row for h in p.hits)), 0)
        self.detail = next((i for i, h in enumerate(self.point.hits) if h.row == row and h.profile == profile), 0)
        self.lanes = sorted({key for point in points for key in point.sounds})
        self.targets = {}
        self.peaks = None
        self.zoom = 1

    @property
    def point(self):
        return self.points[self.index]

    @property
    def hit(self):
        return self.point.hits[self.detail]

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="timeline-panel"):
            yield Static(id="timeline-title", classes="heading", markup=False)
            with VerticalScroll(id="timeline-scroll"):
                yield Static(id="plot")
                yield Static(id="event-summary", markup=False)
                yield Static(id="inspector")
            with Horizontal(classes="dialog-actions"):
                yield Button("←  " + tr("Previous"), action="screen.move(-1)", flat=True)
                yield Button("→  " + tr("Next"), action="screen.move(1)", flat=True)
                yield Button("−", action="screen.zoom(0.5)", flat=True)
                yield Button("+", action="screen.zoom(2)", flat=True)
                yield Button("P  " + tr("Next result"), id="cycle-hit", action="screen.cycle", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("Space  " + tr("Listen"), action="screen.listen", flat=True, classes="primary")
                yield Button("W  " + tr("Web review"), action="screen.web", flat=True)
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True)

    def on_mount(self):
        self.call_after_refresh(self.draw)
        self.run_worker(self.load_audio, thread=True)

    def load_audio(self):
        peaks = waveform(self.folder / "pcm.npy", bins=max(4096, ceil(self.duration * 64)))
        self.app.call_from_thread(self.loaded, peaks)

    def loaded(self, peaks):
        if self.is_mounted:
            self.peaks = peaks
            self.draw()

    def on_resize(self):
        self.call_after_refresh(self.draw)

    def draw(self):
        if not self.is_mounted or not self.query("#plot"):
            return
        tr = self.app.tr
        theme = self.app.current_theme
        left = 15
        width = max(8, self.query_one("#timeline-scroll").size.width - left - 2)
        length = self.duration / self.zoom
        start = max(0., min(self.duration - length, self.point.time - length / 2))
        end = start + length
        self.query_one("#timeline-title", Static).update(
            f"{tr('Timeline')}   {self.index+1}/{len(self.points)}   ·   {stamp(self.point.time)}   ·   {self.zoom:g}×")
        chart = Text(no_wrap=True, overflow="crop")
        chart.append(f"{tr('Time'):<{left}}" + stamp(start) + stamp(end).rjust(width - len(stamp(start))) + "\n")
        chart.append(f"{tr('Audio'):<{left}}")
        chart.append(envelope(self.peaks, start / self.duration, end / self.duration, width), theme.secondary)
        self.targets = {}
        for y, key in enumerate(self.lanes, 2):
            label = tr(sound(key))
            chart.append(f"\n{label[:left-1]:<{left}}")
            markers = {}
            for i, point in enumerate(self.points):
                if start <= point.time <= end and key in point.sounds:
                    col = round((point.time - start) / length * (width - 1))
                    self.targets.setdefault(y, []).append((col + left, i))
                    markers[col] = markers.get(col, False) or i == self.index
            for col in range(width):
                if col in markers:
                    chart.append("◆" if markers[col] else "●", "bold " + theme.primary if markers[col] else theme.secondary)
                else:
                    chart.append("─", theme.variables["line"])
        self.query_one("#plot", Static).update(chart)
        profiles = [("PC" if h.source == "pc" else "ESP32") + " " + tr(PROFILES.get(h.profile, h.profile))
                    for h in self.point.hits]
        result = profiles[self.detail]
        caption = f"{self.detail+1}/{len(profiles)}  {result}   ·   {self.app.model}"
        if len(profiles) > 1:
            caption += "\n" + tr("Also detected") + "   " + "   ·   ".join(p for p in profiles if p != result)
        self.query_one("#event-summary", Static).update(caption)
        self.query_one("#cycle-hit").disabled = len(profiles) < 2
        self.query_one("#inspector", Static).update(describe(self.docs[self.hit.source], self.point, self.hit, tr))

    @on(events.Click, "#plot")
    def select_marker(self, event):
        x, y = event.offset
        targets = self.targets.get(y, [])
        if targets:
            self.select(min(targets, key=lambda pair: abs(x - pair[0]))[1])

    def select(self, index):
        self.index, self.detail = index, 0
        self.query_one("#timeline-scroll").scroll_home(animate=False)
        self.draw()

    def action_move(self, step):
        self.select((self.index + step) % len(self.points))

    def action_zoom(self, factor):
        self.zoom = min(max(1, self.duration / 2), max(1, self.zoom * factor))
        self.draw()

    def action_cycle(self):
        self.detail = (self.detail + 1) % len(self.point.hits)
        self.draw()

    def action_listen(self):
        self.app.play_at(self.point.time, [p.time for p in self.points])

    def action_web(self):
        self.dismiss((self.hit, self.point.time))
