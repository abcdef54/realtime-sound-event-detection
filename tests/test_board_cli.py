"""`rsed board`, `rsed listen` and the Python API, without a board or a microphone."""
import sys
import time
from contextlib import contextmanager
from dataclasses import replace

import numpy as np
import pytest

from rsed import board
from rsed.cli import main
from rsed.deployment import flash, jobs
from rsed.reallife import board_mic, microphone
from rsed.reallife.monitor import read_log
from rsed.recordings import RecordingStore
from rsed.runtime.board import BoardEvent, MicSettings, MqttStatus, WifiStatus, mqtt_settings, wifi_settings
from rsed.samples import SAMPLES
from rsed.tui import connection

S3 = dict(chip="esp32s3", mac="aa:bb:cc:dd:ee:ff", size=1 << 24, octal=True, revision=2)


# A public certificate for the tests. Nobody has its key.
CA = """-----BEGIN CERTIFICATE-----
MIIBhjCCASugAwIBAgIUfY1AtzfqxR+QMs32ZN+oiF2k2vwwCgYIKoZIzj0EAwIw
FzEVMBMGA1UEAwwMUlNFRCB0ZXN0IENBMCAXDTI2MTIzMTAxMzg1NFoYDzIxMjYx
MjA3MDEzODU0WjAXMRUwEwYDVQQDDAxSU0VEIHRlc3QgQ0EwWTATBgcqhkjOPQIB
BggqhkjOPQMBBwNCAARN4Im+mk+96dWkWIIpfCv33qaQRYt98wzR9lAFA59yha6L
bcaGAbiSmEZfvvhBKxWfG+z6/jlvwpXNTibVJn01o1MwUTAdBgNVHQ4EFgQU8vLp
ev0iPkvhqadMelcLwKmymbUwHwYDVR0jBBgwFoAU8vLpev0iPkvhqadMelcLwKmy
mbUwDwYDVR0TAQH/BAUwAwEB/zAKBggqhkjOPQQDAgNJADBGAiEAhXSsFZ27z4lf
v/ccetK4+50wcO1QjVqtP65Xd+BsUYQCIQD5Lo3cy9Jq/mZZ53xtgsMv7NiMIT4o
gxwBW14AAiU55A==
-----END CERTIFICATE-----
"""


class Board:
    def __init__(self):
        self.now = self.kept = MicSettings("i2s", False, 4, 5, 6, 20)
        self.alerts = 2
        self.applied = []
        self.network, self.results = WifiStatus("off", "", "", False, 0, "", 0, 0), []
        self.server, self.answers = MqttStatus("off", "", "", 0, "", False, "", 0, 0), []

    def info(self):
        return dict(detector="Strix 4.0", mic=self.now.source, events=str(self.alerts), sites=["home", "hospital"],
                    hazards=["explosion", "glass_break"], serial_port="/dev/test", restart="watchdog", uptime_s="3725", wifi=self.network.state,
                    mqtt=self.server.state)

    def settings(self):
        return self.now

    def apply(self, settings, *, save=False):
        self.now = settings
        self.applied.append((settings, save))

    def wifi(self):
        if self.results:
            self.network = self.results.pop(0)
        return self.network

    def join_wifi(self, name, password=""):
        self.applied.append((name, password))
        self.network = WifiStatus("joining" if name else "off", "", name, not password, 0, "", 0, 0)
        return self.network

    def forget_wifi(self):
        self.join_wifi("")

    def mqtt(self):
        if self.answers:
            self.server = self.answers.pop(0)
        return self.server

    def use_mqtt(self, host, port=8883, user="", password="", ca=None):
        mqtt_settings(host, port, user, password, ca)
        self.applied.append((host, port, user, password, ca))
        self.server = MqttStatus("connecting", "", host, port, user, bool(ca), "0a1b2c3d", 0, 0)
        return self.server

    def forget_mqtt(self):
        self.applied.append("forget")
        self.server = MqttStatus("off", "", "", 0, "", False, "0a1b2c3d", 0, 0)

    def test_mqtt(self):
        self.applied.append("test")
        self.server = replace(self.server, test="waiting")
        return self.server

    def events(self, keep=0):
        found = [BoardEvent(5, 0, 0b10, 0b10)] * self.alerts
        if keep:
            self.alerts = 0
        return 10, 0, found


