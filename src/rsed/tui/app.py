"""RSED terminal workspace. The selected detector is local to this session."""
from __future__ import annotations

from threading import Event

from rich.text import Text
from textual import on
from textual.app import App
from textual.widgets import Button, ContentSwitcher, DataTable, Static

from ..detector import DEFAULT_BUNDLE, DetectorSpec, FeatureLayout, bundle_names, bundle_path
from ..recordings import RecordingStore
from . import benchmark, services as svc
from .comparison import compare_alerts, export_alerts
from .controls import COMMANDS, GRAPHITE, PAGES, PAPER, CommandMenu, Details, Prompt, VideoChoice
from .microphone import LiveMic
from .review import ReviewSession
from .views import alert_table, by_sound, percent, recall_chart, sound, workspace


class RsedApp(App):
    TITLE = "RSED"
    CSS_PATH = "app.tcss"
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = ([(str(i), f"page({i})", name) for i, name in enumerate(PAGES, 1)]
                + [(cmd.key, action, cmd.label) for action, cmd in COMMANDS.items()]
                + [("ctrl+p", "help", "Commands")])

    def __init__(self, model: str = DEFAULT_BUNDLE, store: str = "real_life", port: str = "/dev/ttyACM0",
                 theme: str = "paper"):
        super().__init__()
        self.register_theme(PAPER)
        self.register_theme(GRAPHITE)
        self.theme = theme
        self.model = model
        self.store = RecordingStore.named(store)
        self.review = ReviewSession(self.store)
        self.port = port
        self.page = 1
        self.slug = None
        self.filter_text = ""
        self.source = "both"
        self.diff_only = False
        self.alerts = []
        self.available = set()
        self.profile = "home"
        self.aware = True
        self.deadline = "@any"
        self.archive = {}
        self.local = {}
        self.busy = False
        self.cancel = Event()
        self.job_name = ""
        self.board_info = {}
        self.specs = {}
        self.scores = []
        self.clips = {}

    def compose(self):
        yield from workspace()

    def on_unmount(self) -> None:
        self.review.close()

    def on_mount(self) -> None:
        for name, columns in {
            "models": ("Detector", "Backbone", "Features", "Profiles"),
            "clips": ("Recording ID", "Length", "PC", "ESP32", "Video"),
            "scores": ("Detector", "Run", "Found", "Recall", "Precision", "F1"),
        }.items():
            self.query_one("#" + name, DataTable).add_columns(*columns)
        self.action_reload()
        self.action_page(1)

    def on_resize(self, event) -> None:
        root = self.screen_stack[0]
        root.set_class(event.size.width < 100 or event.size.height < 30, "small")
        root.set_class(event.size.width < 75, "narrow")
        names = PAGES if event.size.width >= 75 else ("Home", "Models", "Audio", "Scores", "USB")
        for i, item in enumerate(root.query("#nav Button"), 1):
            item.label = f"{i}  {names[i - 1]}"
        if self.is_mounted and self.screen is root:
            self.dashboard()
            self.render_alerts()
            self.shortcuts()

    def shortcuts(self) -> None:
        actions = ("A Import   M Mic   S Sample", "↑↓ Browse   Enter Select", "M Mic   Enter Alerts   V View",
                   "C Class   T Time   P Profile", "U Read   Y Replay")
        prefix = "1–5 Pages   Tab Focus   " if self.size.width >= 75 else "1–5 Pages   "
        self.query_one("#keys", Static).update(prefix + actions[self.page - 1] + "   ? Commands   Q Quit")

    def status(self, message: str) -> None:
        bar = self.query_one("#status", Static)
        bar.set_class(self.busy, "working")
        bar.update(message)
        self.query_one("#stop").set_class(bool(self.busy and self.job_name), "running")

    def action_help(self) -> None:
        if self.busy:
            self.notify("Esc stops a run. Open commands once the task finishes.")
            return

        async def execute(action):
            if action:
                await self.run_action(action)
        self.push_screen(CommandMenu(), execute)

    def action_theme_switch(self) -> None:
        self.theme = GRAPHITE.name if self.theme == PAPER.name else PAPER.name
        self.dashboard()
        self.status(f"{self.theme.title()} theme   ·   Press L to switch")

    def action_page(self, page: int) -> None:
        self.page = page
        self.query_one(ContentSwitcher).current = f"page-{page}"
        for i, item in enumerate(self.query("#nav Button"), 1):
            item.set_class(i == page, "current")
        focus = ("#add", "#models", "#clips", "#scores", "#probe")[page - 1]
        self.query_one(focus).focus()
        self.shortcuts()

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
        self.archive.clear()
        self.local.clear()
        self.fill_models()
        self.fill_clips()
        self.fill_scores()
        self.show_device()
        self.status(f"Ready    /    {self.store.root}    /    {len(self.clips)} recordings")

    def dashboard(self) -> None:
        self.query_one("#active", Static).update(f"{self.model}   /   {self.store.name}")
        summary = Text()
        if self.model in self.specs:
            spec, width = self.specs[self.model]
            summary.append(f"{spec.name}  ·  {spec.backbone.upper()}\n", "bold")
            summary.append(f"{len(spec.keys)} sound types  ·  {width} features\n"
                           f"{spec.window_seconds:g} s window  ·  {spec.hop_seconds:g} s step")
        else:
            summary.append("Unavailable. Choose a detector on page 2.")
        self.query_one("#summary", Static).update(summary)
        device = "Last USB check OK" if self.board_info else "USB not checked"
        self.query_one("#library", Static).update(f"{len(self.clips)} recordings\n{len(self.specs)} detectors\n{device}")
        data = [s for s in self.scores if s.model == self.model and s.source in ("PC", "ESP32")]
        self.query_one("#chart-title", Static).update(f"Published recall   /   {self.mode} {self.deadline}")
        self.query_one("#recall", Static).update(recall_chart(data, self.size.width, self.current_theme))

    def fill_models(self) -> None:
        grid = self.query_one("#models", DataTable)
        grid.clear()
        for name, (spec, width) in self.specs.items():
            title = Text(("● " if self.model == name else "  ") + name, "bold" if self.model == name else "")
            grid.add_row(title, spec.backbone, width, ", ".join(svc.PROFILES.get(s, s) for s in spec.sites), key=name)
        if self.model in self.specs:
            grid.move_cursor(row=list(self.specs).index(self.model), animate=False)

    @on(DataTable.RowHighlighted, "#models")
    def show_model(self, event: DataTable.RowHighlighted) -> None:
        name = event.row_key.value
        if name in self.specs:
            spec, _ = self.specs[name]
            self.query_one("#details", Static).update(
                f"{spec.name}   ·   {spec.window_seconds:g} s window / {spec.hop_seconds:g} s hop\n"
                f"Sounds   {', '.join(map(sound, spec.keys))}\nHeads    {', '.join(spec.heads)}")

    @on(DataTable.RowSelected, "#models")
    def select_model(self, event: DataTable.RowSelected) -> None:
        if self.busy:
            return
        self.model = event.row_key.value
        self.source = "both"
        self.diff_only = False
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
                         f"{meta['duration']:.1f}s", *results, "✓" if meta.get("video") else "—", key=slug)
        label = f"Recordings   /   {len(visible)} of {len(self.clips)}"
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
        if (event.cursor_row == event.data_table.cursor_row and event.data_table.row_count
                and self.slug != event.row_key.value):
            self.slug = event.row_key.value
            self.show_alerts()

    @on(DataTable.RowSelected, "#clips")
    def focus_alerts(self) -> None:
        self.query_one("#events").focus()

    @on(DataTable.RowSelected, "#events")
    def focus_clips(self) -> None:
        self.query_one("#clips").focus()

    def show_alerts(self) -> None:
        self.show_device()
        docs = {}
        if self.slug:
            for source, suffix in (("pc", ""), ("board", "_board")):
                doc = svc.read_json(self.store.model_file(self.slug, self.model + suffix))
                if isinstance(doc.get("episodes"), dict):
                    docs[source] = doc
        self.available = set(docs)
        self.alerts = compare_alerts(docs.get("pc", {}), docs.get("board", {}))
        self.render_alerts()

    def render_alerts(self) -> None:
        paired = len(self.available) == 2
        view = self.source if paired else next(iter(self.available), "pc")
        comparing = view == "both" and paired
        grid = self.query_one("#events", DataTable)
        titles = {"pc": "PC", "board": "ESP32", "both": "Both"}
        self.query_one("#source", Button).label = f"V  {titles[view]}"
        self.query_one("#differences", Button).label = "D  Show all" if comparing and self.diff_only else "D  Diff only"
        self.query_one("#source").disabled = self.query_one("#differences").disabled = not paired
        padding = 2 if self.size.width < 100 or self.size.height < 30 else 6
        width = min(self.size.width, 126) - padding
        totals = alert_table(grid, self.alerts, view, self.diff_only, width)
        label = self.query_one("#selected", Static)
        if not self.available:
            if self.slug:
                label.update("No runs yet. Press R for PC or B for both.")
            elif self.filter_text:
                label.update("No results. Clear the search with /.")
            else:
                label.update("A  Import audio   ·   S  Run sample")
            return

        label.update(totals if comparing else f"{titles[view]}   /   {totals}   ·   {self.slug}")

    def action_view(self) -> None:
        self.action_page(3)
        if len(self.available) == 2:
            self.source = {"both": "pc", "pc": "board", "board": "both"}[self.source]
            self.diff_only = False
            self.render_alerts()
        else:
            self.notify("Run both devices with B to compare their alerts.")

    def action_differences(self) -> None:
        self.action_page(3)
        if len(self.available) != 2:
            self.notify("Run both devices with B to compare their alerts.")
            return
        self.source = "both"
        self.diff_only = not self.diff_only
        self.render_alerts()
        self.status("Match requires the same start time, profile and set of sound types.")

    def action_export(self) -> None:
        if self.busy:
            return
        if not self.slug or not self.available:
            self.notify("Select a recording with results first.")
            return
        try:
            path = export_alerts(self.store.path(self.slug), self.model, self.alerts, paired=len(self.available) == 2)
        except OSError as exc:
            self.notify(str(exc), severity="error", markup=False)
        else:
            self.push_screen(Details("Saved all alerts", Text(f"{path}\n\n")))

    def action_filter(self) -> None:
        if self.busy:
            return

        def update(value):
            if value is not None:
                self.filter_text = value
                self.fill_clips()
                self.action_page(3)
        self.push_screen(Prompt("Find recordings", "Search by title or ID. Leave blank to show all.", self.filter_text), update)

    def action_review(self) -> None:
        if self.busy:
            return
        if not self.slug:
            self.notify("Select or import a recording first.")
            return
        if not self.available:
            self.run_pc(both=False, review=True)
            return
        board = self.source == "board" or "pc" not in self.available
        source = self.model + ("_board" if board and "board" in self.available else "")
        slug, profile = self.slug, self.profile

        def opened(result):
            url, launched = result
            self.status(f"Web UI running   /   {url.split('?')[0]}   ·   Keep RSED open")
            if not launched:
                self.push_screen(Details("Open this address in your browser", Text(f"{url}\n\nKeep RSED open.\n")))
        self.start_job("Opening web review", lambda: self.review.open(slug, source, profile), opened)

    def action_microphone(self) -> None:
        if self.busy:
            self.notify("Finish the current task before recording.")
            return
        if self.model not in self.specs:
            self.notify("Select a detector on page 2 first.")
            return

        def saved(slug):
            if slug:
                self.local.pop(self.model, None)
                self.diff_only = False
                self.imported(slug)
                self.fill_scores()
                self.status(f"Saved recording   /   {len(self.alerts)} alerts   ·   W  Web UI   ·   X  Save CSV")

        self.push_screen(LiveMic(self.store, self.model, self.specs[self.model][0]), saved)

    def action_import_audio(self) -> None:
        if self.busy:
            return

        def selected(value):
            if not value:
                return
            path = svc.audio_path(value)

            def prepare(keep, tracks=None):
                if keep is not None:
                    label = "Preparing audio and video" if keep else "Preparing audio"
                    self.start_job(label, lambda: svc.import_audio(self.store, path, keep_video=keep, tracks=tracks),
                                   self.imported)
                else:
                    self.status("Import cancelled. No files added.")

            def choose(tracks):
                if tracks.has_video:
                    self.status("Choose whether to include a video preview.")
                    self.push_screen(VideoChoice(), lambda keep: prepare(keep, tracks))
                else:
                    prepare(False, tracks)

            if path.suffix.lower() in svc.CONTAINERS:
                self.start_job("Checking media tracks", lambda: svc.FFmpeg().tracks(path), choose)
            else:
                prepare(False)
        self.push_screen(Prompt("Import audio or video", "Paste a Linux or Windows path, e.g. C:\\Audio\\clip.mp4"), selected)

    def imported(self, slug: str) -> None:
        self.filter_text = ""
        self.clips[slug] = self.store.meta(slug)
        self.slug = slug
        self.source = "pc"
        self.fill_clips()
        self.dashboard()
        self.action_page(3)
        self.status("Ready. Press R to run on PC or B to run on PC and ESP32-S3.")

    def action_sample(self) -> None:
        def prepared(slug):
            self.imported(slug)
            self.action_detect()
        self.start_job("Preparing sample", lambda: svc.import_audio(self.store, svc.SAMPLE), prepared)

    def action_detect(self) -> None:
        self.run_pc(both=False)

    def action_both(self) -> None:
        self.run_pc(both=True)

    def run_pc(self, *, both: bool, review: bool = False) -> None:
        self.action_page(3)
        if not self.slug:
            self.notify("Press A to import a recording first.")
            return
        slug, model = self.slug, self.model

        def complete(doc):
            self.display_run(slug, "pc")
            if review and not self.cancel.is_set():
                self.action_review()
            elif both and not self.cancel.is_set():
                self.replay(slug, paired=True)
            else:
                counts = "   ·   ".join(f"{svc.PROFILES.get(k, k)} {len(v)}" for k, v in doc["episodes"].items())
                self.status(f"PC alerts   /   {counts}   /   {slug}")

        stage = "1/2  PC" if both else "PC"
        self.start_job(f"{stage}   /   {model} on {slug}",
                       lambda: svc.detect(self.store, slug, model, self.progress), complete, can_stop=True)

    def display_run(self, slug: str, source: str) -> None:
        self.slug, self.source, self.diff_only = slug, source, False
        self.fill_clips()
        if self.local.pop(self.model, None) is not None:
            self.fill_scores()

    @property
    def mode(self) -> str:
        return "Class-aware" if self.aware else "Class-agnostic"

    @property
    def metric(self) -> str:
        return self.mode.lower().replace("-", "_") + ("_any" if self.deadline == "@any" else "_at_5s")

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
        kind = "Correct sound type" if self.aware else "Any sound type"
        timing = "no delay limit" if self.deadline == "@any" else "within 5 s of the event start"
        self.query_one("#metric-title", Static).update(f"Event recall   /   {kind}, {timing}")
        self.query_one("#deadline", Button).label = f"T  {self.deadline}"
        self.query_one("#mode", Button).label = f"C  {self.mode}"
        self.query_one("#profile", Button).label = f"P  {svc.PROFILES[self.profile]}"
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
        for index, score in enumerate(self.rows):
            grid.add_row(score.model, score.source, f"{score.hits}/{score.events}", percent(score.recall),
                         percent(score.precision), percent(score.f1), key=str(index))
        if not self.rows:
            self.query_one("#score-info", Static).update("No scores here yet. Press E to score labeled recordings.")

    @on(DataTable.RowHighlighted, "#scores")
    def highlight_score(self, event: DataTable.RowHighlighted) -> None:
        if event.cursor_row >= len(self.rows):
            return
        score = self.rows[event.cursor_row]
        if score.precision is None:
            basis = "—  No compatible alert judgments for this mode."
        else:
            basis = "Precision uses " + ("reviewed and inferred alerts." if score.inferred else "reviewed alerts only.")
        self.query_one("#score-info", Static).update(
            f"{score.recordings} recordings   ·   {score.events} events   ·   {score.events - score.hits} missed\n"
            f"{basis}  Enter shows per-sound scores.")

    @on(DataTable.RowSelected, "#scores")
    def action_breakdown(self) -> None:
        if self.busy:
            return
        if self.page == 2 and self.specs:
            model = list(self.specs)[self.query_one("#models", DataTable).cursor_row]
            candidates = [s for s in self.scores if s.model == model and s.source in ("PC", "Local PC")]
            if not candidates:
                self.notify("No benchmark for this detector yet.")
                return
            row = min(candidates, key=lambda s: (s.profile != self.profile, s.source != "Local PC"))
        else:
            self.action_page(4)
            if not self.rows:
                return
            row = self.rows[self.query_one("#scores", DataTable).cursor_row]
        if not row.breakdown:
            self.notify("No breakdown by sound in this report.")
            return
        title = f"{row.model} · {row.source} · {svc.PROFILES[row.profile]} · {self.mode} {self.deadline}"
        self.push_screen(Details(title, by_sound(row, self.current_theme)))

    def action_evaluate(self) -> None:
        model = self.model

        def complete(result):
            self.local[model] = result
            self.fill_scores()
            self.action_page(4)
            self.status(f"Scored {model} locally. Published reports are unchanged.")
        self.start_job(f"Scoring labeled recordings for {model}",
                       lambda: benchmark.local_results(self.store, model), complete)

    def action_port(self) -> None:
        if not self.busy:
            self.push_screen(Prompt("USB serial port", "Example   /dev/ttyACM0", self.port), self.edit_port)

    def action_probe(self) -> None:
        if self.busy:
            return
        self.action_page(5)
        self.board_info = {}
        self.show_device()
        self.dashboard()
        self.start_job(f"Reading {self.port}", lambda: svc.probe(self.port), self.device_result)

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

    def action_replay(self) -> None:
        if not self.slug:
            self.notify("Select a recording on page 3 first.")
            return
        self.replay(self.slug, paired=False)

    def replay(self, slug: str, *, paired: bool) -> None:
        port, model = self.port, self.model

        def complete(result):
            info, doc = result
            self.device_result(info)
            self.display_run(slug, "both" if paired else "board")
            if paired:
                self.action_page(3)
                self.focus_alerts()
            timing = doc["board"]["ms_median"]
            self.status(f"Replay complete    /    {doc['board']['comparison']['windows']} windows    /    {slug}")
            self.query_one("#replay-result", Static).update(
                f"Last replay    {model}    /    {slug}\n"
                f"Median mel {timing['mel']:.1f} ms   ·   Model {timing['invoke']:.1f} ms   ·   "
                f"Rules {timing['detector']:.2f} ms\nPress 3 to inspect board alerts.")
        stage = "2/2  ESP32" if paired else "ESP32"
        self.start_job(f"{stage}   /   {port}   /   {slug}",
                       lambda: svc.replay(self.store, slug, model, port, self.progress), complete,
                       can_stop=True, fallback="PC saved. " if paired else "")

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

    def start_job(self, label, operation, complete, *, can_stop=False, fallback="") -> None:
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
                self.status(f"{fallback}Stopped. No partial result saved.")
            elif error is not None:
                self.status(f"{fallback}Failed   /   {error}")
                self.notify(f"{fallback}{error}", title=label, severity="error", markup=False, timeout=7)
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
