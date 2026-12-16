"""Page composition and presentation helpers for the terminal workspace."""
from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, ContentSwitcher, DataTable, Static

from .controls import PAGES, button
from .services import PROFILES


def percent(value: float | None) -> str:
    return f"{value:.2%}" if value is not None else "—"


def sound(key: str) -> str:
    return key.replace("_", " ").capitalize()


def table(name: str) -> DataTable:
    return DataTable(id=name, cursor_type="row", zebra_stripes=True, cursor_background_priority="css")


def note(name: str, classes="muted") -> Static:
    return Static(id=name, markup=False, classes=classes)


def workspace() -> ComposeResult:
    with Horizontal(id="top"):
        yield Static("▁▃▆█▅▂▅▇▃▁  RSED", id="logo")
        yield note("active")
        yield button("theme_switch")
        yield button("help")
    with Horizontal(id="nav"):
        for i, name in enumerate(PAGES, 1):
            yield Button(f"{i}  {name}", id=f"nav-{i}", flat=True, action=f"app.page({i})")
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
            yield note("chart-title", "heading")
            yield note("recall", "")
            yield Static("Record from a microphone, import a file or try the 10 s sample.",
                         classes="muted hint")
        with VerticalScroll(id="page-2", classes="page"):
            yield Static("Detectors   /   Choose a row and press Enter to use it for this session", classes="heading")
            yield table("models")
            yield button("breakdown", "model-scores")
            yield note("details", "info")
        with VerticalScroll(id="page-3", classes="page"):
            with Horizontal(id="recordings-header"):
                yield note("recording-title", "heading")
                yield button("microphone", "record-mic")
            with Horizontal(classes="tools"):
                yield button("import_audio", "import")
                yield button("filter", "find")
                yield button("detect", "run")
                yield button("both", primary=True)
                yield button("review")
                yield button("export")
            yield table("clips")
            with Horizontal(id="results-bar"):
                yield note("selected", "")
                yield button("view", "source")
                yield button("differences")
            yield table("events")
        with VerticalScroll(id="page-4", classes="page"):
            yield note("metric-title", "heading")
            with Horizontal(classes="tools"):
                yield button("profile")
                yield button("mode")
                yield button("deadline")
                yield button("evaluate", primary=True)
                yield button("breakdown")
            yield table("scores")
            yield note("score-info", "info")
        with VerticalScroll(id="page-5", classes="page"):
            yield Static("ESP32-S3   /   USB connection", classes="heading")
            yield note("port", "info")
            with Horizontal(classes="tools"):
                yield button("probe", primary=True)
                yield button("port", "edit-port")
                yield button("replay")
                yield button("both", "device-both")
            yield note("device", "info")
            yield note("replay-result", "hint")
    with Horizontal(id="activity"):
        yield note("status")
        yield button("cancel_job", "stop")
    yield note("keys")


def recall_chart(rows, width: int, theme) -> Text:
    if not rows:
        return Text("No published scores for this detector. Press E to score your labeled runs.")
    text = Text()
    length = min(48, max(6, width - 47))
    for row in sorted(rows, key=lambda s: (s.profile, s.source != "PC")):
        if text:
            text.append("\n")
        color = theme.primary if row.source == "PC" else theme.secondary
        filled = round((row.recall or 0) * length)
        text.append(f"{PROFILES.get(row.profile, row.profile):<10}{row.source:<7}")
        text.append("━" * filled, color).append("─" * (length - filled), theme.variables["line"])
        text.append(f"  {percent(row.recall):>7}", "bold " + color)
        text.append(f"   {row.hits}/{row.events}", theme.variables["quiet"])
    return text


def by_sound(row, theme) -> Text:
    text = Text("Sound            Found    Recall    Correct  Precision      F1\n", "bold")
    for score in row.breakdown:
        found = f"{score.hits}/{score.events}"
        correct = f"{score.correct}/{score.alerts}"
        text.append(f"\n{sound(score.key):<16}{found:>7} {percent(score.recall):>8}  {correct:>9}  "
                    f"{percent(score.precision):>9} ", "not bold")
        text.append(f"{percent(score.f1):>7}", theme.primary)
    text.append("\n\nFound = events detected. Correct = valid alerts of that type.\n"
                "— = insufficient data. Only recall uses the time limit.\n", "not bold")
    return text


def alert_table(grid: DataTable, alerts, view: str, diff_only: bool, width: int) -> str:
    """Keep the result column visible by wrapping long lists of sounds."""
    grid.clear(columns=True)
    grid.add_column("Time", width=max(6, max((len(f"{a.time:.2f}s") for a in alerts), default=0)))
    grid.add_column("Profile", width=8)
    if view != "both":
        grid.add_column("PC" if view == "pc" else "ESP32", width=max(16, width - 30))
        for row in alerts:
            labels = getattr(row, view)
            if labels:
                grid.add_row(f"{row.time:.2f}s", PROFILES.get(row.profile, row.profile),
                             ", ".join(map(sound, labels)), height=None)
        return f"{grid.row_count} alerts"

    column = max(11, (width - 40) // 2)
    grid.add_column("PC", width=column)
    grid.add_column("ESP32", width=column)
    grid.add_column("Result", width=10)
    matches = 0
    for row in alerts:
        if row.pc == row.board:
            matches += 1
            if diff_only:
                continue
        labels = [", ".join(map(sound, names)) or "—" for names in (row.pc, row.board)]
        grid.add_row(f"{row.time:.2f}s", PROFILES.get(row.profile, row.profile), *labels, row.verdict, height=None)
    pc = sum(bool(row.pc) for row in alerts)
    board = sum(bool(row.board) for row in alerts)
    return f"PC {pc}  ·  ESP32 {board}  ·  {matches} match  ·  {len(alerts) - matches} differ"