@pytest.fixture
def device(tmp_path, monkeypatch):
    pytest.importorskip("serial")
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    fake = Board()

    @contextmanager
    def connected(port, **options):
        yield port, fake

    monkeypatch.setattr(connection, "connected", connected)
    monkeypatch.setattr(connection, "probe", lambda port: fake.info())
    return fake


@pytest.fixture
def flashed(device, monkeypatch):
    """Records the firmware jobs. `state` is what the check finds."""
    pytest.importorskip("esptool")
    calls, state = [], dict(board=S3, port="/dev/test", blank=False, folder="", boot=False)

    def run(action, port, watch, **options):
        calls.append((action, device.alerts, {k: v for k, v in options.items() if k != "block"}))
        return {"check": dict(state), "backup": dict(state, folder="/saved")}.get(action, dict(info=device.info()))

    monkeypatch.setattr(jobs, "run", run)
    return calls, state


def test_install_saves_the_alerts_and_the_firmware_first(flashed):
    calls, state = flashed
    steps = []
    assert board.install("strix_4.0", progress=steps.append)["detector"] == "Strix 4.0"
    assert calls == [("check", 0, dict(model="strix_4.0")), ("backup", 0, {}),
                     ("install", 0, dict(model="strix_4.0", folder="/saved"))]
    assert steps == ["Saved 2 alerts of the ESP32 to the alert log"] and len(read_log(RecordingStore.named().alert_log)) == 2
    calls.clear()
    board.install("strix_4.0", backup=False)
    assert [c[0] for c in calls] == ["check", "install"] and calls[-1][2]["unsaved"] == S3
    calls.clear()
    state.update(folder="/old")
    board.install("strix_4.0")
    assert [c[0] for c in calls] == ["check", "install"] and calls[-1][2]["folder"] == "/old"


def test_nothing_is_written_without_consent(flashed, monkeypatch, capsys):
    calls, state = flashed
    for action in (lambda: board.install("strix_4.0", confirm=lambda state: False),
                   lambda: board.erase(confirm=lambda state: False)):
        with pytest.raises(board.Cancelled):
            action()
    with pytest.raises(SystemExit, match="Add --yes"):
        main(["board", "install", "strix_4.0"])  # Tests have no terminal.
    assert {c[0] for c in calls} == {"check"}
    assert "will be saved first" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="Unknown detector"):
        main(["board", "install", "missing"])
    main(["board", "install", "strix_4.0", "--yes", "--no-backup"])
    out = capsys.readouterr().out
    assert "will be lost" in out and "strix_4.0 runs on the ESP32." in out and "unsaved" in calls[-1][2]


def test_restore_finds_a_copy_by_name(flashed, tmp_path, monkeypatch):
    calls, _ = flashed
    folder = tmp_path / "copy"
    folder.mkdir()
    with pytest.raises(ValueError, match="No firmware backup"):
        board.restore(folder)
    (folder / "board.json").write_text("{}")
    board.restore(folder)
    assert calls[-1][0] == "restore" and calls[-1][2] == dict(folder=folder)
    main(["board", "restore", str(folder), "--all", "--yes"])
    assert calls[-1][0] == "restore-all"
    with pytest.raises(SystemExit, match="No backup starts with"):
        main(["board", "restore", "2026"])

    def changed(action, port, watch, **options):
        if action == "restore":
            raise RuntimeError(flash.OUTSIDE)
        return dict(board=S3, port=port, blank=False, folder="/old")

    monkeypatch.setattr(jobs, "run", changed)
    with pytest.raises(SystemExit, match="Add --all"):
        main(["board", "restore", str(folder), "--yes"])


