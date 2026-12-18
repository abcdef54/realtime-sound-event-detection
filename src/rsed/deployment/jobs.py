"""Keep esptool output separate from Textual and hold one serial session per check."""
from contextlib import closing
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from . import flash


def observe(port, expected=None):
    from ..runtime.board import DetectBoard

    # Opening the port can reset a USB board. Compare two readings on one connection.
    with closing(DetectBoard(port, timeout=6)) as board:
        return dict(check_progress(board, board.info(), expected), serial_port=port)


def check_progress(board, first, expected=None):
    if first.get("standalone") != "1":
        raise ValueError("Standalone firmware did not start")
    if first.get("model_ok") != "1":
        raise ValueError("Standalone startup failed · " + first.get("state", "?"))
    if expected is not None:
        flash.require(first["model_sha256"] == expected, "Model checksum mismatch")
    time.sleep(min(12, max(2.1, int(first["hop_us"])/1e6 + 0.3)))
    second = board.info()
    flash.require(second.get("model_ok") == "1" and first["model_sha256"] == second["model_sha256"]
                  and int(second["windows"]) > int(first["windows"])
                  and int(second["uptime_ms"]) > int(first["uptime_ms"]), "No new local inference observed")
    return dict(second, previous_windows=first["windows"])


def execute(action, port, root, folder=None):
    step = 0

    def progress(name):
        nonlocal step
        step += 1
        (root / "step").write_text(f"{step} {name}", encoding="utf-8")

    progress("Identify chip and read protection settings")
    with flash.connection(port) as (esp, board):
        if action == "backup":
            reused = flash.saved_copy(esp, board, progress)
            folder = reused or flash.snapshot(esp, board, progress)
            return dict(folder=str(folder), board=board, port=port, reused=bool(reused))
        folder = Path(folder)
        if action == "restore":
            return flash.restore(esp, board, folder, progress)
        flash.require(action == "deploy", "Unknown operation")
        block = (root / "block").read_bytes()
        result = flash.deploy(esp, board, folder, block, progress)
    progress("Confirm independent inference")
    time.sleep(1.5)
    from .image import HEADER
    result["info"] = observe(port, HEADER.unpack_from(block)[-1].hex())
    flash.require(result["info"].get("usb_invoke") == "1" and
                  result["info"].get("block_sha256") == flash.digest(block), "Firmware verification failed")
    return result


def run(action, port, watch, *, folder=None, block=None):
    from ..tui.connection import _USB_LOCK, resolve_port

    with _USB_LOCK, TemporaryDirectory(prefix="rsed-flash-") as tmp:
        root = Path(tmp)
        port = resolve_port(port)
        if block is not None:
            flash.save(root / "block", block)
        watch(root / "step")
        try:
            proc = subprocess.run([sys.executable, "-m", __name__, action, port, tmp, str(folder or "")],
                                  stdin=subprocess.DEVNULL, capture_output=True)
        finally:
            watch(None)
        if proc.returncode:
            lines = proc.stderr.decode(errors="replace").strip().splitlines()
            raise RuntimeError(lines[-1] if lines else f"esptool · exit {proc.returncode}")
        return json.loads((root / "result").read_text(encoding="utf-8"))


if __name__ == "__main__":
    _, job, serial_port, temp, source = sys.argv
    directory = Path(temp)
    try:
        reply = execute(job, serial_port, directory, source)
        flash.save(directory / "result", json.dumps(reply).encode())
    except Exception as exc:
        raise SystemExit(" ".join(str(exc).split()) or type(exc).__name__)
