"""RSED terminal workspace. The selected detector is local to this session."""
from __future__ import annotations

from pathlib import Path
from threading import Event

from rich.text import Text
from textual import on
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, ContentSwitcher, DataTable, Input, Static

from .. import __version__
from ..detector import DEFAULT_BUNDLE, DetectorSpec, FeatureLayout, bundle_names, bundle_path
from ..recordings import RecordingStore
from . import services as svc

PAGES = ("Dashboard", "Detectors", "Recordings", "Benchmark", "ESP32-S3")
MINT, BLUE, SOFT = "#5be2c2", "#a8baff", "#9eb1c8"


def percent(value: float | None) -> str:
    return f"{value:.2%}" if value is not None else "—"


def button(label: str, name: str, primary: bool = False) -> Button:
    return Button(label, id=name, flat=True, classes="primary" if primary else "")


def table(name: str) -> DataTable:
    return DataTable(id=name, cursor_type="row", zebra_stripes=True, cursor_background_priority="css")


class Prompt(ModalScreen[str]):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, value: str = ""):
        super().__init__()
        self.prompt = title
        self.value = value

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt-box"):
            yield Static(self.prompt, markup=False)
            yield Input(value=self.value)
            yield Static("Enter  Confirm     Esc  Cancel")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value.strip())


class Help(ModalScreen):
    BINDINGS = [("escape,question_mark,enter", "dismiss", "Close")]

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="help-box"):
            yield Static(
                "[bold #5be2c2]RSED   /   Keyboard shortcuts[/]\n\n"
                "1–5     Switch pages        Tab / Shift+Tab   Move focus\n"
                "↑ ↓     Browse rows         Enter   Choose detector\n"
                "/       Filter recordings   A       Import audio\n"
                "R       Run selected clip   Esc     Stop inference or replay\n"
                "F5      Refresh files\n"
                "P       Switch profile      T       Switch recall deadline\n"
                "E       Score local PC results using saved labels\n"
                "Q       Quit                Esc     Close this dialog\n\n"
                "On Recordings, select a clip and run it on PC first.\n"
                "Use ESP32-S3 to probe a port or replay that clip via USB.\n"
                "Detector choices last until you quit. Use rsed review\n"
                "real-life in another terminal to listen and add labels.")


