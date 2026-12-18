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
from pathlib import Path
from threading import Lock

from ..runtime.board import DetectBoard

AUTO = "auto"
USB_ID = (0x303A, 0x1001)
_USB_LOCK = Lock()
NO_BOARD = "Waiting for an ESP32. For a USB adapter, press O to select its port."
MULTIPLE = "Multiple ESP32 boards found. Press O to select a port."
NO_USBIPD = "WSL needs usbipd-win to attach USB devices. Install it on Windows or select a port with O."
CHECK_USBIPD = "Cannot read USB devices. Check usbipd list in PowerShell."
WRONG_FIRMWARE = ("No RSED reply. Close other serial monitors. To install RSED on an ESP32-S3 N16R8, "
                  "choose strix_4.0 on page 2 and press F.")


class ConnectionIssue(RuntimeError):
    """An actionable connection status, suitable for the device panel."""


def candidates() -> list[str]:
    # Generic USB-to-UART chips can belong to unrelated devices. Never send
    # a firmware request to those unless the user explicitly selects the port.
    from serial.tools.list_ports import comports
    return sorted({p.device for p in comports() if (p.vid, p.pid) == USB_ID})


def board_mac(port: str) -> str | None:
    """Read the chip's MAC from its native USB descriptor, without opening the port or restarting the board."""
    try:
        from serial.tools.list_ports import comports
    except ImportError:
        return None
    found = [p for p in comports() if (p.vid, p.pid) == USB_ID and port in (AUTO, p.device)]
    mac = (found[0].serial_number or "").lower() if len(found) == 1 else ""
    return mac if re.fullmatch(r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", mac) else None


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


def attach_shared_board():
    """Only attach an unambiguous, already shared board. Never elevate or bind."""
    try:
        devices = json.loads(_usbipd("state"))["Devices"]
        matches = [d for d in devices if d.get("BusId") and
                   re.match(r"USB\\VID_303A&PID_1001(?:\\|&)", d.get("InstanceId") or "", re.I)]
    except (ValueError, TypeError, AttributeError, KeyError) as exc:
        raise ConnectionIssue(CHECK_USBIPD) from exc
    if not matches:
        raise ConnectionIssue(NO_BOARD)
    if len(matches) > 1:
        raise ConnectionIssue("Multiple ESP32 boards on Windows. Attach the intended board to WSL with usbipd.")
    device = matches[0]
    bus = device["BusId"]
    if not isinstance(bus, str) or not re.fullmatch(r"\d+-\d+(?:\.\d+)*", bus):
        raise ConnectionIssue(CHECK_USBIPD)
    if device.get("ClientIPAddress"):
        raise ConnectionIssue("ESP32 already attached but no serial port is visible. Check usbipd list.")
    if not device.get("PersistedGuid"):
        raise ConnectionIssue(f"Share the ESP32 once in administrator PowerShell. Run usbipd bind --busid {bus}")
    _usbipd("attach", "--wsl", "--busid", bus)


def resolve_port(port: str) -> str:
    if port != AUTO:
        return port
    found = candidates()
    if not found and sys.platform == "linux" and os.environ.get("WSL_DISTRO_NAME"):
        attach_shared_board()
        # USB enumeration and udev permissions can lag behind usbipd.
        for _ in range(20):
            time.sleep(0.15)
            found = candidates()
            if found:
                break
    if len(found) > 1:
        raise ConnectionIssue(MULTIPLE)
    if not found:
        raise ConnectionIssue(NO_BOARD)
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
        except OSError as exc:
            if port != AUTO:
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
