"""Local microphone inputs. FFmpeg handles device rates and downmixes to detector PCM."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from contextlib import suppress
from dataclasses import dataclass
from queue import Empty, Full, Queue
from tempfile import TemporaryFile
from threading import Event, Thread
from time import monotonic
from typing import Iterator

import numpy as np

from .. import ffmpeg
from ..recordings import SR
from .video import FFmpeg


@dataclass(frozen=True)
class Microphone:
    name: str
    exe: str
    args: tuple[str, ...]


def microphones() -> list[Microphone]:
    """Enumerate inputs without opening a recording stream."""
    # Under WSL the Windows devices may be the only ones available.
    windows = shutil.which("ffmpeg.exe") if os.environ.get("WSL_DISTRO_NAME") else None
    exe = FFmpeg(os.environ.get("RSED_FFMPEG") or windows).exe
    if sys.platform == "win32" or exe.lower().endswith(".exe"):
        # DirectShow prints its list to stderr and then exits with an error for the dummy input.
        result = subprocess.run([exe, "-hide_banner", "-list_devices", "true", "-f", "dshow", "-i", "dummy"],
                                capture_output=True, timeout=20)
        names = re.findall(r'"(.+?)" \(audio\)', result.stderr.decode(errors="replace"))
        if not names:
            raise RuntimeError("No Windows microphone found. Check your input device and microphone permissions.")
        return [Microphone(name, exe, ("-f", "dshow", "-audio_buffer_size", "100", "-i", f"audio={name}"))
                for name in names]
    if sys.platform == "darwin":
        inputs = [Microphone("System microphone", exe, ("-f", "avfoundation", "-i", ":default"))]
        # AVFoundation also prints its list to stderr, cameras first.
        result = subprocess.run([exe, "-hide_banner", "-f", "avfoundation", "-list_devices", "true", "-i", ""],
                                capture_output=True, timeout=20)
        audio = result.stderr.decode(errors="replace").partition("AVFoundation audio devices:")[2]
        return inputs + [Microphone(name.strip(), exe, ("-f", "avfoundation", "-i", f":{index}"))
                         for index, name in re.findall(r"\] \[(\d+)\] (.+)", audio)]

    inputs = [Microphone("Default microphone · PulseAudio / PipeWire", exe, ("-f", "pulse", "-i", "default"))]
    if pactl := shutil.which("pactl"):
        sources = subprocess.run([pactl, "list", "short", "sources"], capture_output=True, timeout=5)
        for line in sources.stdout.decode(errors="replace").splitlines():
            fields = line.split()
            if len(fields) >= 2 and not fields[1].endswith(".monitor"):
                inputs.append(Microphone(fields[1], exe, ("-f", "pulse", "-i", fields[1])))
    if exe != ffmpeg.installed_path("ffmpeg"):  # The build that RSED installs has no ALSA input.
        inputs.append(Microphone("Default microphone · ALSA", exe, ("-f", "alsa", "-i", "default")))
    return inputs


class InputStopped(RuntimeError):
    """A device failed after capture started. Previously received samples are still usable."""


def blocks(mic: Microphone, stop: Event) -> Iterator[np.ndarray]:
    """Drain the pipe independently of inference. Never silently skip audio on overload."""
    args = [mic.exe, "-hide_banner", "-loglevel", "error", "-probesize", "32", *mic.args,
            "-ac", "1", "-ar", str(SR), "-f", "s16le", "-flush_packets", "1", "pipe:1"]
    queue: Queue[bytes] = Queue(maxsize=30)
    overrun = Event()

    def read():
        try:
            while not stop.is_set():
                data = process.stdout.read(2 * SR // 10)
                queue.put_nowait(data)
                if not data:
                    break
        except Full:
            overrun.set()

    with TemporaryFile() as errors, subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                    stderr=errors) as process:
        reader = Thread(target=read, daemon=True)
        reader.start()
        deadline = monotonic() + 15
        try:
            while not stop.is_set():
                if overrun.is_set():
                    raise InputStopped("Detection fell behind the microphone. Close other busy apps and retry.")
                try:
                    data = queue.get(timeout=0.1)
                except Empty:
                    if monotonic() > deadline:
                        raise InputStopped("No audio received. Check your microphone and input permissions.")
                    continue
                if not data:
                    if stop.wait(0.2):  # Ctrl+C in a terminal also reaches FFmpeg.
                        return
                    errors.seek(0)
                    detail = errors.read(500).decode(errors="replace").strip().splitlines()
                    raise InputStopped("Microphone stopped. " + (detail[0] if detail else "Check the input device."))
                deadline = monotonic() + 5
                yield np.frombuffer(data, dtype="<i2")
        finally:
            if process.poll() is None:
                try:
                    process.stdin.write(b"q\n")
                    process.stdin.flush()
                    process.wait(timeout=0.5)
                except (OSError, subprocess.TimeoutExpired):
                    process.kill()
                    process.wait()
            # On Windows a closed child pipe can raise EINVAL on the final
            # flush. Preserve the original disconnect reason for the user.
            with suppress(OSError):
                process.stdin.close()
            reader.join()
