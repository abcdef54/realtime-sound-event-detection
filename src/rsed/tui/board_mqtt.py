"""Choose the MQTT server that gets the alerts of the ESP32. The board keeps the password and never sends it back."""
from __future__ import annotations

from textual import on
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Input, Select, Static

from ..reallife.board_mqtt import NO_PASSWORD, PORT, TESTS, advice, details, parse, send_test, use
from ..runtime.board import MqttStatus, mqtt_settings
from .board_mic import BoardDialog
from .services import audio_path


class BoardMqtt(BoardDialog):
    def __init__(self, port: str, now: MqttStatus):
        super().__init__(port)
        self.now = now

    def compose(self):
        tr, now = self.app.tr, self.now
        server = now.host if now.port in (0, PORT) else f"{now.host}:{now.port}"
        kinds = Select([(tr("Public"), False), (tr("Own file"), True)], value=now.own_ca, allow_blank=False, compact=True,
                       id="mqtt-own-ca")

        def row(label, widget, **options):
            return Horizontal(Static(tr(label)), widget, classes="setting", **options)

        with Vertical(classes="dialog", id="board-mqtt-panel"):
            yield Static(tr("ESP32 MQTT"), classes="heading")
            yield row("Server", Input(server, compact=True, id="mqtt-server", placeholder="mqtt.example.com:8883"))
            yield row("User", Input(now.user, compact=True, id="mqtt-user"))
            yield row("Password", Input(password=True, compact=True, id="mqtt-password"))
            yield row("Certificate", kinds)
            yield row("File", Input(compact=True, id="mqtt-ca", placeholder="ca.crt"), id="row-mqtt-ca")
            yield Static("", classes="muted board-note", id="board-mqtt-note")
            with Horizontal(classes="dialog-actions"):
                yield Button(tr("Connect"), id="mqtt-connect", flat=True, classes="primary")
                yield Button(tr("Check again"), id="mqtt-check", flat=True)
                yield Button(tr("Send test"), id="mqtt-test", flat=True, disabled=not now.host)
                yield Button(tr("Forget"), id="mqtt-forget", flat=True, disabled=not now.host)
                yield Button(tr("Close"), action="screen.cancel", flat=True)

    def on_mount(self):
        self.query_one("#row-mqtt-ca").display = self.now.own_ca
        self.call_after_refresh(self.show_status, self.now)
        self.query_one("#mqtt-server").focus()

    @on(Select.Changed, "#mqtt-own-ca")
    def choose_certificate(self, event: Select.Changed):
        self.query_one("#row-mqtt-ca").display = bool(event.value)

    def show_status(self, now: MqttStatus, last="A firmware backup of the board contains the password."):
        tr = self.app.tr
        # The fields above show the rest. On a small terminal, the buttons need the space.
        lines = [f"{tr(label):<18}{tr(value)}" for label, value in details(now) if label not in ("Server", "User", "Certificate")]
        lines += [tr(text) for text in advice(now)]
        lines.append(tr(last))
        self.query_one("#mqtt-test").disabled = self.query_one("#mqtt-forget").disabled = not now.host
        self.show("\n".join(lines))

    @on(Button.Pressed, "#mqtt-connect")
    @on(Input.Submitted)
    def connect(self):
        if self.query_one("#mqtt-connect").disabled:
            return
        server, user, password, ca = (self.query_one(f"#mqtt-{name}", Input).value
                                      for name in ("server", "user", "password", "ca"))
        try:
            host, port = parse(server)
            if user and not password:
                raise ValueError(NO_PASSWORD)
            if not self.query_one("#mqtt-own-ca", Select).value:
                ca = None
            elif not ca.strip():
                raise ValueError("Choose the certificate file of the server.")
            else:
                ca = audio_path(ca)
            mqtt_settings(host, port, user, password, ca)
        except ValueError as exc:
            self.show(self.app.tr(str(exc)))
            return
        self.connect_to(host, lambda board: use(board, host, port, user, password, ca))

    @on(Button.Pressed, "#mqtt-check")
    def check(self):
        self.on_board(lambda board: board.mqtt(), self.show_status)

    @on(Button.Pressed, "#mqtt-test")
    def test(self):
        self.show(self.app.tr("Waiting for the server …"))
        self.on_board(send_test, lambda now: self.show_status(now, TESTS[now.test]))

    @on(Button.Pressed, "#mqtt-forget")
    def forget(self):
        def work(board):
            board.forget_mqtt()
            return board.mqtt()

        self.on_board(work, self.show_status)

    def action_cancel(self):
        self.dismiss(None)
