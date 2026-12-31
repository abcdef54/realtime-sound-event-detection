"""Shared actions, shortcuts and dialogs. Mouse and keyboard invoke the same actions."""
from __future__ import annotations

from dataclasses import dataclass

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.theme import Theme
from textual.widgets import Button, Input, OptionList, Static
from textual.widgets.option_list import Option

from .i18n import search_text

PAPER = Theme("paper", dark=False, background="#faf8f3", foreground="#292522", surface="#f1ede6",
              panel="#e9e3da", primary="#9e3c17", secondary="#6d4c89", accent="#9e3c17",
              variables={"quiet": "#665e56", "line": "#c9bfb1", "picked": "#ffe0c7", "contrast": "#ffffff"})
GRAPHITE = Theme("graphite", dark=True, background="#252422", foreground="#faf5ed", surface="#302e2b",
                 panel="#413d38", primary="#ffb284", secondary="#d8b5fa", accent="#ffb284",
                 variables={"quiet": "#ccc2b6", "line": "#70685f", "picked": "#60402e", "contrast": "#291909"})

PAGES = ("Home", "Detectors", "Recordings", "Benchmark", "ESP32", "Live mic")


@dataclass(frozen=True)
class Command:
    key: str
    label: str
    description: str

    @property
    def shortcut(self) -> str:
        return {"slash": "/", "question_mark": "?", "escape": "Esc", "space": "Space"}.get(self.key, self.key.upper())


COMMANDS = {
    "reset_demo": Command("ctrl+g", "Reset demo", "Remove saved demo benchmarks in this workspace"),
    "doctor": Command("ctrl+r", "Doctor", "Check Desktop in a temporary workspace"),
    "conversion": Command("8", "INT8", "Check custom models for ESP32"),
    "convert_int8": Command("ctrl+k", "Convert to INT8", "Create an INT8 copy"),
    "demo_dataset": Command("ctrl+t", "Demo dataset", "Benchmark two synthetic WAV files"),
    "dataset": Command("ctrl+d", "Add dataset", "Run a detector on an audio folder"),
    "dataset_history": Command("h", "Dataset history", "Reopen dataset scores or run another detector"),
    "import_benchmark": Command("f11", "Import scores", "Open shared benchmark JSON files"),
    "export_benchmark": Command("f12", "Export scores", "Export this detector's aggregate scores without audio"),
    "project": Command("f10", "Workspace", "Create or switch workspaces"),
    "examples": Command("shift+s", "Examples", "Choose a labeled sample to run"),
    "comparison": Command("7", "Compare", "Compare two saved runs and review changes"),
    "import_audio": Command("a", "Add file", "Import audio or extract sound from a video"),
    "microphone": Command("m", "Live mic", "Record a microphone and detect sounds live on PC"),
    "alerts": Command("ctrl+n", "Alerts", "Choose the sounds that alert you during live detection, and how"),
    "alert_log": Command("ctrl+e", "Alert log", "See every alert heard while listening, and open its recording"),
    "board_mic": Command("ctrl+b", "ESP32 microphone", "Choose the microphone, the alert output and their pins on the ESP32"),
    "board_wifi": Command("ctrl+l", "ESP32 Wi-Fi", "Connect the ESP32 to a 2.4 GHz network"),
    "board_mqtt": Command("ctrl+o", "ESP32 MQTT", "Choose the server that gets the alerts of the ESP32"),
    "sample": Command("s", "Run sample", "Try the included glass-break clip on PC"),
    "listen": Command("space", "Listen", "Play the recording or listen around the selected alert"),
    "timeline": Command("n", "Timeline", "Explore events, profiles, scores and trigger rules"),
    "saved_runs": Command("k", "Saved runs", "Import predictions, compare timelines or export events"),
    "manage": Command("j", "Manage", "Rename, open the folder or remove this recording"),
    "restore": Command("ctrl+u", "Restore", "Restore the last removed recording"),
    "filter": Command("slash", "Find", "Search recordings by title or ID"),
    "detect": Command("r", "Run on PC", "Run the selected recording on this computer"),
    "both": Command("b", "Run PC + ESP32", "Run on PC, then ESP32 and compare alerts"),
    "view": Command("v", "Switch view", "Cycle through PC, ESP32 and side-by-side results"),
    "differences": Command("d", "Show mismatched alerts", "Toggle between all alerts and differences in time or sound"),
    "review": Command("w", "Web review", "Open the spectrogram and detections. Run PC if needed"),
    "report": Command("f9", "Report", "Save an offline HTML report with optional audio"),
    "export": Command("x", "Export CSV", "Export all alerts for the selected recording"),
    "profile": Command("p", "Profile", "Switch Quiet and Hospital thresholds"),
    "mode": Command("c", "Class", "Require the correct sound type or accept any"),
    "deadline": Command("t", "Time", "Switch between @any and @5s recall"),
    "score_samples": Command("shift+e", "Run all samples", "Run the labeled samples on PC and score the detections"),
    "evaluate": Command("e", "Score local", "Score saved PC and ESP32 runs with your labels"),
    "install_detector": Command("f7", "Install package", "Install a detector from a ZIP or folder"),
    "remove_detector": Command("f8", "Remove", "Remove the selected external detector and keep saved results"),
    "flash_detector": Command("f", "Run from ESP32 flash", "Put the highlighted detector on the ESP32 and offer a backup"),
    "breakdown": Command("i", "By sound", "See recall, precision and F1 for each sound"),
    "probe": Command("u", "Check board", "Check the firmware and available memory over USB"),
    "port": Command("o", "Edit port", "Choose a detected port or enter one manually"),
    "replay": Command("y", "Run on ESP32", "Replay a clip after running it on PC"),
    "language": Command("g", "Tiếng Việt", "Switch between English and Vietnamese"),
    "theme_switch": Command("l", "Theme", "Switch between light and dark themes"),
    "sort": Command("z", "Sort", "Sort recordings or benchmark scores"),
    "guide": Command("f1", "Page help", "Explain this page and its shortcuts"),
    "settings": Command("f2", "Settings", "Change saved preferences or restore defaults"),
    "diagnostics": Command("f3", "System check", "About RSED, detector, ports and dependencies"),
    "history": Command("f4", "Activity history", "Review recent messages and errors"),
    "copy_selection": Command("ctrl+y", "Copy selection", "Copy the current result or status"),
    "queue": Command("f6", "Queue", "Run a batch, resume paused work or retry failures"),
    "reload": Command("f5", "Refresh", "Rescan recordings and reset local scores"),
    "help": Command("question_mark", "Commands", "Find an action or keyboard shortcut"),
    "cancel_job": Command("escape", "Stop", "Stop inference or USB replay"),
    "quit": Command("q", "Quit", "Exit RSED"),
}


