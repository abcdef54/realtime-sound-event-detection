"""RSED terminal workspace. Settings are local to this device."""
from __future__ import annotations

import errno
import os
from pathlib import Path
from threading import Event
from time import monotonic, time

from rich.text import Text
from textual import events, on
from textual.app import App
from textual.widgets import Button, ContentSwitcher, DataTable, Static

from ..detector import DetectorSpec, FeatureLayout, bundle_names, bundle_path
from ..recordings import RecordingStore
from ..packages import discover, install_package, remove_package
from . import benchmark, services as svc
from .browser import DetectorPicker
from .connection import AUTO, ConnectionIssue, NO_BOARD
from .comparison import compare_alerts, export_alerts
from .controls import COMMANDS, GRAPHITE, PAGES, PAPER, CommandMenu, Details, Prompt, translate_buttons
from .events import group_events
from .timeline import Timeline
from .i18n import Translator, search_text
from .library import Choice, LibraryActions, removed_clips
from .microphone import LiveMic
from .player import Playback, Player
from .preferences import LocalState
from .queue_panel import QueuePanel
from .review import ReviewSession
from .settings import PortPicker
from .views import alert_table, by_sound, recall_chart, sound, translate_workspace, workspace
from .workspace import WorkspaceActions, duration as display_duration

NEXT_VIEW = {"both": "pc", "pc": "board", "board": "both"}
VIEW_ACTION = {"pc": "Show PC only", "board": "Show ESP32 only", "both": "Compare PC + ESP32"}


