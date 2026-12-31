"""An ESP32-S3 or ESP32 with the detect firmware (rsed_c/firmware, RSED_APP=detect), over its serial port.

Needs pyserial (`pip install -e '.[board]'`). Protocol: see
rsed_c/firmware/main/detect.cc. The board keeps the last 2 s of audio; every full 1 s chunk (once 2 s are buffered)
gives one window, a shorter final chunk ends the clip with one window on its last 2 s.
"""
from __future__ import annotations

import re
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

DEFAULT_PORT = "COM3" if sys.platform == "win32" else "/dev/ttyACM0"
CMD_INFO, CMD_RESET, CMD_AUDIO, CMD_MEL, CMD_MODEL = 1, 4, 5, 6, 7
CMD_CONFIG, CMD_LIVE, CMD_EVENTS, CMD_TEST = 10, 11, 12, 13  # Only firmware with a `mic` line in INFO answers these.
CMD_WIFI = 14  # Only firmware with a `wifi` line in INFO answers this.
CMD_LOG = 15  # Only firmware with an `alert_log` line in INFO answers this. It does not answer CMD_EVENTS.
CMD_MQTT = 16  # Only firmware with an `mqtt` line in INFO answers this.
BLOCK = 320  # samples in one block of the board's microphone
HOP, WINDOW = 100 * BLOCK, 200 * BLOCK  # The board decides once a second, on the last two seconds.
# The free pins of an ESP32-S3 with octal PSRAM, for firmware that does not list its pins in INFO.
PINS = "1-18 21 38-42 47-48"
USB_ID = (0x303A, 0x1001)  # the USB port in the chip
RATES = (921600, 115200)  # over a USB adapter: the detect firmware, and the firmware for INT8 packages


def _listed(pin: int, pins: str) -> bool:
    """Whether a list such as "1-18 21" contains this pin"""
    ranges = (part.partition("-") for part in pins.split())
    return any(int(first) <= pin <= int(last or first) for first, _, last in ranges)


def _adapter(port: str) -> bool:
    """Whether a USB adapter provides this port. It does not reach the USB port in the chip."""
    try:
        from serial.tools.list_ports import comports
        found = [(p.vid, p.pid) for p in comports(include_links=True) if p.device == port]
    except (ImportError, OSError):
        return False
    return bool(found) and found[0][0] is not None and found[0] != USB_ID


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


@dataclass(frozen=True)
class MicSettings:
    """The microphone and the alert pin of the board, as the firmware stores them (MicConfig in mic_input.h)."""
    source: str = "none"  # none, i2s or pdm
    right: bool = False
    clk: int = -1
    ws: int = -1
    din: int = -1
    gain_db: int = 0
    site: int = 0
    alert_pin: int = -1
    alert_low: bool = False
    hold_s: int = 5
    muted: int = 0

    LAYOUT = struct.Struct("<BBbbbBBbBBH4x")
    SOURCES = ("none", "i2s", "pdm")

    def pack(self) -> bytes:
        return self.LAYOUT.pack(self.SOURCES.index(self.source), self.right, self.clk, self.ws, self.din, self.gain_db,
                                self.site, self.alert_pin, self.alert_low, self.hold_s, self.muted)

    @classmethod
    def unpack(cls, data: bytes) -> MicSettings:
        source, right, clk, ws, din, gain, site, pin, low, hold, muted = cls.LAYOUT.unpack(data)
        return cls(cls.SOURCES[source], bool(right), clk, ws, din, gain, site, pin, bool(low), hold, muted)

    def problem(self, info: dict | None = None) -> str:
        """Why the board would refuse these pins. `info` is what the board reports."""
        pins = (info or {}).get("pins", PINS)
        inputs = " ".join([pins, *filter(None, [(info or {}).get("input_pins")])])
        outputs = [] if self.source == "none" else [self.clk] + ([self.ws] if self.source == "i2s" else [])
        outputs += [self.alert_pin] if self.alert_pin != -1 else []
        data = [] if self.source == "none" else [self.din]
        for used, free in ((outputs, pins), (data, inputs)):
            if any(not _listed(pin, free) for pin in used):
                return f"Use GPIO {free.replace(' ', ', ')}."
        used = outputs + data
        return "Use a different GPIO for each signal." if len(set(used)) < len(used) else ""


