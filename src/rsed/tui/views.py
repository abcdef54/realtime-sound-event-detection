"""Page composition and presentation helpers for the terminal workspace."""
from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, ContentSwitcher, DataTable, Static

from .controls import PAGES, button, translate_buttons
from .services import PROFILES


def sound(key: str) -> str:
    return key.replace("_", " ").capitalize()


def table(name: str) -> DataTable:
    return DataTable(id=name, cursor_type="row", zebra_stripes=True, cursor_background_priority="css")


def note(name: str, classes="muted") -> Static:
    return Static(id=name, markup=False, classes=classes)


def workspace(mic, tasks, comparisons) -> ComposeResult:
    with Horizontal(id="top"):
        yield Static("▁▃▆█▅▂▅▇▃▁  RSED", id="logo")
        yield note("active")
        yield Button(id="workspace", flat=True, action="app.workspace")
        yield button("language")
        yield button("theme_switch")
        yield button("settings")
        yield Button("F1", id="page-guide", flat=True, action="app.guide")
        yield button("help")
    with Horizontal(id="nav"):
        for i, name in enumerate(PAGES, 1):
            yield Button(f"{i}  {name}", id=f"nav-{i}", flat=True, action=f"app.page({i})")
        yield Button("7  Compare", id="nav-7", action="app.comparison", flat=True)
        yield Button("8  INT8", id="nav-8", action="app.conversion", flat=True)
    with ContentSwitcher(initial="page-1", id="views"):
        with VerticalScroll(id="page-1", classes="page"):
            with Horizontal(id="hero"):
                yield Static(" ▄▄     ▄▄ \n █▀█████▀█ \n █ ◉ ▀ ◉ █ \n  ▀█▄▄▄█▀  ", id="owl")
                yield note("summary", "")
                yield note("library")
            with Horizontal(classes="tools"):
                yield button("import_audio", "add", primary=True)
                yield button("microphone")
                yield button("sample")
                yield Button("4  Benchmark", id="compare", action="app.page(4)", flat=True)
            with Horizontal(classes="dialog-actions"):
                yield button("project")
                yield button("examples")
            with Horizontal(classes="dialog-actions"):
                yield button("doctor", primary=True)
                yield button("reset_demo")
            yield note("doctor-progress", "progress-line")
            yield note("home-hint", "muted hint")
            for index in range(2):
                yield Button(id=f"recent-{index}", flat=True, classes="recent", action=f"app.recent({index})")
            yield note("chart-title", "heading")
            yield note("recall", "")
        with VerticalScroll(id="page-2", classes="page"):
            yield note("model-title", "heading")
            yield table("models")
            with Horizontal(classes="dialog-actions"):
                yield button("flash_detector")
                yield button("breakdown", "model-scores")
            with Horizontal(classes="dialog-actions"):
                yield button("install_detector")
                yield button("remove_detector")
            yield note("model-progress", "progress-line")
            yield note("details", "info")
        with VerticalScroll(id="page-3", classes="page"):
            with Horizontal(id="recording-header"):
                yield note("recording-title", "")
                yield button("examples", "more-samples")
            yield note("sample-hint")
            yield table("sample-list")
            with Horizontal(classes="tools", id="recording-tools"):
                yield Button(id="try-sample", action="app.try_sample", flat=True, classes="primary")
                yield button("listen", "preview-sample")
                yield button("import_audio", "import")
                yield button("restore", "restore-empty")
                yield button("filter", "find")
                yield button("detect", "run")
                yield button("both", primary=True)
                yield button("review")
                yield button("export")
            with Horizontal(id="library-actions"):
                yield button("listen")
                yield button("timeline")
                yield button("saved_runs")
                yield button("report")
                yield button("manage")
                yield button("restore")
                yield button("sort", "sort-clips")
            yield table("clips")
            with Horizontal(id="results-bar"):
                yield note("selected", "")
                with Horizontal(id="alert-controls"):
                    yield button("view", "source")
                    yield button("differences")
            yield note("device-verdict")
            yield table("events")
        with VerticalScroll(id="page-4", classes="page"):
            yield table("dataset-folders")
            with Horizontal(classes="dialog-actions", id="folder-actions"):
                yield Button(id="run-folder", flat=True, action="app.run_folder", classes="primary")
                yield button("dataset")
                yield button("demo_dataset")
                yield Button(id="forget-folder", flat=True, action="app.forget_folder")
            yield note("metric-title", "heading")
            yield note("benchmark-intro", "hint")
            with Horizontal(classes="tools"):
                yield button("profile")
                yield button("mode")
                yield button("deadline")
                yield button("evaluate", primary=True)
                yield button("breakdown")
            with Horizontal(classes="dialog-actions", id="score-actions"):
                yield button("dataset_history")
                yield button("import_benchmark")
                yield button("export_benchmark")
                yield button("score_samples")
            yield note("score-hint")
            yield table("scores")
            yield note("score-info", "info")
        with VerticalScroll(id="page-5", classes="page"):
            yield note("board-title", "heading")
            yield note("port", "info")
            with Horizontal(classes="tools"):
                yield button("probe", primary=True)
                yield button("port", "edit-port")
                yield button("replay")
                yield button("both", "device-both")
            with Horizontal(classes="dialog-actions", id="firmware-actions"):
                yield Button(id="backup-firmware", flat=True, action="app.backup_firmware")
                yield Button(id="restore-firmware", flat=True, action="app.restore_firmware")
                yield Button(id="erase-board", flat=True, action="app.erase_board")
            with Horizontal(classes="dialog-actions", id="board-actions"):
                yield Button(id="board-details", flat=True, action="app.board_details")
                yield Button(id="use-board", flat=True, action="app.use_board")
                yield button("board_wifi")
                yield button("board_mqtt")
            yield note("flash-progress", "progress-line")
            yield note("device", "info")
            yield note("replay-result", "hint")
        yield mic
        yield tasks
        yield comparisons
        with VerticalScroll(id="page-9", classes="page"):
            yield note("convert-title", "heading")
            yield note("convert-empty", "info")
            yield table("convert-models")
            with Horizontal(classes="dialog-actions"):
                yield button("convert_int8", primary=True)
                yield Button(id="benchmark-int8", flat=True, action="app.benchmark_int8", classes="primary")
                yield Button(id="deploy-model", flat=True, action="app.deploy_model")
                yield button("remove_detector", "remove-converted")
            yield note("convert-progress", "progress-line")
            yield note("convert-hint", "info")
    with Horizontal(id="activity"):
        yield note("mic-indicator", "")
        yield note("status")
        yield button("cancel_job", "stop")
        yield button("queue", "open-queue")
    yield note("keys")


