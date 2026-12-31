"""Choose the microphone, the alert pin and their GPIOs on the ESP32. A test uses them before they are saved."""
from __future__ import annotations

from dataclasses import replace
from math import log10
from struct import error as struct_error
from time import monotonic, sleep

from textual import on
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Select, Static

from ..reallife.board_mic import WIRING, level
from ..runtime.board import MicSettings

SOURCES = {"none": "No microphone", "i2s": "I2S, such as INMP441 or ICS-43434", "pdm": "PDM, such as SPM1423"}
PIN_LABELS = {"clk": "Clock GPIO", "ws": "Word select GPIO", "din": "Data GPIO", "alert_pin": "Alert GPIO"}


class BoardDialog(ModalScreen):
    """A dialog that sends requests to the board and shows their result in its note."""
    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, port: str):
        super().__init__()
        self.port = port

    def show(self, text):
        if self.is_mounted:
            self.query_one(".board-note", Static).update(text)

    def on_board(self, work, done):
        """Talk to the board outside the interface, one action at a time."""
        from .connection import connected
        buttons = list(self.query(".dialog Button"))
        states = [button.disabled for button in buttons]

        def finish(result, error):
            if not self.is_mounted:
                return
            for button, disabled in zip(buttons, states):
                button.disabled = disabled
            if error:
                self.show(self.app.tr.error(error))
            else:
                done(result)

        def run():
            result = error = None
            try:
                with connected(self.port) as (_, board):
                    result = work(board)
            except (OSError, RuntimeError, ValueError) as exc:
                error = str(exc)
            self.app.call_from_thread(finish, result, error)

        for button in buttons:
            button.disabled = True
        self.run_worker(run, thread=True, exit_on_error=False)

    def connect_to(self, name, work):
        """Count the seconds until the board has an answer."""
        start, button = monotonic(), self.query_one(".dialog Button.primary", Button)

        def tick():
            if button.disabled:
                self.show(self.app.tr("Connecting to {name} … {seconds} s", name=name, seconds=int(monotonic() - start)))
            else:
                timer.stop()

        self.on_board(work, self.show_status)
        timer = self.set_interval(0.5, tick)
        tick()


