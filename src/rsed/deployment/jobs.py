"""Keep esptool output separate from Textual and hold one serial session per check."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from . import flash
from .image import assemble, detector_chunks, detector_manifest, DETECTOR
from .layout import kept_settings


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


def started(port, bundle):
    from ..runtime.board import DetectBoard
    with closing(DetectBoard(port, timeout=6)) as board:
        info = board.info()
    flash.require(info.get("bundle_sha256") == bundle and info.get("model_ok") == "1", "Firmware verification failed")
    return dict(info, serial_port=port)


def check(esp, board, port, progress):
    """Tell whether the flash is blank or already has a backup. Neither needs a full read."""
    progress("Compare with saved backups")
    current = flash.checksums(esp, flash.Live(esp, board["size"]))
    nothing = hashlib.md5(flash.blank(board["size"]), usedforsecurity=False).hexdigest()
    blank = current == {(0, board["size"]): nothing}
    folder = None if blank else flash.saved_copy(board, current)
    return dict(board=board, port=port, blank=blank, folder=str(folder or ""))


def back_up(esp, board, port, progress):
    result = check(esp, board, port, progress)
    if result["blank"]:
        return result
    return dict(result, reused=bool(result["folder"]),
                folder=result["folder"] or str(flash.snapshot(esp, board, progress)))


def count_reads(esp, size, path):
    """Publish how much of the flash is read. It is the only step of more than a minute."""
    read, last = esp.read_flash, -1

    def report(done, _, offset):
        nonlocal last
        if (percent := 100 * (offset + done) // size) > last:  # A part that is read again does not count back.
            last = percent
            path.write_text(str(percent), encoding="utf-8")

    esp.read_flash = lambda offset, length, progress_fn=None: read(
        offset, length, report if length > flash.BLOCK else progress_fn)  # Not the partition table.


def execute(action, port, root, folder=None):
    step = 0

    def progress(name):
        nonlocal step
        step += 1
        (root / "step").write_text(f"{step} {name}", encoding="utf-8")

    progress("Identify chip and read protection settings")
    with flash.connection(port) as (esp, board):
        name = (root / "model").read_text(encoding="utf-8") if (root / "model").exists() else None
        block = (root / "block").read_bytes() if (root / "block").exists() else None
        unsaved = json.loads((root / "unsaved").read_text(encoding="utf-8")) if (root / "unsaved").exists() else None
        if action == "backup":
            count_reads(esp, board["size"], root / "percent")
            return back_up(esp, board, port, progress)
        if action == "check":
            # Refuse an unsuitable board before any question or long read.
            live = flash.Live(esp, board["size"])
            boot = bool(name) and len(detector_chunks(board, live, name)) > 1
            if block:
                assemble(board, live, block)
            keeps = boot and bool(kept_settings(live, (DETECTOR / "partitions.bin").read_bytes()))
            return dict(check(esp, board, port, progress), boot=boot, keeps=keeps)
        folder = Path(folder) if folder else None
        if action in ("restore", "restore-all"):
            return flash.restore(esp, board, folder, progress, everything=action == "restore-all")
        if action == "erase":
            flash.erase(esp, board, folder, progress, unsaved)
            return {}
        if action == "install":
            flash.install(esp, board, folder, name, progress, unsaved)
        else:
            flash.require(action == "deploy", "Unknown operation")
            result = flash.deploy(esp, board, folder, block, progress, unsaved)
    if action == "install":
        progress("Confirm the detector starts")
        time.sleep(1.5)
        return dict(info=started(port, detector_manifest()["apps"][name]["bundle_sha256"]))
    progress("Confirm independent inference")
    time.sleep(1.5)
    from .image import HEADER
    result["info"] = observe(port, HEADER.unpack_from(block)[-1].hex())
    flash.require(result["info"].get("usb_invoke") == "1" and
                  result["info"].get("block_sha256") == flash.digest(block), "Firmware verification failed")
    return result


def run(action, port, watch, *, folder=None, block=None, model=None, unsaved=None):
    from ..tui.connection import _USB_LOCK, resolve_port

    with _USB_LOCK, TemporaryDirectory(prefix="rsed-flash-") as tmp:
        root = Path(tmp)
        port = resolve_port(port)
        if block is not None:
            flash.save(root / "block", block)
        if model:
            flash.save(root / "model", model.encode())
        if unsaved:
            flash.save(root / "unsaved", json.dumps(unsaved).encode())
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