def translate_workspace(app, tr) -> None:
    translate_buttons(app)
    app.query_one("#run-folder", Button).label = tr("Run selected")
    app.query_one("#forget-folder", Button).label = tr("Forget path")
    app.query_one("#benchmark-int8", Button).label = tr("Test this model on page 4")
    app.query_one("#deploy-model", Button).label = tr("Flash model")
    app.query_one("#board-details", Button).label = tr("Details")
    app.query_one("#use-board", Button).label = tr("Use board model")
    app.query_one("#backup-firmware", Button).label = tr("Back up firmware")
    app.query_one("#restore-firmware", Button).label = tr("Backups and restore")
    app.query_one("#erase-board", Button).label = tr("Erase board")
    guide = app.query_one("#page-guide", Button)
    guide.label = "F1"
    guide.tooltip = tr("Page help")
    compare = app.query_one("#compare", Button)
    compare.label = "4  " + tr("Benchmark")
    compare.refresh(layout=True)
    for widget, text in (
        ("home-hint", "Record from a microphone, import a file or try the 10 s sample."),
        ("model-title", "Detectors   /   Enter selects a built-in detector or shows package details"),
        ("board-title", "ESP32   /   USB connection"),
    ):
        app.query_one("#" + widget, Static).update(tr(text))


def recall_chart(rows, width: int, theme, tr) -> Text:
    if not rows:
        return Text(tr("No scores here yet. Press E to score labeled recordings."))
    text = Text()
    length = min(48, max(6, width - 47))
    for row in sorted(rows, key=lambda s: (s.profile, not s.source.endswith("PC"))):
        if text:
            text.append("\n")
        color = theme.primary if row.source.endswith("PC") else theme.secondary
        filled = round((row.recall or 0) * length)
        source = "PC" if row.source == "Same-class overlap" else row.source.removeprefix("Local ").removeprefix("Imported ")
        text.append(f"{tr(PROFILES.get(row.profile, row.profile)):<10}{source:<7}")
        text.append("━" * filled, color).append("─" * (length - filled), theme.variables["line"])
        text.append(f"  {tr.percent(row.recall):>7}", "bold " + color)
        text.append(f"   {row.hits}/{row.events}", theme.variables["quiet"])
    return text


