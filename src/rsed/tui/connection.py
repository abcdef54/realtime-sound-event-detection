"""Discover the native Espressif USB Serial/JTAG endpoint and check RSED firmware."""
from __future__ import annotations

import errno
import json
import os
import re
import shutil
import subprocess
import sys
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from ..runtime.board import DetectBoard, USB_ID

AUTO = "auto"
MAC = re.compile(r"[0-9a-f]{2}(?::[0-9a-f]{2}){5}", re.I)
_USB_LOCK = Lock()
NO_BOARD = "Waiting for an ESP32. For a USB adapter, press O to select its port."
AWAY = "The chosen ESP32 is not connected. Connect it, or press O to choose another one."
MULTIPLE = "Multiple ESP32 boards found. Press O to select a port."
NO_USBIPD = "WSL needs usbipd-win to attach USB devices. Install it on Windows or select a port with O."
CHECK_USBIPD = "Cannot read USB devices. Check usbipd list in PowerShell."
WRONG_FIRMWARE = ("No RSED reply. Close other serial monitors. To install RSED on an ESP32-S3 or ESP32, "
                  "choose strix_4.0 on page 2 and press F.")


class ConnectionIssue(RuntimeError):
    """An actionable connection status, suitable for the device panel."""


@dataclass(frozen=True)
class Board:
    """An ESP32 on its native USB port. Without `port`, Windows holds it and WSL cannot open it yet."""
    mac: str = ""
    port: str = ""
    bus: str = ""
    shared: bool = True

    @property
    def id(self) -> str:
        """What to save as the port. The MAC stays the same when the port changes."""
        return self.mac or self.port


def _mac(text) -> str:
    return text.lower() if MAC.fullmatch(text or "") else ""


def short_id(mac: str) -> str:
    return "…" + mac[-5:].upper()


def automatic(port: str) -> bool:
    """RSED finds the port itself, for the only board or for the board with this MAC."""
    return port == AUTO or bool(_mac(port))


def _here() -> list[Board]:
    # Generic USB-to-UART chips can belong to unrelated devices. Never send
    # a firmware request to those unless the user explicitly selects the port.
    from serial.tools.list_ports import comports
    return sorted({Board(_mac(p.serial_number), p.device) for p in comports() if (p.vid, p.pid) == USB_ID},
                  key=lambda board: board.port)


def candidates(port: str = AUTO) -> list[str]:
    """The open ports of every board, or of the board with this MAC."""
    return [board.port for board in _here() if port == AUTO or board.mac == _mac(port)]


def adapters() -> list[tuple[str, str]]:
    """The ports of USB adapters and their names. The original ESP32 needs one. Only the user can tell what is behind it."""
    from serial.tools.list_ports import comports
    return sorted((p.device, p.product or p.description or "USB") for p in comports()
                  if p.vid is not None and (p.vid, p.pid) != USB_ID)


def boards() -> list[Board]:
    """Every board that this computer sees, without opening one. In WSL also the boards that Windows holds."""
    found = _here()
    if _in_wsl():
        try:
            devices = _windows_boards()
        except ConnectionIssue:  # Without usbipd, WSL only knows its own ports.
            return found
        known = {board.mac for board in found}
        for device in devices:
            mac = _mac(device["InstanceId"].rpartition("\\")[2])
            if mac and mac not in known:
                found.append(Board(mac, bus=device["BusId"], shared=bool(device.get("PersistedGuid"))))
    return found


def board_mac(port: str) -> str | None:
    """Read the chip's MAC from its native USB descriptor, without opening the port or restarting the board."""
    try:
        found = [board for board in _here() if port in (AUTO, board.port) or board.mac == _mac(port) != ""]
    except ImportError:
        return None
    return found[0].mac or None if len(found) == 1 else None