def test_firmware_calls_refuse_an_open_connection(monkeypatch):
    pytest.importorskip("esptool")
    with connection._USB_LOCK, pytest.raises(RuntimeError, match="Leave the"):
        board.backup()


def test_microphone_settings(device, capsys, monkeypatch):
    main(["board", "mic"])
    assert "I2S, clock 4, word select 5, data 6, left channel, gain 20 dB" in capsys.readouterr().out and not device.applied
    main(["board", "mic", "--type", "pdm", "--channel", "right"])
    assert device.applied == [(MicSettings("pdm", True, 42, -1, 41, 10), True)]
    main(["board", "mic", "--alert-pin", "7", "--alert-level", "low"])
    assert device.applied[-1] == (replace(device.applied[0][0], alert_pin=7, alert_low=True), True)
    count = len(device.applied)
    for wrong in (["--clk", "0"], ["--clk", "41"], ["--gain", "900"]):
        with pytest.raises(SystemExit):
            main(["board", "mic", *wrong])
    assert len(device.applied) == count
    monkeypatch.setattr(board_mic, "level", lambda board, settings: 0)
    main(["board", "mic", "--test"])
    assert "No signal" in capsys.readouterr().out


def test_wifi(device, capsys, monkeypatch):
    import io
    from rsed.reallife import board_wifi
    monkeypatch.setattr(board_wifi, "sleep", lambda seconds: None)

    def run(*args, typed=""):
        monkeypatch.setattr(sys, "stdin", io.StringIO(typed))
        main(["board", "wifi", *args])
        return capsys.readouterr().out

    assert "Not set up" in run() and not device.applied
    waiting = WifiStatus("waiting", "missing", "Home", False, 0, "", 0, 0)
    device.results = [device.network, replace(waiting, state="joining"), replace(waiting, problem="lost"), waiting]
    out = run("--name", "Home", typed="secret-password\n")
    assert device.applied == [("Home", "secret-password")] and "secret" not in out
    assert "Network not found" in out and "tries again" in out
    now = iter(range(0, 300, 3))
    monkeypatch.setattr(board_wifi, "monotonic", lambda: next(now))
    refused = replace(waiting, problem="password")
    device.results = [device.network, refused, replace(refused, state="joining"), WifiStatus("joined", "", "Home", False, -50, "10.0.0.2", 0, 0)]
    out = run("--name", "Home", typed="secret-password\n")
    assert "Connected" in out and "password" not in out  # The first refusal is not yet an answer.
    device.results = [replace(waiting, problem="silent")] * 9
    assert "did not answer the ESP32" in run("--name", "Home", typed="secret-password\n") and len(device.results) >= 5
    device.results = [device.network, WifiStatus("joined", "", "Cafe", True, -52, "192.168.1.20", 1, 1766570000)]
    out = run("--name", "Cafe", "--open")
    assert device.applied[-1] == ("Cafe", "")
    assert all(text in out for text in ("Connected", "-52 dBm", "192.168.1.20", "2025-12-24")) and "tries again" not in out
    main(["board", "info"])
    assert "Wi-Fi       connected" in capsys.readouterr().out
    assert "forgot" in run("--forget") and device.applied[-1] == ("", "")
    count = len(device.applied)
    for wrong, typed in ((["--name", "Home"], "\n"), (["--name", "Home"], "short\n"), (["--name", "é" * 17, "--open"], ""),
                         (["--name", ""], "password\n"), (["--open"], ""), (["--name", "Home", "--forget"], "")):
        with pytest.raises(SystemExit):
            run(*wrong, typed=typed)
    assert len(device.applied) == count
    monkeypatch.setattr(Board, "info", lambda self: dict(detector="Strix 4.0"))
    with pytest.raises(SystemExit, match="Update it with"):
        run()


