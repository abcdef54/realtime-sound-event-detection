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

PAPER = Theme("paper", dark=False, background="#faf8f3", foreground="#292522", surface="#f1ede6",
              panel="#e9e3da", primary="#9e3c17", secondary="#6d4c89", accent="#9e3c17",
              variables={"quiet": "#665e56", "line": "#c9bfb1", "picked": "#ffe0c7", "contrast": "#ffffff"})
GRAPHITE = Theme("graphite", dark=True, background="#252422", foreground="#faf5ed", surface="#302e2b",
                 panel="#413d38", primary="#ffb284", secondary="#d8b5fa", accent="#ffb284",
                 variables={"quiet": "#ccc2b6", "line": "#70685f", "picked": "#60402e", "contrast": "#291909"})

PAGES = ("Home", "Detectors", "Recordings", "Benchmark", "ESP32-S3")


@dataclass(frozen=True)
class Command:
    key: str
    label: str
    description: str

    @property
    def shortcut(self) -> str:
        return {"slash": "/", "question_mark": "?", "escape": "Esc"}.get(self.key, self.key.upper())


COMMANDS = {
    "import_audio": Command("a", "Import", "Add audio or extract sound from a video"),
    "microphone": Command("m", "Live mic", "Record a microphone and detect sounds live on PC"),
    "sample": Command("s", "Run sample", "Try the included glass-break clip on PC"),
    "filter": Command("slash", "Find", "Search recordings by title or ID"),
    "detect": Command("r", "Run PC", "Run the selected recording on this computer"),
    "both": Command("b", "Run both", "Run on PC, then ESP32-S3 and compare alerts"),
    "view": Command("v", "View", "Cycle between side by side, PC and ESP32"),
    "differences": Command("d", "Differences", "Show only alerts that differ or show all"),
    "review": Command("w", "Web UI", "Open the spectrogram and detections. Run PC if needed"),
    "export": Command("x", "Save CSV", "Export all alerts for the selected recording"),
    "profile": Command("p", "Profile", "Switch Quiet and Hospital thresholds"),
    "mode": Command("c", "Class", "Require the correct sound type or accept any"),
    "deadline": Command("t", "Time", "Switch between @any and @5s recall"),
    "evaluate": Command("e", "Score local", "Score saved PC and ESP32 runs with your labels"),
    "breakdown": Command("i", "By sound", "See recall, precision and F1 for each sound"),
    "probe": Command("u", "Read device", "Check the firmware and available memory over USB"),
    "port": Command("o", "Edit port", "Change the serial port for this session"),
    "replay": Command("y", "Run ESP32", "Replay a clip after running it on PC"),
    "theme_switch": Command("l", "Theme", "Switch between Paper and Graphite"),
    "reload": Command("f5", "Refresh", "Rescan recordings and reset local scores"),
    "help": Command("question_mark", "Commands", "Find an action or keyboard shortcut"),
    "cancel_job": Command("escape", "Stop", "Stop inference or USB replay"),
    "quit": Command("q", "Quit", "Exit RSED"),
}


def button(action: str, widget_id: str | None = None, *, primary=False) -> Button:
    cmd = COMMANDS[action]
    return Button(f"{cmd.shortcut}  {cmd.label}", id=widget_id or action.replace("_", "-"),
                  action=f"app.{action}", tooltip=cmd.description, flat=True, classes="primary" if primary else "")


class Prompt(ModalScreen[str]):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def __init__(self, title: str, hint: str, value: str = ""):
        super().__init__()
        self.title_text, self.hint, self.value = title, hint, value

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static(self.title_text, classes="heading")
            yield Static(self.hint, markup=False)
            yield Input(value=self.value)
            with Horizontal(classes="tools"):
                yield Button("Enter  Confirm", id="confirm", classes="primary", flat=True)
                yield Button("Esc  Cancel", action="screen.dismiss", flat=True)

    @on(Button.Pressed, "#confirm")
    @on(Input.Submitted)
    def confirm(self) -> None:
        self.dismiss(self.query_one(Input).value.strip())


class CommandMenu(ModalScreen[str]):
    BINDINGS = [Binding("up", "move(-1)", "Previous", priority=True),
                Binding("down", "move(1)", "Next", priority=True),
                ("escape", "dismiss", "Close")]

    def compose(self) -> ComposeResult:
        with Vertical(id="commands", classes="dialog"):
            yield Static("Commands   /   type to search", classes="heading")
            yield Input(placeholder="Try “compare”, “profile” or “USB”")
            yield OptionList()
            yield Static("↑↓ Choose   Enter Run   Tab Move focus   Esc Close", classes="muted")

    @on(Input.Changed)
    def search(self) -> None:
        query = self.query_one(Input).value.casefold().strip()
        options = self.query_one(OptionList)
        options.clear_options()
        for action, cmd in COMMANDS.items():
            if action in ("help", "cancel_job"):
                continue
            line = f"{cmd.shortcut:<4}{cmd.label:<15}{cmd.description}"
            if query in line.casefold():
                options.add_option(Option(Text(line), id=action))
        options.highlighted = 0 if options.option_count else None

    def on_mount(self) -> None:
        self.search()

    def action_move(self, step: int) -> None:
        options = self.query_one(OptionList)
        if options.option_count:
            options.highlighted = ((options.highlighted or 0) + step) % options.option_count

    @on(Input.Submitted)
    def select(self) -> None:
        options = self.query_one(OptionList)
        if options.highlighted is not None:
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
        with VerticalScroll(classes="dialog"):
            yield Static(self.title_text, classes="heading", markup=False)
            yield Static(self.body)
            yield Button("Esc  Close", action="screen.dismiss", flat=True, classes="primary")


class VideoChoice(ModalScreen[bool]):
    BINDINGS = [("y", "keep", "Keep video"), ("n", "audio", "Audio only"), ("escape", "dismiss", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Static("Keep video for web playback?", classes="heading")
            yield Static("Both choices extract the audio for detection. Keep video adds a synced preview. "
                         "Your original file stays untouched.")
            with Horizontal(classes="tools"):
                yield Button("Y  Keep video", action="screen.keep", id="keep-video", flat=True, classes="primary")
                yield Button("N  Audio only", action="screen.audio", id="audio-only", flat=True)
                yield Button("Esc  Cancel", action="screen.dismiss", flat=True)

    def action_keep(self) -> None:
        self.dismiss(True)

    def action_audio(self) -> None:
        self.dismiss(False)