class RsedApp(App):
    TITLE = "RSED"
    CSS_PATH = "app.tcss"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = [(str(i), f"page({i})", name) for i, name in enumerate(PAGES, 1)] + [
        ("question_mark", "help", "Help"), ("f5", "reload", "Refresh"), ("q", "quit", "Quit"),
        ("a", "import_audio", "Import"), ("slash", "filter", "Find recording"),
        ("r", "detect", "Run"), ("p", "profile", "Profile"), ("t", "deadline", "Deadline"),
        ("e", "evaluate", "Score local results"),
        ("escape", "cancel_job", "Stop"),
    ]

    def __init__(self, model: str = DEFAULT_BUNDLE, store: str = "real_life", port: str = "/dev/ttyACM0"):
        super().__init__()
        self.model = model
        self.store = RecordingStore.named(store)
        self.port = port
        self.page = 1
        self.slug = None
        self.filter_text = ""
        self.source = "pc"
        self.profile = "home"
        self.metric = "class_aware_any"
        self.local = {}
        self.busy = False
        self.cancel = Event()
        self.job_name = ""
        self.board_info = {}
        self.specs = {}
        self.scores = []
        self.clips = {}

    def compose(self) -> ComposeResult:
        with Horizontal(id="top"):
            yield Static(f"▂▅█▃▆▂  RSED  [#9eb1c8]v{__version__}[/]", id="logo")
            yield Static(id="active", markup=False)
        with Horizontal(id="workspace"):
            with Vertical(id="rail"):
                for i, name in enumerate(PAGES, 1):
                    yield button(f"{i}  {name}", f"nav-{i}")
            with ContentSwitcher(initial="page-1", id="views"):
                with VerticalScroll(id="page-1", classes="page"):
                    yield Static("OVERVIEW", classes="title")
                    with Horizontal(id="overview"):
                        yield Static(id="summary", classes="card")
                        yield Static(id="library", classes="card")
                    yield Static(id="recall", classes="card")
                    with Horizontal(id="actions"):
                        yield button("Import audio", "add", True)
                        yield button("Run sample", "sample")
                        yield button("Compare", "compare")
                with VerticalScroll(id="page-2", classes="page"):
                    yield Static("DETECTORS    /    Enter to activate", classes="title")
                    yield table("models")
                    yield Static(id="details", classes="card", markup=False)
                with VerticalScroll(id="page-3", classes="page"):
                    yield Static("RECORDINGS", id="recording-title", classes="title", markup=False)
                    with Horizontal(classes="tools"):
                        yield button("Run on PC", "run", True)
                        yield button("Import", "import")
                        yield button("Find", "find")
                        yield button("View PC", "source")
                    yield table("clips")
                    yield Static(id="selected", markup=False)
                    yield table("events")
                with VerticalScroll(id="page-4", classes="page"):
                    yield Static("BENCHMARK    /    Class-aware recall", classes="title")
                    with Horizontal(classes="tools"):
                        yield button("Quiet", "profile")
                        yield button("@any", "deadline")
                        yield button("Evaluate local PC", "evaluate", True)
                    yield table("scores")
                    yield Static(id="score-info", classes="card", markup=False)
                with VerticalScroll(id="page-5", classes="page"):
                    yield Static("ESP32-S3    /    USB replay", classes="title")
                    yield Static(id="port", classes="card", markup=False)
                    with Horizontal(classes="tools"):
                        yield button("Read device", "probe", True)
                        yield button("Edit port", "edit-port")
                        yield button("Replay clip", "replay")
                    yield Static(id="device", classes="card", markup=False)
                    yield Static(id="replay-result", classes="note", markup=False)
        yield Static(id="status", markup=False)
        yield Static("1–5 Pages   Tab Focus   ↑↓ Browse   F5 Refresh   ? Help   Q Quit", id="keys", markup=False)

    def on_mount(self) -> None:
        for name, columns in {
            "models": ("Detector", "Backbone", "Features", "Profiles"),
            "clips": ("Recording ID", "Length", "PC", "ESP32"),
            "events": ("Alert at", "Profile", "Sounds"),
            "scores": ("Detector", "Source", "Hits", "Recall", "Precision", "F1", "Verdicts"),
        }.items():
            self.query_one("#" + name, DataTable).add_columns(*columns)
        self.action_reload()
        self.action_page(1)

    def on_resize(self, event) -> None:
        root = self.screen_stack[0]
        root.set_class(event.size.width < 98 or event.size.height < 26, "small")
        root.set_class(event.size.width < 64, "narrow")
        names = PAGES if event.size.width >= 75 else ("Home", "Models", "Audio", "Scores", "USB")
        for i, item in enumerate(root.query("#rail Button"), 1):
            item.label = f"{i}  {names[i - 1]}"
        if self.is_mounted and self.screen is root:
            self.dashboard()

    def status(self, message: str) -> None:
        bar = self.query_one("#status", Static)
        bar.set_class(self.busy, "working")
        bar.update(message)

    def action_help(self) -> None:
        if not self.busy:
            self.push_screen(Help())

    def action_page(self, page: int) -> None:
        self.page = page
        self.query_one(ContentSwitcher).current = f"page-{page}"
        for i, item in enumerate(self.query("#rail Button"), 1):
            item.set_class(i == page, "current")
        focus = ("#add", "#models", "#clips", "#scores", "#probe")[page - 1]
        self.query_one(focus).focus()

    def action_reload(self) -> None:
        if self.busy:
            return
        self.specs.clear()
        for name in bundle_names():
            try:
                path = bundle_path(name)
                spec = DetectorSpec.load(path)
                self.specs[name] = (spec, FeatureLayout.load(path / spec.feature_metadata).width)
            except (OSError, ValueError, KeyError) as exc:
                self.notify(f"{name}: {exc}", severity="error", markup=False)
        self.clips.clear()
        for slug in self.store.slugs():
            try:
                meta = self.store.meta(slug)
                if isinstance(meta.get("duration"), (int, float)):
                    self.clips[slug] = meta
            except (OSError, ValueError, AttributeError):
                self.notify(f"Skipped invalid recording {slug}", severity="warning", markup=False)
        self.local.clear()
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        self.show_device()
        self.status(f"Ready    /    {self.store.root}    /    {len(self.clips)} recordings")

    def dashboard(self) -> None:
        self.query_one("#active", Static).update(f"{self.model}   /   {self.store.name}")
        summary = Text("ACTIVE DETECTOR\n", SOFT)
        if self.model in self.specs:
            spec, width = self.specs[self.model]
            summary.append(spec.name, f"bold {MINT}")
            summary.append(f"  ·  {spec.backbone.upper()}\n{width} features  ·  {len(spec.keys)} sounds\n"
                           f"{spec.window_seconds:g} s window  ·  {spec.hop_seconds:g} s hop", "white")
        else:
            summary.append("Unavailable. Choose a detector on page 2.")
        self.query_one("#summary", Static).update(summary)
        library = Text("WORKSPACE\n", SOFT)
        library.append(f"{len(self.clips)} recordings\n{len(self.specs)} detectors\n", "bold white")
        library.append("USB  ·  Last probe OK" if self.board_info else "USB  ·  Unchecked", BLUE)
        self.query_one("#library", Static).update(library)
        data = [s for s in self.scores if s.model == self.model and s.source in ("PC", "ESP32")]
        bars = Text(f"SAVED RECALL    /    Class-aware {self.deadline}\n", SOFT)
        if not data:
            bars.append("No saved report for this detector. Use Benchmark to evaluate labeled clips.")
        for score in sorted(data, key=lambda s: (s.profile, s.source != "PC")):
            length = 16 if self.size.width >= 75 else 7
            filled = round((score.recall or 0) * length)
            color = MINT if score.source == "PC" else BLUE
            bars.append(f"\n{svc.PROFILES.get(score.profile, score.profile):<10}{score.source:<7}", "white")
            bars.append("━" * filled, color).append("─" * (length - filled), "#364960")
            bars.append(f"  {percent(score.recall):>7}", "bold " + color)
            bars.append(f"  {score.hits}/{score.events}", SOFT)
        self.query_one("#recall", Static).update(bars)

    def fill_models(self) -> None:
        grid = self.query_one("#models", DataTable)
        grid.clear()
        for name, (spec, width) in self.specs.items():
            title = Text(("● " if self.model == name else "  ") + name, MINT if self.model == name else "")
            grid.add_row(title, spec.backbone, width, ", ".join(spec.sites), key=name)
        if self.model in self.specs:
            grid.move_cursor(row=list(self.specs).index(self.model), animate=False)

    @on(DataTable.RowHighlighted, "#models")
    def show_model(self, event: DataTable.RowHighlighted) -> None:
        name = event.row_key.value
        if name in self.specs:
            spec, _ = self.specs[name]
            self.query_one("#details", Static).update(
                f"{spec.name}   ·   {spec.window_seconds:g} s window / {spec.hop_seconds:g} s hop\n"
                f"Heads    {', '.join(spec.heads)}\nSounds   {', '.join(spec.keys)}")

    @on(DataTable.RowSelected, "#models")
    def select_model(self, event: DataTable.RowSelected) -> None:
        if self.busy:
            return
        self.model = event.row_key.value
        self.source = "pc"
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        self.status(f"Selected {self.model} for this session. Press 3 to choose a recording.")

    def fill_clips(self) -> None:
        grid = self.query_one("#clips", DataTable)
        grid.clear()
        visible = []
        for slug, meta in self.clips.items():
            if self.filter_text.casefold() not in f"{slug} {meta.get('title', '')}".casefold():
                continue
            visible.append(slug)
            results = ["✓" if self.store.model_file(slug, key).exists() else "—"
                       for key in (self.model, self.model + "_board")]
            grid.add_row(Text(slug if len(slug) <= 32 else slug[:24] + "…" + slug[-7:]),
                         f"{meta['duration']:.1f}s", *results, key=slug)
        label = f"RECORDINGS    /    {len(visible)} of {len(self.clips)}"
        if self.filter_text:
            label += f"    /    {self.filter_text}"
        self.query_one("#recording-title", Static).update(label)
        if self.slug not in visible:
            self.slug = visible[0] if visible else None
        if self.slug:
            grid.move_cursor(row=visible.index(self.slug), animate=False)
        self.show_alerts()

    @on(DataTable.RowHighlighted, "#clips")
    def highlight_clip(self, event: DataTable.RowHighlighted) -> None:
        if event.cursor_row == event.data_table.cursor_row and event.data_table.row_count:
            self.slug = event.row_key.value
            self.show_alerts()

    def show_alerts(self) -> None:
        grid = self.query_one("#events", DataTable)
        grid.clear()
        label = self.query_one("#selected", Static)
        self.show_device()
        self.query_one("#source", Button).label = "To ESP32" if self.source == "pc" else "To PC"
        if not self.slug:
            label.update("No matches. Press / to clear the filter." if self.filter_text else
                         "Press A to import audio or run the sample on Dashboard.")
            return
        key = self.model if self.source == "pc" else self.model + "_board"
        doc = svc.read_json(self.store.model_file(self.slug, key))
        if "episodes" not in doc:
            hint = "Press R to run on PC." if self.source == "pc" else "Use page 5 to replay on ESP32-S3."
            label.update(f"{self.slug}    /    No results. {hint}")
            return
        alerts = [(e["t_on"], site, e["hazards"]) for site, events in doc["episodes"].items() for e in events]
        for time, site, sounds in sorted(alerts):
            grid.add_row(f"{time:.2f} s", svc.PROFILES.get(site, site), ", ".join(sounds))
        source = "PC" if self.source == "pc" else "ESP32"
        label.update(f"{source}   /   {len(alerts)} alerts   /   {self.slug}")

    def action_filter(self) -> None:
        if self.busy:
            return

        def update(value):
            if value is not None:
                self.filter_text = value
                self.fill_clips()
                self.action_page(3)
        self.push_screen(Prompt("Find by title or ID. Leave blank to show all.", self.filter_text), update)

    def action_import_audio(self) -> None:
        def selected(value):
            if value:
                self.start_job("Preparing audio", lambda: svc.import_audio(self.store, Path(value)), self.imported)
        if not self.busy:
            self.push_screen(Prompt("Audio file path   /   WAV, MP3, FLAC or OGG"), selected)

    def imported(self, slug: str) -> None:
        self.filter_text = ""
        self.clips[slug] = self.store.meta(slug)
        self.slug = slug
        self.source = "pc"
        self.fill_clips()
        self.dashboard()
        self.action_page(3)
        self.status(f"Prepared {slug}. Press R to detect events.")

    def action_detect(self) -> None:
        if self.page != 3:
            self.action_page(3)
            return
        if not self.slug:
            self.notify("Choose or import a recording first.")
            return
        slug, model = self.slug, self.model
        self.start_job(f"Running {model} on {slug}", lambda: svc.detect(self.store, slug, model, self.progress),
                       lambda doc: self.detected(slug, doc), can_stop=True)

    def detected(self, slug, doc) -> None:
        self.slug = slug
        self.source = "pc"
        self.fill_clips()
        if self.local.pop(self.model, None) is not None:
            self.fill_scores()
        counts = "    ".join(f"{svc.PROFILES.get(k, k)} {len(v)}" for k, v in doc["episodes"].items())
        self.status(f"PC alerts    /    {counts}    /    {slug}")

    @property
    def deadline(self) -> str:
        return "@any" if self.metric == "class_aware_any" else "@5s"

    def action_deadline(self) -> None:
        self.metric = "class_aware_at_5s" if self.deadline == "@any" else "class_aware_any"
        self.fill_scores()

    def action_profile(self) -> None:
        self.profile = "hospital" if self.profile == "home" else "home"
        self.fill_scores()
        self.action_page(4)

    def fill_scores(self) -> None:
        self.query_one("#deadline", Button).label = self.deadline
        self.query_one("#profile", Button).label = svc.PROFILES[self.profile]
        self.scores = svc.published(self.metric)
        for model, (report, verdict) in self.local.items():
            self.scores.extend(svc.scores(model, "Local PC", report, verdict, self.metric))
        self.dashboard()
        grid = self.query_one("#scores", DataTable)
        grid.clear()
        self.rows = sorted((s for s in self.scores if s.profile == self.profile),
                           key=lambda s: (s.model != self.model, s.source != "Local PC", s.source != "PC",
                                          -(s.recall or 0)))
        for index, score in enumerate(self.rows):
            grid.add_row(score.model, score.source, f"{score.hits}/{score.events}", percent(score.recall),
                         percent(score.precision), percent(score.f1), "All" if score.inferred else "Manual",
                         key=str(index))
        if not self.rows:
            self.query_one("#score-info", Static).update("No saved reports here. Evaluate labeled PC recordings.")

    @on(DataTable.RowHighlighted, "#scores")
    def highlight_score(self, event: DataTable.RowHighlighted) -> None:
        if event.cursor_row >= len(self.rows):
            return
        score = self.rows[event.cursor_row]
        basis = "manual + inferred judgments" if score.inferred else "manual judgments only"
        self.query_one("#score-info", Static).update(
            f"{score.recordings} recordings   ·   {score.events} events   ·   {self.deadline}\n"
            f"Precision and F1 use {basis}.\n"
            "P changes profile. T switches between 5 seconds and any matching time.")

    def action_evaluate(self) -> None:
        model = self.model

        def complete(result):
            self.local[model] = result
            self.fill_scores()
            self.action_page(4)
            self.status(f"Evaluated {model} in memory. Published reports are unchanged.")
        self.start_job(f"Scoring labeled recordings for {model}", lambda: svc.local_results(self.store, model), complete)

    def show_device(self) -> None:
        self.query_one("#port", Static).update(f"Port    {self.port}\nClip    {self.slug or 'Choose on page 3'}")
        info = self.board_info
        if info:
            lines = [f"Last device read    {info.get('detector', 'Unknown')}    /    "
                     f"{info.get('inference_cores', '?')} inference core(s)"]
            for name, key in (("Tensor arena used", "arena"), ("Internal heap free", "internal_free"),
                              ("PSRAM free", "psram_free")):
                if str(info.get(key, "")).isdigit():
                    lines.append(f"{name:<24}{int(info[key])/1024:,.1f} KiB")
        else:
            lines = ["No device reading. Connect a board running the detect firmware.",
                     "Select Read device to request memory and firmware details."]
        self.query_one("#device", Static).update("\n".join(lines))

    def edit_port(self, value: str | None) -> None:
        if value:
            self.port = value
            self.board_info = {}
            self.query_one("#replay-result", Static).update("")
            self.show_device()
            self.dashboard()

    def device_result(self, info) -> None:
        self.board_info = info
        self.show_device()
        self.dashboard()
        self.status(f"Read device on {self.port}")

    def replay(self) -> None:
        slug, port, model = self.slug, self.port, self.model
        if not slug:
            self.notify("Select a recording on page 3 first.")
            return

        def complete(result):
            info, doc = result
            self.device_result(info)
            self.source = "board"
            self.slug = slug
            self.fill_clips()
            timing = doc["board"]["ms_median"]
            self.status(f"Replay complete    /    {doc['board']['comparison']['windows']} windows    /    {slug}")
            self.query_one("#replay-result", Static).update(
                f"Last replay    {model}    /    {slug}\n"
                f"Median mel {timing['mel']:.1f} ms   ·   Model {timing['invoke']:.1f} ms   ·   "
                f"Rules {timing['detector']:.2f} ms\nPress 3 to inspect board alerts.")
        self.start_job(f"Replaying {slug} on {port}",
                       lambda: svc.replay(self.store, slug, model, port, self.progress), complete, can_stop=True)

    def action_cancel_job(self) -> None:
        if self.busy and self.job_name:
            self.cancel.set()
            self.status("Stopping after the current batch…")

    def action_quit(self) -> None:
        if not self.busy:
            self.exit()
        elif self.job_name:
            self.action_cancel_job()
        else:
            self.notify("Wait for the current task to finish before quitting.")

    def progress(self, done: int, total: int) -> None:
        if self.cancel.is_set():
            raise InterruptedError
        self.call_from_thread(self.status, f"{done/total:5.1%}   Esc to stop   /   {self.job_name}")

    def start_job(self, label, operation, complete, *, can_stop=False) -> None:
        if self.busy:
            self.notify("A task is already running.")
            return
        self.busy = True
        self.cancel.clear()
        self.job_name = label if can_stop else ""
        self.status(f"●  {label} …")

        def finish(result=None, error=None):
            self.busy = False
            if isinstance(error, InterruptedError):
                self.status("Stopped. No new detector results saved.")
            elif error is not None:
                self.status(f"Failed    /    {error}")
                self.notify(str(error), title=label, severity="error", markup=False, timeout=7)
            else:
                complete(result)

        def process():
            try:
                result = operation()
            except Exception as exc:
                self.call_from_thread(finish, error=exc)
            else:
                self.call_from_thread(finish, result)
        self.run_worker(process, thread=True)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        name = event.button.id
        if name.startswith("nav-"):
            self.action_page(int(name[-1]))
        elif name in ("add", "import"):
            self.action_import_audio()
        elif name == "sample":
            def prepared(slug):
                self.imported(slug)
                self.action_detect()
            self.start_job("Preparing glass-break sample", lambda: svc.import_audio(self.store, svc.SAMPLE), prepared)
        elif name == "compare":
            self.action_page(4)
        elif name == "run":
            self.action_detect()
        elif name == "find":
            self.action_filter()
        elif name == "source":
            self.source = "board" if self.source == "pc" else "pc"
            self.show_alerts()
        elif name == "profile":
            self.action_profile()
        elif name == "deadline":
            self.action_deadline()
        elif name == "evaluate":
            self.action_evaluate()
        elif name == "edit-port" and not self.busy:
            self.push_screen(Prompt("USB serial port", self.port), self.edit_port)
        elif name == "probe":
            self.start_job(f"Reading {self.port}", lambda: svc.probe(self.port), self.device_result)
        elif name == "replay":
            self.replay()
