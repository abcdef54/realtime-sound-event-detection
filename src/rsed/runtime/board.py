"""The ESP32-S3 running the detect firmware (rsed_c/firmware, RSED_APP=detect), over its USB serial port.

Needs pyserial (`pip install -e '.[board]'`). Protocol: see
rsed_c/firmware/main/detect.cc. The board keeps the last 2 s of audio; every full 1 s chunk (once 2 s are buffered)
gives one window, a shorter final chunk ends the clip with one window on its last 2 s.
"""
from __future__ import annotations

import struct
import sys
import time
from dataclasses import dataclass

import numpy as np

DEFAULT_PORT = "COM3" if sys.platform == "win32" else "/dev/ttyACM0"
CMD_INFO, CMD_RESET, CMD_AUDIO, CMD_MEL, CMD_MODEL = 1, 4, 5, 6, 7


@dataclass
class BoardWindow:
    mel_us: int
    invoke_us: int
    detector_us: int
    onset: np.ndarray  # (S,) per site
    fired: np.ndarray  # (S, H)
    primary: np.ndarray  # (S, H)
    score: np.ndarray  # (S, H) float32
    features: np.ndarray  # (D,) int8: main outputs then extra outputs


class DetectBoard:
    def __init__(self, port: str = DEFAULT_PORT, timeout: float = 10.0):
        import serial
        self.s = serial.Serial()
        self.s.port, self.s.baudrate, self.s.timeout = port, 115200, timeout
        self.s.write_timeout = timeout
        self.s.dtr = self.s.rts = False  # do not reset the board on open
        self.s.open()
        time.sleep(1.0)
        self.s.reset_input_buffer()

    def close(self) -> None:
        self.s.close()

    def _request(self, cmd: int, n: int = 0, payload: bytes = b"") -> None:
        try:
            self.s.write(b"RSRQ" + struct.pack("<III", cmd, n, 0) + payload)
        except OSError as exc:
            from serial import SerialTimeoutException
            if not isinstance(exc, SerialTimeoutException):
                raise
            # A blank chip never reads its input. Closing the port would wait for the unsent bytes.
            self.s.reset_output_buffer()
            raise TimeoutError("the board does not accept requests") from exc

    def _expect(self, magic: bytes) -> None:
        # Other firmware can print without a pause, so silence alone cannot end the wait.
        got, end = b"", time.monotonic() + self.s.timeout
        while not got.endswith(magic):
            c = self.s.read(1)
            if not c or time.monotonic() > end:
                raise TimeoutError(f"no {magic!r} from the board")
            got = (got + c)[-8:]

    def _read(self, n: int) -> bytes:
        b = self.s.read(n)
        if len(b) != n:
            raise TimeoutError(f"short read {len(b)}/{n}")
        return b

    def _u32(self) -> int:
        return struct.unpack("<I", self._read(4))[0]

    def info(self) -> dict:
        """The firmware's INFO text as a dict (hazards and sites as lists in index order)."""
        self._request(CMD_INFO)
        self._expect(b"RSIF")
        text = self._read(self._u32()).decode()
        out: dict = {"hazards": [], "sites": []}
        for line in text.splitlines():
            key, _, value = line.partition(" ")
            if key in ("hazard", "site"):
                out[key + "s"].append(value.split(" ", 1)[1])
            else:
                out[key] = value
        return out

    def reset(self) -> None:
        self._request(CMD_RESET)
        self._expect(b"RSOK")

    def audio(self, pcm: np.ndarray) -> BoardWindow | None:
        """Sends one chunk (at most 1 s of int16 audio); returns the window it completed, if any."""
        self._request(CMD_AUDIO, len(pcm), np.asarray(pcm, "<i2").tobytes())
        self._expect(b"RSDT")
        if not self._u32():
            return None
        mel_us, invoke_us, detector_us, n_sites = (self._u32() for _ in range(4))
        onset, fired, primary, score = [], [], [], []
        for _ in range(n_sites):
            o, f, p, h = (self._u32() for _ in range(4))
            onset.append(bool(o))
            fired.append([(f >> i) & 1 for i in range(h)])
            primary.append([(p >> i) & 1 for i in range(h)])
            score.append(np.frombuffer(self._read(4 * h), "<f4"))
        feats = np.frombuffer(self._read(self._u32()), np.int8).copy()
        return BoardWindow(mel_us, invoke_us, detector_us, np.array(onset), np.array(fired, bool),
                           np.array(primary, bool), np.stack(score), feats)

    def mel_input(self, window: np.ndarray) -> np.ndarray:
        """The board's int8 model input (quantised C mel) of one 2 s window of int16 audio."""
        w = np.asarray(window, "<i2")
        self._request(CMD_MEL, len(w), w.tobytes())
        self._expect(b"RSIN")
        return np.frombuffer(self._read(self._u32()), np.int8).copy()

    def model(self, x: np.ndarray) -> np.ndarray:
        """The feature model alone on an int8 input; raw int8 features (main then extra)."""
        x = np.ascontiguousarray(x, np.int8).ravel()
        self._request(CMD_MODEL, len(x), x.tobytes())
        self._expect(b"RSMO")
        return np.frombuffer(self._read(self._u32()), np.int8).copy()

    def stream(self, pcm: np.ndarray, hop: int = 32000, *, progress=None) -> list[BoardWindow]:
        """A whole recording as one stream: reset, then 1 s chunks (the last one may be shorter)."""
        self.reset()
        out = []
        for a in range(0, len(pcm), hop):
            w = self.audio(pcm[a:a + hop])
            if w is not None:
                out.append(w)
            if progress is not None:
                progress(min(a + hop, len(pcm)), len(pcm))
        return out