def by_sound(row, theme, tr) -> Text:
    text = Text(tr("Sound            Found    Recall    Correct  Precision      F1\n"), "bold")
    for score in row.breakdown:
        found = f"{score.hits}/{score.events}"
        correct = f"{score.correct}/{score.alerts}"
        text.append(f"\n{tr(sound(score.key)):<16}{found:>7} {tr.percent(score.recall):>8}  {correct:>9}  "
                    f"{tr.percent(score.precision):>9} ", "not bold")
        text.append(f"{tr.percent(score.f1):>7}", theme.primary)
    if row.source == "Same-class overlap" or getattr(row, "rule", None) == "overlap":
        text.append("\n\n" + tr("Each labeled interval can match one alert of the same type."), "not bold")
        return text
    text.append(tr("\n\nFound = events detected. Correct = valid alerts of that type.\n"
                   "— = insufficient data. Only recall uses the time limit.\n"), "not bold")
    return text


def alert_table(grid: DataTable, alerts, view: str, diff_only: bool, width: int, tr, groups) -> str:
    """Keep the result column visible by wrapping long lists of sounds."""
    grid.clear(columns=True)
    grid.add_column(tr("Time"), width=max(len(tr("Time")), 6, max((len(f"{a.time:.2f}s") for a in alerts), default=0)))
    if view != "both":
        grid.add_column(tr("Profile"), width=20)
        grid.add_column("PC" if view == "pc" else "ESP32", width=max(14, width - 37))
        for point in groups:
            profiles = " + ".join(tr(PROFILES.get(hit.profile, hit.profile)) for hit in point.hits)
            grid.add_row(f"{point.time:.2f}s", profiles, ", ".join(tr(sound(k)) for k in point.sounds),
                         height=None, key=str(point.hits[0].row))
        count = sum(len(point.hits) for point in groups)
        return tr("Events {total}  ·  Profile alerts {count}", total=len(groups), count=count)

    grid.add_column(tr("Profile"), width=max(8, len(tr("Profile"))))

    column = max(11, (width - 40) // 2)
    grid.add_column("PC", width=column)
    grid.add_column("ESP32", width=column)
    grid.add_column(tr("Result"), width=10)
    matches = 0
    for index, row in enumerate(alerts):
        if row.verdict == "Match":
            matches += 1
            if diff_only:
                continue
        labels = [", ".join(tr(sound(k)) for k in names) or "—" for names in (row.pc, row.board)]
        if row.verdict == "Span":
            labels = [label + " " + "–".join(f"{v:g}" for v in span) + "s"
                      for label, span in zip(labels, (row.pc_span, row.board_span))]
        grid.add_row(f"{row.time:.2f}s", tr(PROFILES.get(row.profile, row.profile)), *labels, tr(row.verdict), height=None, key=str(index))
    pc = sum(bool(row.pc) for row in alerts)
    board = sum(bool(row.board) for row in alerts)
    if diff_only:
        if not alerts:
            return tr("Neither device reported any alerts.")
        if not grid.row_count:
            return tr("All alerts match.")
        return tr("Differences only  ·  {count} of {total} rows", count=grid.row_count, total=len(alerts))
    return tr("PC {pc}  ·  ESP32 {board}  ·  Matched {matches}  ·  Unmatched {diff}",
              pc=pc, board=board, matches=matches, diff=len(alerts) - matches)
