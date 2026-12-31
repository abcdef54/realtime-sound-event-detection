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
    devices = [SimpleNamespace(device="adapter", vid=0x10C4, pid=0xEA60, serial_number=None),
               SimpleNamespace(device=port, vid=0x303A, pid=0x1001, serial_number=None)]
    monkeypatch.setattr(usb.sys, "platform", platform)
    monkeypatch.delenv("WSL_DISTRO_NAME", raising=False)
    monkeypatch.setattr(ports, "comports", lambda: devices)
    monkeypatch.setattr(usb, "_usbipd", lambda *args: pytest.fail("native platforms never run usbipd"))
    assert usb.resolve_port("auto") == port
    devices.append(SimpleNamespace(device="another", vid=0x303A, pid=0x1001, serial_number=None))
    with pytest.raises(usb.ConnectionIssue, match="Multiple"):
        usb.resolve_port("auto")
    assert usb.resolve_port("adapter") == "adapter"
    devices[0].product, devices[0].description = "CP2102N", ""
    assert usb.adapters() == [("adapter", "CP2102N")]  # The user can choose it.
    devices.clear()
    with pytest.raises(usb.ConnectionIssue, match="Waiting"):
        usb.resolve_port("auto")


@pytest.fixture
def wsl(monkeypatch):
    monkeypatch.setenv("WSL_DISTRO_NAME", "Ubuntu")
    monkeypatch.setattr(usb.sys, "platform", "linux")
    monkeypatch.setattr(usb, "candidates", lambda port="auto": [])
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
    monkeypatch.setattr(usb, "candidates", lambda port="auto": next(responses))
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


FIRST, SECOND = "7c:e8:b1:00:00:01", "7c:e8:b1:00:00:02"


def usb_port(name, mac):
    return SimpleNamespace(device=name, vid=0x303A, pid=0x1001, serial_number=mac.upper())


def windows_board(bus, mac, shared=True, attached=False):
    return {"BusId": bus, "InstanceId": "USB\\VID_303A&PID_1001\\" + mac.upper(),
            "PersistedGuid": "shared" if shared else None, "ClientIPAddress": "192.0.2.2" if attached else None}


@pytest.fixture
def two_boards(monkeypatch):
    """WSL has the first board and Windows still holds the second one. Attaching a board gives it the next port."""
    ports = pytest.importorskip("serial.tools.list_ports")
    monkeypatch.setenv("WSL_DISTRO_NAME", "Ubuntu")
    monkeypatch.setattr(usb.sys, "platform", "linux")
    monkeypatch.setattr(usb.time, "sleep", lambda s: None)
    here = [usb_port("/dev/ttyACM0", FIRST)]
    windows = [windows_board("1-5", FIRST, attached=True), windows_board("1-1", SECOND)]
    commands = []

    def run(*args):
        commands.append(args[0])
        if args[0] == "attach":
            here.append(usb_port("/dev/ttyACM1", SECOND))
        return json.dumps({"Devices": windows})

    monkeypatch.setattr(ports, "comports", lambda: here)
    monkeypatch.setattr(usb, "_usbipd", run)
    return here, windows, commands


def test_list_has_the_boards_of_wsl_and_windows(two_boards, monkeypatch):
    here, windows, commands = two_boards
    assert usb.boards() == [usb.Board(FIRST, "/dev/ttyACM0"), usb.Board(SECOND, bus="1-1")]
    windows[1]["PersistedGuid"] = None
    assert not usb.boards()[1].shared
    monkeypatch.delenv("WSL_DISTRO_NAME")
    commands.clear()
    assert usb.boards() == [usb.Board(FIRST, "/dev/ttyACM0")] and not commands


def test_list_works_without_usbipd(two_boards, monkeypatch):
    def missing(*args):
        raise usb.ConnectionIssue(usb.NO_USBIPD)

    monkeypatch.setattr(usb, "_usbipd", missing)
    assert usb.boards() == [usb.Board(FIRST, "/dev/ttyACM0")]


def test_a_chosen_board_is_attached_and_never_replaced_by_another(two_boards):
    here, windows, commands = two_boards
    assert usb.resolve_port("auto") == "/dev/ttyACM0" and not commands
    assert usb.resolve_port(SECOND.upper()) == "/dev/ttyACM1"
    assert commands == ["state", "attach"]


def test_a_chosen_board_keeps_its_identity_when_the_ports_swap(two_boards):
    here, windows, commands = two_boards
    here[:] = [usb_port("/dev/ttyACM0", SECOND), usb_port("/dev/ttyACM1", FIRST)]
    assert usb.resolve_port(FIRST) == "/dev/ttyACM1" and usb.board_mac(FIRST) == FIRST
    here.pop()
    windows.clear()
    assert usb.board_mac(FIRST) is None
    with pytest.raises(usb.ConnectionIssue, match="chosen ESP32 is not connected"):
        usb.resolve_port(FIRST)