def test_wifi_bytes_fit_the_firmware():
    from pathlib import Path
    source = (Path(__file__).parents[1] / "rsed_c/firmware/main/wifi.h").read_text(encoding="utf-8")
    data = wifi_settings("Nhà tôi", "p" * 63)
    assert f"sizeof(WifiConfig) == {len(data)}" in source and f"sizeof(WifiStatus) == {WifiStatus.LAYOUT.size}" in source
    assert data[:33].rstrip(b"\0").decode() == "Nhà tôi" and data[33:97] == b"p" * 63 + b"\0"
    now = WifiStatus.unpack(WifiStatus.LAYOUT.pack(3, 201, 0, 0, bytes(4), 2, 0, "Nhà tôi".encode()))
    assert (now.state, now.problem, now.name, now.ip, now.losses) == ("waiting", "missing", "Nhà tôi", "", 2)


def test_mqtt(device, capsys, monkeypatch, tmp_path):
    import io
    from rsed.reallife import board_mqtt
    monkeypatch.setattr(board_mqtt, "sleep", lambda seconds: None)
    ca = tmp_path / "ca.crt"
    ca.write_text(CA)

    def run(*args, typed=""):
        monkeypatch.setattr(sys, "stdin", io.StringIO(typed))
        main(["board", "mqtt", *args])
        return capsys.readouterr().out

    assert "Not set up" in run() and not device.applied
    connecting = MqttStatus("connecting", "", "mqtt.example.com", 8883, "ward-3", False, "0a1b2c3d", 0, 0)
    device.answers = [device.server, connecting, replace(connecting, state="retrying", problem="login", unsent=3, lost=2)]
    out = run("--server", "mqtt.example.com", "--user", "ward-3", typed="secret\n")
    assert device.applied == [("mqtt.example.com", 8883, "ward-3", "secret", None)] and "secret" not in out
    assert all(text in out for text in ("did not accept", "tries again", "rsed/0a1b2c3d/alerts", "Lost alerts       2"))
    device.answers = [device.server, MqttStatus("connected", "", "192.168.1.10", 1234, "", True, "0a1b2c3d", 0, 0)]
    out = run("--server", "192.168.1.10:1234", "--ca", str(ca))
    assert device.applied[-1] == ("192.168.1.10", 1234, "", "", str(ca))
    assert all(text in out for text in ("192.168.1.10:1234", "Connected", "Own file")) and "tries again" not in out
    main(["board", "info"])
    assert "MQTT        connected" in capsys.readouterr().out
    device.answers = [device.server, replace(connecting, state="waiting")]
    assert "when it has Wi-Fi" in run("--server", "mqtt.example.com")
    count = len(device.applied)
    for state, problem, message in (("waiting", "", "did not send"), ("retrying", "login", "did not send")):
        device.server, device.answers = replace(connecting, state=state, problem=problem, test="confirmed"), []
        with pytest.raises(SystemExit, match=message):  # The result of an earlier test does not count.
            run("--test")
    assert len(device.applied) == count
    online = replace(connecting, state="connected")
    device.answers = [connecting, online, replace(online, test="waiting"), replace(online, test="confirmed")]
    assert "confirmed the test message" in run("--test") and device.applied[-1] == "test"
    device.answers = [online, online, replace(connecting, state="retrying", problem="lost", test="failed")]
    with pytest.raises(SystemExit, match="did not confirm"):
        run("--test")
    assert "forgot" in run("--forget") and device.applied[-1] == "forget"
    count = len(device.applied)
    for wrong, typed in ((["--server", ""], ""), (["--server", "mqtts://example.com"], ""), (["--server", "a:b"], ""),
                         (["--server", "a:70000"], ""), (["--server", "a", "--user", "x"], "\n"), (["--user", "x"], ""),
                         (["--ca", str(ca)], ""), (["--server", "a", "--ca", str(tmp_path / "none")], ""),
                         (["--server", "a", "--forget"], ""), (["--test", "--forget"], "")):
        with pytest.raises(SystemExit):
            run(*wrong, typed=typed)
    assert len(device.applied) == count
    monkeypatch.setattr(Board, "info", lambda self: dict(detector="Strix 4.0"))
    with pytest.raises(SystemExit, match="Update it with"):
        run()


