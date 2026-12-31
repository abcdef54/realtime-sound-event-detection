"""Use an ESP32 from Python. The desktop app and `rsed board` take the same steps.

    from rsed import board

    board.install("strix_4.0")             # saves the current firmware first
    with board.connect() as esp32:
        print(esp32.info()["detector"])
        windows = esp32.stream(pcm)        # int16, 32 kHz, mono

`port` is "auto", a name such as COM8 or /dev/ttyACM0, or an ID from `rsed board list`. Leave the `with` block before a
firmware call, because one program at a time can use the port.
"""
from __future__ import annotations

import signal
from contextlib import contextmanager
from pathlib import Path
from threading import Event, Thread, current_thread, main_thread
from typing import Callable, Iterator

from .runtime.board import BoardEvent, BoardWindow, DetectBoard, LiveReply, MicSettings, MqttStatus, WifiStatus

__all__ = ["BoardEvent", "BoardWindow", "Cancelled", "DetectBoard", "LiveReply", "MicSettings", "MqttStatus", "WifiStatus",
           "backup", "backups", "connect", "erase", "info", "install", "read_alerts", "restore"]


class Cancelled(RuntimeError):
    """`confirm` said no. Nothing was written."""


@contextmanager
def connect(port: str = "auto", *, timeout: float = 10) -> Iterator[DetectBoard]:
    """Open the board that runs a detector of RSED. This does not restart it."""
    from .tui.connection import connected
    _free()
    with connected(port, timeout=timeout) as (_, device):
        yield device


def info(port: str = "auto") -> dict:
    """What the board runs: the detector, its sounds and profiles, the microphone and the memory."""
    from .tui.connection import probe
    _free()
    return probe(port)


def backups() -> list:
    """The firmware copies on this computer, newest first."""
    from .deployment import archive
    return archive.saved()


def backup(port: str = "auto", *, progress: Callable[[str], None] | None = None) -> Path | None:
    """Copy the whole flash to this computer. Returns None for a blank board."""
    _prepare(port, progress)
    folder = _job("backup", port, progress)["folder"]
    return Path(folder) if folder else None


def install(model: str, port: str = "auto", *, audio: str | Path | None = None, backup: bool = True,
            confirm: Callable[[dict], bool] | None = None, progress: Callable[[str], None] | None = None) -> dict:
    """Put a built-in detector on an ESP32-S3 or a dual-core ESP32, or an INT8 package on a supported ESP32.

    An INT8 package repeats `audio` from the flash when no computer is connected. Without `audio` it uses a demo tone.
    A `progress` object with a method `percent` also gets how much of the flash is read.
    `backup=False` skips the copy of firmware that this computer does not have yet.
    `confirm` gets the checked board before the write. Returns the same facts as `info`."""
    from .detector import bundle_names
    if model in bundle_names():
        if audio:
            raise ValueError("A built-in detector does not store audio.")
        wanted, action = dict(model=model), "install"
    else:
        from .deployment.image import pack
        from .packages import discover
        package = discover()[0].get(model)
        if package is None:
            raise ValueError(f"Unknown detector {model!r}. Run 'rsed detectors' to list them.")
        wanted, action = dict(block=pack(package, Path(audio) if audio else None)), "deploy"
    return _write(action, port, backup, confirm, progress, wanted)["info"]


def restore(folder: str | Path, port: str = "auto", *, everything: bool = False, backup: bool = True,
            confirm: Callable[[dict], bool] | None = None, progress: Callable[[str], None] | None = None) -> None:
    """Return the app of a saved copy to the board that it came from.

    When the boot area or the saved settings changed as well, nothing is written until `everything` is True."""
    folder = Path(folder).expanduser().resolve()
    if not (folder / "board.json").is_file():
        raise ValueError(f"No firmware backup in {folder}")
    _write("restore-all" if everything else "restore", port, backup, confirm, progress, {}, folder)


def erase(port: str = "auto", *, backup: bool = True, confirm: Callable[[dict], bool] | None = None,
          progress: Callable[[str], None] | None = None) -> None:
    """Clear the whole flash, the boot area and the saved settings included."""
    _write("erase", port, backup, confirm, progress, {})


def read_alerts(port: str = "auto", log: Path | None = None) -> int:
    """Move the alerts that the board heard on its own into the alert log of the active workspace."""
    from .reallife.board_mic import collect_alerts
    with connect(port) as device:
        return collect_alerts(device, log or _log())


def _log() -> Path:
    from .recordings import RecordingStore
    return RecordingStore.named().alert_log


def _free() -> None:
    from .tui.connection import _USB_LOCK
    if _USB_LOCK.locked():
        raise RuntimeError("This program already uses the port. Leave the 'with board.connect()' block first.")


def _prepare(port, progress) -> None:
    """A firmware job can clear the alerts that the board keeps."""
    from importlib.util import find_spec
    from .reallife.board_mic import keep_alerts
    if not find_spec("esptool"):
        raise RuntimeError("esptool is missing. Install the desktop extra.")
    _free()
    if (count := keep_alerts(port, _log())) and progress:
        progress(f"Saved {count} alert{'' if count == 1 else 's'} of the ESP32 to the alert log")


def _write(action, port, keep, confirm, progress, wanted, folder=None) -> dict:
    _prepare(port, progress)
    state = _job("check", port, progress, **wanted)
    blank, saved, port = state["blank"], state["folder"], state["port"]
    if action == "erase" and blank:
        return {}
    if confirm and not confirm(dict(state, will_back_up=keep and not blank and not saved)):
        raise Cancelled("Nothing was written.")
    if not blank and not saved and keep:
        saved = _job("backup", port, progress)["folder"]
    if folder:
        # Restore compares the flash outside the app with the copy itself. A blank board has nothing to keep.
        source = dict(folder=folder)
        action = "restore-all" if blank else action
    else:
        source = dict(folder=saved) if saved or blank else dict(unsaved=state["board"])
    with _uninterrupted():
        return _job(action, port, progress, **wanted, **source)


@contextmanager
def _uninterrupted():
    """Ctrl+C during a write would leave a board that cannot start."""
    if current_thread() is not main_thread():
        yield
        return
    previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)


def _job(action, port, progress, **options) -> dict:
    """Run one job and report each of its steps once."""
    from .deployment import jobs
    done, threads = Event(), []

    def follow(path):
        last, percent, report = "", None, getattr(progress, "percent", None)
        while not done.wait(0.1):
            try:
                step = path.read_text(encoding="utf-8").partition(" ")[2]
            except OSError:
                continue
            if step and step != last:
                last = step
                progress(step)
            if report:
                try:
                    done_now = path.with_name("percent").read_text(encoding="utf-8")
                except OSError:
                    continue
                if done_now and done_now != percent:
                    percent = done_now
                    report(int(done_now))

    def watch(path):
        if path is None:
            done.set()
            for thread in threads:
                thread.join()
        elif progress:
            threads.append(Thread(target=follow, args=(path,), daemon=True))
            threads[-1].start()

    return jobs.run(action, port, watch, **options)
