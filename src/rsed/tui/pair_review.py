"""Listen to a paired snapshot and record a decision without leaving the review queue."""
from __future__ import annotations

from rich.text import Text
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Static

from ..comparisons import history
from .compare_panel import Pick
from .library import Choice
from .player import PlaybackScreen, stamp
from .timeline import envelope, waveform


class PairReview(PlaybackScreen):
    BINDINGS = [
        ("escape", "back", "Back"), ("left", "move(-1)", "Previous"), ("right,n", "move(1)", "Skip"),
        ("a", "side('a')", "Play alert A"), ("b", "side('b')", "Play alert B"),
        ("space", "listen", "Listen"), ("1", "vote('ok')", "Correct"),
        ("2", "vote('other_class')", "Wrong class"), ("3", "vote('bad')", "False alarm"),
        ("d", "vote('done')", "Done"), ("e", "edit", "Edit label"), ("w", "web", "Web review"),
        ("minus", "zoom(2)", "Zoom out"), ("plus,equals", "zoom(0.5)", "Zoom in"),
    ]

    def __init__(self, panel, position, play):
        super().__init__()
        self.panel = panel
        self.position = position
        self.autoplay = play
        self.span = 12
        self.loaded_slug = None
        self.peaks = None

    @property
    def index(self):
        return self.panel.indices_shown[self.position]

    @property
    def row(self):
        return self.panel.report["rows"][self.index]

    @property
    def clip(self):
        return self.panel.report["clips"][self.row["slug"]]

    def compose(self):
        tr = self.app.tr
        with VerticalScroll(classes="dialog", id="pair-inspector"):
            for key in ("title", "plot", "legend", "transport"):
                yield Static(id="pair-" + key, markup=False, classes="heading" if key == "title" else "")
            with Horizontal(classes="dialog-actions"):
                yield Button("Space " + tr("Listen"), action="screen.listen", id="pair-play", classes="primary", flat=True)
                yield Button("← " + tr("Previous"), action="screen.move(-1)", flat=True)
                yield Button("→ " + tr("Skip"), action="screen.move(1)", flat=True)
                yield Button("−", action="screen.zoom(2)", flat=True)
                yield Button("+", action="screen.zoom(0.5)", flat=True)
                yield Button("W Web", action="screen.web", tooltip=tr("Web review"), flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("A " + tr("Play alert A"), id="pair-listen-a", action="screen.side('a')", flat=True)
                yield Button("B " + tr("Play alert B"), id="pair-listen-b", action="screen.side('b')", flat=True)
            with Horizontal(id="pair-votes", classes="dialog-actions"):
                for i, (key, label) in enumerate((("ok", "Correct"), ("other_class", "Wrong class"),
                                                  ("bad", "False alarm")), 1):
                    yield Button(f"{i} {tr(label)}", action=f"screen.vote('{key}')", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield Button("D " + tr("Reviewed"), action="screen.vote('done')", flat=True)
                yield Button("E " + tr("Edit label"), action="screen.edit", flat=True, id="pair-edit")
                yield Button(tr("Esc  Close"), action="screen.back", flat=True)

    def on_mount(self):
        self.set_interval(.12, self.pulse)
        self.call_after_refresh(self.show_item)

    def on_resize(self, event):
        self.set_class(event.size.height < 30 or event.size.width < 90, "small")
        if self.is_mounted:
            self.call_after_refresh(self.draw)

    def pulse(self):
        if self.audio and self.audio.process:
            self.tick()

    def show_item(self):
        if self.audio:
            self.audio.pause()
            self.audio = None
        slug = self.row["slug"]
        if self.loaded_slug != slug:
            self.loaded_slug, self.peaks = slug, None
            path = self.app.store.path(slug) / "pcm.npy"

            def load():
                peaks = waveform(path)
                self.app.call_from_thread(self.loaded, slug, peaks)
            self.run_worker(load, thread=True)
        self.anchor = self.row["time"]
        for side in "ab":
            self.query_one("#pair-listen-" + side).disabled = self.row[side] is None
        self.query_one("#pair-votes").display = self.row["kind"] == "Needs judgment"
        self.query_one("#pair-edit").display = "event" in self.row
        self.draw()
        if self.autoplay:
            self.autoplay = False
            self.action_listen()

    def loaded(self, slug, peaks):
        if self.is_mounted and self.loaded_slug == slug:
            self.peaks = peaks
            self.draw()

    def draw(self):
        if not self.is_mounted or not self.query("#pair-plot"):
            return
        tr, theme = self.app.tr, self.app.current_theme
        row, clip = self.row, self.clip
        status = self.panel.progress.get(str(self.index), {})
        title = f"{self.position+1}/{len(self.panel.indices_shown)}   {tr(row['kind'])}   ·   {row['label']}   /   {row['slug']}"
        self.query_one("#pair-title", Static).update(title)
        width = max(12, self.query_one("#pair-inspector").content_size.width - 16)
        duration = max(clip["duration"], row["time"], row["a"] or 0, row["b"] or 0, .001)
        span = min(duration, self.span)
        lo = max(0, min(getattr(self, "anchor", row["time"]) - span/2, duration-span))
        hi = lo + span

        def column(t):
            return min(width-1, max(0, round((t-lo) / span * (width-1))))

        text = Text(" " * 12 + stamp(lo) + stamp(hi).rjust(width-len(stamp(lo))) + "\n")
        text.append(f"{tr('Audio'):<12}")
        peak_duration = max(.001, clip["duration"])
        audio_width = min(width, max(0, round(width * (min(hi, peak_duration)-lo)/span)))
        if audio_width:
            text.append(envelope(self.peaks, lo/peak_duration, min(1., hi/peak_duration), audio_width), theme.secondary)
        text.append(" " * (width - audio_width))
        legend = Text()
        for side, name in (("events", tr("Expected")), ("a", "A"), ("b", "B")):
            lane = ["─"] * width
            visible = []
            for item in clip[side]:
                if item["end"] <= lo or item["start"] >= hi:
                    continue
                for j in range(column(item["start"]), column(item["end"])+1):
                    lane[j] = "━"
                marker = item.get("time", item["start"])
                if lo <= marker <= hi:
                    lane[column(marker)] = "●"
                visible.extend(item.get("labels", [item.get("hazard")]))
            if side != "events" and row[side] is not None and lo <= row[side] <= hi:
                lane[column(row[side])] = "◆"
            elif side == "events" and "event" in row and lo <= row["time"] <= hi:
                lane[column(row["time"])] = "◆"
            text.append(f"\n{name:<12}")
            color = theme.primary if side == "b" else theme.secondary if side == "a" else theme.foreground
            text.append("".join(lane), color)
            if side != "events":
                model = self.panel.report["settings"]["left" if side == "a" else "right"]
                t = "—" if row[side] is None else f"{row[side]:.2f}s"
                if ("event" in row and self.panel.settings.deadline and row[side] is not None
                        and row[side] - row["time"] > self.panel.settings.deadline):
                    t += " " + tr("late")
                legend.append(f"{name}  {model}   {t}   ", color)
                legend.append(", ".join(dict.fromkeys(visible)) + "\n")
        legend.append(tr("◆ Selected   ● Nearby   ━ Interval"))
        if status:
            legend.append("   ✓ " + tr(status["decision"]) + " " + (status.get("label") or ""))
        self.chart = text
        self.chart_range = lo, hi, width
        self.query_one("#pair-plot", Static).update(text)
        self.query_one("#pair-legend", Static).update(legend)
        self.paint()

    def paint(self):
        playing = self.audio and self.audio.process is not None
        button = self.query_one("#pair-play", Button)
        button.label = "Space " + self.app.tr("Pause" if playing else "Listen")
        status = self.query_one("#pair-transport", Static)
        if not self.audio:
            status.update("")
            return
        pos = self.audio.position
        status.update(f"{stamp(pos)}   /   {stamp(self.audio.duration)}")
        chart = self.chart.copy()
        lo, hi, width = self.chart_range
        if lo <= pos <= hi:
            column = round((pos - lo) / (hi - lo) * (width - 1))
            for line in range(1, 5):
                offset = line * (width + 13) + 12 + column
                chart.stylize("reverse", offset, offset + 1)
        self.query_one("#pair-plot", Static).update(chart)

    def action_side(self, side):
        t = self.row[side]
        if t is None:
            return
        if not self.audio:
            self.audio = self.app.open_playback(self.app.store.path(self.row["slug"]))
        if self.audio:
            self.center = self.anchor = min(self.audio.duration, t)
            self.draw()
            self.start_range()

    def action_zoom(self, factor):
        self.span = max(1., min(self.clip["duration"] * 2, self.span * factor))
        self.draw()

    def action_move(self, delta):
        self.position = (self.position + delta) % len(self.panel.indices_shown)
        self.show_item()

    def action_back(self):
        self.dismiss(self.position)

    def action_listen(self):
        if self.audio:
            self.action_toggle()
            return
        self.audio = self.app.open_playback(self.app.store.path(self.row["slug"]))
        if self.audio:
            self.center = min(self.audio.duration, self.row["time"])
            self.start_range()

    def action_web(self):
        row = self.row
        side = 0 if row["b"] is None and row["a"] is not None else 1
        filename = self.clip["paths"][side]
        if self.audio:
            self.audio.pause()
        when = row["b" if side else "a"]
        self.dismiss((self.position, filename, row["time"] if when is None else when, row["slug"]))

    def action_edit(self):
        if "event" not in self.row:
            return
        labels = self.panel.report["identities"][0]["labels"]
        self.app.push_screen(Pick(self.app.tr("Edit label"), [(k, k) for k in labels], self.row["label"]),
                             lambda value: self.action_vote("edit", value) if value else None)

    def action_vote(self, decision, label=None):
        if decision not in ("done", "edit") and self.row["kind"] != "Needs judgment":
            return
        if self.audio:
            self.audio.pause()
        if decision == "done":
            self.save_decision(decision, label)
            return
        tr = self.app.tr
        action = tr("Change the reference label") if label else tr("Save this judgment for B only")
        message = f"{self.row['slug']} · {self.row['time']:.2f}s\n{self.row['label']} → {label or tr(decision)}"
        self.app.push_screen(Choice(action, message, [("save-review", "Save")]),
                             lambda answer: self.save_decision(decision, label) if answer else None)

    def save_decision(self, decision, label):
        p = self.panel
        try:
            p.progress = history.review(self.app.store, p.folder, p.report, p.progress, self.index, decision, label=label)
        except (OSError, ValueError, KeyError, IndexError) as exc:
            self.notify(self.app.tr.error(str(exc)), severity="error", markup=False)
            return
        if decision != "done":
            self.app.local.clear()
        for delta in range(1, len(p.indices_shown)+1):
            next_pos = (self.position + delta) % len(p.indices_shown)
            if str(p.indices_shown[next_pos]) not in p.progress:
                self.position = next_pos
                self.show_item()
                return
        self.notify(self.app.tr("Review complete"))
        self.action_back()