def test_mqtt_bytes_fit_the_firmware(tmp_path):
    import ssl
    from pathlib import Path
    from rsed.runtime.board import CMD_MQTT, DetectBoard
    source = (Path(__file__).parents[1] / "rsed_c/firmware/main/mqtt.h").read_text(encoding="utf-8")
    der, pem = ssl.PEM_cert_to_DER_cert(CA), tmp_path / "ca.pem"
    pem.write_text("A note before the certificate\n" + CA + "and after it\n")
    data = mqtt_settings("mqtt.example.com", 1234, "trạm 3", "p" * 127, pem)
    assert f"sizeof(MqttConfig) == {len(data)}" in source and f"sizeof(MqttStatus) == {MqttStatus.LAYOUT.size}" in source
    assert data[:128].rstrip(b"\0") == b"mqtt.example.com" and data[128:192].rstrip(b"\0").decode() == "trạm 3"
    assert data[192:320] == b"p" * 127 + b"\0" and data[320:324] == (1234 | len(der) << 16).to_bytes(4, "little")
    assert data[324:].rstrip(b"\0") == der.rstrip(b"\0")
    pem.write_bytes(der)
    assert mqtt_settings("mqtt.example.com", 1234, "trạm 3", "p" * 127, pem) == data
    for text in ("", "no certificate", CA + CA, CA.replace("M", "A")):
        pem.write_text(text)
        with pytest.raises(ValueError):
            mqtt_settings("a", ca=pem)
    for wrong in (dict(host="a b"), dict(host="ü.de"), dict(host="a" * 128), dict(host="a", port=0), dict(host="a", password="x"),
                  dict(host="a", user="x" * 64), dict(host="a", user="x", password="x" * 128)):
        with pytest.raises(ValueError):
            mqtt_settings(**wrong)

    # The class that programs use, with a board that answers in bytes
    board, sent = object.__new__(DetectBoard), []
    now = MqttStatus.LAYOUT.pack(4, 3, 1, 2, 1234, 0xA1B2C3D, 7, 1, b"mqtt.example.com", "trạm 3".encode())
    answer = b"".join
    replies = [answer([b"RSMQ", bytes([status, 0, 0, 0]), now]) for status in (0, 0, 0, 1, 3, 0, 2)]
    board._request = lambda cmd, n=0, payload=b"", flags=0: (sent.append((cmd, n, payload, flags)), stream.append(replies.pop(0)))
    stream = []

    def read(count):
        taken, stream[0] = stream[0][:count], stream[0][count:]
        if not stream[0]:
            stream.pop(0)
        return taken

    board._read, board._expect = read, lambda magic: read(4) == magic or pytest.fail("wrong reply")
    assert board.mqtt() == MqttStatus("retrying", "login", "mqtt.example.com", 1234, "trạm 3", True, "0a1b2c3d", 7, 1, "confirmed")
    pem.write_text(CA)
    board.use_mqtt("mqtt.example.com", 1234, "trạm 3", "p" * 127, pem)
    board.forget_mqtt()
    assert sent == [(CMD_MQTT, 0, b"", 0), (CMD_MQTT, len(data), data, 0), (CMD_MQTT, len(data), bytes(len(data)), 0)]
    for message in ("refused", "could not save"):
        with pytest.raises(ValueError, match=message):
            board.use_mqtt("a")
    assert board.test_mqtt().test == "confirmed" and sent[-1] == (CMD_MQTT, 0, b"", 1)
    with pytest.raises(ValueError, match="not connected"):
        board.test_mqtt()
    assert not stream and not replies


def test_alerts_and_info(device, capsys):
    main(["board", "alerts"])
    assert capsys.readouterr().out.count("glass_break") == 2
    main(["board", "alerts"])
    assert "0 new alerts" in capsys.readouterr().out
    main(["board", "info"])
    out = capsys.readouterr().out
    assert "Strix 4.0" in out and "The firmware had stopped" in out and "1 h 2 min" in out