@dataclass(frozen=True)
class WifiStatus:
    """The network of the board (WifiStatus in wifi.h). The board never sends its password."""
    state: str     # off, joining, joined, waiting or error
    problem: str   # why the last connection ended: "", password, missing, silent, security or lost
    name: str
    open: bool     # the network has no password
    rssi: int      # dBm, 0 without a connection
    ip: str
    losses: int    # connections that ended since power-on
    time: int      # seconds since 1970 (UTC), 0 until the board knows the time

    LAYOUT = struct.Struct("<BBbB4sII36s")
    STATES = ("off", "joining", "joined", "waiting", "error")

    @classmethod
    def unpack(cls, data: bytes) -> WifiStatus:
        state, reason, rssi, is_open, ip, losses, seconds, name = cls.LAYOUT.unpack(data)
        # The numbers are wifi_err_reason_t of ESP-IDF.
        problem = ("" if not reason else "password" if reason in (15, 202, 204) else
                   "missing" if reason in (201, 212) else "security" if reason in (210, 211) else
                   "silent" if reason in (2, 4) else "lost")
        return cls(cls.STATES[state], problem, name.partition(b"\0")[0].decode("utf-8", "replace"), bool(is_open), rssi,
                   ".".join(map(str, ip)) if any(ip) else "", losses, seconds)


def wifi_settings(name: str, password: str) -> bytes:
    """What the board saves for a network. An empty name forgets the network."""
    ssid, secret = name.encode(), password.encode()
    if len(ssid) > 32 or b"\0" in ssid + secret:
        raise ValueError("A Wi-Fi name has at most 32 bytes.")
    if secret and not 8 <= len(secret) <= 63:
        raise ValueError("A Wi-Fi password has 8 to 63 characters.")
    return struct.pack("<33s64s3x", ssid, secret)


@dataclass(frozen=True)
class MqttStatus:
    """The server that gets the alerts of the board (MqttStatus in mqtt.h). The board never sends its password."""
    state: str     # off, waiting, connecting, connected, retrying or error
    problem: str   # why the last connection failed or ended: "", address, certificate, login or lost
    host: str
    port: int
    user: str
    own_ca: bool   # the board checks the server with a certificate that the user gave
    device: str    # the code of the board in the topics, "" before the first server
    unsent: int    # alerts that the server does not have
    lost: int      # unsent alerts that new ones replaced since power-on
    test: str = ""  # the last test message since power-on: "", waiting, confirmed or failed

    LAYOUT = struct.Struct("<BBBBIIII128s64s")
    STATES = ("off", "waiting", "connecting", "connected", "retrying", "error")
    PROBLEMS = ("", "address", "certificate", "login", "lost")
    TESTS = ("", "waiting", "confirmed", "failed")

    @classmethod
    def unpack(cls, data: bytes) -> MqttStatus:
        state, problem, own_ca, test, port, device, unsent, lost, host, user = cls.LAYOUT.unpack(data)
        host, user = (text.partition(b"\0")[0].decode("utf-8", "replace") for text in (host, user))
        return cls(cls.STATES[state], cls.PROBLEMS[problem], host, port, user, bool(own_ca), f"{device:08x}" if device else "",
                   unsent, lost, cls.TESTS[test])


def read_ca(path: str | Path) -> bytes:
    """The one certificate in a PEM or DER file, as DER."""
    import ssl
    try:
        data = Path(path).expanduser().read_bytes()
    except OSError as exc:
        raise ValueError("RSED cannot read the certificate file.") from exc
    found = re.findall(rb"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", data, re.DOTALL)
    if len(found) > 1:
        raise ValueError("The certificate file must contain exactly one certificate.")
    try:
        der = ssl.PEM_cert_to_DER_cert(found[0].decode("ascii")) if found else data
        ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cadata=der)
    except (ValueError, ssl.SSLError) as exc:
        raise ValueError("This file is not a PEM or DER certificate.") from exc
    if len(der) > 2048:
        raise ValueError("The certificate is too large for the ESP32. It can have 2048 bytes.")
    return der


