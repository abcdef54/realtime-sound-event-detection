"""Tell the user about a new sound on any page or outside the terminal."""
from __future__ import annotations

import base64
import os
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape

import numpy as np
from rich.text import Text
from textual import on
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Select, SelectionList, Static
from textual.widgets.selection_list import Selection

from ..reallife.monitor import NO_TIME, read_log
from ..recordings import SR
from .library import open_folder
from .player import ffplay, play_command
from .services import PROFILES
from .views import sound, table

# Windows shows a notification only for a registered app. PowerShell is one on every supported version.
TOAST = r"""
[void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
[void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType = WindowsRuntime]
$xml = [Windows.Data.Xml.Dom.XmlDocument]::new()
$xml.LoadXml([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s')))
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show(
    [Windows.UI.Notifications.ToastNotification]::new($xml))
"""


def chime() -> np.ndarray:
    """One short wooden knock. The microphone hears it too, and beeps made every detector report an alert."""
    t = np.arange(int(0.3 * SR)) / SR
    wave = sum(gain * np.sin(2 * np.pi * 330 * n * t) for n, gain in ((1, 1.0), (3, 0.3), (6, 0.1)))
    wave *= np.exp(-t / 0.05) * np.minimum(1, t / 0.008)
    return np.int16(wave / np.abs(wave).max() * 32000)


def _run(command, **options):
    hidden = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}
    subprocess.run(command, capture_output=True, timeout=15, check=True, **options, **hidden)


def play_chime() -> None:
    exe = ffplay()
    if not exe:
        raise FileNotFoundError("Install FFmpeg with F2 to hear alerts.")
    _run(play_command(exe, 100), input=chime().tobytes())


def desktop_message(title: str, body: str) -> None:
    if sys.platform == "win32" or os.environ.get("WSL_DISTRO_NAME"):
        xml = (f'<toast><visual><binding template="ToastGeneric"><text>{escape(title)}</text><text>{escape(body)}</text>'
               '</binding></visual><audio silent="true"/></toast>')
        script = TOAST % base64.b64encode(xml.encode()).decode()
        command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                   base64.b64encode(script.encode("utf-16-le")).decode()]
    elif sys.platform == "darwin":
        command = ["osascript", "-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
                   "-e", "end run", title, body]
    else:
        command = ["notify-send", "--app-name=RSED", "--", title, body]
    if not shutil.which(command[0]):
        raise FileNotFoundError(f"{command[0]} not found.")
    _run(command, stdin=subprocess.DEVNULL)


def deliver(title: str, body: str, *, chime: bool, desktop: bool) -> list[str]:
    """Best effort. A missing player or notification service must never stop the detection."""
    errors = []
    for wanted, send in ((chime, play_chime), (desktop, lambda: desktop_message(title, body))):
        if wanted:
            try:
                send()
            except (OSError, subprocess.SubprocessError) as exc:
                errors.append(str(exc))
    return errors


EVENTS = {"started": "Listening started", "stopped": "Listening stopped", "interrupted": "Microphone lost",
          "resumed": "Listening again"}