def test_restart_cause_in_the_app():
    from pathlib import Path
    from rsed.tui.device import RESTARTS, board_details
    from rsed.tui.i18n import Translator
    vi = Translator("vi")
    source = (Path(__file__).parents[1] / "rsed_c/firmware/main/usb_commands.h").read_text(encoding="utf-8")
    for key, text in RESTARTS.items():
        assert f'return "{key}";' in source  # The firmware and the app use the same keys.
        assert key == "usb" or vi(text) != text
    assert "treo" in "".join(board_details(dict(restart="watchdog", uptime_s="60"), vi))
    assert not any("Last start" in line for line in board_details({}, Translator("en")))  # older firmware


def test_errors_name_commands_instead_of_keys(monkeypatch, device, capsys):
    def nobody(port):
        raise connection.ConnectionIssue(connection.NO_BOARD)

    monkeypatch.setattr(connection, "probe", nobody)
    with pytest.raises(SystemExit, match="--port"):
        main(["board", "info"])


def test_listen_prints_alerts_and_saves(tmp_path, monkeypatch, capsys):
    pytest.importorskip("ai_edge_litert")
    from rsed.audio import load_audio, to_int16
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    pcm = to_int16(load_audio(SAMPLES["glass_break"], 32000))

    def blocks(mic, stop):
        for i in range(0, len(pcm), 3200):
            yield pcm[i:i + 3200]

    inputs = [microphone.Microphone("Desk", "unused", ()), microphone.Microphone("Headset", "unused", ())]
    monkeypatch.setattr(microphone, "microphones", lambda: inputs)
    monkeypatch.setattr(microphone, "blocks", blocks)
    main(["listen", "--list"])
    assert capsys.readouterr().out.splitlines() == ["1  Desk", "2  Headset", "board  Microphone on the ESP32"]
    main(["listen", "--mic", "head", "--save", "all"])
    out = capsys.readouterr().out
    assert "Headset" in out and "glass_break  (6 s)" in out
    store = RecordingStore.named()
    assert len(store.slugs()) == 1 and np.array_equal(store.pcm(store.slugs()[0]), pcm)
    main(["listen", "--mute", "glass_break"])
    assert "glass_break  (" not in capsys.readouterr().out
    assert [(row["sound"], row["silenced"]) for row in read_log(store.alert_log) if row["event"] == "alert"][0] == ("glass_break", "yes")
    for wrong in (["--mute", "cat"], ["--profile", "office"], ["--mic", "e"], ["--mic", "none"]):
        with pytest.raises(SystemExit):
            main(["listen", *wrong])


def test_score_a_folder_and_convert_the_demo(tmp_path, monkeypatch, capsys):
    pytest.importorskip("ai_edge_litert")
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    main(["detectors", "install", "demo"])
    main(["detectors", "convert", "rsed_demo_tone"])
    assert "Converted  rsed_demo_tone_int8" in capsys.readouterr().out
    main(["benchmark", "run", "--model", "rsed_demo_tone_int8", "--out", str(tmp_path / "run.json")])
    out = capsys.readouterr().out
    assert "2 files" in out and "found 1/1 events" in out and (tmp_path / "run.json").is_file()
    main(["benchmark", "list"])
    assert "rsed_demo_tone_int8" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="unknown package"):
        main(["detectors", "convert", "missing"])