def mqtt_settings(host: str, port: int = 8883, user: str = "", password: str = "", ca: str | Path | None = None) -> bytes:
    """What the board saves for a server. An empty host forgets the server."""
    if host and not re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9.-]{0,126})", host):
        raise ValueError("Type only the name or the IPv4 address of the server, such as mqtt.example.com.")
    if not 1 <= port <= 65535:
        raise ValueError("A port is a number from 1 to 65535.")
    name, secret = user.encode(), password.encode()
    if len(name) > 63 or len(secret) > 127 or b"\0" in name + secret:
        raise ValueError("A user name has at most 63 bytes and a password at most 127 bytes.")
    if secret and not name:
        raise ValueError("A password needs a user name.")
    der = read_ca(ca) if ca else b""
    return struct.pack("<128s64s128sHH2048s", host.encode(), name, secret, port, len(der), der)


@dataclass
class LiveReply:
    state: int   # 0 no microphone, 1 listening, 2 refused by the driver
    stream: int  # changes when the board starts a new stream
    window: int  # number of the first window
    windows: list[BoardWindow]
    block: int   # number of the first block of `pcm`
    pcm: np.ndarray


@dataclass(frozen=True)
class BoardEvent:
    seconds: int  # since power-on
    site: int
    sounds: int   # one bit for each sound that started
    loud: int     # the sounds that were not silenced
    time: int = 0  # since 1970, 0: the board did not know it
    boot: int = 0  # a random number for each power-on, only from the log in flash


