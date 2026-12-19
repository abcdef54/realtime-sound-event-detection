"""Exercise discovery without touching a real serial port or running usbipd."""
import asyncio
import json
from types import SimpleNamespace

import pytest

from rsed.recordings import write_json
from rsed.runtime.board import DEFAULT_PORT
from rsed.tui import connection as usb
from rsed.tui.preferences import LocalState


def test_old_platform_default_migrates_but_explicit_port_persists(tmp_path):
    write_json(tmp_path / "settings.json", {"port": DEFAULT_PORT, "lang": "vi"})
    state = LocalState(tmp_path)
    assert state.prefs.port == "auto" and state.prefs.lang == "vi"
    state.remember(port=DEFAULT_PORT)
    assert LocalState(tmp_path).prefs.port == DEFAULT_PORT
    write_json(tmp_path / "settings.json", {"port": "COM12"})
    assert LocalState(tmp_path).prefs.port == "COM12"


@pytest.mark.parametrize("platform,port", [("win32", "COM8"), ("linux", "/dev/ttyACM2")])
def test_native_discovery_does_not_open_unrelated_ports(monkeypatch, platform, port):
    ports = pytest.importorskip("serial.tools.list_ports")
    devices = [SimpleNamespace(device="adapter", vid=0x10C4, pid=0xEA60),
               SimpleNamespace(device=port, vid=0x303A, pid=0x1001)]
    monkeypatch.setattr(usb.sys, "platform", platform)
    monkeypatch.delenv("WSL_DISTRO_NAME", raising=False)
    monkeypatch.setattr(ports, "comports", lambda: devices)
    monkeypatch.setattr(usb, "_usbipd", lambda *args: pytest.fail("native platforms never run usbipd"))
    assert usb.resolve_port("auto") == port
    devices.append(SimpleNamespace(device="another", vid=0x303A, pid=0x1001))
    with pytest.raises(usb.ConnectionIssue, match="Multiple"):
        usb.resolve_port("auto")
    assert usb.resolve_port("adapter") == "adapter"
    devices.clear()
    with pytest.raises(usb.ConnectionIssue, match="Waiting"):
        usb.resolve_port("auto")


@pytest.fixture
def wsl(monkeypatch):
    monkeypatch.setenv("WSL_DISTRO_NAME", "Ubuntu")
    monkeypatch.setattr(usb.sys, "platform", "linux")
    monkeypatch.setattr(usb, "candidates", lambda: [])
    devices = [{"BusId": "2-8", "InstanceId": r"USB\VID_303A&PID_1001\ABC",
                "PersistedGuid": "shared", "ClientIPAddress": None},
               {"BusId": "2-7", "InstanceId": r"USB\VID_1234&PID_5678\OTHER"}]
    commands = []

    def run(*args):
        commands.append(args)
        return json.dumps({"Devices": devices})

    monkeypatch.setattr(usb, "_usbipd", run)
    return devices, commands


def test_wsl_waits_for_udev_and_only_attaches_once(wsl, monkeypatch):
    devices, commands = wsl
    responses = iter([[], [], ["/dev/ttyACM1"], ["/dev/ttyACM1"]])
    monkeypatch.setattr(usb, "candidates", lambda: next(responses))
    assert usb.resolve_port("auto") == "/dev/ttyACM1"
    assert usb.resolve_port("auto") == "/dev/ttyACM1"
    assert commands == [("state",), ("attach", "--wsl", "--busid", "2-8")]


@pytest.mark.parametrize("change,message", [
    ({"PersistedGuid": None}, "usbipd bind --busid 2-8"),
    ({"ClientIPAddress": "192.0.2.2"}, "already attached"),
    ({"InstanceId": "other"}, "Waiting"),
    ({"BusId": "--force"}, "Cannot read"),
])
def test_wsl_does_not_take_ownership_or_select_unrelated_devices(wsl, change, message):
    devices, commands = wsl
    devices[0].update(change)
    with pytest.raises(usb.ConnectionIssue, match=message):
        usb.resolve_port("auto")
    assert commands == [("state",)]


def test_wsl_multiple_boards_require_selection(wsl):
    devices, commands = wsl
    devices.append(dict(devices[0], BusId="3-2"))
    with pytest.raises(usb.ConnectionIssue, match="Multiple"):
        usb.resolve_port("auto")
    assert commands == [("state",)]


def test_invalid_firmware_is_rejected_and_serial_port_closed(monkeypatch):
    closed = []
    monkeypatch.setattr(usb, "candidates", lambda: ["COM8"])
    monkeypatch.setattr(usb, "DetectBoard", lambda *a, **kw: SimpleNamespace(
        info=lambda: {}, close=lambda: closed.append(True)))
    with pytest.raises(usb.ConnectionIssue, match="No RSED reply"):
        usb.probe("auto")
    assert closed == [True]