def button(action: str, widget_id: str | None = None, *, primary=False) -> Button:
    return Button(id=widget_id or action.replace("_", "-"), action=f"app.{action}",
                  flat=True, classes="primary" if primary else "")


def translate_buttons(app, selector: str = "Button") -> None:
    for item in app.query(selector):
        action = (item.action or "").removeprefix("app.")
        if action in COMMANDS:
            cmd = COMMANDS[action]
            label = f"{cmd.shortcut}  {app.command_label(action)}"
            if item.label.plain != label:
                item.label = label
                item.refresh(layout=True)
            item.tooltip = app.tr(cmd.description)


class Prompt(ModalScreen[str]):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, hint: str, value: str = ""):
        super().__init__()
        self.title_text, self.hint, self.value = title, hint, value

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        with Vertical(classes="dialog"):
            yield Static(tr(self.title_text), classes="heading")
            yield Static(tr(self.hint), markup=False)
            yield Input(value=self.value)
            with Horizontal(classes="tools"):
                yield Button(tr("Enter  Confirm"), id="confirm", classes="primary", flat=True)
                yield Button(tr("Esc  Cancel"), action="screen.dismiss", flat=True)

    @on(Button.Pressed, "#confirm")
    @on(Input.Submitted)
    def confirm(self) -> None:
        self.dismiss(self.query_one(Input).value.strip())


