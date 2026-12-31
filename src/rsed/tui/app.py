"""RSED terminal workspace. Settings are local to this device."""
from __future__ import annotations

from uuid import uuid4

import errno
import os
from pathlib import Path
from threading import Event
from time import monotonic, time

from rich.text import Text
from textual import events, on
from textual.app import App
from textual.widgets import Button, ContentSwitcher, DataTable, Static

from ..adapters import external
from ..recordings.benchmarks import METRICS
from ..recordings.results import export_result, read_result
from ..detector import DEFAULT_BUNDLE, DetectorSpec, FeatureLayout, bundle_names, bundle_path
from ..recordings import RecordingStore
from ..packages import discover, install_package, remove_package
from . import benchmark, services as svc
from .browser import DetectorPicker
from .connection import AUTO, AWAY, ConnectionIssue, NO_BOARD, automatic, boards, candidates, short_id
from .comparison import compare_alerts, export_alerts, portable_alerts
from .device import verdict
from .conversion import ConversionActions
from .firmware import FirmwareActions
from .controls import COMMANDS, GRAPHITE, PAGES, PAPER, CommandMenu, Details, Prompt, translate_buttons
from .datasets import DatasetActions, DatasetScore, dataset_rows
from .events import group_events
from .examples import SampleActions
from .timeline import Timeline
from .i18n import Translator, search_text
from .library import Choice, LibraryActions, removed_clips
from .alerts import AlertHistory, AlertSettings
from .microphone import LiveMic
from .player import Playback, Player
from .preferences import LocalState
from .queue_panel import QueuePanel
from .compare_panel import ComparePanel, TOOLS
from .review import ReviewSession
from .settings import PortPicker
from .views import alert_table, by_sound, recall_chart, sound, translate_workspace, workspace
from .workspace import WorkspaceActions, duration as display_duration

NEXT_VIEW = {"both": "pc", "pc": "board", "board": "both"}
VIEW_ACTION = {"pc": "Show PC only", "board": "Show ESP32 only", "both": "Compare PC + ESP32"}