class AlertHistory(ModalScreen):
    """The alert log of this workspace, newest first. Sessions show where nobody was listening."""
    BINDINGS = [("escape", "dismiss", "Close")]

    def compose(self):
        tr = self.app.tr
        with Vertical(classes="dialog", id="alert-log-panel"):
            yield Static(tr("Alert log"), classes="heading")
            yield table("alert-log-rows")
            yield Static("", classes="muted", id="alert-log-info")
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Enter  Open recording"), id="alert-open", flat=True, classes="primary")
                yield Button(tr("Read from ESP32"), id="alert-board", flat=True)
                yield Button(tr("Open folder"), id="alert-folder", flat=True)
                yield Button(tr("Esc  Close"), action="screen.dismiss", flat=True)

    def on_mount(self):
        tr = self.app.tr
        self.query_one(DataTable).add_columns(tr("Time"), tr("Sound"), tr("Profile"), tr("Recording"))
        board = self.query_one("#alert-board")
        board.display = self.app.board_info.get("mic", "none") != "none"
        board.disabled = self.app.busy
        self.load()

    def load(self):
        tr = self.app.tr
        self.path = self.app.store.alert_log
        self.rows = read_log(self.path)
        grid = self.query_one(DataTable)
        grid.clear()
        for row in self.rows:
            if row["event"] == "alert":
                name = tr(sound(row["sound"])) + (f" ({tr('silenced')})" if row["silenced"] else "")
                if row["note"] == NO_TIME:
                    name += f" ({tr('heard earlier, time unknown')})"
                profile = tr(PROFILES.get(row["profile"], row["profile"]))
                grid.add_row(row["time"], Text(name), Text(profile), "✓" if row["recording"] in self.app.clips else "—")
            else:
                grid.add_row(row["time"], Text(tr(EVENTS.get(row["event"], row["event"])), "italic"), "", "")
        alerts = sum(row["event"] == "alert" for row in self.rows)
        self.query_one("#alert-log-info", Static).update(
            tr("{count} alerts", count=alerts) + "   ·   " + self.path.name if self.rows else
            tr("Empty. On page 6 set Save to Only around alerts, or to No audio."))
        self.query_one("#alert-open").disabled = self.query_one("#alert-folder").disabled = not self.rows
        grid.focus()

    @on(DataTable.RowSelected)
    @on(Button.Pressed, "#alert-open")
    def open_recording(self):
        slug = self.rows[self.query_one(DataTable).cursor_row]["recording"] if self.rows else ""
        if slug in self.app.clips:
            self.dismiss(slug)
        elif self.rows:
            self.notify(self.app.tr("This row has no saved recording."))

    @on(Button.Pressed, "#alert-board")
    def read_board(self, event):
        from ..reallife.board_mic import collect_alerts
        from .connection import connected
        tr, port, path = self.app.tr, self.app.port, self.path

        def done(count, error):
            if not self.is_mounted:
                return
            event.button.disabled = False
            if not error:
                self.app.board_info = dict(self.app.board_info, events="0")
                self.app.mic.show_hint()
            self.load()
            self.notify(tr.error(error) if error else tr("{count} new alerts from the ESP32.", count=count), markup=False)

        def run():
            count, error = 0, ""
            try:
                with connected(port) as (_, board):
                    count = collect_alerts(board, path)
            except (OSError, RuntimeError, ValueError) as exc:
                error = str(exc)
            self.app.call_from_thread(done, count, error)

        event.button.disabled = True
        self.run_worker(run, thread=True, exit_on_error=False)

    @on(Button.Pressed, "#alert-folder")
    def open_log(self):
        try:
            open_folder(self.path.parent)
        except (OSError, subprocess.SubprocessError) as exc:
            self.notify(self.app.tr.error(str(exc)), severity="error", markup=False)


class AlertSettings(ModalScreen):
    """Choose what may interrupt the user. Saved results always keep every sound."""
    BINDINGS = [("escape", "dismiss", "Cancel")]

    def compose(self):
        app, tr = self.app, self.app.tr
        prefs = app.state.prefs
        self.sounds = app.mic.sounds()
        with Vertical(classes="dialog", id="alert-panel"):
            yield Static(tr("Alerts"), classes="heading")
            with VerticalScroll(id="alert-fields"):
                if not app.package:
                    with Horizontal(classes="setting"):
                        yield Static(tr("Profile"))
                        yield Select([(tr(name), key) for key, name in PROFILES.items()], value=app.profile,
                                     allow_blank=False, compact=True, id="alert-profile")
                yield Static(tr("Alert me about"), classes="muted")
                yield SelectionList(*(Selection(Text(tr(sound(key))), key, key not in prefs.muted) for key in self.sounds),
                                    id="alert-sounds", compact=True)
                yield Static(tr("Tell me with"), classes="muted")
                yield SelectionList(Selection(tr("A sound"), "chime", prefs.alert_chime),
                                    Selection(tr("A desktop notification"), "desktop", prefs.alert_desktop),
                                    id="alert-ways", compact=True)
            yield Static(tr("Results keep every sound."), classes="muted", id="alert-note")
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Save"), id="alert-save", flat=True, classes="primary")
                yield Button(tr("Try it"), id="alert-try", flat=True)
                yield Button(tr("Cancel"), action="screen.dismiss", flat=True)

    def on_mount(self):
        self.query_one("#alert-sounds").focus()

    @property
    def ways(self):
        chosen = self.query_one("#alert-ways", SelectionList).selected
        return dict(chime="chime" in chosen, desktop="desktop" in chosen)

    @on(Button.Pressed, "#alert-try")
    def attempt(self):
        tr, ways = self.app.tr, self.ways

        def send():
            errors = deliver("RSED", tr("This is a test alert."), **ways)
            self.app.call_from_thread(self.show, "\n".join(map(tr.error, errors)) or tr("Test alert sent."))

        self.run_worker(send, thread=True, exclusive=True)

    def show(self, text):
        if self.is_mounted:
            self.query_one("#alert-note", Static).update(text)

    @on(Button.Pressed, "#alert-save")
    def save(self):
        wanted = self.query_one("#alert-sounds", SelectionList).selected
        others = [key for key in self.app.state.prefs.muted if key not in self.sounds]
        values = dict(muted=(*others, *(key for key in self.sounds if key not in wanted)),
                      alert_chime=self.ways["chime"], alert_desktop=self.ways["desktop"])
        if not self.app.package:
            values["profile"] = self.query_one("#alert-profile", Select).value
        self.dismiss(values)