class CommandMenu(ModalScreen[str]):
    BINDINGS = [Binding("up", "move(-1)", "Previous", priority=True),
                Binding("down", "move(1)", "Next", priority=True),
                ("escape", "dismiss", "Close")]

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        with Vertical(id="commands", classes="dialog"):
            yield Static(tr("Commands   /   type to search"), classes="heading")
            yield Input(placeholder=tr("Try “compare”, “profile” or “USB”"))
            yield OptionList()
            yield Static(tr("↑↓ Choose   Enter Run   Tab Move focus   Esc Close"), classes="muted")

    @on(Input.Changed)
    def search(self) -> None:
        query = search_text(self.query_one(Input).value.strip())
        options = self.query_one(OptionList)
        options.clear_options()
        tr = self.app.tr
        panel = self.app.tasks_panel if self.app.page == 7 else None
        if panel is not None:
            for name, label in panel.labels():
                if query in search_text(label):
                    options.add_option(Option(Text(label), id="queue-" + name, disabled=not panel.enabled(name)))
        compare_keys = set()
        if self.app.page == 8:
            from .compare_panel import TOOLS
            compare_keys = set(TOOLS)
            for key, label in TOOLS.items():
                if query in search_text(f"{key} {label} {tr(label)}"):
                    line = f"{key.upper():<7}{tr(label)}"
                    disabled = self.app.comparisons.query_one("#pair-" + key, Button).disabled
                    options.add_option(Option(Text(line), id="pair-" + key, disabled=disabled))
        for action, cmd in COMMANDS.items():
            if cmd.key in compare_keys:
                continue
            if panel is not None and cmd.key in panel.shortcuts:
                continue
            if action in ("help", "cancel_job"):
                continue
            line = f"{cmd.shortcut:<4}{self.app.command_label(action):<15}  {tr(cmd.description)}"
            if query in search_text(f"{line} {tr(cmd.label)} {cmd.label} {cmd.description}"):
                reason = self.app.unavailable(action)
                if reason:
                    line = f"{cmd.shortcut:<4}{self.app.command_label(action):<15}  {reason}"
                options.add_option(Option(Text(line), id=action, disabled=bool(reason)))
        options.highlighted = next((i for i in range(options.option_count) if not options.get_option_at_index(i).disabled), None)

    def on_mount(self) -> None:
        self.search()

    def action_move(self, step: int) -> None:
        options = self.query_one(OptionList)
        if options.option_count:
            for i in range(1, options.option_count + 1):
                index = ((options.highlighted or 0) + i * step) % options.option_count
                if not options.get_option_at_index(index).disabled:
                    options.highlighted = index
                    break

    @on(Input.Submitted)
    def select(self) -> None:
        options = self.query_one(OptionList)
        if options.highlighted is not None and not options.get_option_at_index(options.highlighted).disabled:
            self.dismiss(options.get_option_at_index(options.highlighted).id)

    @on(OptionList.OptionSelected)
    def choose(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)


class Details(ModalScreen):
    BINDINGS = [("escape,enter", "dismiss", "Close")]

    def __init__(self, title: str, body: Text):
        super().__init__()
        self.title_text, self.body = title, body

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        with VerticalScroll(classes="dialog"):
            yield Static(self.title_text, classes="heading", markup=False)
            yield Static(self.body)
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True, classes="primary")
                yield Button(tr("Copy"), id="copy-info", flat=True)

    @on(Button.Pressed, "#copy-info")
    def copy_info(self):
        self.app.copy_to_clipboard(self.body.plain)


class VideoChoice(ModalScreen[bool]):
    BINDINGS = [("y", "keep", "Keep video"), ("n", "audio", "Audio only"), ("escape", "dismiss", "Cancel")]

    def compose(self) -> ComposeResult:
        tr = self.app.tr
        with Vertical(classes="dialog"):
            yield Static(tr("Keep video for web playback?"), classes="heading")
            yield Static(tr("Both choices extract the audio for detection. Keep video adds a synced preview. Your original file stays untouched."))
            with Horizontal(classes="tools"):
                yield Button(tr("Y  Keep video"), action="screen.keep", id="keep-video", flat=True, classes="primary")
                yield Button(tr("N  Audio only"), action="screen.audio", id="audio-only", flat=True)
                yield Button(tr("Esc  Cancel"), action="screen.dismiss", flat=True)

    def action_keep(self) -> None:
        self.dismiss(True)

    def action_audio(self) -> None:
        self.dismiss(False)
