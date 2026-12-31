"""The MQTT server that gets the alerts of the ESP32, for `rsed board mqtt` and the desktop app."""
from __future__ import annotations

from dataclasses import replace
from time import monotonic, sleep

from ..runtime.board import DetectBoard, MqttStatus

NO_MQTT = "This ESP32 firmware cannot use an MQTT server. On page 2 select a built-in detector and press F."
NO_SERVER = "Type the name of the server."
NO_PASSWORD = "Type the password of this user."
PORT = 8883
STATES = {"off": "Not set up", "waiting": "Not connected yet", "connecting": "Connecting", "connected": "Connected",
          "retrying": "Not connected", "error": "Cannot start"}
WAITING = "The board connects when it has Wi-Fi and knows the time."
PROBLEMS = {
    "address": "The server did not answer. Check its name and port.",
    "certificate": "The board does not trust the certificate of the server. Check the name of the server and the certificate file.",
    "login": "The server did not accept the user name or the password.",
    "lost": "The connection ended.",
}
TESTS = {
    "": "The board is not connected, so it did not send a test message.",
    "confirmed": "The server confirmed the test message. Look for it in the program that gets the alerts.",
    "failed": "The server did not confirm the test message.",
}


def parse(server: str) -> tuple[str, int]:
    """The host and the port in "host" or "host:port"."""
    host, colon, port = server.strip().partition(":")
    if not host:
        raise ValueError(NO_SERVER)
    if colon and not (port.isascii() and port.isdigit()):
        raise ValueError("Type the server as name:port, such as mqtt.example.com:8883.")
    return host, int(port) if colon else PORT


def read(board: DetectBoard) -> MqttStatus:
    if "mqtt" not in board.info():  # Older firmware does not answer the request.
        raise ValueError(NO_MQTT)
    return board.mqtt()


def use(board: DetectBoard, host: str, port: int = PORT, user: str = "", password: str = "", ca=None,
        seconds: float = 20) -> MqttStatus:
    """Save the server and wait for the first result. The board goes on trying after that."""
    return _wait(board, board.use_mqtt(host, port, user, password, ca), lambda now: now.state == "connecting", seconds)


def send_test(board: DetectBoard, seconds: float = 45) -> MqttStatus:
    """Send a test message and wait for the server. `test` of the result is "" when there is no connection."""
    now = _wait(board, read(board), lambda now: now.state == "connecting", 20)
    if now.state != "connected":
        return replace(now, test="")
    now = _wait(board, board.test_mqtt(), lambda now: now.test == "waiting", seconds)
    return now if now.test == "confirmed" else replace(now, test="failed")


def _wait(board, now, busy, seconds):
    end = monotonic() + seconds
    while busy(now) and monotonic() < end:
        sleep(0.3)
        now = board.mqtt()
    return now


def details(now: MqttStatus) -> list[tuple[str, str]]:
    """Rows of a label and a value. The labels, the states and the kind of certificate have translations."""
    rows = [("Server", f"{now.host}:{now.port}" if now.host else "—"), ("State", STATES[now.state])]
    if now.host:
        rows += [("User", now.user or "—"), ("Certificate", "Own file" if now.own_ca else "Public"),
                 ("Topic", f"rsed/{now.device}/alerts"), ("Alerts to send", str(now.unsent))]
        if now.lost:
            rows.append(("Lost alerts", str(now.lost)))
    return rows


def advice(now: MqttStatus) -> list[str]:
    """What the user can do about the state."""
    if now.state == "waiting":
        return [WAITING]
    if now.problem and now.state != "connected":
        return [PROBLEMS[now.problem], "The board tries again on its own."]
    return []