def test_tab_watches_disconnect_and_changed_port_without_reopening(tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("WSL_DISTRO_NAME", raising=False)
    devices, opened = [], []

    def board(port, timeout):
        opened.append(port)
        return SimpleNamespace(info=lambda: dict(detector="Strix 4.0", sites=["home"], hazards=["alarm"]),
                               close=lambda: None)

    monkeypatch.setattr(usb, "candidates", lambda: devices)
    monkeypatch.setattr(usb, "DetectBoard", board)
    app = RsedApp(store="test")

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            async def poll():
                app.watch_board()
                await app.workers.wait_for_complete()
                await pilot.pause()

            devices.append("COM8")
            await poll()
            assert not opened
            await pilot.press("5")
            await poll()
            assert opened == ["COM8"] and "COM8" in app.port_label
            await poll()
            assert opened == ["COM8"]
            devices.clear()
            await poll()
            assert not app.board_info and "Waiting" in app.query_one("#device").content
            devices.append("COM12")
            await poll()
            assert opened == ["COM8", "COM12"] and "COM12" in app.port_label
            assert app.port == app.state.prefs.port == "auto"
            app.edit_port("COM5")
            await poll()
            assert not app.board_info and len(opened) == 2
            await pilot.press("o")
            app.screen.query_one("Select").value = "auto"
            await pilot.pause()
            await pilot.click("#use-port")
            await poll()
            assert app.port == "auto" and "COM12" in app.port_label

    asyncio.run(exercise())


def test_mac_comes_from_the_usb_descriptor(monkeypatch):
    from types import SimpleNamespace as Port
    from serial.tools import list_ports
    board = Port(device="/dev/ttyACM0", vid=0x303A, pid=0x1001, serial_number="7C:E8:B1:00:00:01")
    other = Port(device="/dev/ttyACM1", vid=0x303A, pid=0x1001, serial_number="7C:E8:B1:00:00:02")
    adapter = Port(device="/dev/ttyUSB0", vid=0x10C4, pid=0xEA60, serial_number="7C:E8:B1:00:00:03")
    found = [board, adapter]
    monkeypatch.setattr(list_ports, "comports", lambda: found)
    assert usb.board_mac("auto") == usb.board_mac("/dev/ttyACM0") == "7c:e8:b1:00:00:01"
    assert usb.board_mac("/dev/ttyUSB0") is None
    found.append(other)
    assert usb.board_mac("auto") is None and usb.board_mac("/dev/ttyACM1") == "7c:e8:b1:00:00:02"
    board.serial_number = "6&1a2b3c"
    assert usb.board_mac("/dev/ttyACM0") is None


def test_a_board_that_never_reads_is_not_rsed(monkeypatch):
    serial = pytest.importorskip("serial")
    from rsed.runtime.board import DetectBoard
    done = []

    class Blank:
        dtr = rts = False

        def write(self, data):
            assert self.write_timeout == 3
            raise serial.SerialTimeoutException("Write timeout")

        def __getattr__(self, name):
            if name in ("open", "close", "reset_input_buffer", "reset_output_buffer"):
                return lambda: done.append(name)
            raise AttributeError(name)

    monkeypatch.setattr(serial, "Serial", Blank)
    monkeypatch.setattr("rsed.runtime.board.time.sleep", lambda s: None)
    with pytest.raises(TimeoutError, match="does not accept"):
        DetectBoard("COM8", timeout=3).info()
    assert done[-1] == "reset_output_buffer"
    monkeypatch.setattr(usb, "candidates", lambda: ["COM8"])
    with pytest.raises(usb.ConnectionIssue, match="strix_4.0 on page 2"):
        usb.probe("COM8")


@pytest.mark.parametrize("reply", [b"", b"RSIF"])
def test_a_board_that_never_stops_printing_still_times_out(reply):
    """A blank chip restarts in a loop and prints boot errors forever."""
    from itertools import chain, cycle
    from time import monotonic
    from rsed.runtime.board import DetectBoard
    noise = chain(b"invalid header: 0xffffffff" + reply, cycle(b"rst:0x7 "))
    board = DetectBoard.__new__(DetectBoard)
    board.s = SimpleNamespace(timeout=0.2, read=lambda n: bytes([next(noise)]))
    start = monotonic()
    if reply:
        board._expect(b"RSIF")
    else:
        with pytest.raises(TimeoutError, match="RSIF"):
            board._expect(b"RSIF")
    assert monotonic() - start < 2