def _usbipd(*args):
    exe = shutil.which("usbipd.exe")
    if not exe:
        fallback = Path("/mnt/c/Program Files/usbipd-win/usbipd.exe")
        if not fallback.is_file():
            raise ConnectionIssue(NO_USBIPD)
        exe = str(fallback)
    try:
        result = subprocess.run([exe, *args], capture_output=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        if args[0] == "attach":
            raise ConnectionIssue("WSL could not attach the ESP32. Close Windows serial apps and press U.") from exc
        raise ConnectionIssue(CHECK_USBIPD) from exc
    return result.stdout


def _in_wsl() -> bool:
    return sys.platform == "linux" and bool(os.environ.get("WSL_DISTRO_NAME"))


def _windows_boards() -> list[dict]:
    try:
        devices = [d for d in json.loads(_usbipd("state"))["Devices"] if d.get("BusId") and
                   re.match(r"USB\\VID_303A&PID_1001(?:\\|&)", d.get("InstanceId") or "", re.I)]
    except (ValueError, TypeError, AttributeError, KeyError) as exc:
        raise ConnectionIssue(CHECK_USBIPD) from exc
    if not all(isinstance(d["BusId"], str) and re.fullmatch(r"\d+-\d+(?:\.\d+)*", d["BusId"]) for d in devices):
        raise ConnectionIssue(CHECK_USBIPD)
    return devices


def attach_shared_board(port: str = AUTO):
    """Only attach the only board, or the board with this MAC. It must be shared. Never elevate or bind."""
    matches = [d for d in _windows_boards() if port == AUTO or _mac(d["InstanceId"].rpartition("\\")[2]) == _mac(port)]
    if not matches:
        raise ConnectionIssue(NO_BOARD if port == AUTO else AWAY)
    if len(matches) > 1:
        raise ConnectionIssue(MULTIPLE)
    device = matches[0]
    bus = device["BusId"]
    if device.get("ClientIPAddress"):
        raise ConnectionIssue("ESP32 already attached but no serial port is visible. Check usbipd list.")
    if not device.get("PersistedGuid"):
        raise ConnectionIssue(f"Share the ESP32 once in administrator PowerShell. Run usbipd bind --busid {bus}")
    _usbipd("attach", "--wsl", "--busid", bus)


def resolve_port(port: str) -> str:
    """The port of a board: "auto" for the only one, the MAC of a chosen one, or a port name, which stays as it is."""
    if not automatic(port):
        return port
    found = candidates(port)
    if not found and _in_wsl():
        attach_shared_board(port)
        # USB enumeration and udev permissions can lag behind usbipd.
        for _ in range(20):
            time.sleep(0.15)
            found = candidates(port)
            if found:
                break
    if len(found) > 1:
        raise ConnectionIssue(MULTIPLE)
    if not found:
        raise ConnectionIssue(NO_BOARD if port == AUTO else AWAY)
    return found[0]


@contextmanager
def connected(port: str, *, timeout=10, current=None):
    """Serialize background discovery with explicit checks and replay."""
    with _USB_LOCK:
        device = resolve_port(port)
        if current == device:
            # A presence check must not reopen a healthy board on every tick.
            yield device, None
            return
        try:
            board = DetectBoard(device, timeout=timeout)
        except TimeoutError as exc:
            raise ConnectionIssue(WRONG_FIRMWARE) from exc
        except OSError as exc:
            if not automatic(port):
                raise
            if exc.errno == errno.EACCES and sys.platform == "linux":
                raise ConnectionIssue("No serial access. Check device permissions and dialout membership.") from exc
            raise ConnectionIssue("Cannot open the ESP32. Check permissions and close other serial apps.") from exc
        with closing(board):
            yield device, board


def probe(port: str, *, current=None) -> dict | None:
    with connected(port, timeout=3, current=current) as (device, board):
        if board is None:
            return None
        try:
            info = board.info()
        except (TimeoutError, ValueError, IndexError) as exc:
            raise ConnectionIssue(WRONG_FIRMWARE) from exc
        if not info.get("detector") or not info.get("sites") or not info.get("hazards"):
            raise ConnectionIssue(WRONG_FIRMWARE)
        if info.get("standalone") == "1":
            from ..deployment.jobs import check_progress
            info = check_progress(board, info)
        if info.get("model_ok") == "0":
            raise ConnectionIssue("RSED firmware responded but failed to load its detector.")
        return dict(info, serial_port=device)


def detector_on(port: str) -> str:
    """What the board on this port runs, for a list. Empty when it is blank, busy or runs other firmware."""
    try:
        info = probe(port)
    except (OSError, RuntimeError, ValueError):
        return ""
    return info.get("model_id") or info["detector"]
