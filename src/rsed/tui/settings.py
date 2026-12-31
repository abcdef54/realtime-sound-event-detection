"""Session settings, local capabilities and help. Never opens a device on startup."""
from __future__ import annotations

import shutil
import sys
from importlib.util import find_spec

from rich.text import Text
from textual import on
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Select, Static

from .. import __version__, ffmpeg
from .connection import AUTO, adapters, boards, detector_on, short_id
from .player import ffplay
from .preferences import Preferences
from .services import FFmpeg, PROFILES


def ports():
    try:
        from serial.tools.list_ports import comports
        return sorted({p.device for p in comports()})
    except (ImportError, OSError):
        return []


def diagnostics(app):
    tr = app.tr
    body = Text(f"RSED {__version__}   /   Python {sys.version.split()[0]}   /   {sys.platform}\n", "bold")
    body.append(f"{app.model}   ·   {app.port_label}   ·   {app.board_info.get('detector') or tr('USB not checked')}\n\n", "not bold")
    try:
        ff = FFmpeg()
        video = shutil.which(ff.exe) and shutil.which(ff.probe_exe)
    except FileNotFoundError:
        video = False
    checks = [
        ("Detector", app.model in app.selectable, "Check the model files."),
        ("ONNX Runtime", find_spec("onnxruntime"), "Install ONNX Runtime with the onnx extra."),
        ("LiteRT", find_spec("ai_edge_litert"), "Install the desktop extra."),
        ("C compiler", any(shutil.which(c) for c in ("gcc", "cc", "clang")), "Add GCC to PATH."),
        ("Playback", ffplay(), "Press F2 to install FFmpeg."),
        ("Video", video, "Press F2 to install FFmpeg."),
        ("USB", find_spec("serial"), "Install pyserial."),
        ("ESP32 firmware", find_spec("esptool"), "Install the desktop extra."),
    ]
    for name, present, hint in checks:
        body.append(f"{'✓' if present else '○'}  {tr(name):<18}  {tr('Available') if present else tr(hint)}\n", "not bold")
    body.append(f"\n{tr('Serial ports')}   {', '.join(ports()) or tr('None found')}\n", "not bold")
    body.append(f"{tr('Recordings')}   {app.store.root.resolve()}\n{tr('Settings')}   {app.state_dir or '—'}\n", "not bold")
    return body


