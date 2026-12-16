"""Microphone controls and live feedback. Capture and inference run off the UI thread."""
from __future__ import annotations

from collections import deque
from math import log10
from threading import Event

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Select, Static

from ..detector import DetectorSpec
from ..reallife import live, microphone
from ..recordings import RecordingStore
from .services import PROFILES
from .views import note, sound


class LiveMic(ModalScreen[str]):
    BINDINGS = [("r", "record", "Record"), ("escape", "stop", "Stop and save"), ("x", "discard", "Discard")]

    def __init__(self, store: RecordingStore, model: str, spec: DetectorSpec):
        super().__init__()
        self.store, self.model, self.spec = store, model, spec
        self.stop = Event()
        self.discard = Event()
        self.recording = False
        self.devices = []
        self.recent = deque(maxlen=4)
        self.count = 0

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="dialog", id="mic-dialog"):
            yield Static(f"Live microphone   /   {self.model}   ·   PC", classes="heading")
            yield Select([("Finding microphones…", -1)], allow_blank=False, id="mic-device",
                         disabled=True, compact=True)
            yield note("mic-state", "info")
            yield note("mic-level", "")
            yield note("mic-window", "")
            yield note("mic-history", "muted hint")
            with Horizontal(classes="tools"):
                yield Button("R  Start recording", id="mic-start", action="screen.record", disabled=True,
                             classes="primary", flat=True)
                yield Button("Esc  Close", id="mic-stop", action="screen.stop", flat=True)
                yield Button("X  Discard", id="mic-discard", action="screen.discard", flat=True)

    def on_mount(self) -> None:
        self.message("Looking for input devices. Your microphone is off.")
        self.run_worker(self.find_devices, thread=True)

    def on_unmount(self) -> None:
        self.discard.set()
        self.stop.set()

    def message(self, value: str) -> None:
        self.query_one("#mic-state", Static).update(value)

    def find_devices(self) -> None:
        try:
            devices = microphone.microphones()
        except Exception as exc:
            self.app.call_from_thread(self.ready, [], str(exc))
        else:
            self.app.call_from_thread(self.ready, devices, "")

    def ready(self, devices, error: str) -> None:
        if self.stop.is_set() or not self.is_mounted:
            return
        self.devices = devices
        select = self.query_one(Select)
        if not devices:
            select.set_options([("No microphone available", -1)])
            self.message(error or "Connect a microphone and reopen this panel.")
            return
        select.set_options((Text(mic.name), i) for i, mic in enumerate(devices))
        select.value = 0
        select.disabled = False
        start = self.query_one("#mic-start", Button)
        start.disabled = False
        start.focus()
        profiles = " + ".join(PROFILES.get(s, s) for s in self.spec.sites)
        self.message(f"{profiles}   ·   {self.spec.window_seconds:g} s window   ·   {self.spec.hop_seconds:g} s step\n"
                     "Record locally. Stop to save audio and alerts in Recordings.")

    def action_record(self) -> None:
        index = self.query_one(Select).value
        if self.recording or not self.devices or self.stop.is_set():
            return
        self.recording = True
        self.add_class("capturing")
        self.query_one(Select).disabled = True
        button = self.query_one("#mic-stop", Button)
        button.label = "Esc  Stop & save"
        button.add_class("primary")
        button.focus()
        self.message("Loading detector and opening microphone…")
        self.run_worker(lambda: self.capture(self.devices[index]), thread=True)

    def capture(self, device: microphone.Microphone) -> None:
        ui = self.app.call_from_thread
        try:
            slug = live.record(self.store, self.model, device, self.stop, self.discard,
                               lambda *args: ui(self.update_stream, *args),
                               lambda error: ui(self.message, f"{error}\nSave the recorded part or discard it."))
        except Exception as exc:
            ui(self.failed, str(exc))
        else:
            ui(self.dismiss, slug)

    def failed(self, error: str) -> None:
        self.stop.set()
        self.recording = False
        self.remove_class("capturing")
        self.query_one("#mic-start").disabled = True
        button = self.query_one("#mic-stop", Button)
        button.label = "Esc  Close"
        button.disabled = False
        self.message(f"{error}\nClose and reopen the microphone to try again.")

    def update_stream(self, seconds: float, peak: int, windows: list[live.Window]) -> None:
        if self.stop.is_set():
            return
        minutes, elapsed = divmod(round(seconds, 1), 60)
        self.count += sum(len(w.onsets) for w in windows)
        self.message(f"● REC   {int(minutes):02d}:{elapsed:04.1f}    ·    {self.count} alerts")
        db = 20 * log10(peak / 32768) if peak else float("-inf")
        width = 26
        n = round(width * (1 + max(db, -60) / 60))
        meter = Text("Input   ").append("━" * n, self.app.current_theme.primary)
        meter.append("─" * (width - n), self.app.current_theme.variables["line"])
        meter.append(f"  {db:5.1f} dBFS" if peak else "  Silent")
        self.query_one("#mic-level", Static).update(meter)
        if seconds < self.spec.window_seconds:
            self.query_one("#mic-window", Static).update(f"First decision at {self.spec.window_seconds:g} s")
        for window in windows:
            line = Text(f"Window   {window.end - self.spec.window_seconds:.1f} – {window.end:.1f} s")
            for site, keys in window.fired.items():
                profile = PROFILES.get(site, site)
                labels = ", ".join(map(sound, keys))
                line.append(f"\n{profile:<10}").append(labels or "No alert", "bold" if keys else "")
                if site in window.onsets:
                    self.recent.appendleft(f"{window.end:6.1f}s   {profile:<10}{labels}")
            self.query_one("#mic-window", Static).update(line)
            history = "Recent alerts\n" + "\n".join(self.recent) if self.recent else "Listening for alerts…"
            self.query_one("#mic-history", Static).update(history)

    def action_discard(self) -> None:
        if self.recording and not self.stop.is_set():
            self.discard.set()
            self.action_stop()

    def action_stop(self) -> None:
        if not self.recording:
            self.dismiss()
        elif not self.stop.is_set():
            self.stop.set()
            self.query_one("#mic-stop").disabled = self.query_one("#mic-discard").disabled = True
            self.message("Discarding recording…" if self.discard.is_set() else "Stopping and saving audio and alerts…")