class DetectBoard:
    _piece = None  # samples in one AUDIO request. 0: a full second. None: ask the board
    _recent, _aligned = np.empty(0, "<i2"), True  # for a board that takes pieces: the last two seconds of the stream

    def __init__(self, port: str = DEFAULT_PORT, timeout: float = 10.0):
        import serial
        self.s = serial.Serial()
        self.s.port, self.s.baudrate, self.s.timeout = port, 115200, timeout
        self.s.write_timeout = timeout
        self._open()

    def _open(self) -> None:
        # The system raises both lines. RTS without DTR restarts the chip, so RTS must fall first.
        self.s.dtr, self.s.rts = True, False
        self.s.open()
        self.s.dtr = False
        time.sleep(1.0)
        self.s.reset_input_buffer()
        if _adapter(self.s.port):
            self._find_rate()

    def _find_rate(self) -> None:
        """Ask at each speed until the board answers. Some adapters restart the chip when their port opens."""
        timeout, self.s.timeout = self.s.timeout, 1.0
        end = time.monotonic() + 8
        try:
            while time.monotonic() < end:
                for rate in RATES:
                    self.s.baudrate = rate
                    self.s.reset_input_buffer()
                    try:
                        self.info()
                        return
                    except (TimeoutError, ValueError):
                        continue
        finally:
            self.s.timeout = timeout
        self.s.close()
        raise TimeoutError("no reply from the board")

    def reopen(self, port: str) -> None:
        """Connect again after the cable or the power came back. The port can have another name."""
        self.s.close()
        self.s.port = port
        self._piece = None
        self._open()

    def close(self) -> None:
        self.s.close()

    def _request(self, cmd: int, n: int = 0, payload: bytes = b"", flags: int = 0) -> None:
        try:
            self.s.write(b"RSRQ" + struct.pack("<III", cmd, n, flags) + payload)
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
        self._piece = int(out.get("audio_piece", 0))
        return out

    def _small(self) -> int:
        """The board takes audio in pieces of this many samples. 0: firmware up to 0.26.0, which takes a second at once."""
        if self._piece is None:
            self.info()
        return self._piece

    def reset(self) -> None:
        self._recent, self._aligned = self._recent[:0], True
        self._request(CMD_RESET)
        self._expect(b"RSOK")

    def audio(self, pcm: np.ndarray) -> BoardWindow | None:
        """Sends one chunk (at most 1 s of int16 audio); returns the window it completed, if any."""
        if self._small():
            return self._audio_in_pieces(np.asarray(pcm, "<i2"))
        self._request(CMD_AUDIO, len(pcm), np.asarray(pcm, "<i2").tobytes())
        self._expect(b"RSDT")
        return self._window() if self._u32() else None

    def _audio_in_pieces(self, pcm: np.ndarray) -> BoardWindow | None:
        self._recent = np.concatenate([self._recent, pcm])[-WINDOW:]
        again = not self._aligned or len(pcm) != HOP
        if again:  # The network of the board runs on whole seconds. Another window needs all of its audio again.
            self._aligned = False
            if len(self._recent) < WINDOW:
                return None
            pcm, self._aligned = self._recent, True
        window = None
        for at in range(0, len(pcm), self._piece):
            piece = pcm[at:at + self._piece]
            self._request(CMD_AUDIO, len(piece), piece.tobytes(), int(again and at == 0))
            self._expect(b"RSDT")
            window = self._window() if self._u32() else None
        return window

    def _window(self) -> BoardWindow:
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
        if self._small():  # Each frame needs 40 ms around its place. The first two and the last contain reflected audio.
            clips = [(w[:3 * BLOCK], 0), (w[:3 * BLOCK], 1), *((w[(t - 2) * BLOCK:(t + 2) * BLOCK], 2) for t in range(2, 199)),
                     (w[-3 * BLOCK:], 2)]
            frames = []
            for clip, t in clips:
                self._request(CMD_MEL, len(clip), clip.tobytes(), t)
                self._expect(b"RSIN")
                frames.append(np.frombuffer(self._read(self._u32()), np.int8))
            return np.stack(frames, axis=1).ravel()
        self._request(CMD_MEL, len(w), w.tobytes())
        self._expect(b"RSIN")
        return np.frombuffer(self._read(self._u32()), np.int8).copy()

    def model(self, x: np.ndarray) -> np.ndarray:
        """The feature model alone on an int8 input; raw int8 features (main then extra)."""
        x = np.ascontiguousarray(x, np.int8).ravel()
        if self._small():
            frames, features = x.reshape(128, 200).T, b""
            for t in range(0, 200, 25):
                self._request(CMD_MODEL, 25 * 128, frames[t:t + 25].tobytes(), t)
                self._expect(b"RSMO")
                features = self._read(self._u32())
            return np.frombuffer(features, np.int8).copy()
        self._request(CMD_MODEL, len(x), x.tobytes())
        self._expect(b"RSMO")
        return np.frombuffer(self._read(self._u32()), np.int8).copy()

    def settings(self) -> MicSettings:
        self._request(CMD_CONFIG)
        return self._settings()[1]

    def apply(self, settings: MicSettings, *, save: bool = False) -> None:
        """Use these settings now. `save` also keeps them without power."""
        self._request(CMD_CONFIG, 16, settings.pack(), int(save))
        status, _ = self._settings()
        if status:
            raise ValueError({1: "The ESP32 refused these settings.", 3: "The ESP32 could not save its settings."}.get(
                status, "The ESP32 cannot start its microphone. Check its pins."))

    def _settings(self):
        self._expect(b"RSCF")
        status = self._u32()
        return status, MicSettings.unpack(self._read(16))

    def wifi(self) -> WifiStatus:
        self._request(CMD_WIFI)
        return self._wifi()[1]

    def join_wifi(self, name: str, password: str = "") -> WifiStatus:
        """Save a 2.4 GHz network on the board and use it from now on. The connection follows in the background."""
        settings = wifi_settings(name, password)
        self._request(CMD_WIFI, len(settings), settings)
        status, now = self._wifi()
        if status:
            raise ValueError({1: "The ESP32 refused these settings.", 3: "The ESP32 could not save its settings."}.get(
                status, "The ESP32 cannot start its Wi-Fi."))
        return now

    def forget_wifi(self) -> None:
        self.join_wifi("")

    def _wifi(self):
        self._expect(b"RSWF")
        status = self._u32()
        return status, WifiStatus.unpack(self._read(WifiStatus.LAYOUT.size))

    def mqtt(self) -> MqttStatus:
        self._request(CMD_MQTT)
        return self._mqtt()[1]

    def use_mqtt(self, host: str, port: int = 8883, user: str = "", password: str = "",
                 ca: str | Path | None = None) -> MqttStatus:
        """Save the server that gets the alerts, and use it from now on. The connection follows in the background.

        `ca` is the certificate file of a private authority. Without it, the server needs a public certificate."""
        return self._save_mqtt(mqtt_settings(host, port, user, password, ca))

    def forget_mqtt(self) -> None:
        self._save_mqtt(bytes(len(mqtt_settings(""))))

    def test_mqtt(self) -> MqttStatus:
        """Send a test message to the topic of the alerts. `mqtt().test` gives the result a moment later."""
        self._request(CMD_MQTT, flags=1)
        status, now = self._mqtt()
        if status:
            raise ValueError("The ESP32 is not connected to its server.")
        return now

    def _save_mqtt(self, settings: bytes) -> MqttStatus:
        self._request(CMD_MQTT, len(settings), settings)
        status, now = self._mqtt()
        if status:
            raise ValueError("The ESP32 refused these settings." if status == 1 else "The ESP32 could not save its settings.")
        return now

    def _mqtt(self):
        self._expect(b"RSMQ")
        status = self._u32()
        return status, MqttStatus.unpack(self._read(MqttStatus.LAYOUT.size))

    def live(self, window: int = 0, block: int = 0, *, restart: bool = False, audio: bool = False) -> LiveReply:
        """The windows and the audio of the board's microphone that follow `window` and `block`."""
        self._request(CMD_LIVE, 8, struct.pack("<II", window, block), restart | audio << 1)
        self._expect(b"RSLV")
        state, stream, _, first, count = (self._u32() for _ in range(5))
        windows = []
        for _ in range(count):
            self._u32()  # length
            windows.append(self._window())
        start = self._u32()
        pcm = np.frombuffer(self._read(self._u32() * BLOCK * 2), "<i2")
        return LiveReply(state, stream, first, windows, start, pcm)

    def events(self, keep: int = 0) -> tuple[int, int, list[BoardEvent]]:
        """Uptime in seconds, number of the first event, and the alerts since power-on. Forgets those before `keep`."""
        self._request(CMD_EVENTS, flags=keep)
        self._expect(b"RSEV")
        uptime, first, count = (self._u32() for _ in range(3))
        rows = struct.iter_unpack("<IHH", self._read(8 * count))
        return uptime, first, [BoardEvent(t, sounds >> 12, sounds & 0xFFF, loud) for t, sounds, loud in rows]

    def alert_log(self, done: int = 0) -> tuple[int, int, int, list[BoardEvent]]:
        """Uptime, the number of this power-on, `done` for the next call, and the oldest unread alerts in flash.

        The board marks the alerts of the last call as read when it gets `done`. Call until the list is empty."""
        self._request(CMD_LOG, flags=done)
        self._expect(b"RSLG")
        uptime, boot, next_done, count = (self._u32() for _ in range(4))
        rows = struct.iter_unpack("<IIHHI", self._read(16 * count))
        return uptime, boot, next_done, [BoardEvent(seconds, sounds >> 12, sounds & 0xFFF, loud, when, start)
                                         for when, seconds, sounds, loud, start in rows]

    def test_signal(self, frames: np.ndarray) -> bool:
        """Loop 32-bit stereo frames on the data pin in place of a microphone. An empty array stops it."""
        data = np.ascontiguousarray(frames, "<i4").tobytes()
        self._request(CMD_TEST, len(data), data)
        self._expect(b"RSTS")
        return bool(self._u32())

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