class RsedApp(WorkspaceActions, LibraryActions, App):
    TITLE = "RSED"
    CSS_PATH = "app.tcss"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = ([(str(i), f"page({i})", name) for i, name in enumerate(PAGES, 1)]
                + [(cmd.key, "run_shortcut" if action == "detect" else action, cmd.label) for action, cmd in COMMANDS.items()]
                + [("ctrl+p", "help", "Commands")])

    def __init__(self, model: str | None = None, store: str = "real_life", port: str | None = None,
                 theme: str | None = None, lang: str | None = None, *, state_dir: Path | None = None):
        super().__init__()
        self.register_theme(PAPER)
        self.register_theme(GRAPHITE)
        self.state_dir = state_dir
        self.state = LocalState(state_dir)
        prefs = self.state.prefs
        self.theme = theme or prefs.theme
        self.tr = Translator(lang or prefs.lang)
        self.mic = LiveMic()
        self.tasks_panel = QueuePanel()
        self.before_queue = 3
        self.model = model or prefs.model
        self.store = RecordingStore.named(store)
        self.review = ReviewSession(self.store)
        self.review_pending = False
        self.port = port or prefs.port
        self.page = 1
        self.slug = None
        self.filter_text = ""
        self.source = "both"
        self.diff_only = False
        self.alerts = []
        self.groups = []
        self.documents = {}
        self.available = set()
        self.profile = prefs.profile
        self.aware = prefs.aware
        self.deadline = prefs.deadline
        self.modified = {}
        self.score_sort = None
        self.clip_sort = None
        self.removed = []
        self.alert_selection = None
        self.archive = {}
        self.local = {}
        self.busy = False
        self.cancel = Event()
        self.job_name = ""
        self.board_info = {}
        self.missing_port = False
        self.connection_hint = ""
        self.checking_usb = False
        self.retry_usb_after = 0.
        self.last_replay = None
        self.specs = {}
        self.packages = {}
        self.scores = []
        self.clips = {}

    def compose(self):
        yield from workspace(self.mic, self.tasks_panel)

    def on_unmount(self) -> None:
        self.review.close()

    def on_mount(self) -> None:
        self.translate()
        self.action_reload()
        self.action_page(1)
        self.report_config_error()
        self.set_interval(3, self.watch_board)

    def translate(self) -> None:
        translate_workspace(self, self.tr)
        self.navigation(self.size.width)
        for name, columns in {
            "models": ("Detector", "Backbone", "Features", "Profiles"),
            "clips": ("Recording", "Length", "PC", "ESP32", "Video"),
            "scores": ("Detector", "Run", "Found", "Recall", "Precision", "F1"),
        }.items():
            grid = self.query_one("#" + name, DataTable)
            grid.clear(columns=True)
            grid.add_columns(*(self.tr(label) for label in columns))

    def action_language(self) -> None:
        if self.busy:
            self.notify(self.tr("Switch languages once the task finishes."))
            return
        cursors = {name: self.query_one("#" + name, DataTable).cursor_row for name in ("models", "scores", "events")}
        self.tr = Translator("vi" if self.tr.lang == "en" else "en")
        self.remember(lang=self.tr.lang)
        self.translate()
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        for name, row in cursors.items():
            self.query_one("#" + name, DataTable).move_cursor(row=row, animate=False)
        self.action_page(self.page)
        self.status(self.tr("English   ·   Press G to switch languages"))

    def navigation(self, width: int) -> None:
        names = PAGES if width >= 94 else ("Start", "Models", "Audio", "Scores", "USB", "Mic")
        if width < 72:
            names = ("Start", "Model", "Clips", "Scores", "USB", "Mic")
        gap = " " if width < 72 else "  "
        for i, item in enumerate(self.screen_stack[0].query("#nav Button"), 1):
            item.label = f"{i}{gap}{self.tr(names[i - 1])}"

    def on_resize(self, event) -> None:
        root = self.screen_stack[0]
        root.set_class(event.size.width < 100 or event.size.height < 30, "small")
        root.set_class(event.size.width < 81, "narrow")
        root.set_class(event.size.width < 78, "compact")
        self.navigation(event.size.width)
        if self.specs and self.screen is root:
            self.dashboard(event.size.width)
            self.render_alerts()
            self.shortcuts()

    @property
    def browsing_detections(self):
        return self.page == 3 and self.focused is not None and self.focused.id == "events"

    @on(events.DescendantFocus, "#events")
    @on(events.DescendantBlur, "#events")
    def update_detection_hints(self):
        self.call_after_refresh(self.shortcuts)
        self.call_after_refresh(self.stop_control)

    def shortcuts(self) -> None:
        if self.browsing_detections:
            self.query_one("#keys", Static).update(self.tr("Esc Recordings   Enter Timeline   Space Listen"))
            return
        if self.page == 7:
            self.query_one("#keys", Static).update(self.tr("Enter Results   D Log   F6 Back"))
            return
        if self.busy:
            stop = ("Esc Save   X Discard" if self.mic.recording and self.page == 6 else
                    "Esc  Stop & save" if self.mic.recording else "Esc to stop" if self.job_name else "")
            if self.tasks_panel.running:
                stop = "F6 Queue   Esc Pause"
            self.query_one("#keys", Static).update(self.tr("1–6 Pages") + "   " + self.tr(stop))
            return
        mic = "Esc Save   X Discard" if self.mic.recording else "R Record   F5 Inputs"
        recordings = ("Enter Alerts   V Switch view" if len(self.available) == 2 else
                      "Space Listen   Enter Alerts" if self.available else
                      "Space Listen   R Run on PC" if self.slug else "A Add file   S Run sample")
        actions = ("A Add file   M Mic   S Sample", "↑↓ Browse   Enter Select", recordings,
                   "C Class   T Time   P Profile", "U Read   Y Replay" if "pc" in self.available else "U Check board   O Port", mic)
        parts = [self.tr("1–6 Pages"), self.tr(actions[self.page - 1]), self.tr("? Commands"), self.tr("Q Quit")]
        focus = self.tr("F1 Help")
        if len("   ".join(parts + [focus])) <= self.size.width - 4:
            parts.insert(1, focus)
        elif len("   ".join(parts)) > self.size.width - 2:
            parts.remove(self.tr("? Commands"))
        self.query_one("#keys", Static).update("   ".join(parts))

    def status(self, message: str) -> None:
        bar = self.query_one("#status", Static)
        bar.set_class(self.busy, "working")
        bar.update(message)
        self.stop_control()

    def stop_control(self) -> None:
        stop = self.query_one("#stop", Button)
        label = self.tr("Esc  Stop & save") if self.mic.recording else self.tr("Esc  Stop")
        if self.tasks_panel.running:
            label = self.tr("Esc  Pause")
        if self.browsing_detections:
            label = label.removeprefix("Esc  ")
        if stop.label.plain != label:
            stop.label = label
            stop.refresh(layout=True)
        stop.set_class(bool(self.busy and self.job_name and not (self.mic.recording and self.page == 6)), "running")

    def action_help(self) -> None:
        if self.busy:
            self.notify(self.tr("Esc stops a run. Open commands once the task finishes."))
            return

        async def execute(action):
            if action and action.startswith("queue-"):
                self.tasks_panel.action_command(action.removeprefix("queue-"))
            elif action:
                await self.run_action(action)
        self.push_screen(CommandMenu(), execute)

    def command_label(self, action: str) -> str:
        """Name the next action in both the toolbar and the command menu."""
        if action == "queue" and self.page == 7:
            return self.tr("Back")
        if action == "theme_switch":
            return self.tr("Light" if self.theme == GRAPHITE.name else "Dark")
        if len(self.available) == 2:
            if action == "view":
                return self.tr(VIEW_ACTION[NEXT_VIEW[self.source]])
            if action == "differences" and self.source == "both" and self.diff_only:
                return self.tr("Show all alerts")
        return self.tr(COMMANDS[action].label)

    def action_theme_switch(self) -> None:
        self.theme = GRAPHITE.name if self.theme == PAPER.name else PAPER.name
        self.remember(theme=self.theme)
        translate_buttons(self, "#theme-switch")
        self.dashboard()
        self.status(self.tr("Dark mode on" if self.theme == GRAPHITE.name else "Light mode on"))

    def on_key(self, event) -> None:
        if event.key == "escape" and self.browsing_detections:
            event.prevent_default()
            event.stop()
            self.query_one("#clips", DataTable).focus()
            return
        # Queue shortcuts also work when Tab has moved focus into the header or footer.
        if self.page == 7 and self.screen is self.screen_stack[0] and event.key in self.tasks_panel.shortcuts:
            event.prevent_default()
            event.stop()
            self.tasks_panel.action_command(self.tasks_panel.shortcuts[event.key])

    def action_queue(self) -> None:
        if self.page == 7:
            self.action_page(self.before_queue)
        else:
            self.before_queue = self.page
            self.action_page(7)

    def action_page(self, page: int) -> None:
        self.page = page
        translate_buttons(self, "#open-queue")
        self.query_one(ContentSwitcher).current = f"page-{page}"
        for i, item in enumerate(self.query("#nav Button"), 1):
            item.set_class(i == page, "current")
        if page == 7:
            self.tasks_panel.open()
        elif page == 6:
            self.mic.activate()
        else:
            focus = ("#add", "#models", "#clips", "#scores", "#probe")[page - 1]
            self.query_one(focus).focus()
        self.stop_control()
        self.sync_controls()
        if page == 5:
            self.call_after_refresh(self.watch_board)

    def action_reload(self) -> None:
        if self.busy:
            return
        if self.page == 6:
            self.mic.activate(refresh=True)
            return
        self.tasks_panel.queue.reload()
        self.packages, warnings = discover()
        for warning in warnings:
            self.notify(warning, severity="warning", markup=False)
        self.specs.clear()
        for name in bundle_names():
            try:
                path = bundle_path(name)
                spec = DetectorSpec.load(path)
                self.specs[name] = (spec, FeatureLayout.load(path / spec.feature_metadata).width)
            except (OSError, ValueError, KeyError) as exc:
                self.notify(f"{name}: {exc}", severity="error", markup=False)
        self.removed = removed_clips(self.store)
        self.clips.clear()
        self.modified.clear()
        for slug in self.store.slugs():
            try:
                meta = self.store.meta(slug)
                if isinstance(meta.get("duration"), (int, float)):
                    self.modified[slug] = self.store.path(slug).stat().st_mtime
                    self.clips[slug] = meta
            except (OSError, ValueError, AttributeError):
                self.notify(self.tr("Skipped invalid recording {slug}", slug=slug), severity="warning", markup=False)
        self.archive.clear()
        self.local.clear()
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        self.show_device()
        if self.page == 7:
            self.tasks_panel.rebuild()
        self.status(self.tr("Ready    /    {path}    /    {count} recordings", path=self.store.root, count=len(self.clips)))

    def dashboard(self, screen_width: int | None = None) -> None:
        screen_width = screen_width or self.size.width
        self.recent_activity()
        active = f"{self.model}   /   {self.store.name}" if screen_width >= 106 else self.model
        self.query_one("#active", Static).update(active if screen_width >= 90 else "")
        summary = Text()
        if self.model in self.specs:
            spec, _ = self.specs[self.model]
            summary.append(f"{spec.name}\n", "bold")
            summary.append(self.tr("{types} sound types", types=len(spec.keys)) + "\n")
            summary.append(" + ".join(self.tr(svc.PROFILES.get(site, site)) for site in spec.sites))
        else:
            summary.append(self.tr("Unavailable. Choose a detector on page 2."))
        self.query_one("#summary", Static).update(summary)
        device = self.tr("Last USB check OK") if self.board_info else self.tr("USB not checked")
        self.query_one("#library", Static).update(
            self.tr("{clips} recordings\n{device}\nF3  System check", clips=len(self.clips), device=device))
        data = [s for s in self.scores if s.model == self.model and s.source in ("PC", "ESP32")]
        self.query_one("#chart-title", Static).update(f"{self.tr('Published recall')}   /   {self.mode} {self.deadline}")
        self.query_one("#recall", Static).update(recall_chart(data, screen_width, self.current_theme, self.tr))

    def fill_models(self) -> None:
        grid = self.query_one("#models", DataTable)
        grid.clear()
        for name, (spec, width) in self.specs.items():
            title = Text(("● " if self.model == name else "  ") + name, "bold" if self.model == name else "")
            grid.add_row(title, spec.backbone, width, ", ".join(self.tr(svc.PROFILES.get(s, s)) for s in spec.sites), key=name)
        for name, doc in self.packages.items():
            grid.add_row(Text("  " + name), "—", "—", self.tr("Inspection only"), key=name)
        self.query_one("#remove-detector", Button).disabled = True
        if self.model in self.specs:
            grid.move_cursor(row=list(self.specs).index(self.model), animate=False)

    @on(DataTable.RowHighlighted, "#models")
    def show_model(self, event: DataTable.RowHighlighted) -> None:
        name = event.row_key.value
        self.query_one("#remove-detector", Button).disabled = name not in self.packages
        self.query_one("#model-scores", Button).disabled = name in self.packages
        if name in self.packages:
            self.query_one("#details", Static).update(self.package_details(name))
        if name in self.specs:
            spec, _ = self.specs[name]
            self.query_one("#details", Static).update(
                self.tr("{name}   ·   {window:g} s window / {hop:g} s hop\nSounds   {sounds}\nHeads    {heads}",
                        name=spec.name, window=spec.window_seconds, hop=spec.hop_seconds,
                        sounds=", ".join(self.tr(sound(k)) for k in spec.keys), heads=", ".join(spec.heads)))

    @on(DataTable.RowSelected, "#models")
    def select_model(self, event: DataTable.RowSelected) -> None:
        if self.busy:
            return
        name = event.row_key.value
        if name in self.packages:
            self.push_screen(Details(name, Text(self.package_details(name))))
            return
        if name not in self.specs:
            return
        self.model = name
        self.remember(model=self.model)
        self.source = "both"
        self.diff_only = False
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        self.status(self.tr("Selected {model}. Press 3 to choose a recording.", model=self.model))

    def package_details(self, name):
        doc = self.packages[name]
        audio = doc["audio"]
        return (f"{doc['name']} {doc['version']}   ·   {doc['runtime']}   ·   {audio['sample_rate']} Hz\n"
                + self.tr("Installed for inspection. Inference is unavailable.") + "\n" + ", ".join(doc["labels"]))

    def highlighted_model(self):
        grid = self.query_one("#models", DataTable)
        return grid.ordered_rows[grid.cursor_row].key.value if grid.row_count else None

    def action_install_detector(self):
        if self.busy:
            return
        self.action_page(2)

        def installed(doc, path):
            recent = [str(path.parent), *self.state.prefs.package_folders]
            self.remember(package_folders=tuple(dict.fromkeys(recent))[:6])
            self.action_reload()
            grid = self.query_one("#models", DataTable)
            if self.page == 2 and doc["id"] in self.packages:
                grid.move_cursor(row=grid.get_row_index(doc["id"]), animate=False)
                grid.focus()
            self.status(self.tr("Installed for inspection. Inference is unavailable."))

        def install(paths):
            if paths:
                path = paths[0]
                self.start_job(self.tr("Checking detector package"),
                               lambda: install_package(path), lambda doc: installed(doc, path))

        self.push_screen(DetectorPicker(self.state.prefs.package_folders), install)

    def action_remove_detector(self):
        if self.busy or self.page != 2:
            return
        name = self.highlighted_model()
        if name not in self.packages:
            self.notify(self.tr("Select an external detector first."))
            return

        def remove(confirmed):
            if confirmed:
                try:
                    remove_package(name)
                except (OSError, ValueError) as exc:
                    self.notify(str(exc), severity="error", markup=False)
                self.action_reload()

        self.push_screen(Choice(self.tr("Remove {name}?", name=name),
                                self.tr("Recordings and saved results will stay on disk."),
                                [("remove-package", "Remove")]), remove)

    def fill_clips(self) -> None:
        grid = self.query_one("#clips", DataTable)
        grid.clear()
        visible = []
        window = self.specs[self.model][0].window_seconds if self.model in self.specs else 0
        query = search_text(self.filter_text)
        clips = list(self.clips.items())
        if self.clip_sort:
            field, reverse = self.clip_sort
            clips.sort(key=lambda pair: self.clip_value(pair[0], pair[1], field), reverse=reverse)
        for slug, meta in clips:
            if query and query not in search_text(f"{slug} {meta.get('title', '')}"):
                continue
            visible.append(slug)
            results = ["✓" if self.store.model_file(slug, key).exists() else "—"
                       for key in (self.model, self.model + "_board")]
            duration = meta["duration"]
            length = f"{duration:.3f}s" if duration < window else display_duration(duration)
            name = Text(meta.get("title") or slug)
            name.truncate(32, overflow="ellipsis")
            grid.add_row(name,
                         length, *results, "✓" if meta.get("video") else "—", key=slug)
        if self.slug not in visible:
            self.slug = visible[0] if visible else None
        if self.slug:
            grid.move_cursor(row=visible.index(self.slug), animate=False)
        self.show_alerts()

    @on(DataTable.RowHighlighted, "#clips")
    def highlight_clip(self, event: DataTable.RowHighlighted) -> None:
        if (event.cursor_row == event.data_table.cursor_row and event.data_table.row_count
                and self.slug != event.row_key.value):
            self.slug = event.row_key.value
            self.show_alerts()

    @on(DataTable.RowSelected, "#clips")
    def focus_alerts(self) -> None:
        table = self.query_one("#events", DataTable)
        if table.row_count:
            table.focus()

    @on(DataTable.RowSelected, "#events")
    def inspect_alert(self) -> None:
        self.action_timeline()

    def action_timeline(self):
        if not self.groups or not self.slug:
            self.notify(self.tr("No visible alerts to inspect."))
            return
        grid = self.query_one("#events", DataTable)
        row = int(grid.ordered_rows[grid.cursor_row].key.value)
        screen = Timeline(self.groups, self.documents, self.store.path(self.slug),
                          self.clips[self.slug]["duration"], row, self.profile)

        def open_hit(selected):
            if selected:
                hit, timestamp = selected
                self.open_review(hit.source, hit.profile, timestamp)

        self.push_screen(screen, open_hit)

    def visible_alerts(self):
        table = self.query_one("#events", DataTable)
        return [self.alerts[int(row.key.value)] for row in table.ordered_rows]

    def selected_alert(self):
        rows = self.visible_alerts()
        index = self.query_one("#events", DataTable).cursor_row
        return rows[index] if 0 <= index < len(rows) else None

    def action_listen(self):
        if (self.busy and not self.tasks_panel.running) or not self.slug:
            if not self.busy:
                self.notify(self.tr("Select or import a recording first."))
            return
        alert = self.selected_alert() if self.focused is self.query_one("#events") else None
        audio = self.open_playback(self.store.path(self.slug))
        if audio:
            title = self.clips[self.slug].get("title") or self.slug
            self.push_screen(Player(audio, title, [a.time for a in self.visible_alerts()], alert.time if alert else None))

    def open_playback(self, folder: Path) -> Playback | None:
        try:
            return Playback(folder / "pcm.npy", self.state.prefs.volume)
        except (OSError, ValueError, EOFError) as exc:
            self.log_message(str(exc))
            self.notify(self.tr.error(str(exc)), severity="error", markup=False)
            return None

    def padding_note(self, slug: str | None, model: str) -> str:
        if slug not in self.clips or model not in self.specs:
            return ""
        duration = self.clips[slug]["duration"]
        window = self.specs[model][0].window_seconds
        if not 0 < duration < window:
            return ""
        ms = round((window - duration) * 1000)
        return self.tr("Detection adds {ms} ms of silence", ms=ms or "<1")

    def show_alerts(self) -> None:
        self.show_device()
        count = self.query_one("#clips", DataTable).row_count
        title = self.tr("Recordings   /   {visible} of {total}", visible=count, total=len(self.clips))
        note = self.padding_note(self.slug, self.model)
        self.query_one("#recording-title", Static).update("    /    ".join(filter(None, (title, note, self.filter_text))))
        docs = {}
        if self.slug:
            for source, suffix in (("pc", ""), ("board", "_board")):
                doc = svc.read_json(self.store.model_file(self.slug, self.model + suffix))
                if isinstance(doc.get("episodes"), dict):
                    docs[source] = doc
        self.documents = docs
        self.available = set(docs)
        self.alerts = compare_alerts(docs.get("pc", {}), docs.get("board", {}))
        self.render_alerts()
        self.sync_controls()

    def render_alerts(self) -> None:
        paired = len(self.available) == 2
        view = self.source if paired else next(iter(self.available), "pc")
        comparing = view == "both" and paired
        grid = self.query_one("#events", DataTable)
        self.query_one("#results-bar").set_class(paired, "paired")
        if paired:
            translate_buttons(self, "#alert-controls Button")
        padding = 2 if self.size.width < 100 or self.size.height < 30 else 6
        width = min(self.size.width, 126) - padding
        selection = (self.model, self.slug, view, self.diff_only)
        previous = grid.cursor_row if selection == self.alert_selection else 0
        self.alert_selection = selection
        self.groups = group_events(self.alerts, view, self.diff_only)
        self.query_one("#timeline").disabled = not self.groups
        totals = alert_table(grid, self.alerts, view, self.diff_only, width, self.tr, self.groups)
        if grid.row_count:
            grid.move_cursor(row=min(previous, grid.row_count - 1), animate=False)
        grid.display = bool(grid.row_count)
        label = self.query_one("#selected", Static)
        if not self.available:
            if self.slug:
                label.update(self.tr("No results yet. R runs on PC, B runs on PC + ESP32."))
            elif self.filter_text:
                label.update(self.tr("No results. Clear the search with /."))
            else:
                label.update(self.tr("A  Add file   ·   S  Run sample"))
            return

        device = "PC" if view == "pc" else "ESP32"
        label.update(totals if comparing else f"{device}   /   {totals}")

    def action_view(self) -> None:
        self.action_page(3)
        if len(self.available) == 2:
            self.source = NEXT_VIEW[self.source]
            self.diff_only = False
            self.render_alerts()
        else:
            self.notify(self.tr("Run both devices with B to compare their alerts."))

    def action_differences(self) -> None:
        self.action_page(3)
        if len(self.available) != 2:
            self.notify(self.tr("Run both devices with B to compare their alerts."))
            return
        self.source = "both"
        self.diff_only = not self.diff_only
        self.render_alerts()
        self.status(self.tr("Match requires the same start time, profile and set of sound types."))

    def action_export(self) -> None:
        if self.page == 6 and self.mic.recording:
            self.action_discard_mic()
            return
        if self.busy:
            return
        if not self.slug or not self.available:
            self.notify(self.tr("Select a recording with results first."))
            return
        try:
            path = export_alerts(self.store.path(self.slug), self.model, self.alerts, paired=len(self.available) == 2)
        except OSError as exc:
            self.notify(str(exc), severity="error", markup=False)
        else:
            self.push_screen(Details(self.tr("Saved all alerts"), Text(f"{path}\n\n")))

    def action_filter(self) -> None:
        if self.busy and not self.tasks_panel.running:
            return

        def update(value):
            if value is not None:
                self.filter_text = value
                self.fill_clips()
                self.action_page(3)
        self.push_screen(Prompt("Find recordings", "Search by title or ID. Leave blank to show all.", self.filter_text), update)

    def action_review(self) -> None:
        if self.busy and not (self.tasks_panel.running and self.available):
            return
        if not self.slug:
            self.notify(self.tr("Select or import a recording first."))
            return
        if not self.available:
            self.run_pc(both=False, review=True)
            return
        alert = self.selected_alert()
        board = ("pc" not in self.available or (self.source == "board" and "board" in self.available)
                 or (alert and not alert.pc and "board" in self.available))
        self.open_review("board" if board else "pc", alert.profile if alert else self.profile,
                         alert.time if alert else None)

    def open_review(self, device, profile, timestamp, *, event_index=None):
        slug = self.slug
        source = device if device.endswith(".json") else self.model + ("_board" if device == "board" else "")

        def opened(result):
            url, launched = result
            self.status(f"{self.tr('Web UI running')}   /   {url.split('?')[0]}   ·   {self.tr('Keep RSED open')}")
            if not launched:
                self.push_screen(Details(self.tr("Open this address in your browser"), Text(f"{url}\n\n{self.tr('Keep RSED open')}.\n")))

        def launch():
            if event_index is not None:
                return self.review.open(slug, source, profile, timestamp, event_index=event_index)
            return self.review.open(slug, source, profile, timestamp)

        if self.review_pending:
            return
        if self.tasks_panel.running:
            self.review_pending = True

            def browse():
                try:
                    result = launch()
                except Exception as exc:
                    self.call_from_thread(self.notify, self.tr.error(str(exc)), severity="error", markup=False)
                else:
                    self.call_from_thread(opened, result)
                finally:
                    self.call_from_thread(setattr, self, "review_pending", False)

            self.run_worker(browse, thread=True, group="web-review")
        else:
            self.start_job(self.tr("Opening web review"), launch, opened)

    def action_microphone(self) -> None:
        self.action_page(6)

    def action_run_shortcut(self) -> None:
        if self.page == 6:
            self.action_record_mic()
        else:
            self.action_detect()

    def action_record_mic(self) -> None:
        if self.busy:
            self.notify(self.tr("A task is already running."))
            return
        device = self.mic.begin()
        if device is None:
            return
        self.shortcuts()

        def saved(slug):
            if not slug:
                self.status(self.tr("No recording saved."))
                return
            self.modified[slug] = time()
            self.clips[slug] = self.store.meta(slug)
            self.filter_text = ""
            self.display_run(slug, "pc")
            self.dashboard()
            message = self.tr("Saved {slug}   ·   {count} alerts   ·   3  Recordings   ·   W  Web UI",
                              slug=slug, count=len(self.alerts))
            self.mic.message(message)
            self.status(self.tr("Microphone off. Press R to start again.") if self.page == 6 else message)

        self.start_job(self.tr("Live mic"), lambda: self.mic.capture(device), saved, can_stop=True)

    def action_discard_mic(self) -> None:
        self.mic.finish(discard=True)

    def imported(self, slug: str) -> None:
        self.modified[slug] = time()
        self.filter_text = ""
        self.clips[slug] = self.store.meta(slug)
        self.slug = slug
        self.source, self.diff_only = "pc", False
        self.fill_clips()
        self.dashboard()
        self.action_page(3)
        self.status(self.tr("Ready. Press R to run on PC or B to run on PC and ESP32-S3."))

    def action_sample(self) -> None:
        def prepared(slug):
            self.imported(slug)
            self.action_detect()
        self.start_job(self.tr("Preparing sample"), lambda: svc.import_audio(self.store, svc.SAMPLE, unique=True), prepared)

    def action_detect(self) -> None:
        self.run_pc(both=False)

    def action_both(self) -> None:
        self.run_pc(both=True)

    def run_pc(self, *, both: bool, review: bool = False) -> None:
        self.action_page(3)
        if not self.slug:
            self.notify(self.tr("Press A to import a recording first."))
            return
        slug, model = self.slug, self.model

        def complete(doc):
            self.display_run(slug, "pc")
            if review and not self.cancel.is_set():
                self.action_review()
            elif both and not self.cancel.is_set():
                self.replay(slug, paired=True)
            else:
                counts = "   ·   ".join(f"{self.tr(svc.PROFILES.get(k, k))} {len(v)}" for k, v in doc["episodes"].items())
                self.status(f"{self.tr('PC alerts')}   /   {counts}   /   {slug}")

        stage = "1/2  PC" if both else "PC"
        self.start_job(f"{stage}   /   {model}   /   {slug}",
                       lambda: svc.detect(self.store, slug, model, self.progress), complete, can_stop=True)

    def display_run(self, slug: str, source: str) -> None:
        self.modified[slug] = time()
        self.slug, self.source, self.diff_only = slug, source, False
        self.recent_activity()
        self.fill_clips()
        if self.local.pop(self.model, None) is not None:
            self.fill_scores()

    @property
    def mode(self) -> str:
        return self.tr("Class-aware" if self.aware else "Class-agnostic")

    @property
    def metric(self) -> str:
        return ("class_aware" if self.aware else "class_agnostic") + ("_any" if self.deadline == "@any" else "_at_5s")

    def action_deadline(self) -> None:
        self.deadline = "@5s" if self.deadline == "@any" else "@any"
        self.update_benchmark()

    def action_mode(self) -> None:
        self.aware = not self.aware
        self.update_benchmark()

    def action_profile(self) -> None:
        self.profile = "hospital" if self.profile == "home" else "home"
        self.update_benchmark()

    def update_benchmark(self) -> None:
        self.remember(profile=self.profile, aware=self.aware, deadline=self.deadline)
        grid = self.query_one("#scores", DataTable)
        selected = self.rows[grid.cursor_row] if self.rows else None
        self.fill_scores()
        if selected:
            for index, row in enumerate(self.rows):
                if (row.model, row.source) == (selected.model, selected.source):
                    grid.move_cursor(row=index, animate=False)
                    break
        self.action_page(4)

    def fill_scores(self) -> None:
        kind = self.tr("Correct sound type") if self.aware else self.tr("Any sound type")
        timing = self.tr("no delay limit") if self.deadline == "@any" else self.tr("within 5 s of the event start")
        self.query_one("#metric-title", Static).update(f"{self.tr('Event recall')}   /   {kind}, {timing}")
        self.query_one("#deadline", Button).label = f"T  {self.deadline}"
        self.query_one("#mode", Button).label = f"C  {self.mode}"
        self.query_one("#profile", Button).label = f"P  {self.tr(svc.PROFILES[self.profile])}"
        if self.metric not in self.archive:
            self.archive[self.metric] = benchmark.published(self.metric)
        self.scores = list(self.archive[self.metric])
        for model, runs in self.local.items():
            for source, (report, verdict) in runs.items():
                self.scores.extend(benchmark.scores(model, source, report, verdict, self.metric))
        self.dashboard()
        grid = self.query_one("#scores", DataTable)
        grid.clear()
        self.rows = sorted((s for s in self.scores if s.profile == self.profile),
                           key=lambda s: (s.model != self.model, not s.source.startswith("Local"),
                                          -(s.recall or 0), s.model, s.source))
        if self.score_sort:
            field, reverse = self.score_sort
            self.rows.sort(key=lambda row: getattr(row, field) or 0, reverse=reverse)
            self.rows.sort(key=lambda row: getattr(row, field) is None)
        if len({row.events for row in self.rows}) > 1:
            title = self.query_one("#metric-title", Static)
            title.update(str(title.content) + "   ·   " + self.tr("Different event counts"))
        for index, score in enumerate(self.rows):
            grid.add_row(score.model, self.tr(score.source), f"{score.hits}/{score.events}", self.tr.percent(score.recall),
                         self.tr.percent(score.precision), self.tr.percent(score.f1), key=str(index))
        if not self.rows:
            self.query_one("#score-info", Static).update(self.tr("No scores here yet. Press E to score labeled recordings."))

    @on(DataTable.HeaderSelected, "#scores")
    def score_header(self, event):
        self.sort_scores(event.column_index)

    def sort_scores(self, column):
        field = ("model", "source", "hits", "recall", "precision", "f1")[column]
        reverse = not self.score_sort[1] if self.score_sort and self.score_sort[0] == field else column >= 2
        self.score_sort = field, reverse
        self.update_benchmark()
        name = list(self.query_one("#scores", DataTable).columns.values())[column].label.plain
        self.status(f"{name}   {'↓' if reverse else '↑'}")

    @on(DataTable.HeaderSelected, "#clips")
    def clip_header(self, event):
        self.sort_clips(("name", "duration", "pc", "board", "video")[event.column_index])

    def action_sort(self):
        if self.page == 3:
            current = self.clip_sort[0] if self.clip_sort else None
            self.sort_clips({None: "duration", "duration": "recent", "recent": "name"}.get(current, "duration"))
        if self.page == 4:
            fields = ("recall", "precision", "f1")
            current = self.score_sort[0] if self.score_sort else None
            self.sort_scores(3 + ((fields.index(current) + 1) % 3 if current in fields else 0))

    @on(DataTable.RowHighlighted, "#scores")
    def highlight_score(self, event: DataTable.RowHighlighted) -> None:
        if event.cursor_row >= len(self.rows):
            return
        score = self.rows[event.cursor_row]
        if score.precision is None:
            basis = self.tr("—  No compatible alert judgments for this mode.")
        else:
            basis = (self.tr("Precision uses reviewed and inferred alerts.") if score.inferred
                     else self.tr("Precision uses reviewed alerts only."))
        self.query_one("#score-info", Static).update(self.tr(
            "{clips} recordings   ·   {events} events   ·   {missed} missed\n{basis}  Enter shows per-sound scores.",
            clips=score.recordings, events=score.events, missed=score.events - score.hits, basis=basis))

    @on(DataTable.RowSelected, "#scores")
    def action_breakdown(self) -> None:
        if self.busy:
            return
        if self.page == 2 and self.specs:
            model = self.highlighted_model()
            candidates = [s for s in self.scores if s.model == model and s.source in ("PC", "Local PC")]
            if not candidates:
                self.notify(self.tr("No benchmark for this detector yet."))
                return
            row = min(candidates, key=lambda s: (s.profile != self.profile, s.source != "Local PC"))
        else:
            self.action_page(4)
            if not self.rows:
                return
            row = self.rows[self.query_one("#scores", DataTable).cursor_row]
        if not row.breakdown:
            self.notify(self.tr("No breakdown by sound in this report."))
            return
        title = f"{row.model} · {self.tr(row.source)} · {self.tr(svc.PROFILES[row.profile])} · {self.mode} {self.deadline}"
        self.push_screen(Details(title, by_sound(row, self.current_theme, self.tr)))

    def action_evaluate(self) -> None:
        model = self.model

        def complete(result):
            self.local[model] = result
            self.fill_scores()
            self.action_page(4)
            self.status(self.tr("Scored {model} locally. Published reports are unchanged.", model=model))
        self.start_job(self.tr("Scoring labeled recordings for {model}", model=model),
                       lambda: benchmark.local_results(self.store, model), complete)

    def action_port(self) -> None:
        if not self.busy:
            self.push_screen(PortPicker(), self.edit_port)

    @property
    def port_label(self):
        if self.port != AUTO:
            return self.port
        actual = self.board_info.get("serial_port")
        return self.tr("Automatic") + (f" · {actual}" if actual else "")

    def watch_board(self):
        """Poll only on the device tab. Do not occupy the foreground job slot."""
        if (self.page != 5 or self.port != AUTO or self.busy or self.checking_usb
                or self.screen is not self.screen_stack[0] or monotonic() < self.retry_usb_after):
            return
        previous = self.board_info
        current = previous.get("serial_port")
        self.checking_usb = True

        def checked(info, error):
            self.checking_usb = False
            if self.port != AUTO or self.board_info is not previous or self.busy:
                return
            if error:
                # Avoid sending repeated requests to a busy or incompatible board.
                if error != NO_BOARD:
                    self.retry_usb_after = monotonic() + 10
                if not previous and self.connection_hint == error:
                    return
                self.board_info = {}
                self.connection_hint = error
            elif info:
                self.board_info = info
                self.connection_hint = ""
            else:
                return
            self.show_device()
            self.dashboard()
            if self.page == 5:
                self.status(self.tr.error(error) if error else
                            self.tr("Read device on {port}", port=self.port_label))

        def scan():
            try:
                info = svc.probe(AUTO, current=current) if current else svc.probe(AUTO)
            except Exception as exc:
                self.call_from_thread(checked, None, str(exc))
            else:
                self.call_from_thread(checked, info, "")

        self.run_worker(scan, thread=True, group="usb-watch")

    def action_probe(self) -> None:
        if self.busy:
            return
        self.action_page(5)
        if self.checking_usb and self.port == AUTO:
            return
        self.retry_usb_after = 0.
        self.connection_hint = ""
        self.board_info = {}
        self.missing_port = False
        self.show_device()
        self.dashboard()
        self.start_job(self.tr("Reading {port}", port=self.port_label), lambda: svc.probe(self.port),
                       self.device_result, on_error=self.handle_probe_error)

    def handle_probe_error(self, error) -> bool:
        if isinstance(error, ConnectionIssue):
            self.connection_hint = str(error)
            self.retry_usb_after = monotonic() + (3 if str(error) == NO_BOARD else 10)
            self.show_device()
            self.status(self.tr.error(str(error)))
            return True
        # pyserial wraps a missing device in SerialException but retains the POSIX errno.
        if not isinstance(error, OSError) or error.errno != errno.ENOENT:
            return False
        self.missing_port = True
        self.show_device()
        self.status(self.tr("Port {port} not found. See tab 5.", port=self.port))
        return True

    def show_device(self) -> None:
        self.query_one("#port", Static).update(
            self.tr("Port    {port}\nClip    {clip}", port=self.port_label, clip=self.slug or self.tr("Choose on page 3")))
        info = self.board_info
        if info:
            heading = ("Connected    {model}    /    {cores} inference core(s)" if self.port == AUTO else
                       "Last device read    {model}    /    {cores} inference core(s)")
            lines = [self.tr(heading,
                             model=info.get("detector", self.tr("Unknown")), cores=info.get("inference_cores", "?"))]
            for name, key in (("Tensor arena used", "arena"), ("Internal heap free", "internal_free"),
                              ("PSRAM free", "psram_free")):
                if str(info.get(key, "")).isdigit():
                    lines.append(f"{self.tr(name):<24}{int(info[key])/1024:,.1f} KiB")
        elif self.connection_hint:
            lines = [self.tr.error(self.connection_hint)]
        elif self.port == AUTO:
            lines = [self.tr("Looking for an ESP32-S3…")]
        elif self.missing_port:
            lines = [self.tr("Serial port {port} not found.", port=self.port)]
            if os.environ.get("WSL_DISTRO_NAME"):
                lines.extend([
                    self.tr("In PowerShell, run usbipd list and find the ESP32 BUSID."),
                    self.tr("If it is shared, attach it to WSL using its BUSID"),
                    "usbipd attach --wsl --busid <BUSID>",
                ])
            lines.append(self.tr("Check the USB connection. Press O to choose a port, then U to retry."))
        else:
            lines = [self.tr("No device reading. Connect a board running the detect firmware."),
                     self.tr("Select Check board to see memory and firmware details.")]
        self.query_one("#device", Static).update("\n".join(lines))
        if self.last_replay is None:
            self.query_one("#replay-result", Static).update("")
        else:
            model, slug, timing = self.last_replay
            self.query_one("#replay-result", Static).update(self.tr(
                "Last replay    {model}    /    {slug}\nMedian mel {mel:.1f} ms   ·   Model {invoke:.1f} ms   ·   "
                "Rules {detector:.2f} ms\nPress 3 to inspect board alerts.", model=model, slug=slug,
                mel=timing["mel"], invoke=timing["invoke"], detector=timing["detector"]))

    def edit_port(self, value: str | None) -> None:
        if value:
            self.port = value
            self.connection_hint = ""
            self.retry_usb_after = 0.
            self.remember(port=value)
            self.board_info = {}
            self.missing_port = False
            self.last_replay = None
            if self.page == 7:
                self.tasks_panel.controls()
            self.show_device()
            self.dashboard()
            self.watch_board()

    def device_result(self, info) -> None:
        self.board_info = info
        self.connection_hint = ""
        self.missing_port = False
        self.show_device()
        self.dashboard()
        self.status(self.tr("Read device on {port}", port=self.port_label))

    def action_replay(self) -> None:
        if not self.slug:
            self.notify(self.tr("Select a recording on page 3 first."))
            return
        self.replay(self.slug, paired=False)

    def replay(self, slug: str, *, paired: bool) -> None:
        port, model = self.port, self.model

        def complete(result):
            info, doc = result
            timing = doc["board"]["ms_median"]
            self.last_replay = model, slug, timing
            self.device_result(info)
            self.display_run(slug, "both" if paired else "board")
            if paired:
                self.action_page(3)
                self.focus_alerts()
            note = self.padding_note(slug, model)
            if note:
                self.status(f"{self.tr('Replay complete')}   /   {note}")
            else:
                self.status(self.tr("Replay complete    /    {windows} windows    /    {slug}",
                                    windows=doc["board"]["comparison"]["windows"], slug=slug))
        stage = "2/2  ESP32" if paired else "ESP32"
        self.start_job(f"{stage}   /   {self.port_label}   /   {slug}",
                       lambda: svc.replay(self.store, slug, model, port, self.progress), complete,
                       can_stop=True, fallback=self.tr("PC saved. ") if paired else "")

    def action_cancel_job(self) -> None:
        if self.mic.recording:
            self.mic.finish()
        elif self.busy and self.job_name:
            self.cancel.set()
            if self.tasks_panel.running:
                self.tasks_panel.controls()
                self.status(self.tr("Pausing at the next checkpoint…"))
            else:
                self.status(self.tr("Stopping after the current batch…"))

    def action_quit(self) -> None:
        if not self.busy:
            self.exit()
        elif self.job_name:
            self.action_cancel_job()
        else:
            self.notify(self.tr("Wait for the current task to finish before quitting."))

    def progress(self, done: int, total: int) -> None:
        if self.cancel.is_set():
            raise InterruptedError
        self.call_from_thread(self.status, f"{done/total:5.1%}   {self.tr('Esc to stop')}   /   {self.job_name}")

    def start_job(self, label, operation, complete, *, can_stop=False, fallback="", settled=None, on_error=None) -> None:
        if self.busy:
            self.notify(self.tr("A task is already running."))
            return
        self.busy = True
        self.cancel.clear()
        self.job_name = label if can_stop else ""
        self.status(f"●  {label} …")
        self.sync_controls()

        def finish(result=None, error=None):
            self.busy = False
            if settled:
                settled(error)
            self.sync_controls()
            if isinstance(error, InterruptedError):
                self.log_message(f"{label}   ·   " + self.tr("Stopped. No partial result saved."))
                self.status(fallback + self.tr("Stopped. No partial result saved."))
            elif error is not None:
                message = self.tr.error(str(error))
                self.log_message(f"{label}   ·   {fallback}{message}")
                if on_error and on_error(error):
                    return
                self.status(f"{fallback}{self.tr('Failed')}   /   {message}")
                self.notify(f"{fallback}{message}", title=label, severity="error", markup=False, timeout=7)
            else:
                if not settled:
                    self.log_message("✓  " + label)
                complete(result)

        def process():
            try:
                result = operation()
            except Exception as exc:
                self.call_from_thread(finish, error=exc)
            else:
                self.call_from_thread(finish, result)
        self.run_worker(process, thread=True)