@pytest.mark.skipif(sys.platform == "win32", reason="needs POSIX signals")
def test_ctrl_c_saves_the_recording(tmp_path):
    """The signal reaches RSED and its FFmpeg at the same time."""
    import os
    import signal
    import subprocess
    pytest.importorskip("ai_edge_litert")
    mic = tmp_path / "ffmpeg"
    mic.write_text(f"#!{sys.executable}\nimport sys, time\nwhile True:\n    sys.stdout.buffer.write(bytes(6400))\n"
                   "    sys.stdout.buffer.flush()\n    time.sleep(0.01)\n")
    mic.chmod(0o755)
    env = dict(os.environ, RSED_HOME=str(tmp_path / "home"), RSED_FFMPEG=str(mic))
    code = "import sys; from rsed.cli import main; main(['listen', '--save', 'all'])"
    with subprocess.Popen([sys.executable, "-u", "-c", code], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, start_new_session=True) as process:
        recordings = tmp_path / "home/Default/recordings"
        for _ in range(300):
            if any(f.stat().st_size > 200_000 for f in recordings.rglob("*.wav")):
                break
            time.sleep(0.1)
        os.killpg(process.pid, signal.SIGINT)
        out = process.communicate(timeout=60)[0]
    assert process.returncode == 0 and "saved mic_" in out, out
    assert list(recordings.glob("mic_*/pcm.npy"))


def test_listen_explains_why_a_python_detector_cannot_run_live(monkeypatch):
    from rsed import packages
    from rsed.cli.listen import _choices
    monkeypatch.setattr(packages, "discover", lambda: ({"mine": {"runtime": "python"}}, []))
    with pytest.raises(SystemExit, match="mine runs in Python and cannot listen live"):
        _choices("mine", False)


@pytest.fixture
def two_boards(monkeypatch):
    """One board here and one that Windows holds, in a terminal. Returns the ports that the commands used."""
    found = [connection.Board("7c:e8:b1:00:00:01", "/dev/ttyACM0"),
             connection.Board("7c:e8:b1:00:00:02", bus="1-1", shared=False)]
    monkeypatch.setattr(connection, "boards", lambda: found)
    monkeypatch.setattr(connection, "detector_on", lambda port: "Strix 4.0")
    monkeypatch.setattr(connection, "adapters", lambda: [])
    return found


def terminal(monkeypatch, *answers):
    asked, answers = [], iter(answers)
    monkeypatch.setattr("sys.stdin.isatty", lambda: True, raising=False)
    monkeypatch.setattr("sys.stdout.isatty", lambda: True, raising=False)
    monkeypatch.setattr("builtins.input", lambda question: asked.append(question) or next(answers))
    return asked


def test_board_list(two_boards, monkeypatch, capsys):
    main(["board", "list"])
    out = capsys.readouterr().out
    assert "1  Strix 4.0       /dev/ttyACM0    7c:e8:b1:00:00:01" in out
    assert "2  not known yet   on Windows      7c:e8:b1:00:00:02" in out and "usbipd bind --busid 1-1" in out
    two_boards.clear()
    monkeypatch.setattr(connection, "adapters", lambda: [("COM5", "CP2102N")])
    main(["board", "list"])
    out = capsys.readouterr().out
    assert "No ESP32 found" in out and "use --port COM5" in out


def test_several_boards_ask_once_in_a_terminal(device, two_boards, monkeypatch, capsys):
    ports = []
    monkeypatch.setattr(connection, "probe", lambda port: ports.append(port) or device.info())
    main(["board", "info"])  # A script keeps the port that it always had.
    asked = terminal(monkeypatch, "2", "9")
    main(["board", "info"])
    main(["board", "info", "--port", "COM8"])
    assert ports == ["auto", "7c:e8:b1:00:00:02", "COM8"] and len(asked) == 1
    with pytest.raises(SystemExit, match="No board chosen"):
        main(["board", "info"])
    two_boards.pop()
    main(["board", "info"])
    assert len(asked) == 2 and ports[3:] == ["auto"]


def test_an_install_keeps_one_board_for_every_step(flashed, two_boards, monkeypatch):
    ports = []
    run = jobs.run
    monkeypatch.setattr(jobs, "run", lambda action, port, watch, **options: ports.append(port) or run(action, port, watch, **options))
    asked = terminal(monkeypatch, "1", "y")
    main(["board", "install", "strix_4.0"])
    assert len(asked) == 2 and ports == ["7c:e8:b1:00:00:01", "/dev/test", "/dev/test"]  # The check names the port.