class Settings(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def compose(self):
        app, tr = self.app, self.app.tr
        current = dict(lang=tr.lang, theme=app.theme, model=app.model, profile=app.profile,
                       aware=app.aware, deadline=app.deadline)
        options = [
            ("lang", "Language", [("English", "en"), ("Tiếng Việt", "vi")]),
            ("theme", "Theme", [(tr("Light"), "paper"), (tr("Dark"), "graphite")]),
            ("model", "Detector", [(name, name) for name in dict.fromkeys([*app.selectable, app.model])]),
            ("profile", "Profile", [(tr(name), key) for key, name in PROFILES.items()]),
            ("aware", "Class", [(tr("Correct sound type"), True), (tr("Any sound type"), False)]),
            ("deadline", "Time", [(tr("no delay limit"), "@any"), (tr("within 5 s of the event start"), "@5s")]),
        ]
        with Vertical(classes="dialog", id="settings-panel"):
            yield Static(tr("Settings"), classes="heading")
            with VerticalScroll(id="settings-fields"):
                for key, label, values in options:
                    with Horizontal(classes="setting"):
                        yield Static(tr(label))
                        yield Select(values, value=current[key], allow_blank=False, compact=True, id="pref-"+key)
                yield Static(tr("USB serial port"), classes="muted")
                yield Input(value=app.port, id="pref-port", placeholder=tr("auto or a serial port"))
                yield Static(tr("Last input") + "   " + (app.state.prefs.microphone or "—"), markup=False)
                yield Static(tr("Choose a microphone on page 6. Changes are saved on this computer."), classes="muted")
                yield from self.extras()
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Save"), id="apply", flat=True, classes="primary")
                yield Button(tr("Restore defaults"), id="defaults", flat=True)
                yield Button(tr("Cancel"), action="screen.dismiss", flat=True)
        self.reset = False

    def extras(self):
        """Features that need a program outside the Python environment."""
        tr = self.app.tr
        mine, ready, offered = ffmpeg.installed(), ffmpeg.complete(), ffmpeg.build()
        state = ("Installed by RSED" if mine else "Already on this computer" if ready else
                 "Not installed" if offered else "Not installed. Run 'brew install ffmpeg'.")
        with Vertical(id="extras"):
            yield Static(tr("Extra features"), classes="heading")
            yield Static(tr("FFmpeg: microphone of the computer, sound playback, video, M4A and AAC"))
            with Horizontal(classes="setting"):
                yield Static(("✓  " if ready else "○  ") + tr(state), id="ffmpeg-state")
                if mine:
                    yield Button(tr("Uninstall FFmpeg"), id="ffmpeg-remove", flat=True)
                elif offered and not ready:
                    yield Button(tr("Install FFmpeg"), id="ffmpeg-install", flat=True, classes="primary")

    @on(Button.Pressed, "#ffmpeg-install, #ffmpeg-remove")
    def extra(self, event):
        """Ask above the settings, so Cancel returns to them."""
        from .library import Choice
        app, tr, choice = self.app, self.app.tr, ffmpeg.build()
        adding = event.button.id == "ffmpeg-install"
        if adding:
            text = tr("RSED downloads FFmpeg {version} ({size} MB) from github.com/BtbN/FFmpeg-Builds and checks its SHA-256. "
                      "FFmpeg is free software under the GPL. The Python environment does not change.",
                      version=ffmpeg.VERSION, size=round(choice.size / 1e6))
        else:
            text = tr("This removes only the copy that RSED installed. Recordings and results stay.")

        def answered(yes):
            if yes:
                self.dismiss()
                app.change_ffmpeg(adding)

        app.push_screen(Choice(tr("Install FFmpeg") + "?" if adding else tr("Uninstall FFmpeg") + "?",
                               f"{text}\n{ffmpeg.folder()}",
                               [("confirm-extra", "Install" if adding else "Uninstall")], default="confirm-extra"), answered)

    @on(Select.Changed, "#pref-model")
    def show_metric_options(self, event):
        for key in ("profile", "aware", "deadline"):
            self.query_one("#pref-" + key).parent.display = event.value not in self.app.packages

    @on(Button.Pressed, "#defaults")
    def defaults(self):
        defaults = Preferences()
        for select in self.query(Select):
            select.value = getattr(defaults, select.id.removeprefix("pref-"))
        self.query_one(Input).value = defaults.port
        self.reset = True
        self.query_one("#apply").focus()
        self.notify(self.app.tr("Save to reset preferences, including recent folders and microphone."))

    @on(Button.Pressed, "#apply")
    def apply(self):
        values = {select.id.removeprefix("pref-"): select.value for select in self.query(Select)}
        values["port"] = self.query_one(Input).value.strip() or AUTO
        if self.reset:
            values.update(microphone="", folders=(), package_folders=(), volume=Preferences.volume)
        self.dismiss(values)


class PortPicker(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog"):
            yield Static(tr("USB serial port"), classes="heading")
            yield Select([(tr("Automatic connection"), AUTO), *((name, name) for name in ports())],
                         prompt=tr("Serial ports"), compact=True)
            yield Static(tr("Looking for boards…"), id="port-note")
            yield Input(value=self.app.port)
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Save"), id="use-port", flat=True, classes="primary")
                yield Button(tr("Cancel"), action="screen.dismiss", flat=True)

    def on_mount(self):
        self.run_worker(self.find_boards, thread=True)

    def find_boards(self):
        """Windows and each board need a moment to answer, so the dialog opens first."""
        found = [(board, detector_on(board.port) if board.port else "") for board in boards()]
        self.app.call_from_thread(self.show_boards, found)

    def show_boards(self, found):
        if not self.is_attached:
            return
        tr, select = self.app.tr, self.query_one(Select)
        named = [(" · ".join((name or tr("no RSED reply"), board.port, short_id(board.id))) if board.port else
                  " · ".join((tr("ESP32 on Windows"), short_id(board.id))), board.id) for board, name in found]
        taken = {board.port for board, _ in found}
        chosen = select.value
        behind = {port: f"{name} · {port}" for port, name in adapters()}
        choices = [(tr("Automatic connection"), AUTO), *named,
                   *((behind.get(name, name), name) for name in ports() if name not in taken)]
        with select.prevent(Select.Changed):
            select.set_options(choices)
            if chosen in [value for _, value in choices]:
                select.value = chosen
        self.query_one("#port-note", Static).update(
            tr("Several boards are connected. Choose one. RSED remembers the board, not the port.") if len(found) > 1 else
            tr("Auto finds the native ESP32 USB port. For a USB adapter, select or enter its port."))

    @on(Select.Changed)
    def choose(self, event):
        if isinstance(event.value, str):
            self.query_one(Input).value = event.value

    @on(Input.Submitted)
    @on(Button.Pressed, "#use-port")
    def save(self):
        self.dismiss(self.query_one(Input).value.strip() or AUTO)


class History(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Close")]

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="messages"):
            yield Static(tr("Activity history"), classes="heading")
            with VerticalScroll():
                yield Static(self.messages(), markup=False, id="message-list")
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Copy"), id="copy-log", flat=True)
                yield Button(tr("Clear history"), id="clear-log", flat=True)
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True)

    def messages(self):
        return "\n\n".join(reversed(self.app.state.messages)) or self.app.tr("Nothing here yet.")

    @on(Button.Pressed, "#copy-log")
    def copy(self):
        self.app.copy_to_clipboard(self.messages())

    @on(Button.Pressed, "#clear-log")
    def clear(self):
        self.app.state.clear()
        self.query_one("#message-list").update(self.messages())
