"""Live microphone page. Device enumeration is deferred until the first visit."""
from __future__ import annotations

from collections import deque
from math import log10
from threading import Event

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Button, Select, Static

from ..reallife import live, microphone
from ..reallife.board import board_model
from .services import PROFILES
from .views import note, sound


class LiveMic(VerticalScroll):
    def __init__(self):
        super().__init__(id="page-6", classes="page")
        self.stop = Event()
        self.discard = Event()
        self.recording = False
        self.scanning = False
        self.devices = []
        self.recent = deque(maxlen=6)
        self.count = 0
        self.on_board = False

    def compose(self) -> ComposeResult:
        yield note("mic-title", "heading")
        yield note("mic-settings")
        for key, options in (("device", [("…", -1)]), ("target", [("PC", "pc"), ("ESP32", "board")])):
            with Horizontal(classes="mic-row"):
                yield note(f"mic-{key}-label")
                yield Select(options, allow_blank=False, id="mic-" + key, disabled=key == "device", compact=True)
        with Horizontal(classes="tools"):
            yield Button(id="mic-start", action="app.record_mic", disabled=True, classes="primary", flat=True)
            yield Button(id="mic-stop", action="app.cancel_job", classes="primary", flat=True)
            yield Button(id="mic-discard", action="app.discard_mic", flat=True)
            yield Button(id="mic-rescan", action="app.reload", flat=True)
        yield note("mic-state", "info")
        yield note("mic-level", "")
        yield note("mic-window", "")
        yield note("mic-history", "muted hint")

    def on_unmount(self) -> None:
        self.discard.set()
        self.stop.set()

    def message(self, value: str) -> None:
        self.query_one("#mic-state", Static).update(value)

    @property
    def inputs(self) -> Select:
        return self.query_one("#mic-device", Select)

    @on(Select.Changed, "#mic-target")
    def choose_target(self, event: Select.Changed):
        on_board = event.value == "board"
        if on_board != self.on_board and not self.recording:
            self.on_board = on_board
            self.activate()
            self.app.watch_board()

    def ready_hint(self) -> str:
        """What to do next with the chosen device, or what it still needs."""
        tr = self.app.tr
        if not self.on_board:
            return tr("Choose an input and press R. Audio and alerts stay on this computer.")
        info = self.app.board_info
        if not info:
            return (tr.error(self.app.connection_hint) if self.app.connection_hint else
                    tr("Connect the ESP32 by USB. Page 5 shows its state."))
        if self.app.board_model() != self.app.model:
            return (tr("The ESP32 runs another model.") + " " +
                    tr("Install this model on page 8." if self.app.package else "Press F on page 2 to install {model}.",
                       model=self.app.model))
        return tr("Press R to send microphone audio to ESP32 via USB.")

    def show_hint(self) -> None:
        if self.devices and not self.recording and not self.scanning and not self.app.restriction("record_mic"):
            self.message(self.ready_hint())

    def activate(self, *, refresh=False) -> None:
        if self.recording:
            self.query_one("#mic-stop").focus()
            return
        tr = self.app.tr
        custom = bool(self.app.package and not self.app.restriction("record_mic"))
        for key, label in (("device", "Listen with"), ("target", "Run on")):
            self.query_one(f"#mic-{key}-label", Static).update(tr(label))
        self.query_one("#mic-title", Static).update(f"{tr('Live mic')}   /   {self.app.model}")
        for name, label in (("start", "R  Start recording"), ("stop", "Esc  Stop & save"),
                            ("discard", "X  Discard"), ("rescan", "F5  Refresh inputs")):
            button = self.query_one("#mic-" + name, Button)
            button.label = tr(label)
            button.refresh(layout=True)
        self.query_one("#mic-rescan").disabled = bool(self.app.restriction("record_mic"))
        if not custom and self.app.model not in self.app.specs:
            self.query_one("#mic-settings", Static).update("")
            self.message(self.app.restriction("record_mic") or tr("Select a detector on page 2 first."))
            self.inputs.disabled = True
            self.query_one("#mic-start").disabled = True
            return
        if custom:
            from ..adapters.external import config
            spec = config(self.app.package)
            rate = spec.audio.sample_rate
            self.duration = spec.windowing.window_frames / rate
            hop = spec.windowing.hop_frames / rate
            profiles = " + ".join(tr(PROFILES.get(p, p)) for p in spec.profiles)
        else:
            spec = self.app.specs[self.app.model][0]
            profiles = " + ".join(tr(PROFILES.get(s, s)) for s in spec.sites)
            self.duration, hop = spec.window_seconds, spec.hop_seconds
        settings = tr("{profiles}   ·   {window:g} s window   ·   {hop:g} s step",
                      profiles=profiles, window=self.duration, hop=hop)
        self.query_one("#mic-settings", Static).update(settings)
        if self.scanning:
            return
        if self.devices and not refresh:
            self.ready(self.devices)
            return
        self.scanning = True
        self.query_one("#mic-start").disabled = True
        self.inputs.disabled = True
        self.message(tr("Looking for input devices. Your microphone is off."))
        self.run_worker(self.find_devices, thread=True)

    def find_devices(self) -> None:
        try:
            devices = microphone.microphones()
        except Exception as exc:
            self.app.call_from_thread(self.ready, [], str(exc))
        else:
            self.app.call_from_thread(self.ready, devices)

    def ready(self, devices, error: str = "") -> None:
        self.scanning = False
        if not self.is_mounted or self.app.restriction("record_mic"):
            return
        tr = self.app.tr
        select = self.inputs
        previous = self.devices[select.value] if self.devices else None
        self.devices = devices
        if not devices:
            select.set_options([(tr("No microphone available"), -1)])
            self.message(tr.error(error) + "  " + tr("Connect a microphone and press F5 to retry."))
            if self.display:
                self.query_one("#mic-rescan").focus()
            return
        select.set_options((Text(tr(m.name)), i) for i, m in enumerate(devices))
        preferred = self.app.state.prefs.microphone
        default = next((i for i, device in enumerate(devices) if device.name == preferred), 0)
        select.value = devices.index(previous) if previous in devices else default
        select.disabled = self.query_one("#mic-start").disabled = False
        if self.display:
            self.query_one("#mic-start").focus()
        self.message(self.ready_hint())

    def begin(self) -> microphone.Microphone | None:
        if self.recording or self.scanning or not self.devices or self.query_one("#mic-start").disabled:
            return None
        self.query_one("#mic-target").disabled = True
        self.recording = True
        self.stop.clear()
        self.discard.clear()
        self.recent.clear()
        self.count = 0
        for name in ("level", "window", "history"):
            self.query_one("#mic-" + name, Static).update("")
        self.add_class("capturing")
        self.inputs.disabled = True
        self.query_one("#mic-stop").disabled = self.query_one("#mic-discard").disabled = False
        self.query_one("#mic-stop").focus()
        self.message(self.app.tr("Loading detector and opening microphone…"))
        self.indicator("● MIC")
        device = self.devices[self.inputs.value]
        self.app.remember(microphone=device.name)
        return device

    def indicator(self, text: str) -> None:
        self.app.query_one("#mic-indicator", Static).update(text)

    def capture(self, device: microphone.Microphone) -> str | None:
        ui = self.app.call_from_thread
        try:
            args = (self.app.store, self.app.model, device, self.stop, self.discard,
                    lambda *items: ui(self.update_stream, *items), lambda error: ui(self.interrupted, error))
            listen = live.record_waveform if self.app.package else live.record
            if not self.on_board:
                return listen(*args)
            from .connection import connected
            with connected(self.app.port) as (_, board):
                try:
                    return listen(*args, board=board)
                except live.WrongFirmware as exc:
                    raise ValueError(f"Check the board firmware. It must match {self.app.model}.") from exc
        finally:
            ui(self.reset_controls)

    def interrupted(self, error: str) -> None:
        self.indicator("● MIC !")
        self.message(self.app.tr.error(error) + "\n" + self.app.tr("Save the recorded part or discard it."))
        self.app.notify(self.app.tr("Listening stopped. Open tab 6 to save or discard."), severity="warning")

    def reset_controls(self) -> None:
        self.recording = False
        self.query_one("#mic-target").disabled = False
        self.indicator("")
        self.remove_class("capturing")
        self.inputs.disabled = False
        self.message(self.app.tr("Microphone off. Press R to start again."))
        if self.display:
            self.query_one("#mic-start").focus()

    def update_stream(self, seconds: float, peak: int, windows: list[live.Window]) -> None:
        if self.stop.is_set():
            return
        tr = self.app.tr
        minutes, elapsed = divmod(round(seconds, 1), 60)
        self.count += sum(len(w.onsets) for w in windows)
        self.indicator(f"● {tr('REC')} {int(minutes):02d}:{elapsed:04.1f}   ")
        self.message(tr("{count} alerts", count=self.count))
        db = 20 * log10(peak / 32768) if peak else float("-inf")
        width = 26
        n = round(width * (1 + max(db, -60) / 60))
        meter = Text(tr("Input") + "   ").append("━" * n, self.app.current_theme.primary)
        meter.append("─" * (width - n), self.app.current_theme.variables["line"])
        meter.append(f"  {db:5.1f} dBFS" if peak else "  " + tr("Silent"))
        self.query_one("#mic-level", Static).update(meter)
        duration = self.duration
        if seconds < duration:
            self.query_one("#mic-window", Static).update(tr("First decision at {duration:g} s", duration=duration))
        for window in windows:
            line = Text(f"{tr('Window')}   {window.end - duration:.1f} – {window.end:.1f} s")
            for site, keys in window.fired.items():
                profile = tr(PROFILES.get(site, site))
                labels = ", ".join(tr(sound(key)) for key in keys)
                line.append(f"\n{profile:<12}").append(labels or tr("No alert"), "bold" if keys else "")
                if site in window.onsets:
                    self.recent.appendleft(f"{window.end:6.1f}s   {profile:<12}{labels}")
            self.query_one("#mic-window", Static).update(line)
            history = tr("Recent alerts") + "\n" + "\n".join(self.recent) if self.recent else tr("Listening for alerts…")
            self.query_one("#mic-history", Static).update(history)

    def saved_source(self, slug: str) -> str:
        """The board result is missing when the board was lost during the recording."""
        app = self.app
        if app.package:
            from ..adapters.external import output_path
            path = output_path(app.store, slug, app.package, "board")
        else:
            path = app.store.model_file(slug, board_model(app.model))
        return "board" if path.is_file() else "pc"

    def finish(self, *, discard=False) -> None:
        if self.recording and not self.stop.is_set():
            if discard:
                self.discard.set()
            self.stop.set()
            self.query_one("#mic-stop").disabled = self.query_one("#mic-discard").disabled = True
            self.indicator("")
            self.message(self.app.tr("Discarding recording…" if discard else "Stopping and saving audio and alerts…"))
