"""Zoomable, keyboard and mouse driven timeline of saved alert episodes."""
from __future__ import annotations

from math import ceil
from pathlib import Path

import numpy as np
from rich.text import Text
from textual import events, on
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Static

from .events import Event, evidence
from .player import PlaybackScreen, stamp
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


class Timeline(PlaybackScreen):
    BINDINGS = [
        ("escape", "dismiss", "Close"),
        Binding("left", "move(-1)", "Previous", priority=True),
        Binding("right", "move(1)", "Next", priority=True),
        ("minus", "zoom(0.5)", "Zoom out"), ("plus,equals", "zoom(2)", "Zoom in"),
        ("p", "cycle", "Profile"), ("w", "web", "Web review"),
        Binding("space", "listen", "Listen", priority=True),
        ("shift+left", "seek(-2)", "Back"), ("shift+right", "seek(2)", "Forward"),
        ("comma", "volume(-5)", "Quieter"), ("full_stop", "volume(5)", "Louder"),
        ("l", "loop", "Loop"), ("s", "speed", "Speed"), ("f", "scope", "Full recording"),
    ]

    def __init__(self, points: list[Event], docs, folder, seconds, row, profile, *, saved=False):
        super().__init__()
        self.saved = saved
        self.points, self.docs, self.folder = points, docs, folder
        self.duration = max(seconds, points[-1].time, 0.001)
        self.index = next((i for i, p in enumerate(points) if any(h.row == row for h in p.hits)), 0)
        self.detail = next((i for i, h in enumerate(self.point.hits) if h.row == row and h.profile == profile), 0)
        self.lanes = sorted({key for point in points for key in point.sounds})
        self.targets = {}
        self.peaks = None
        self.zoom = 1
        self.chart = None
        self.playhead = None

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
            with Horizontal(id="preview-readout"):
                yield Static(id="preview-progress", markup=False)
                yield Button(", −", action="screen.volume(-5)", flat=True, tooltip=tr("Volume down"))
                yield Button(". +", action="screen.volume(5)", flat=True, tooltip=tr("Volume up"))
            with Horizontal(id="preview-controls", classes="dialog-actions"):
                yield Button("⇧← 2s", action="screen.seek(-2)", flat=True, tooltip=tr("Back 2 seconds"))
                yield Button("⇧→ 2s", action="screen.seek(2)", flat=True, tooltip=tr("Forward 2 seconds"))
                yield Button("L " + tr("Loop"), action="screen.loop", id="preview-loop", flat=True)
                yield Button("S " + tr("Speed"), action="screen.speed", flat=True)
                yield Button("F " + tr("Full clip"), id="preview-scope", action="screen.scope", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("←  " + tr("Previous"), action="screen.move(-1)", flat=True)
                yield Button("→  " + tr("Next"), action="screen.move(1)", flat=True)
                yield Button("−", action="screen.zoom(0.5)", flat=True, tooltip=tr("Zoom out"))
                yield Button("+", action="screen.zoom(2)", flat=True, tooltip=tr("Zoom in"))
                yield Button("P  " + tr("Next result"), id="cycle-hit", action="screen.cycle", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("Space  " + tr("Listen"), action="screen.listen", id="preview-play", flat=True, classes="primary")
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

    def on_resize(self, event):
        self.set_class(event.size.width < 80 or event.size.height < 30, "compact")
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
        self.chart = chart
        self.chart_range = start, end, width, left
        self.playhead = None
        self.query_one("#plot", Static).update(chart)
        if self.audio:
            self.paint()
        if self.saved:
            self.draw_saved()
            return
        profiles = [("PC" if h.source == "pc" else "ESP32") + " " + tr(PROFILES.get(h.profile, h.profile))
                    for h in self.point.hits]
        result = profiles[self.detail]
        caption = f"{self.detail+1}/{len(profiles)}  {result}   ·   {self.app.model}"
        if len(profiles) > 1:
            caption += "\n" + tr("Also detected") + "   " + "   ·   ".join(p for p in profiles if p != result)
        self.query_one("#event-summary", Static).update(caption)
        self.query_one("#cycle-hit").disabled = len(profiles) < 2
        self.query_one("#inspector", Static).update(describe(self.docs[self.hit.source], self.point, self.hit, tr))

    def draw_saved(self):
        tr = self.app.tr
        hit = self.hit
        doc = self.docs[hit.source]
        event = doc["events"][hit.row if hit.event_index is None else hit.event_index]
        identity = doc["detector"]
        profile = tr(PROFILES.get(hit.profile, hit.profile))
        source = doc.get("hardware") or doc.get("source", "")
        summary = f"{self.detail+1}/{len(self.point.hits)}   {identity['id']} {identity['version']}   ·   {source}  {profile}"
        self.query_one("#event-summary", Static).update(summary)
        self.query_one("#cycle-hit").disabled = len(self.point.hits) < 2
        text = Text(event["label"], style="bold")
        text.append(f"   {event['start_s']:g} – {event['end_s']:g} s")
        if event.get("score") is not None:
            text.append(f"   ·   {doc['score_kind']} {event['score']:.6g}")
        if doc.get("windows"):
            column = doc["classes"].index(event["label"])
            scores = [w["values"][column] for w in doc["windows"]
                      if w.get("profile") == event.get("profile")
                      and w["start_s"] < event["end_s"] and event["start_s"] < w["end_s"]]
            if scores:
                lo, hi = min(scores), max(scores)
                bars = "▁▂▃▄▅▆▇█"
                step = ceil(len(scores) / 40)
                chart = "".join(bars[round(7 * (max(scores[i:i+step]) - lo) / (hi - lo or 1))]
                                for i in range(0, len(scores), step))
                text.append(f"\n{tr('Window scores')}   {lo:.4g}  {chart}  {hi:.4g}")
        for reason in event.get("evidence", []):
            text.append("\n" + reason)
        if hit.source.startswith("model_") and "decisions" in doc:
            text.append("\n")
            text.append(describe(doc, self.point, hit, tr))
        self.query_one("#inspector", Static).update(text)

    @on(events.Click, "#plot")
    def select_marker(self, event):
        x, y = event.offset
        targets = self.targets.get(y, [])
        if targets:
            self.select(min(targets, key=lambda pair: abs(x - pair[0]))[1])

    def select(self, index):
        self.index, self.detail = index, 0
        if self.audio:
            self.center = min(self.audio.duration, self.point.time)
            self.start_range(autoplay=self.audio.process is not None)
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

    def check_action(self, action, parameters):
        if action in ("seek", "volume", "loop", "speed", "scope"):
            return self.audio is not None
        return super().check_action(action, parameters)

    def action_listen(self):
        if self.audio:
            self.action_toggle()
            return
        self.audio = self.app.open_playback(self.folder)
        if self.audio is None:
            return
        self.center = min(self.audio.duration, self.point.time)
        self.add_class("previewing")
        self.set_interval(0.1, self.tick)
        self.start_range()
        self.call_after_refresh(self.draw)

    def action_scope(self):
        if self.center is None:
            self.center = min(self.audio.duration, self.point.time)
            self.start_range()
        else:
            self.action_full()

    def paint(self):
        audio, tr = self.audio, self.app.tr
        position = audio.position
        toggle = self.query_one("#preview-play", Button)
        label = "Space  " + tr("Pause" if audio.process is not None else "Play")
        if toggle.label.plain != label:
            toggle.label = label
        scope = self.query_one("#preview-scope", Button)
        label = "F " + tr("Full clip" if self.center is not None else "Excerpt")
        if scope.label.plain != label:
            scope.label = label
        self.query_one("#preview-loop").set_class(self.looping, "primary")
        progress = self.query_one("#preview-progress", Static)
        times = f"{stamp(position)} / {stamp(self.hi)}"
        settings = f"{audio.speed:g}×   {tr('Volume')} {audio.volume}%"
        width = max(4, progress.size.width - len(times) - len(settings) - 5)
        n = round(width * (position - self.lo) / max(self.hi - self.lo, 1e-6))
        meter = "━" * n + "●" + "─" * (width - n)
        progress.update(f"{times}  {meter}  {settings}")
        self.draw_playhead(position)

    def draw_playhead(self, position):
        if self.chart is None:
            return
        start, end, width, left = self.chart_range
        col = round((position - start) / (end - start) * (width - 1)) if start <= position <= end else None
        if col == self.playhead:
            return
        self.playhead = col
        chart = self.chart.copy()
        if col is not None:
            # The waveform follows the time axis and its left-hand label.
            offset = left + width + 1 + left + col
            chart.stylize("reverse " + self.app.current_theme.primary, offset, offset + 1)
        self.query_one("#plot", Static).update(chart)

    def action_web(self):
        self.dismiss((self.hit, self.point.time))