class RsedApp(FirmwareActions, ConversionActions, WorkspaceActions, LibraryActions, SampleActions, DatasetActions, App):
    TITLE = "RSED"
    CSS_PATH = "app.tcss"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = ([(str(i), f"page({i})", name) for i, name in enumerate(PAGES, 1)]
                + [(cmd.key, "run_shortcut" if action == "detect" else action, cmd.label) for action, cmd in COMMANDS.items()]
                + [("ctrl+p", "help", "Commands"), ("S", "examples", "Examples"),
                   ("E", "score_samples", "Run all samples")])

    def __init__(self, model: str | None = None, store: str = "real_life", port: str | None = None,
                 theme: str | None = None, lang: str | None = None, *, state_dir: Path | None = None):
        super().__init__()
        self.register_theme(PAPER)
        self.register_theme(GRAPHITE)
        self.state_dir = state_dir
        self.store = RecordingStore.named(store)
        self.state = LocalState(state_dir, history=self.store.project.path)
        prefs = self.state.prefs
        self.theme = theme or prefs.theme
        self.tr = Translator(lang or prefs.lang)
        self.mic = LiveMic()
        self.tasks_panel = QueuePanel()
        self.comparisons = ComparePanel()
        self.before_queue = 3
        self.model = model or prefs.model
        self.review = ReviewSession(self.store)
        self.review_pending = False
        self.port = port or prefs.port
        self.page = 1
        self.slug = None
        self.pending_sample = None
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
        self.facts = None  # What page 2 shows about the board, reread on every refresh.
        self.missing_port = False
        self.connection_hint = ""
        self.checking_usb = False
        self.retry_usb_after = 0.
        self.last_replay = None
        self.specs = {}
        self.packages = {}
        self.scores = []
        self.clips = {}
        self.rows = []
        self.datasets = []

    def compose(self):
        yield from workspace(self.mic, self.tasks_panel, self.comparisons)

    def on_unmount(self) -> None:
        self.review.close()

    def on_mount(self) -> None:
        self.translate()
        self.action_reload()
        self.action_page(1)
        self.report_config_error()
        self.set_interval(3, self.watch_board)
        self.offer_recovery()

    def translate(self) -> None:
        translate_workspace(self, self.tr)
        self.translate_catalog()
        if hasattr(self, "folders"):
            self.fill_folders()
        self.navigation(self.size.width)
        for name, columns in {
            "models": ("Detector", "ESP32", "Backbone", "Features", "Profiles"),
            "clips": ("Recording", "Length", "PC", "ESP32", "Video"),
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
        names = PAGES if width >= 110 else ("Start", "Models", "Audio", "Scores", "USB", "Live mic")
        if width < 78:
            names = ("Start", "Model", "Clips", "Scores", "USB", "Mic")
        gap = " " if width < 110 else "  "
        names = (*names, "Compare", "INT8")
        if sum(len(self.tr(name)) + len(gap) + 3 for name in names) > min(width, 126) - 4:
            names = ("RSED", "AI", "WAV", "Test", "USB", "Mic", "A/B", "INT8")
            gap = " "
        for i, item in enumerate(self.screen_stack[0].query("#nav Button"), 1):
            item.label = f"{i}{gap}{self.tr(names[i - 1])}"
            item.styles.min_width = len(item.label.plain) + (1 if width < 78 else 2)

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

    @on(events.DescendantFocus, "#dataset-folders")
    @on(events.DescendantBlur, "#dataset-folders")
    @on(events.DescendantFocus, "#events")
    @on(events.DescendantBlur, "#events")
    def update_detection_hints(self):
        self.call_after_refresh(self.shortcuts)
        self.call_after_refresh(self.stop_control)

    def shortcuts(self) -> None:
        if self.browsing_detections:
            self.query_one("#keys", Static).update(self.tr("Esc Recordings   Enter Timeline   Space Listen"))
            return
        if self.page == 3 and (not self.clips or self.pending_sample) and not self.busy:
            self.query_one("#keys", Static).update(self.tr("↑↓ Browse   Space Preview   Enter Run   A Add file   4 Benchmark"))
            return
        if self.page == 4 and not self.busy and self.query_one("#dataset-folders").has_focus:
            self.query_one("#keys", Static).update(self.tr("Enter Run   D Add folder   Delete Forget path   H History   F1 Help"))
            return
        if self.page == 9 and not self.busy:
            self.query_one("#keys", Static).update(self.tr("2 Models   Enter Convert or test   F1 Help"))
            return
        if self.page == 8 and not self.busy:
            self.query_one("#keys", Static).update(self.tr("A/B Runs   R Compare   F Filter   U Review   H History   F1 Help"))
            return
        if self.page == 7:
            self.query_one("#keys", Static).update(self.tr("Enter Results   D Log   F6 Back"))
            return
        if self.busy:
            stop = ("Esc  Stop" if self.mic.recording and self.mic.monitoring else
                    "Esc Save   X Discard" if self.mic.recording and self.page == 6 else
                    "Esc  Stop & save" if self.mic.recording else "Esc to stop" if self.job_name else "")
            if self.tasks_panel.running:
                stop = "F6 Queue   Esc Pause"
            self.query_one("#keys", Static).update(self.tr("1–8 Pages") + "   " + self.tr(stop))
            return
        mic = "Esc Save   X Discard" if self.mic.recording else "R Record   F5 Inputs"
        recordings = ("Enter Alerts   V Switch view" if len(self.available) == 2 else
                      "Space Listen   Enter Alerts" if self.available else
                      "Space Listen   R Run on PC" if self.slug else "A Add file   S Run sample")
        actions = ("A Add file   M Mic   S Sample", "↑↓ Browse   Enter Select", recordings,
                   "C Class   T Time   P Profile", "U Read   Y Replay" if "pc" in self.available else "U Check board   O Port", mic)
        if self.package:
            actions = ("A Add file   S Run sample", actions[1], recordings, "E Score labeled recordings",
                       "U Check board   O Port", mic if not self.restriction("record_mic") else "2 Choose detector")
        parts = [self.tr("1–8 Pages"), self.tr(actions[self.page - 1]), self.tr("? Commands"), self.tr("Q Quit")]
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
        label = self.tr("Esc  Stop & save") if self.mic.recording and not self.mic.monitoring else self.tr("Esc  Stop")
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
            elif action and action.startswith("pair-"):
                self.action_compare_tool(action.removeprefix("pair-"))
            elif action:
                await self.run_action(action)
        self.push_screen(CommandMenu(), execute)

    def command_label(self, action: str) -> str:
        """Name the next action in both the toolbar and the command menu."""
        if action == "evaluate" and not self.clips and self.can_benchmark_samples:
            return self.tr("Run & score samples")
        if action == "project":
            return f"{self.tr('Workspace')}: {self.store.name[:30]}"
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
        if self.page == 4 and event.key == "delete" and self.focused is self.query_one("#dataset-folders"):
            event.prevent_default()
            event.stop()
            self.action_forget_folder()
            return
        if self.page == 9 and event.key == "delete" and self.focused is self.query_one("#convert-models"):
            event.prevent_default()
            event.stop()
            self.action_remove_detector()
            return
        if self.page == 4 and self.screen is self.screen_stack[0] and event.key == "d":
            event.prevent_default()
            event.stop()
            self.action_dataset()
            return
        if self.page == 8 and self.screen is self.screen_stack[0] and event.key in TOOLS:
            event.prevent_default()
            event.stop()
            self.action_compare_tool(event.key)
            return
        # Queue shortcuts also work when Tab has moved focus into the header or footer.
        if self.page == 7 and self.screen is self.screen_stack[0] and event.key in self.tasks_panel.shortcuts:
            event.prevent_default()
            event.stop()
            self.tasks_panel.action_command(self.tasks_panel.shortcuts[event.key])

    def action_comparison(self):
        self.action_page(8)

    def action_compare_tool(self, key):
        self.comparisons.command(key)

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
            item.set_class((i + 1 if i >= 7 else i) == page, "current")
        if page == 4:
            self.update_score_hint()
        if page == 7:
            self.tasks_panel.open()
        elif page == 8:
            self.comparisons.open()
        elif page == 9:
            self.fill_conversion()
            self.query_one("#convert-models").focus()
        elif page == 6:
            self.mic.activate()
        else:
            library = "#clips" if self.clips else "#sample-list"
            scores = "#scores" if self.rows else "#dataset-folders"
            focus = ("#add", "#models", library, scores, "#probe")[page - 1]
            self.query_one(focus).focus()
        self.stop_control()
        self.sync_controls()
        if page == 5:
            self.show_device()
        if page in (2, 3, 4, 5, 6, 9):
            self.call_after_refresh(self.watch_board)

    @property
    def package(self):
        return self.packages.get(self.model)

    @property
    def selectable(self):
        return [*self.specs, *(key for key, doc in self.packages.items() if not external.unavailable(doc))]

    def action_reload(self) -> None:
        if self.busy:
            return
        if self.page == 6:
            self.mic.activate(refresh=True)
            return
        if self.page == 8:
            self.comparisons.open(refresh=True)
            return
        self.load_datasets()
        self.tasks_panel.queue.reload()
        self.packages, warnings = discover()
        from ..adapters.embedded import inspect_model
        self.checks = {k: inspect_model(doc) for k, doc in self.packages.items()}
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
        if self.model not in self.selectable:
            self.model = DEFAULT_BUNDLE
            self.remember(model=self.model)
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
        if self.page == 9:
            self.fill_conversion()
        if self.page == 7:
            self.tasks_panel.rebuild()
        self.status(self.tr("Ready    /    {path}    /    {count} recordings" if self.clips else "Ready    /    {path}",
                            path=self.store.name, count=len(self.clips)))

    def dashboard(self, screen_width: int | None = None) -> None:
        screen_width = screen_width or self.size.width
        self.recent_activity()
        active = self.model
        self.show_workspace(screen_width)
        self.query_one("#active", Static).update(Text(active if screen_width >= 90 else ""))
        summary = Text()
        if self.model in self.specs:
            spec, _ = self.specs[self.model]
            summary.append(f"{spec.name}\n", "bold")
            summary.append(self.tr("{types} sound types", types=len(spec.keys)) + "\n")
            summary.append(" + ".join(self.tr(svc.PROFILES.get(site, site)) for site in spec.sites))
        elif self.package:
            summary.append(self.package_details(self.model))
        else:
            summary.append(self.tr("Unavailable. Choose a detector on page 2."))
        self.query_one("#summary", Static).update(summary)
        device = self.tr("Last USB check OK") if self.board_info else self.tr("USB not checked")
        self.query_one("#library", Static).update(
            self.tr("{clips} recordings\n{device}\nF3  System check", clips=len(self.clips), device=device))
        if self.package:
            self.query_one("#chart-title", Static).update(self.tr("Same-class overlap"))
            self.query_one("#recall", Static).update(
                recall_chart(self.scores, screen_width, self.current_theme, self.tr) if self.scores
                else self.tr("No scores here yet. Press E to score labeled recordings."))
            return
        data = [s for s in self.scores if s.model == self.model]
        local = [s for s in data if s.source.startswith("Local ")]
        title = "Imported scores" if data and not local else "Event recall"
        self.query_one("#chart-title", Static).update(f"{self.tr(title)}   /   {self.mode} {self.deadline}")
        chart = recall_chart(local or data, screen_width, self.current_theme, self.tr)
        if not data and not self.clips:
            chart = Text(self.tr("No scores yet. Press S to try a labeled example, then E to score it."))
        self.query_one("#recall", Static).update(chart)

    def fill_models(self) -> None:
        self.facts = None
        grid = self.query_one("#models", DataTable)
        running = self.board_info.get("model_id") or self.board_info.get("detector")
        title = self.tr("Detectors · Enter to select")
        if running:
            title += "    /    ESP32 · " + running
        self.query_one("#model-title", Static).update(Text(title))
        grid.clear()
        for name, (spec, width) in self.specs.items():
            title = Text(("● " if self.model == name else "  ") + name, "bold" if self.model == name else "")
            grid.add_row(title, self.board_status(name), spec.backbone, width,
                         ", ".join(self.tr(svc.PROFILES.get(s, s)) for s in spec.sites), key=name)
        for name, doc in self.packages.items():
            if self.listed_as(name) != name:
                continue
            profiles = ", ".join(doc.get("profiles", [])) or "—"
            title = Text(("● " if name == self.model else "  ") + name)
            grid.add_row(title, self.board_status(name), doc["runtime"], "—",
                         self.tr("Inspection only") if external.unavailable(doc) else Text(profiles), key=name)
        self.query_one("#remove-detector", Button).disabled = self.model not in self.packages
        if self.model in self.selectable:
            grid.move_cursor(row=grid.get_row_index(self.model), animate=False)

    @on(DataTable.RowHighlighted, "#convert-models")
    def highlight_conversion(self, event):
        if self.page == 9 and event.data_table.is_attached and self.screen is self.screen_stack[0]:
            self.conversion_hint()

    @on(DataTable.RowSelected, "#convert-models")
    def select_conversion(self):
        self.action_convert_int8()

    @on(DataTable.RowHighlighted, "#models")
    def show_model(self, event: DataTable.RowHighlighted) -> None:
        # A highlight can still be queued when the settings dialog closes or the app exits.
        if not event.data_table.is_attached or not self.screen_stack or self.screen is not self.screen_stack[0]:
            return
        if not self.query("#remove-detector"):
            return
        name = event.row_key.value
        self.query_one("#remove-detector", Button).disabled = name not in self.packages
        self.query_one("#model-scores", Button).disabled = name not in self.selectable
        if name in self.packages:
            self.query_one("#details", Static).update(Text(self.package_details(name)))
        if name in self.specs:
            spec, _ = self.specs[name]
            self.query_one("#details", Static).update(
                self.tr("{name}   ·   {window:g} s window / {hop:g} s hop\nSounds   {sounds}\nHeads    {heads}",
                        name=spec.name, window=spec.window_seconds, hop=spec.hop_seconds,
                        sounds=", ".join(self.tr(sound(k)) for k in spec.keys), heads=", ".join(spec.heads)) +
                "\nESP32    " + self.board_status(name, detail=True))

    @on(DataTable.RowSelected, "#models")
    def select_model(self, event: DataTable.RowSelected) -> None:
        if self.busy:
            return
        name = event.row_key.value
        if name in self.packages and name not in self.selectable:
            self.push_screen(Details(name, Text(self.package_details(name))))
            return
        if name not in self.selectable:
            return
        self.use_model(name)
        if name in self.checks and self.checks[name].state == "FP32":
            self.status(self.tr("FP32 · Page 4 tests on PC. Page 8 converts to INT8."))
        elif name in self.checks and self.checks[name].state == "INT8":
            self.status(self.tr("INT8 · Open page 4 and select a dataset."))
        else:
            self.status(self.tr("Selected {model}. Press 3 to choose a recording.", model=self.model))

    def use_model(self, name):
        self.model = name
        self.remember(model=self.model)
        self.source = "both"
        self.diff_only = False
        self.fill_models()
        self.fill_clips()
        self.fill_scores()

    def package_details(self, name):
        doc = self.packages[name]
        audio = doc["audio"]
        source = self.original(name)
        kept = "\n" + self.tr("The FP32 original {name} is kept. Choose it on page 4 to compare scores.", name=source) if source else ""
        return (f"{doc['name']} {doc['version']}   ·   {doc['runtime']}   ·   {audio['sample_rate']} Hz\n"
                + self.package_status(doc) + kept + "\nESP32 · " + self.board_status(name, detail=True) + "\n" + ", ".join(doc["labels"]))

    def package_status(self, doc):
        if reason := external.unavailable(doc):
            return self.tr("Inspection only") + " · " + self.tr(reason)
        status = "PC + ESP32" if self.checks[doc["id"]].state == "INT8" else "PC recordings only"
        return self.tr(status) + " · " + (", ".join(doc.get("profiles", [])) or "—")

    def highlighted_model(self):
        grid = self.query_one("#convert-models" if self.page == 9 else "#models", DataTable)
        return grid.ordered_rows[grid.cursor_row].key.value if grid.row_count else None

    def action_install_detector(self):
        if self.busy:
            return
        self.action_page(2)

        def installed(doc, path):
            from ..demo import PACKAGE, mark_demo
            if path == PACKAGE:
                mark_demo(doc)
            recent = [str(path.parent), *self.state.prefs.package_folders]
            self.remember(package_folders=tuple(dict.fromkeys(recent))[:6])
            self.action_reload()
            grid = self.query_one("#models", DataTable)
            if self.page == 2 and doc["id"] in self.packages:
                grid.move_cursor(row=grid.get_row_index(self.listed_as(doc["id"])), animate=False)
                grid.focus()
            self.status(self.tr("FP32 · Press Enter to select, then 8 to convert or 4 to test on PC.")
                        if self.checks[doc["id"]].state == "FP32" else self.package_status(doc))

        def install(paths):
            if paths:
                path = paths[0]
                self.start_job(self.tr("Checking detector package"),
                               lambda: install_package(path), lambda doc: installed(doc, path))

        self.push_screen(DetectorPicker(self.state.prefs.package_folders), install)

    def action_remove_detector(self):
        if self.busy or self.page not in (2, 9):
            return
        name = self.highlighted_model()
        if name not in self.packages:
            self.notify(self.tr("Select an external detector first."))
            return
        source = self.original(name)

        def remove(action):
            if action:
                try:
                    for key in (name, source) if action == "remove-both" else (name,):
                        remove_package(key)
                except (OSError, ValueError) as exc:
                    self.notify(str(exc), severity="error", markup=False)
                self.action_reload()

        lines, actions = [self.tr("Recordings and saved results will stay on disk.")], [("remove-package", "Remove")]
        if source:
            lines.insert(0, self.tr("Keep the FP32 original {name} to convert it again, or remove both.", name=source))
            actions = [("remove-package", "Remove INT8 copy"), ("remove-both", "Remove both")]
        if name == self.board_model():
            lines.append(self.tr("The ESP32 keeps running this model, but the app can no longer test it."))
        self.push_screen(Choice(self.tr("Remove {name}?", name=name), "\n".join(lines), actions), remove)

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
            results = ["✓" if self.clip_value(slug, meta, key) else "—" for key in ("pc", "board")]
            duration = meta["duration"]
            length = f"{duration:.3f}s" if duration < window else display_duration(duration)
            name = Text(meta.get("title") or slug)
            if meta.get("sample") == name.plain:
                name = Text(self.tr("Sample") + " · " + self.tr(sound(name.plain)))
            name.truncate(32, overflow="ellipsis")
            grid.add_row(name,
                         length, *results, "✓" if meta.get("video") else "—", key=slug)
        self.pending_sample = None
        for name, seconds in self.remaining_samples():
            title = self.tr("Sample") + " · " + self.tr(sound(name))
            if not query or query in search_text(f"{name} {title}"):
                grid.add_row(Text(title), display_duration(seconds), self.tr("Ready"), "—", "—", key="sample:" + name)
        if self.slug not in visible:
            self.slug = visible[0] if visible else None
        if self.slug:
            grid.move_cursor(row=visible.index(self.slug), animate=False)
        self.show_alerts()
        self.sample_controls()

    @on(DataTable.RowHighlighted, "#clips")
    def highlight_clip(self, event: DataTable.RowHighlighted) -> None:
        grid = event.data_table
        if not grid.row_count or grid.ordered_rows[grid.cursor_row].key != event.row_key:
            return
        key = event.row_key.value
        pending = key.removeprefix("sample:") if key.startswith("sample:") else None
        slug = None if pending else key
        if (slug, pending) != (self.slug, self.pending_sample):
            self.slug, self.pending_sample = slug, pending
            self.show_alerts()

    @on(DataTable.RowSelected, "#sample-list")
    def action_try_sample(self):
        self.run_sample(self.selected_sample())

    @on(DataTable.RowSelected, "#clips")
    def focus_alerts(self) -> None:
        if self.pending_sample:
            self.run_sample(self.pending_sample)
            return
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
                          self.clips[self.slug]["duration"], row, self.profile, saved=bool(self.package))

        def open_hit(selected):
            if selected:
                hit, timestamp = selected
                if self.package:
                    self.open_review(self.result_path(hit.source).name, hit.profile, timestamp, event_index=hit.event_index)
                else:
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
        if self.page == 3 and (not self.clips or self.pending_sample) and not self.busy:
            self.preview_sample()
            return
        if (self.busy and not self.tasks_panel.running and not self.mic.recording) or not self.slug:
            if not self.busy:
                self.notify(self.tr("Select or import a recording first."))
            return
        if self.blocked("listen"):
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

    def result_path(self, source=None):
        if source is None:
            source = "board" if "board" in self.available and (self.source == "board" or "pc" not in self.available) else "pc"
        return external.output_path(self.store, self.slug, self.package, source)

    def show_alerts(self) -> None:
        self.show_device()
        self.query_one("#run").set_class(bool(self.package), "primary")
        self.query_one("#both").set_class(not self.package, "primary")
        count = self.query_one("#clips", DataTable).row_count
        title = self.tr("Recordings   /   {visible} of {total}", visible=count, total=len(self.clips) + len(self.remaining_samples()))
        note = self.padding_note(self.slug, self.model)
        self.query_one("#recording-title", Static).update("    /    ".join(filter(None, (title, note, self.filter_text))))
        docs = {}
        if self.slug and self.package:
            for source in ("pc", "board"):
                try:
                    docs[source] = read_result(self.result_path(source), self.slug, self.clips[self.slug]["duration"])
                except FileNotFoundError:
                    pass
                except (OSError, ValueError) as exc:
                    self.notify(str(exc), severity="warning", markup=False)
        elif self.slug:
            for source, suffix in (("pc", ""), ("board", "_board")):
                doc = svc.read_json(self.store.model_file(self.slug, self.model + suffix))
                if isinstance(doc.get("episodes"), dict):
                    docs[source] = doc
        self.documents = docs
        self.available = set(docs)
        if self.package:
            self.alerts = portable_alerts(docs)
        else:
            self.alerts = compare_alerts(docs.get("pc", {}), docs.get("board", {}))
        self.render_alerts()
        self.sync_controls()

    def render_alerts(self) -> None:
        paired = len(self.available) == 2
        view = self.source if paired else next(iter(self.available), "pc")
        result = self.query_one("#device-verdict", Static)
        result.display = bool(self.available)
        device = "ESP32" if view in ("board", "both") else "PC"
        result.update(verdict(device, self.documents.get("board", {}).get("performance", {}), self.tr))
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
                label.update(self.tr("Press R to run on PC." if self.package else "No results yet. R runs on PC, B runs on PC + ESP32."))
            elif self.pending_sample:
                label.update(self.tr("Space Preview   ·   Enter Run on PC"))
            elif self.filter_text:
                label.update(self.tr("No results. Clear the search with /."))
            else:
                label.update(self.tr("A  Add file   ·   S  Run sample"))
            return

        device = "PC" if view == "pc" else "ESP32"
        from ..recordings.performance import describe
        stats = describe(self.documents.get(view, {})) if not comparing else ""
        label.update(totals if comparing else f"{device}   /   {totals}" + ("   ·   " + stats if stats else ""))

    def action_view(self) -> None:
        if self.blocked("view"):
            return
        self.action_page(3)
        if len(self.available) == 2:
            self.source = NEXT_VIEW[self.source]
            self.diff_only = False
            self.render_alerts()
        else:
            self.notify(self.tr("Run both devices with B to compare their alerts."))

    def action_differences(self) -> None:
        if self.blocked("differences"):
            return
        self.action_page(3)
        if len(self.available) != 2:
            self.notify(self.tr("Run both devices with B to compare their alerts."))
            return
        self.source = "both"
        self.diff_only = not self.diff_only
        self.render_alerts()
        self.status(self.tr("Match requires the same alert time, span, profile and sounds."))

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
            if self.package and not (self.source == "both" and len(self.available) == 2):
                source = self.source if self.source in self.available else next(iter(self.available))
                device = "ESP32" if source == "board" else "PC"
                path = self.store.path(self.slug) / f"{self.model}-{device}-{uuid4().hex[:10]}.csv"
                export_result(self.documents[source], path)
            else:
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
        if self.blocked("review"):
            return
        if self.busy and not (self.tasks_panel.running and self.available):
            return
        if not self.slug:
            self.notify(self.tr("Select or import a recording first."))
            return
        if not self.available:
            self.run_pc(both=False, review=True)
            return
        alert = self.selected_alert()
        if self.package:
            source = "board" if "board" in self.available and (
                self.source == "board" or "pc" not in self.available or (alert and not alert.pc)) else "pc"
            index = getattr(alert, source + "_index") if alert else None
            self.open_review(self.result_path(source).name, alert.profile if alert else "",
                             alert.time if alert else None, event_index=index)
            return
        board = ("pc" not in self.available or (self.source == "board" and "board" in self.available)
                 or (alert and not alert.pc and "board" in self.available))
        self.open_review("board" if board else "pc", alert.profile if alert else self.profile,
                         alert.time if alert else None)

    def open_review(self, device, profile, timestamp, *, event_index=None, slug=None):
        slug = slug or self.slug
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
        if not self.blocked("microphone"):
            self.action_page(6)

    def action_run_shortcut(self) -> None:
        if self.page == 6:
            self.action_record_mic()
        else:
            self.action_detect()

    def action_record_mic(self) -> None:
        if self.blocked("record_mic"):
            return
        if self.busy:
            self.notify(self.tr("A task is already running."))
            return
        device = self.mic.begin()
        if device is None:
            return
        self.shortcuts()

        def saved(slug):
            if self.mic.monitoring:
                self.mic.message(self.mic.summary())
                self.status(self.mic.summary())
                return
            if not slug:
                self.status(self.tr("No recording saved."))
                return
            self.modified[slug] = time()
            self.clips[slug] = self.store.meta(slug)
            self.filter_text = ""
            source = self.mic.saved_source(slug)
            self.display_run(slug, source)
            self.comparisons.clear_project()
            self.dashboard()
            message = self.tr("Saved {slug}   ·   {count} alerts   ·   3  Recordings   ·   W  Web UI",
                              slug=slug, count=len(self.alerts))
            if self.mic.on_board and source == "pc":
                message += "\n" + self.tr("The ESP32 stopped early. This recording has the PC result only.")
            self.mic.message(message)
            self.status(self.tr("Microphone off. Press R to start again.") if self.page == 6 else message)

        self.start_job(self.tr("Live mic"), lambda: self.mic.capture(device), saved, can_stop=True)

    def action_alerts(self) -> None:
        """Open during a recording too, to silence one sound without stopping."""
        if not self.mic.sounds():
            self.notify(self.tr("Select a detector on page 2 first."))
            return

        def save(values):
            if values:
                self.profile = values.pop("profile", self.profile)
                self.remember(profile=self.profile, **values)
                self.fill_scores()
                self.dashboard()
                self.mic.show_alert_rule()

        self.push_screen(AlertSettings(), save)

    def action_board_mic(self) -> None:
        from ..reallife.board_mic import NO_SUPPORT
        from .board_mic import BoardMicSettings
        from .connection import connected
        if self.busy:
            self.notify(self.tr("A task is already running."))
            return
        port = self.port

        def read():
            with connected(port) as (_, board):
                info = board.info()
                if "mic" not in info:
                    raise ValueError(NO_SUPPORT)
                return board.settings(), info

        def closed(settings):
            if settings:
                self.status(self.tr("The ESP32 keeps these settings without power."))
            self.start_job(self.tr("Reading {port}", port=self.port_label), lambda: svc.probe(port),
                           self.device_result, on_error=self.handle_probe_error)

        self.start_job(self.tr("ESP32 microphone"), read,
                       lambda found: self.push_screen(BoardMicSettings(port, *found), closed))

    def action_board_wifi(self) -> None:
        from ..reallife.board_wifi import read
        from .board_wifi import BoardWifi
        self.open_board_dialog("ESP32 Wi-Fi", read, BoardWifi)

    def action_board_mqtt(self) -> None:
        from ..reallife.board_mqtt import read
        from .board_mqtt import BoardMqtt
        self.open_board_dialog("ESP32 MQTT", read, BoardMqtt)

    def open_board_dialog(self, title, read, dialog) -> None:
        from .connection import connected
        if self.busy:
            self.notify(self.tr("A task is already running."))
            return
        port = self.port

        def ask():
            with connected(port) as (_, board):
                return read(board)

        def closed(_):
            self.start_job(self.tr("Reading {port}", port=self.port_label), lambda: svc.probe(port),
                           self.device_result, on_error=self.handle_probe_error)

        self.start_job(self.tr(title), ask, lambda now: self.push_screen(dialog(port, now), closed))

    def action_alert_log(self) -> None:
        def show(slug):
            if slug:
                self.filter_text = ""
                self.slug, self.source, self.diff_only = slug, "pc", False
                self.fill_clips()
                self.dashboard()
                self.action_page(3)

        self.push_screen(AlertHistory(), show)

    def clip_saved(self, slug: str) -> None:
        """Add a recording during a listening session. Keep the selection of the user."""
        self.modified[slug] = time()
        self.clips[slug] = self.store.meta(slug)
        self.fill_clips()
        self.dashboard()

    def offer_recovery(self) -> None:
        """A recording that was cut off by a crash or a closed terminal is still on disk."""
        from ..reallife import drafts
        draft = next(iter(drafts.unfinished(self.store)), None)
        if draft is None:
            return

        def saved(slug):
            self.modified[slug] = time()
            self.clips[slug] = self.store.meta(slug)
            self.display_run(slug, "pc")
            self.dashboard()
            self.status(self.tr("Saved {name}. Press 3 to open it.", name=slug))
            self.offer_recovery()

        def choose(action):
            if action == "recover-draft":
                self.start_job(self.tr("Saving the unfinished recording"), lambda: drafts.recover(draft, self.model), saved)
            elif action == "drop-draft":
                draft.drop()
                self.offer_recovery()

        detail = "\n".join((draft.slug, self.mic.clock(drafts.seconds(draft)),
                            self.tr("RSED closed before it saved this recording. Cancel to decide later.")))
        self.push_screen(Choice(self.tr("Unfinished recording"), detail,
                                [("recover-draft", "Save it"), ("drop-draft", "Delete")], default="recover-draft"), choose)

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
        self.status(self.tr("Ready. Press R to run on PC or B to run on PC and ESP32."))

    def show_workspace(self, width):
        """Name the open workspace on the button that changes it."""
        name = self.store.name
        short = name if len(name) <= 22 else name[:21] + "…"
        item = self.query_one("#workspace", Button)
        item.label = "▾ " + short
        item.display = width >= 106
        item.tooltip = f"F10   {self.tr('Create or switch workspaces')}\n{self.store.project.path}"
        item.refresh(layout=True)
        translate_buttons(self, "#project")

    def action_workspace(self):
        self.action_project()

    def action_project(self):
        from ..workspace import Project, recent
        from .batch import Queue
        from .compare_panel import Pick

        if self.busy or self.review_pending or self.tasks_panel.running or self.mic.recording:
            self.notify(self.tr("A task is already running."))
            return

        def switch(value, create=False):
            if not value:
                return
            try:
                project = Project.open(value, create=create)
                store = RecordingStore.from_project(project)
                queue = Queue(store)
                project.activate()
            except (ValueError, OSError) as exc:
                self.notify(str(exc), severity="error", markup=False)
                return
            self.review.close()
            self.review = ReviewSession(store)
            self.store = store
            self.state = LocalState(self.state_dir, history=project.path)
            self.tasks_panel.queue = queue
            self.tasks_panel.active = self.tasks_panel.progress = None
            self.tasks_panel.board = any(t.board and t.state != "Done" for t in queue.tasks)
            self.comparisons.clear_project()
            self.slug = self.alert_selection = self.last_replay = None
            self.filter_text, self.source, self.diff_only = "", "both", False
            self.action_page(1)
            self.action_reload()
            self.offer_recovery()

        def choose(value):
            if value in ("new", "open"):
                self.push_screen(Prompt("Workspace", "Enter a name or an absolute folder path."),
                                 lambda path: switch(path, value == "new"))
            elif value:
                switch(value)

        choices = [("new", self.tr("Create workspace")), ("open", self.tr("Open folder"))]
        choices.extend((path, str(path)) for path in recent()
                       if path != self.store.project.path and (path / "project.json").is_file())
        self.push_screen(Pick(self.tr("Workspace") + "  ·  " + self.store.name, choices), choose)

    def action_detect(self) -> None:
        if self.page == 3 and self.pending_sample:
            self.run_sample(self.pending_sample)
            return
        if self.page == 3 and not self.clips:
            self.action_try_sample()
            return
        self.run_pc(both=False)

    def action_both(self) -> None:
        self.run_pc(both=True)

    def run_pc(self, *, both: bool, review: bool = False) -> None:
        if self.blocked("both" if both else "detect"):
            return
        self.action_page(3)
        if not self.slug:
            self.notify(self.tr("Press A to import a recording first."))
            return
        slug, model = self.slug, self.model

        def complete(doc):
            from ..recordings.performance import describe
            self.display_run(slug, "pc")
            self.comparisons.clear_project()
            if review and not self.cancel.is_set():
                self.action_review()
            elif both and not self.cancel.is_set():
                self.replay(slug, paired=True)
            elif self.package:
                self.status(f"{self.tr('PC alerts')}  ·  {len(doc['events'])}  ·  {describe(doc)}")
            else:
                counts = "   ·   ".join(f"{self.tr(svc.PROFILES.get(k, k))} {len(v)}" for k, v in doc["episodes"].items())
                self.status(f"{self.tr('PC alerts')}  ·  {counts}  ·  {describe(doc)}")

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
        if self.blocked("deadline"):
            return
        self.deadline = "@5s" if self.deadline == "@any" else "@any"
        self.update_benchmark()

    def action_mode(self) -> None:
        if self.blocked("mode"):
            return
        self.aware = not self.aware
        self.update_benchmark()

    def action_profile(self) -> None:
        if self.blocked("profile"):
            return
        self.profile = "hospital" if self.profile == "home" else "home"
        self.update_benchmark()

    def update_benchmark(self) -> None:
        self.remember(profile=self.profile, aware=self.aware, deadline=self.deadline)
        grid = self.query_one("#scores", DataTable)
        selected = self.rows[grid.cursor_row] if self.rows else None
        self.fill_scores()
        if selected:
            for index, row in enumerate(self.rows):
                if (row.model, row.source, getattr(row, "key", None)) == (selected.model, selected.source, getattr(selected, "key", None)):
                    grid.move_cursor(row=index, animate=False)
                    break
        self.action_page(4)

    def fill_scores(self) -> None:
        for action in ("mode", "deadline", "profile"):
            button = self.query_one("#" + action, Button)
            reason = self.restriction(action)
            button.display = not reason
            button.disabled = bool(reason)
        if self.package:
            profile = ", ".join(self.package.get("profiles", []))
            self.query_one("#metric-title", Static).update(Text(self.tr("Same-class overlap") + "   " + profile))
            self.scores = list(self.local.get(self.model, []))
            self.scores.extend(s for s in benchmark.imported(self.store, "class_aware_any") if s.model == self.model)
            self.rows = list(self.scores)
        else:
            self.builtin_scores()
        for row in dataset_rows(self.datasets, METRICS[0] if self.package else self.metric):
            if self.package:
                if row.model != self.model:
                    continue
            elif row.profile in svc.PROFILES and row.profile != self.profile:
                continue
            self.rows.append(row)
        self.query_one("#benchmark-intro", Static).display = not self.clips and not self.rows
        self.dashboard()
        self.render_scores()

    def action_import_benchmark(self):
        from ..recordings.benchmarks import import_scores
        from .browser import BenchmarkPicker

        def accept(paths):
            if not paths:
                return
            imported = 0
            for path in paths:
                try:
                    import_scores(self.store, path)
                    imported += 1
                except (ValueError, OSError, RecursionError) as exc:
                    self.notify(str(exc), severity="error", markup=False)
            if not imported:
                return
            self.archive.clear()
            self.comparisons.clear_project()
            self.fill_scores()
            self.action_page(4)
            self.status(self.tr("Opened {count} benchmark files.", count=imported))

        if not self.busy:
            self.push_screen(BenchmarkPicker([str(self.store.benchmarks / "exports")]), accept)

    def action_export_benchmark(self):
        from ..recordings.benchmarks import export_document, export_scores
        from .compare_panel import Pick
        if self.busy:
            return
        model = self.model

        selected = self.query_one("#scores", DataTable).cursor_row
        row = self.rows[selected] if self.page == 4 and selected < len(self.rows) else None
        if isinstance(row, DatasetScore):
            self.start_job(self.tr("Export scores"), lambda: export_document(self.store, row.run.benchmark),
                           lambda path: self.push_screen(Details(row.run.title, Text(str(path)))))
            return

        def export(device):
            if device:
                self.start_job(self.tr("Export scores"),
                               lambda: export_scores(self.store, model, board=device == "ESP32"),
                               lambda path: self.push_screen(Details(self.tr("Export scores"), Text(str(path)))))

        choices = [("PC", "PC")]
        if not self.package or self.checks[model].state == "INT8":
            choices.append(("ESP32", "ESP32"))
        self.push_screen(Pick(self.tr("Export scores") + " · " + model, choices), export)

    def builtin_scores(self):
        kind = self.tr("Correct sound type") if self.aware else self.tr("Any sound type")
        timing = self.tr("no delay limit") if self.deadline == "@any" else self.tr("within 5 s of the event start")
        self.query_one("#metric-title", Static).update(f"{self.tr('Event recall')}   /   {kind}, {timing}")
        self.query_one("#deadline", Button).label = f"T  {self.deadline}"
        self.query_one("#mode", Button).label = f"C  {self.mode}"
        self.query_one("#profile", Button).label = f"P  {self.tr(svc.PROFILES[self.profile])}"
        if self.metric not in self.archive:
            self.archive[self.metric] = benchmark.published(self.metric, self.store.benchmarks)
            self.archive[self.metric].extend(benchmark.imported(self.store, self.metric))
        self.scores = list(self.archive[self.metric])
        for model, runs in self.local.items():
            if model not in self.specs:
                continue
            for source, (report, judged) in runs.items():
                self.scores.extend(benchmark.scores(model, source, report, judged, self.metric))
        self.rows = sorted((s for s in self.scores if s.profile == self.profile
                            or isinstance(s, benchmark.ImportedScore) and s.profile not in svc.PROFILES),
                           key=lambda s: (s.model != self.model, not s.source.startswith("Local"),
                                          -(s.recall or 0), s.model, s.source))

    def update_score_hint(self):
        if any(isinstance(row, DatasetScore) for row in self.rows):
            hint = "H reopens dataset runs. Rates per hour count alerts, including unverified ones."
        elif self.rows:
            hint = "Select a result and press Enter for scores by sound."
            if self.clips and self.can_benchmark_samples and self.model in self.local:
                hint = "Local scores use sample audio. Press Enter for results by sound."
        elif self.clips and self.can_benchmark_samples:
            hint = "E scores saved runs. Shift+E runs and scores all compatible samples."
        elif self.clips:
            hint = "On page 3, run a recording with R and label events with W. Then press E here."
        elif self.compatible_samples:
            hint = "Press E to run the samples on PC and see recall, precision and F1."
        else:
            hint = "Press F11 to open a benchmark file."
        self.query_one("#score-hint", Static).update(self.tr(hint))

    def render_scores(self):
        grid = self.query_one("#scores", DataTable)
        grid.clear(columns=True)
        headings = ["Detector", "Run", "Found", "Recall", "Precision", "F1"]
        if self.datasets:
            headings.append("alerts/h")
        grid.add_columns(*(self.tr(key) for key in headings))
        grid.display = bool(self.rows)
        self.query_one("#breakdown", Button).display = bool(self.rows)
        self.update_score_hint()
        if self.score_sort:
            field, reverse = self.score_sort
            self.rows.sort(key=lambda row: getattr(row, field, None) or 0, reverse=reverse)
            self.rows.sort(key=lambda row: getattr(row, field, None) is None)
        if len({row.events for row in self.rows}) > 1:
            title = self.query_one("#metric-title", Static)
            title.update(str(title.content) + "   ·   " + self.tr("Different event counts"))
        for index, score in enumerate(self.rows):
            source = self.tr(score.source)
            if score.source == "Same-class overlap":
                source = "PC · " + source
            if isinstance(score, DatasetScore):
                source = f"{score.run.benchmark['device']} · {score.run.name} · {score.key}"
                if score.profile not in svc.PROFILES:
                    source += " · " + score.profile
            elif isinstance(score, benchmark.ImportedScore):
                source += " · " + score.key
                if score.profile not in svc.PROFILES:
                    source += " · " + score.profile
            found = f"{score.hits}/{score.events}" if score.events else "—"
            name = Text(source, no_wrap=True)
            if isinstance(score, DatasetScore):
                name.truncate(max(16, min(self.size.width - 67, 36)), overflow="ellipsis")
            cells = [Text(score.model), name, found, self.tr.percent(score.recall),
                     self.tr.percent(score.precision), self.tr.percent(score.f1)]
            if self.datasets:
                cells.append(f"{score.rate:.2f}" if isinstance(score, DatasetScore) else "—")
            grid.add_row(*cells, key=str(index))
        if not self.rows:
            self.query_one("#score-info", Static).update(self.tr("Recall counts events found. Precision counts correct alerts. F1 combines both."))

    @on(DataTable.RowHighlighted, "#dataset-folders")
    def highlight_folder(self, event):
        if self.page == 4 and event.data_table.is_attached and self.screen is self.screen_stack[0]:
            self.folder_controls()

    @on(DataTable.RowSelected, "#dataset-folders")
    def select_folder(self):
        self.action_run_folder()

    @on(DataTable.HeaderSelected, "#scores")
    def score_header(self, event):
        self.sort_scores(event.column_index)

    def sort_scores(self, column):
        field = ("model", "source", "hits", "recall", "precision", "f1", "rate")[column]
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
        if isinstance(score, DatasetScore):
            item = score.run
            basis = (self.tr("Labeled files") + f" {item.labeled}/{score.recordings}" if item.labeled else
                     self.tr("No event labels. Accuracy is unavailable."))
            self.query_one("#score-info", Static).update(
                self.dataset_info(score, item) + "\n" + basis + " · " + item.created)
            return
        if score.source == "Same-class overlap" or getattr(score, "rule", None) == "overlap":
            basis = self.tr("Each labeled interval can match one alert of the same type.")
        elif score.precision is None:
            basis = self.tr("—  No compatible alert judgments for this mode.")
        else:
            basis = (self.tr("Precision uses reviewed and inferred alerts.") if score.inferred
                     else self.tr("Precision uses reviewed alerts only."))
        device = "ESP32" if score.source.endswith("ESP32") else "PC"
        perf = getattr(score, "performance", None) or {}
        if score.source == "Local ESP32":
            from ..recordings.benchmarks import aggregate
            report = self.local[score.model][score.source][0]
            perf = aggregate([svc.read_json(self.store.model_file(k, score.model + "_board")).get("performance", {})
                              for k in report.get("recording_slugs", [])] or [{}])
        self.query_one("#score-info", Static).update(verdict(device, perf, self.tr) + "\n" + self.tr(
            "{clips} recordings   ·   {events} events   ·   {missed} missed\n{basis}  Enter shows per-sound scores.",
            clips=score.recordings, events=score.events, missed=score.events - score.hits, basis=basis))

    @on(DataTable.RowSelected, "#scores")
    def action_breakdown(self) -> None:
        if self.busy:
            return
        if self.page == 2:
            model = self.highlighted_model()
            candidates = [s for s in self.scores if s.model == model and s.source in ("PC", "Local PC", "Same-class overlap")]
            if not candidates:
                self.notify(self.tr("No benchmark for this detector yet."))
                return
            row = min(candidates, key=lambda s: (s.profile != self.profile, s.source != "Local PC"))
        else:
            self.action_page(4)
            if not self.rows:
                return
            row = self.rows[self.query_one("#scores", DataTable).cursor_row]
        if isinstance(row, DatasetScore) and not row.run.labeled:
            self.show_dataset(row.run)
            return
        if not row.breakdown:
            self.notify(self.tr("No breakdown by sound in this report."))
            return
        title = f"{row.model} · {self.tr(row.source)} · {self.tr(svc.PROFILES.get(row.profile, row.profile))}"
        if row.source != "Same-class overlap" and getattr(row, "rule", None) != "overlap":
            title += f" · {self.mode} {self.deadline}"
        self.push_screen(Details(title, by_sound(row, self.current_theme, self.tr)))

    def action_evaluate(self) -> None:
        if not self.clips:
            self.action_score_samples()
            return
        model, package = self.model, self.package

        def complete(result):
            self.local[model] = result
            self.fill_scores()
            self.action_page(4)
            self.status(self.tr("Scored {model} on your labeled recordings.", model=model))
        self.start_job(self.tr("Scoring labeled recordings for {model}", model=model),
                       lambda: (benchmark.package_results(self.store, package) if package
                                else benchmark.local_results(self.store, model)), complete)

    def action_port(self) -> None:
        if not self.busy:
            self.push_screen(PortPicker(), self.edit_port)

    @property
    def port_label(self):
        if not automatic(self.port):
            return self.port
        actual = self.board_info.get("serial_port")
        return (self.tr("Automatic") if self.port == AUTO else short_id(self.port)) + (f" · {actual}" if actual else "")

    def read_board(self, port, **options):
        """Runs in a worker, because the list of boards can wait for Windows."""
        info = svc.probe(port, **options)
        return info and dict(info, more_boards=len(boards()) > 1)

    def watch_board(self):
        """Check presence without reopening a connected device or attaching outside page 5."""
        if self.page not in (2, 5) and not (self.page == 6 and self.mic.uses_board) and (
                self.page not in (3, 4, 9) or not self.packages):
            return
        if (not automatic(self.port) or self.busy or self.checking_usb
                or self.screen is not self.screen_stack[0] or monotonic() < self.retry_usb_after):
            return
        if self.page != 5:
            if not candidates(self.port):
                if self.board_info:
                    self.device_result({})
                return
        port, previous = self.port, self.board_info
        current = previous.get("serial_port")
        self.checking_usb = True

        def checked(info, error):
            self.checking_usb = False
            if (self.port != port or self.board_info is not previous or self.busy
                    or not self.screen_stack or self.screen is not self.screen_stack[0]):
                return
            if error:
                # Avoid sending repeated requests to a busy or incompatible board.
                if error not in (NO_BOARD, AWAY):
                    self.retry_usb_after = monotonic() + 10
                if not previous and self.connection_hint == error:
                    return
                self.board_info = {}
                self.connection_hint = error
            elif info:
                self.board_info = info
                self.connection_hint = ""
                self.remember_board(info)
            else:
                return
            self.refresh_device()
            if self.page == 5:
                self.status(self.tr.error(error) if error else
                            self.tr("Read device on {port}", port=self.port_label))

        def scan():
            try:
                info = self.read_board(port, **({"current": current} if current else {}))
            except Exception as exc:
                self.call_from_thread(checked, None, str(exc))
            else:
                self.call_from_thread(checked, info, "")

        self.run_worker(scan, thread=True, group="usb-watch")

    def action_probe(self) -> None:
        if self.busy:
            return
        self.action_page(5)
        if self.checking_usb and automatic(self.port):
            return
        self.retry_usb_after = 0.
        self.connection_hint = ""
        self.board_info = {}
        self.missing_port = False
        self.refresh_device()
        self.start_job(self.tr("Reading {port}", port=self.port_label), lambda: self.read_board(self.port),
                       self.device_result, on_error=self.handle_probe_error)

    def handle_probe_error(self, error) -> bool:
        if isinstance(error, ConnectionIssue):
            self.connection_hint = str(error)
            self.retry_usb_after = monotonic() + (3 if str(error) in (NO_BOARD, AWAY) else 10)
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
        self.query_one("#board-actions").display = bool(info)
        self.query_one("#board-wifi").display = "wifi" in (info or {})
        self.query_one("#board-mqtt").display = "mqtt" in (info or {})
        key = self.board_model()
        self.query_one("#use-board").display = bool(key and key != self.model)
        if info:
            heading = ("Connected    {model}    /    {cores} inference core(s)" if automatic(self.port) else
                       "Last device read    {model}    /    {cores} inference core(s)")
            lines = [self.tr(heading,
                             model=info.get("model_id") or info.get("detector", self.tr("Unknown")), cores=info.get("inference_cores", "?"))]
            if info.get("standalone") == "1":
                lines = [self.tr("Running on ESP32 · {name}", name=info["model_id"])]
                if key and key != self.model:
                    lines.append(self.tr("Selected on PC · {name}", name=self.model))
                elif not key:
                    lines.append(self.tr("Install the matching package on page 2 with F7."))
            else:
                from .device import board_details
                lines.extend(board_details(info, self.tr))
            if info.get("more_boards"):
                lines.append(self.tr("Another ESP32 is connected. Press O to choose a board."))
        elif self.connection_hint:
            lines = [self.tr.error(self.connection_hint)]
        elif automatic(self.port):
            lines = [self.tr("Looking for an ESP32…")]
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
        if info.get("standalone") == "1":
            from .device import waveform_hint
            if info.get("usb_invoke") != "1":
                hint = self.tr("Update the ESP32 on page 8 to enable USB testing.")
            elif key and key != self.model:
                hint = self.tr("Select Use board model to run tests.")
            elif key:
                hint = self.tr("Page 3 for recordings · Page 4 for datasets · Page 6 for a PC mic")
            else:
                hint = ""
            self.query_one("#replay-result", Static).update(hint)
        elif self.package:
            from .device import waveform_hint
            check = self.checks[self.model]
            hint = waveform_hint(info, self.tr) if check.state == "INT8" else (
                self.tr("FP32 runs on PC. Page 8 creates an INT8 copy.") if check.state == "FP32" else self.tr(check.reason))
            self.query_one("#replay-result", Static).update(hint)
        elif self.last_replay is None:
            self.query_one("#replay-result", Static).update("")
        else:
            model, slug, timing = self.last_replay
            self.query_one("#replay-result", Static).update(self.tr(
                "Last replay    {model}    /    {slug}\nMedian mel {mel:.1f} ms   ·   Model {invoke:.1f} ms   ·   "
                "Rules {detector:.2f} ms\nPress 3 to inspect board alerts.", model=model, slug=slug,
                mel=timing["mel"], invoke=timing["invoke"], detector=timing["detector"]) + "\n" + verdict("ESP32", getattr(self, "last_perf", {}), self.tr))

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
            self.refresh_device()
            self.watch_board()

    def refresh_device(self):
        self.show_device()
        self.dashboard()
        for table, fill in (("#models", self.fill_models), ("#convert-models", self.fill_conversion)):
            grid = self.query_one(table, DataTable)
            row = grid.cursor_row
            fill()
            if row < grid.row_count:
                grid.move_cursor(row=row, animate=False)
        self.conversion_hint()
        self.mic.show_hint()
        self.sync_controls()

    def device_result(self, info) -> None:
        self.board_info = info
        self.remember_board(info)
        self.connection_hint = ""
        self.missing_port = False
        self.refresh_device()
        if info:
            self.status(self.tr("Read device on {port}", port=self.port_label))

    def action_replay(self) -> None:
        if self.blocked("replay"):
            return
        if not self.slug:
            self.notify(self.tr("Select a recording on page 3 first."))
            return
        self.replay(self.slug, paired=False)

    def replay(self, slug: str, *, paired: bool) -> None:
        port, model = self.port, self.model

        def complete(result):
            info, doc = result
            if self.package:
                self.comparisons.clear_project()
                self.device_result(info)
                self.display_run(slug, "both" if paired else "board")
                if paired:
                    self.action_page(3)
                    self.focus_alerts()
                message = f"{slug} · " + verdict("ESP32", doc["performance"], self.tr)
                self.query_one("#replay-result", Static).update(Text(message))
                self.status(message)
                return
            timing = doc["board"]["ms_median"]
            self.last_replay = model, slug, timing
            self.last_perf = doc.get("performance", {})
            self.comparisons.clear_project()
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

    def start_job(self, label, operation, complete, *, can_stop=False, fallback="", settled=None, on_error=None, transient=False,
                  activity=None) -> None:
        if self.busy:
            self.notify(self.tr("A task is already running."))
            return
        self.busy = True
        self.cancel.clear()
        self.job_name = label if can_stop else ""
        self.status(f"●  {label} …")
        indicator = None
        if activity:
            from .activity import Activity
            indicator = Activity(self, activity, label)
        self.sync_controls()

        def finish(result=None, error=None):
            self.busy = False
            if indicator:
                indicator.stop()
            # A callback may open a dialog without updating the activity bar.
            self.status(self.tr("Ready"))
            if settled:
                settled(error)
            self.sync_controls()
            if isinstance(error, InterruptedError):
                self.log_message(f"{label}   ·   " + self.tr("Stopped. No partial result saved."))
                self.status(fallback + self.tr("Stopped. No partial result saved."))
            elif error is not None:
                message = self.tr.error(str(error))
                if not transient:
                    self.log_message(f"{label}   ·   {fallback}{message}")
                if on_error and on_error(error):
                    return
                self.status(f"{fallback}{self.tr('Failed')}   /   {message}")
                self.notify(f"{fallback}{message}", title=label, severity="error", markup=False, timeout=7)
            else:
                if not settled and not transient:
                    self.log_message("✓  " + label)
                complete(result)

        def process():
            try:
                result = operation(indicator.watch) if indicator else operation()
            except Exception as exc:
                self.call_from_thread(finish, error=exc)
            else:
                self.call_from_thread(finish, result)
        self.run_worker(process, thread=True)
