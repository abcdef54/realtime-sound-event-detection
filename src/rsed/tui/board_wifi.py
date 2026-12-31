"""Connect the ESP32 to a Wi-Fi network. The board keeps the password and never sends it back."""
from __future__ import annotations

from time import monotonic

from textual import on
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Select, Static

from ..reallife.board_wifi import NO_NAME, NO_PASSWORD, PROBLEMS, details, join
from ..runtime.board import WifiStatus, wifi_settings
from .board_mic import BoardDialog


class BoardWifi(BoardDialog):
    def __init__(self, port: str, now: WifiStatus):
        super().__init__(port)
        self.now = now

    def compose(self):
        tr = self.app.tr
        security = Select([(tr("Password"), False), (tr("No password"), True)], value=self.now.open, allow_blank=False,
                          compact=True, id="wifi-open")
        with Vertical(classes="dialog", id="board-wifi-panel"):
            yield Static(tr("ESP32 Wi-Fi"), classes="heading")
            yield Horizontal(Static(tr("Network")), Input(self.now.name, compact=True, id="wifi-name"), classes="setting")
            yield Horizontal(Static(tr("Security")), security, classes="setting")
            yield Horizontal(Static(tr("Password")), Input(password=True, compact=True, id="wifi-password"),
                             classes="setting", id="row-wifi-password")
            yield Static("", classes="muted board-note", id="board-wifi-note")
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Connect"), id="wifi-connect", flat=True, classes="primary")
                yield Button(tr("Check again"), id="wifi-check", flat=True)
                yield Button(tr("Forget network"), id="wifi-forget", flat=True, disabled=not self.now.name)
                yield Button(tr("Close"), action="screen.cancel", flat=True)

    def on_mount(self):
        self.call_after_refresh(self.show_status, self.now)
        self.query_one("#wifi-name").focus()

    @on(Select.Changed, "#wifi-open")
    def choose_security(self, event: Select.Changed):
        self.query_one("#row-wifi-password").display = not event.value

    def show_status(self, now: WifiStatus):
        tr = self.app.tr
        lines = [f"{tr(label):<18}{tr(value)}" for label, value in details(now)]
        if now.problem and now.state != "joined":
            lines += [tr(PROBLEMS[now.problem]), tr("The board tries again on its own.")]
        lines.append(tr("The ESP32 only uses 2.4 GHz. A firmware backup of the board contains the password."))
        self.query_one("#wifi-forget").disabled = not now.name
        self.show("\n".join(lines))

    @on(Button.Pressed, "#wifi-connect")
    @on(Input.Submitted)
    def connect(self):
        if self.query_one("#wifi-connect").disabled:
            return
        name = self.query_one("#wifi-name", Input).value
        password = "" if (is_open := self.query_one("#wifi-open", Select).value) else self.query_one("#wifi-password", Input).value
        try:
            if not name or not (password or is_open):
                raise ValueError(NO_PASSWORD if name else NO_NAME)
            wifi_settings(name, password)
        except ValueError as exc:
            self.show(self.app.tr(str(exc)))
            return
        start = monotonic()

        def tick():
            if self.query_one("#wifi-connect").disabled:  # until the board has an answer
                self.show(self.app.tr("Connecting to {name} … {seconds} s", name=name, seconds=int(monotonic() - start)))
            else:
                timer.stop()

        self.on_board(lambda board: join(board, name, password), self.show_status)
        timer = self.set_interval(0.5, tick)
        tick()

    @on(Button.Pressed, "#wifi-check")
    def check(self):
        self.on_board(lambda board: board.wifi(), self.show_status)

    @on(Button.Pressed, "#wifi-forget")
    def forget(self):
        def work(board):
            board.forget_wifi()
            return board.wifi()

        self.on_board(work, self.show_status)

    def action_cancel(self):
        self.dismiss(None)
