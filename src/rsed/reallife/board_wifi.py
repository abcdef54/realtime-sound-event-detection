"""The Wi-Fi of the ESP32, for `rsed board wifi` and the desktop app."""
from __future__ import annotations

from datetime import datetime
from time import monotonic, sleep

from ..runtime.board import DetectBoard, WifiStatus

NO_WIFI = "This ESP32 firmware cannot use Wi-Fi. On page 2 select a built-in detector and press F."
NO_NAME = "Type the name of the network."
NO_PASSWORD = "Type the password, or choose a network without a password."
STATES = {"off": "Not set up", "joining": "Connecting", "joined": "Connected", "waiting": "Not connected", "error": "Cannot start"}
PROBLEMS = {
    "password": "The network did not accept the password. Check it, or move the ESP32 closer.",
    "missing": "Network not found. The ESP32 only uses 2.4 GHz.",
    "security": "The security does not match. Use WPA2 or WPA3 with a password, or choose a network without a password.",
    "silent": "The network was found, but it did not answer the ESP32. Move the ESP32, restart the router, or try another network.",
    "lost": "The connection ended.",
}


def read(board: DetectBoard) -> WifiStatus:
    if "wifi" not in board.info():  # Older firmware does not answer the request.
        raise ValueError(NO_WIFI)
    return board.wifi()


def join(board: DetectBoard, name: str, password: str, seconds: float = 20, again: float = 8) -> WifiStatus:
    """Save the network and wait for the first result. The board goes on trying after that.

    A router can refuse the first try even with the right password, because it still remembers the board from before a
    restart. Only a missing network or a wrong security is certain at once. Other problems get `again` seconds more."""
    start = monotonic()
    now, waited = board.join_wifi(name, password), 0
    while waited < seconds and (now.state == "joining" or now.problem in ("password", "lost", "silent") and waited < again):
        sleep(0.3)
        now, waited = board.wifi(), monotonic() - start
    return now


def details(now: WifiStatus) -> list[tuple[str, str]]:
    """Rows of a label and a value. The labels and the states have translations."""
    rows = [("Network", now.name or "—"), ("State", STATES[now.state])]
    if now.state == "joined":
        rows += [("Signal", f"{now.rssi} dBm"), ("Address", now.ip)]
    if now.time:
        rows.append(("Clock", datetime.fromtimestamp(now.time).strftime("%Y-%m-%d %H:%M:%S")))
    if now.losses:
        rows.append(("Lost connections", str(now.losses)))
    return rows