class BoardMicSettings(BoardDialog):
    def __init__(self, port: str, settings: MicSettings):
        super().__init__(port)
        self.original, self.changed = settings, False

    def compose(self):
        tr, now = self.app.tr, self.original

        def row(label, widget):
            return Horizontal(Static(tr(label), id=f"label-{widget.id}"), widget, classes="setting", id=f"row-{widget.id}")

        def choice(name, options, value):
            return Select([(tr(label), key) for key, label in options.items()], value=value, allow_blank=False,
                          compact=True, id=name)

        def pin(name):
            value = getattr(now, name)
            return row(PIN_LABELS[name], Input("" if value < 0 else str(value), type="integer", compact=True, id=name,
                                               placeholder=tr("None") if name == "alert_pin" else ""))

        gains = {db: f"{db} dB" for db in sorted({0, 10, 20, 30, 40, now.gain_db})}
        holds = {s: f"{s} s" for s in sorted({1, 2, 5, 10, 30, 60, now.hold_s})}
        with Vertical(classes="dialog", id="board-mic-panel"):
            yield Static(tr("ESP32 microphone"), classes="heading")
            with VerticalScroll(id="board-mic-fields"):
                yield row("Microphone type", choice("source", SOURCES, now.source))
                yield pin("clk")
                yield pin("ws")
                yield pin("din")
                yield row("Channel", choice("right", {False: "Left (L/R pin to GND)", True: "Right (L/R pin to 3V3)"}, now.right))
                yield row("Gain", choice("gain_db", gains, now.gain_db))
                yield pin("alert_pin")
                yield row("Alert level", choice("alert_low", {False: "High (3.3 V)", True: "Low (0 V)"}, now.alert_low))
                yield row("Alert length", choice("hold_s", holds, now.hold_s))
            yield Static("", classes="muted board-note", id="board-mic-note")
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Save"), id="board-mic-save", flat=True, classes="primary")
                yield Button(tr("Test microphone"), id="board-mic-test", flat=True)
                yield Button(tr("Test alert"), id="board-alert-test", flat=True)
                yield Button(tr("Cancel"), action="screen.cancel", flat=True)

    def on_mount(self):
        self.show_fields()
        self.query_one("#source").focus()

    @on(Select.Changed, "#source")
    def choose_source(self, event: Select.Changed):
        # Offer the usual wiring when the type changes, and the saved pins when it changes back.
        wiring = (self.original if event.value == self.original.source else replace(self.original, **WIRING[event.value])
                  if event.value in WIRING else None)
        if wiring:
            for name in ("clk", "ws", "din"):
                self.query_one(f"#{name}", Input).value = "" if getattr(wiring, name) < 0 else str(getattr(wiring, name))
            gain = self.query_one("#gain_db", Select)
            gain.value = wiring.gain_db
        self.show_fields()

    @on(Input.Changed, "#alert_pin")
    def show_fields(self):
        source = self.query_one("#source", Select).value
        pin = bool(self.query_one("#alert_pin", Input).value.strip())
        for name in ("clk", "din", "right", "gain_db"):
            self.query_one(f"#row-{name}").display = source != "none"
        self.query_one("#row-ws").display = source == "i2s"
        for name in ("alert_low", "hold_s"):
            self.query_one(f"#row-{name}").display = pin
        self.query_one("#board-mic-test").disabled = source == "none"
        self.query_one("#board-alert-test").disabled = not pin
        self.show(self.app.tr("Connect the microphone with the power off. Use 3V3, never 5V."))

    def settings(self) -> MicSettings | None:
        values = {name: self.query_one(f"#{name}", Select).value for name in ("source", "right", "gain_db", "alert_low", "hold_s")}
        for name in PIN_LABELS:
            text = self.query_one(f"#{name}", Input).value.strip()
            values[name] = int(text) if text.isdecimal() else -1
        if values["source"] == "none":
            values.update(clk=-1, ws=-1, din=-1)
        elif values["source"] == "pdm":
            values["ws"] = -1
        try:
            wanted = replace(self.original, **values)
            wanted.pack()
            problem = wanted.problem()
        except (ValueError, OverflowError, struct_error):
            problem = "Use GPIO 1-18, 21, 38-42, 47 or 48."
        if problem:
            self.show(self.app.tr(problem))
            return None
        return wanted

    @on(Button.Pressed, "#board-mic-test")
    def test_microphone(self):
        if wanted := self.settings():
            self.changed = True
            self.show(self.app.tr("Listening for 3 seconds. Clap or speak near the microphone."))
            self.on_board(lambda board: level(board, wanted), self.show_level)

    def show_level(self, peak):
        tr = self.app.tr
        if not peak:
            self.show(tr("No signal. Check the wiring, the GPIO numbers and the channel."))
        else:
            db = 20 * log10(peak / 32768)
            self.show(tr("Highest level {db:.0f} dBFS.", db=db) + " " + tr(
                "Too loud. Lower the gain." if db > -1 else "Too quiet. Raise the gain or check the wiring." if db < -50 else
                "The microphone works."))

    @on(Button.Pressed, "#board-alert-test")
    def test_alert(self):
        if wanted := self.settings():
            self.changed = True

            def pulse(board):
                # The idle level of the opposite setting is the alert level.
                board.apply(replace(wanted, alert_low=not wanted.alert_low))
                sleep(2)
                board.apply(wanted)

            self.show(self.app.tr("GPIO {pin} is active for 2 seconds.", pin=wanted.alert_pin))
            self.on_board(pulse, lambda _: self.show(self.app.tr("Alert test finished.")))

    @on(Button.Pressed, "#board-mic-save")
    def save(self):
        if wanted := self.settings():
            self.on_board(lambda board: board.apply(wanted, save=True), lambda _: self.dismiss(wanted))

    def action_cancel(self):
        if self.query_one("#board-mic-save").disabled:
            return  # A test still uses the board.
        if self.changed:
            self.on_board(lambda board: board.apply(self.original), lambda _: self.dismiss(None))
            self.changed = False  # A second Escape closes the dialog when the board is gone.
        else:
            self.dismiss(None)