def test_a_chosen_board_must_be_shared(two_boards):
    here, windows, commands = two_boards
    windows[1]["PersistedGuid"] = None
    with pytest.raises(usb.ConnectionIssue, match="usbipd bind --busid 1-1"):
        usb.resolve_port(SECOND)
    assert commands == ["state"]


def test_port_dialog_names_the_boards_and_saves_the_choice(two_boards, tmp_path, monkeypatch):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    monkeypatch.chdir(tmp_path)
    opened = []

    def board(port, timeout):
        opened.append(port)
        name = "Strix 4.0" if port.endswith("0") else "Bubo 3.5"
        return SimpleNamespace(info=lambda: dict(detector=name, sites=["home"], hazards=["alarm"]), close=lambda: None)

    monkeypatch.setattr(usb, "DetectBoard", board)
    app = RsedApp(store="test")

    async def exercise():
        async with app.run_test(size=(80, 24)) as pilot:
            async def settle():
                await app.workers.wait_for_complete()
                await pilot.pause()

            await pilot.press("5")
            app.watch_board()
            await settle()
            assert "Strix 4.0" in app.query_one("#device").content
            assert "Another ESP32 is connected" in app.query_one("#device").content
            await pilot.press("o")
            await settle()
            select = app.screen.query_one("Select")
            choices = {value: str(label) for label, value in select._options if isinstance(value, str)}
            assert choices == {"auto": "Automatic connection", FIRST: "Strix 4.0 · /dev/ttyACM0 · …00:01",
                               SECOND: "ESP32 on Windows · …00:02"}
            select.value = SECOND
            await pilot.pause()
            await pilot.click("#use-port")
            await settle()
            assert app.port == app.state.prefs.port == SECOND
            assert app.port_label == "…00:02 · /dev/ttyACM1" and "Bubo 3.5" in app.query_one("#device").content
            # The board gets another port after a new connection, and the app follows it.
            two_boards[0][:] = [usb_port("/dev/ttyACM0", SECOND), usb_port("/dev/ttyACM1", FIRST)]
            app.watch_board()
            await settle()
            assert opened[-1] == "/dev/ttyACM0" and app.board_info["serial_port"] == "/dev/ttyACM0"

    asyncio.run(exercise())


def test_invalid_firmware_is_rejected_and_serial_port_closed(monkeypatch):
    closed = []
    monkeypatch.setattr(usb, "candidates", lambda port="auto": ["COM8"])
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

    monkeypatch.setattr(usb, "candidates", lambda port="auto": devices)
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
    monkeypatch.setattr(usb, "candidates", lambda port="auto": ["COM8"])
    with pytest.raises(usb.ConnectionIssue, match="strix_4.0 on page 2"):
        usb.probe("COM8")


@pytest.mark.parametrize("rate,late", [(921600, 0), (115200, 0), (921600, 3), (None, 0)])
def test_find_the_speed_behind_a_usb_adapter(monkeypatch, rate, late):
    """The original ESP32 has no USB. Its board can restart when the port opens, and then it misses the first requests."""
    pytest.importorskip("serial")
    import struct
    from rsed.runtime import board as module
    now, reply = [0.0], b"RSIF" + struct.pack("<I", 14) + b"detector Strix"

    class Adapter:
        dtr = rts = False
        waiting, asked, closed, speeds = b"", 0, False, []

        def open(self):
            pass

        def close(self):
            self.closed = True

        def reset_input_buffer(self):
            self.waiting = b""

        def write(self, data):
            self.asked += 1
            self.speeds.append(self.baudrate)
            self.waiting = reply if self.baudrate == rate and self.asked > late else b"\xf8\x00"

        def read(self, n):
            data, self.waiting = self.waiting[:n], self.waiting[n:]
            now[0] += 0 if data else self.timeout
            return data

    port = Adapter()
    monkeypatch.setattr("serial.Serial", lambda: port)
    monkeypatch.setattr(module, "_adapter", lambda name: True)
    monkeypatch.setattr(module.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    if rate is None:
        with pytest.raises(TimeoutError, match="no reply"):
            module.DetectBoard("COM5", timeout=6)
        assert port.closed and now[0] < 12
        monkeypatch.setattr(usb, "candidates", lambda port="auto": [])
        with pytest.raises(usb.ConnectionIssue, match="strix_4.0 on page 2"):
            usb.probe("COM5")
        return
    found = module.DetectBoard("COM5", timeout=6)
    assert port.baudrate == rate and port.timeout == 6 and found.info()["detector"] == "Strix"


def test_only_a_usb_adapter_needs_a_speed(monkeypatch):
    ports = pytest.importorskip("serial.tools.list_ports")
    from rsed.runtime.board import _adapter
    listed = [SimpleNamespace(device=name, vid=vid, pid=pid) for name, vid, pid in (
        ("COM5", 0x10C4, 0xEA60), ("COM8", 0x303A, 0x1001), ("COM1", None, None))]
    monkeypatch.setattr(ports, "comports", lambda include_links=False: listed)
    assert [_adapter(name) for name in ("COM5", "COM8", "COM1", "COM9")] == [True, False, False, False]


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
