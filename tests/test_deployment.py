"""Flash tests use synthetic bytes and a simulated serial transport."""
import hashlib
import json
import struct
import zlib

import pytest

from rsed.deployment import flash

N16R8 = dict(chip="esp32s3", mac="aa", size=1 << 24, revision=2, octal=True)

def test_backup_roundtrip_and_tampering(tmp_path, monkeypatch):
    pytest.importorskip("esptool")
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    data = bytes(2**20)
    board = dict(chip="esp32s3", size=len(data), mac="00:11:22:33:44:55", revision=2, octal=True)
    chip = type("Esp", (), dict(read_flash=lambda self, i, n: data[i:i+n]))()
    monkeypatch.setattr(flash, "matches", lambda *a: True)
    folder = flash.snapshot(chip, board, lambda _: None)
    assert flash.load_backup(folder)[1] == data
    (folder / "flash.bin").write_bytes(data[:-1] + b"x")
    with pytest.raises(ValueError, match="checksum"):
        flash.load_backup(folder)


def test_a_lost_byte_costs_one_part_of_the_backup():
    esptool = pytest.importorskip("esptool")
    data = bytes(range(256)) * 1024

    class Chip:
        """Like the real chip, it answers nothing else until a frame of the wrong length ends a broken read."""
        def __init__(self, broken):
            self.broken, self.stuck, self.reads, self.rest, self._port = broken, False, 0, [], self

        def read_flash(self, start, length):
            self.reads += 1
            if self.stuck or self.broken:
                self.broken, self.stuck, self.rest = self.broken - (not self.stuck), True, [b"old data"]
                raise esptool.FatalError("Corrupt data, expected 0x1000 bytes but received 0xfff bytes.")
            return data[start:start+length]

        def read(self, size):
            return self.rest.pop() if self.rest else b""

        def write(self, frame):
            assert not self.rest and len(frame) != 4
            self.stuck = False

        def flush_input(self):
            pass

    chip = Chip(2)
    assert flash.read(chip, 4096, 8192) == data[4096:12288] and chip.reads == 3
    chip = Chip(99)
    with pytest.raises(esptool.FatalError, match="Corrupt"):
        flash.read(chip, 0, 4096)
    assert chip.reads == 5


def factory():
    data = bytearray(b"\xff" * 2**20)
    entry = struct.pack("<HBBII16sI", 0x50AA, 0, 0, 0x10000, 0xe0000, b"factory", 0)
    data[0x8000:0x8040] = entry + b"\xeb\xeb" + b"\xff" * 14 + hashlib.md5(entry).digest()
    return bytes(data)


def single_app(name):
    """The partition table of RSED 0.24 and older."""
    rows = b"".join(struct.pack("<HBBII16sI", 0x50AA, *row, 0) for row in (
        (1, 2, 0x9000, 0x6000, b"nvs"), (1, 1, 0xf000, 0x1000, b"phy_init"), (0, 0, 0x10000, 0xf00000, name)))
    return (rows + b"\xeb\xeb" + b"\xff" * 14 + hashlib.md5(rows).digest()).ljust(4096, b"\xff")


def ota_entry(number, state=2):
    """What the bootloader stores for an app that starts. State 2 is valid."""
    sequence = struct.pack("<I", number)
    return sequence + b"\xff" * 20 + struct.pack("<II", state, zlib.crc32(sequence, 0xffffffff))


def test_follow_the_app_that_the_bootloader_starts():
    pytest.importorskip("esptool")
    from rsed.deployment.image import detector_parts
    from rsed.deployment.layout import app_slot
    table = detector_parts(N16R8, "strix_4.0")[0][0x8000:]
    first, second = (0x20000, 0x600000), (0x620000, 0x600000)
    # Read from an ESP32-S3 after its first start with this table.
    seen = bytes.fromhex("01000000" + "ff" * 20 + "020000009a984347")
    assert ota_entry(1) == seen
    empty = b"\xff" * 32
    for entries, slot in (((empty, empty), first), ((seen, empty), first), ((seen, ota_entry(2)), second),
                          ((ota_entry(3), ota_entry(2)), first), ((seen, ota_entry(2, 4)), first),
                          ((seen, ota_entry(2)[:-1] + b"x"), first), ((ota_entry(2, 0xffffffff), empty), second)):
        data = bytearray(b"\xff" * (1 << 24))
        data[0x8000:0x8000+len(table)], data[0x10000:0x10020], data[0x11000:0x11020] = table, *entries
        assert app_slot(bytes(data)) == slot
    for entries in ((seen, ota_entry(2, 1)), (seen, ota_entry(2, 0)), (seen[:-1] + b"x", empty)):
        data[0x10000:0x10020], data[0x11000:0x11020] = entries
        with pytest.raises(ValueError, match="Active OTA"):
            app_slot(bytes(data))


def test_restore_restricts_writes(tmp_path, monkeypatch):
    esptool = pytest.importorskip("esptool")
    from rsed.deployment.layout import app_slot
    source = factory()
    assert app_slot(source) == (65536, 0xe0000)
    with pytest.raises(ValueError):
        app_slot(source[:0x8030] + bytes(16) + source[0x8040:])
    board = dict(chip="esp32", mac="aa", size=len(source), revision=0, octal=False)
    (tmp_path/"flash.bin").write_bytes(source)
    (tmp_path/"board.json").write_text(json.dumps(dict(board, sha256=flash.digest(source))))
    actual = bytearray(source)
    writes = []

    def write(esp, chunks, **kwargs):
        (offset, body), = chunks
        writes.append((offset, len(body)))
        actual[offset:offset+len(body)] = body

    monkeypatch.setattr(flash, "matches", lambda _, i, buf: actual[i:i+len(buf)] == buf)
    monkeypatch.setattr(esptool, "write_flash", write)
    actual[65536+4096] = 0
    with pytest.raises(ValueError, match="different"):
        flash.restore(None, dict(board, mac="bb"), tmp_path, print)
    actual[10] = 0
    with pytest.raises(ValueError, match="outside"):
        flash.restore(None, board, tmp_path, print)
    actual[10] = 255
    assert not writes
    flash.restore(None, board, tmp_path, print)
    assert actual == source and writes == [(65536, 65536)]


@pytest.mark.parametrize("sizes", [(3, 2), (2, 3), (2, 5, 3)])
def test_restore_after_several_models(tmp_path, monkeypatch, sizes):
    """Every backup stays usable after later models of any size."""
    esptool = pytest.importorskip("esptool")
    from rsed.deployment import image
    original = bytearray(factory())
    original[65536:65536 + 0xc0000] = b"S" * 0xc0000
    actual = bytearray(original)
    board = dict(chip="esp32", mac="aa", size=len(actual), revision=0, octal=False)

    def write(esp, chunks, **kwargs):
        for offset, body in chunks:
            assert 65536 <= offset and offset + len(body) <= 65536 + 0xe0000
            actual[offset:offset+len(body)] = body

    monkeypatch.setattr(flash, "matches", lambda _, i, buf: actual[i:i+len(buf)] == buf)
    monkeypatch.setattr(esptool, "write_flash", write)
    saved = []
    for n, size in enumerate(sizes):
        folder = tmp_path / str(n)
        folder.mkdir()
        data = bytes(actual)
        (folder/"flash.bin").write_bytes(data)
        (folder/"board.json").write_text(json.dumps(dict(board, sha256=flash.digest(data))))
        saved.append((folder, data))
        body = bytes([65 + n]) * size * 65536
        monkeypatch.setattr(image, "assemble", lambda *args, body=body: (65536, body))
        flash.deploy(None, board, folder, b"model", print)
    for folder, data in saved:
        flash.restore(None, board, folder, print)
        assert actual == data


def standalone(name="demo_int8", digest=b"\x11" * 32):
    from rsed.deployment.image import HEADER, OFFSET
    data = bytearray(factory())
    data[65536:65536 + 2] = b"\xe9\x00"
    data[65536 + OFFSET:65536 + OFFSET + HEADER.size] = HEADER.pack(
        b"RSEDPCM1", 4, 4, 16000, 4, 4, 1, 0, 0, 1, name.encode(), digest)
    return bytes(data)


def firmware_app(text, project=b"blink"):
    """A minimal ESP-IDF image with one segment."""
    body = struct.pack("<I4x8x32s32s", 0xABCD5432, b"1.2", project) + text
    data = bytearray(factory())
    app = b"\xe9\x01" + bytes(22) + struct.pack("<II", 0, len(body)) + body
    data[65536:65536 + len(app)] = app
    return data


def keep(folder, data, created="20261218T141229Z", mac="aa", board=N16R8):
    folder.mkdir(parents=True)
    (folder/"flash.bin").write_bytes(data)
    (folder/"board.json").write_text(json.dumps(dict(
        board, mac=mac, size=len(data), sha256=flash.digest(data), created=created)))
    return folder


def test_name_the_model_in_each_backup(tmp_path, monkeypatch):
    from rsed.deployment.archive import builtin_hashes, contents, saved
    key = next(k for k, name in builtin_hashes().items() if name == "strix_4.0")
    assert contents(standalone()) == ("demo_int8", "11" * 32)
    assert contents(firmware_app(key.encode())) == ("strix_4.0", key)
    assert contents(firmware_app(b"")) == ("blink 1.2", "")
    # Bytes left behind the current app belong to an older firmware.
    leftover = firmware_app(b"")
    leftover[65536 + 4096:65536 + 4096 + 64] = key.encode()
    assert contents(leftover) == ("blink 1.2", "")
    assert contents(b"\xff" * 2**20) == ("", "")

    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    keep(flash.backups() / "a", standalone("old"), "20261218T141229Z")
    keep(flash.backups() / "b", standalone("new"), "20261219T141229Z")
    (keep(flash.backups() / "c", standalone("cut")) / "flash.bin").write_bytes(b"short")
    (flash.backups() / "d").mkdir()
    assert [item.name for item in saved()] == ["new", "old"]
    assert saved()[1].created.timestamp() == 1797603149


def test_identical_flash_is_backed_up_once(tmp_path, monkeypatch):
    pytest.importorskip("esptool")
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    data = factory()
    board = dict(chip="esp32s3", mac="aa", size=len(data), revision=2, octal=True)
    chip = type("Esp", (), dict(flash_md5sum=lambda self, i, n: hashlib.md5(data[i:i+n]).hexdigest(),
                                read_flash=lambda self, i, n: (n == flash.READ and reads.append(1)) or data[i:i+n]))()
    reads = []
    from rsed.deployment.jobs import back_up
    result = back_up(chip, board, "COM8", print)
    first = flash.backups() / result["folder"]
    assert not result["reused"] and not result["blank"]
    again = back_up(chip, board, "COM8", print)
    assert again["reused"] and again["folder"] == result["folder"] and len(reads) == 1
    current = flash.checksums(chip, data)
    assert flash.saved_copy(dict(board, mac="bb"), current) is None
    (first/"flash.bin").write_bytes(bytes(len(data)))
    assert flash.saved_copy(board, current) is None
    data = bytes(b"\xff") * len(data)
    assert back_up(chip, board, "COM8", print)["blank"] and len(reads) == 1

    # A failed save must not leave a folder that looks like a backup.
    def full(path, body):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(flash, "save", full)
    with pytest.raises(OSError, match="No space"):
        flash.snapshot(chip, board, print)
    assert [p.name for p in flash.backups().iterdir()] == [first.name]


def test_rename_and_remove_stay_inside_the_backup_folder(tmp_path, monkeypatch):
    from dataclasses import replace
    from rsed.deployment import archive
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    folder = keep(flash.backups()/"a", standalone())
    archive.rename(archive.saved()[0], "  Before   demo ")
    item = archive.saved()[0]
    assert item.label == "Before demo" and flash.load_backup(folder)[0]["label"] == "Before demo"
    with pytest.raises(ValueError, match="60 characters"):
        archive.rename(item, "x" * 61)
    outside = keep(tmp_path/"elsewhere", standalone())
    for bad in (outside, flash.backups(), flash.backups()/"missing"):
        with pytest.raises(ValueError, match="not in the backup folder"):
            archive.remove(replace(item, folder=bad))
    (flash.backups()/"link").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="not in the backup folder"):
        archive.remove(replace(item, folder=flash.backups()/"link"))
    archive.remove(item)
    assert not folder.exists() and (outside/"flash.bin").is_file()


def test_backup_manager(tmp_path, monkeypatch):
    import asyncio
    pytest.importorskip("textual")
    from rsed.deployment import jobs
    from rsed.tui import backups as panel, connection
    from rsed.tui.app import RsedApp
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    monkeypatch.setattr(connection, "board_mac", lambda port: "aa")
    base = flash.backups()
    keep(base/"1", standalone("mine"), "20261218T141229Z")
    keep(base/"2", standalone("mine"), "20261218T151229Z")
    keep(base/"3", standalone("other"), "20261219T141229Z", mac="bb")
    older_build = bytearray(standalone("mine"))
    older_build[70000] ^= 1
    keep(base/"0", older_build, "20261217T141229Z")
    opened = []
    monkeypatch.setattr(panel, "open_folder", opened.append)
    monkeypatch.setattr(jobs, "run", lambda *args, **kwargs: pytest.fail("the manager must not touch the board"))

    async def exercise():
        app = RsedApp(store="check", port="manual", lang="vi")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("5")
            assert await pilot.click("#restore-firmware")
            await pilot.pause()
            manager = app.screen
            assert [item.folder.name for item in manager.items] == ["2", "1", "0", "3"]
            for button in manager.query("Button"):
                assert button.region.bottom <= 24 and button.region.right <= 80
            await pilot.press("o", "r")
            app.screen.query_one("Input").value = "Trước khi thử"
            await pilot.press("enter")
            await pilot.pause()
            assert opened == [base/"2"] and manager.items[0].label == "Trước khi thử"
            await pilot.press("i")
            assert "aa" in app.screen.body.plain and str(base/"2") in app.screen.body.plain
            await pilot.press("escape", "delete")
            assert "giống hệt" in app.screen.detail
            await pilot.press("escape")
            assert (base/"2").is_dir()
            await pilot.press("delete")
            assert await pilot.click("#delete-backup")
            await pilot.pause()
            assert not (base/"2").exists() and [item.folder.name for item in manager.items] == ["1", "0", "3"]
            await pilot.press("delete")
            assert "phiên bản firmware khác" in app.screen.detail
            await pilot.press("escape", "down", "down", "delete")
            assert "duy nhất" in app.screen.detail
            await pilot.press("escape", "enter")
            assert app.screen is manager  # This copy belongs to another board.
            monkeypatch.setattr(jobs, "run", lambda action, port, watch, **kwargs: dict(
                folder="", blank=False, port="manual", board={}))
            await pilot.press("up", "enter")
            await pilot.pause()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.screen.query("#backup-yes") and "mine" in app.screen.detail

    asyncio.run(exercise())


def test_switch_models_from_the_detector_page(tmp_path, monkeypatch):
    import asyncio
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.adapters.quantize import convert
    from rsed.demo import PACKAGE
    from rsed.deployment import jobs
    from rsed.deployment.archive import builtin_hashes
    from rsed.packages import install_package
    from rsed.tui import connection, firmware
    from rsed.tui.app import RsedApp
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path/"models"))
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    monkeypatch.setattr(connection, "board_mac", lambda port: "aa")
    doc, _ = convert(install_package(PACKAGE))
    bundle = next(key for key, name in builtin_hashes().items() if name == "strix_4.0")
    strix = dict(detector="Strix 4.0", bundle_sha256=bundle, model_ok="1", serial_port="manual",
                 hazards=[], sites=[], mic="none")
    custom = dict(detector="Standalone INT8", standalone="1", model_id=doc["id"], model_ok="1", usb_invoke="1",
                  chip="esp32s3", model_sha256=doc["artifacts"][doc["model"]], serial_port="manual")
    old = keep(flash.backups()/"1", firmware_app(bundle.encode()), "20261218T141229Z")
    new = keep(flash.backups()/"2", firmware_app(bundle.encode()), "20261218T151229Z")
    keep(flash.backups()/"3", firmware_app(bundle.encode()), "20261219T141229Z", mac="bb")
    calls = []

    def run(action, port, watch, **kw):
        calls.append((action, kw.get("folder")))
        return dict(folder="saved" if action == "backup" else "", blank=False, port=port, board={})

    monkeypatch.setattr(jobs, "run", run)
    monkeypatch.setattr(firmware, "identity", lambda port: strix if ("restore", new) in calls else custom)

    async def exercise():
        app = RsedApp(store="check", port="manual", lang="en")
        async with app.run_test(size=(80, 24)) as pilot:
            def row(name):
                return str(app.query_one("#models").get_row(name)[1])

            async def settle():
                await pilot.pause()
                await app.workers.wait_for_complete()
                await pilot.pause()

            grid = app.query_one("#models")
            await pilot.press("2")
            assert (row("strix_4.0"), row("strix_3.5"), row(doc["id"])) == ("Backup", "Can install", "INT8")
            assert "rsed_demo_tone" not in grid.rows  # The INT8 copy stands in for it.

            app.device_result(custom)
            assert row(doc["id"]) == "Running"
            grid.move_cursor(row=grid.get_row_index("strix_4.0"))
            await pilot.press("f")
            await settle()
            assert doc["id"] in app.screen.title_text and "strix_4.0" in app.screen.detail
            assert app.focused.id == "backup-yes" and calls == [("check", None)]
            await pilot.press("enter")
            await settle()
            assert calls == [("check", None), ("backup", None), ("restore", new)] and old.exists()
            await pilot.press("escape")
            await pilot.pause()
            assert row("strix_4.0") == "Running" and row(doc["id"]) == "Has run · ESP32-S3"

            calls.clear()
            grid.move_cursor(row=grid.get_row_index("strix_4.0"))
            await pilot.press("f")
            await pilot.pause()
            assert app.screen is app.screen_stack[0] and not calls

            # The same name from another bundle is not the packaged detector.
            app.device_result(dict(strix, bundle_sha256="0" * 64))
            assert app.board_model() is None and row("strix_4.0") == "Has run · ESP32-S3"
            app.device_result(dict(custom, model_ok="0"))
            assert row(doc["id"]) == "Has run · ESP32-S3"

            app.use_model("rsed_demo_tone")
            assert row("rsed_demo_tone") == "FP32" and app.highlighted_model() == "rsed_demo_tone"
            await pilot.press("f")
            await pilot.pause()
            assert app.screen is app.screen_stack[0] and not calls
            app.use_model("strix_4.0")
            app.device_result(dict(custom, chip="esp32c3"))  # The packaged firmware needs an ESP32-S3.
            assert row("strix_3.5") == "PC only"
            grid.move_cursor(row=grid.get_row_index("strix_3.5"))
            await pilot.press("f")
            await pilot.pause()
            assert app.screen is app.screen_stack[0] and not calls

            # Without esptool the app says how to get it before it asks anything.
            app.device_result(custom)
            monkeypatch.setattr(firmware, "find_spec", lambda name: None)
            for name in ("strix_3.5", "strix_4.0"):  # One would install, the other would restore a backup.
                grid.move_cursor(row=grid.get_row_index(name))
                await pilot.press("f")
                await pilot.pause()
                assert "esptool" in app.screen.title_text and "uv pip install --python" in app.screen.body.plain
                await pilot.press("escape")
                await pilot.pause()
            assert not calls
            monkeypatch.undo()
            monkeypatch.setattr(firmware, "identity", lambda port: custom)
            monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path/"models"))
            grid.move_cursor(row=grid.get_row_index(doc["id"]))
            await pilot.press("f")
            await settle()
            assert app.screen.query("#change-audio") and not calls  # Already installed on this board.

    asyncio.run(exercise())


def test_choose_the_firmware_and_the_layout_of_a_board():
    from rsed.deployment.image import detector_build
    for changes, build in (
            ({}, ("esp32s3-psram", 16)), (dict(size=1 << 25), ("esp32s3-psram", 16)), (dict(size=1 << 23), ("esp32s3-psram", 8)),
            (dict(octal=False), ("esp32s3", 16)), (dict(octal=False, size=1 << 22), ("esp32s3", 4)),
            (dict(chip="esp32", octal=False, cores=2), ("esp32", 16)), (dict(chip="esp32", octal=False, size=1 << 22), ("esp32", 4)),
            (dict(chip="esp32", octal=False, cores=1), None), (dict(size=1 << 21), None), (dict(octal_flash=True), None),
            (dict(chip="esp32c3", octal=False), None), (dict(chip="esp32s2", octal=False), None)):
        assert detector_build(dict(N16R8, **changes)) == build, changes


@pytest.mark.parametrize("board", [
    N16R8, dict(N16R8, size=1 << 23), dict(N16R8, octal=False, size=1 << 23), dict(N16R8, octal=False, size=1 << 22),
    dict(chip="esp32", mac="aa", size=1 << 22, revision=300, octal=False, cores=2)],
    ids=lambda board: f"{board['chip']}-{board['size'] >> 20}{'-psram' * board['octal']}")
def test_install_on_blank_and_foreign_boards(tmp_path, monkeypatch, board):
    """Start from nothing, from another layout and from RSED, then bring the old flash back."""
    esptool = pytest.importorskip("esptool")
    from rsed.deployment.archive import builtin_hashes, contents
    from rsed.deployment.image import boot_offset, detector_chunks, detector_manifest, detector_parts
    from rsed.deployment.layout import app_slot
    bundles = detector_manifest()["bundles"]
    assert {bundle: name for name, bundle in bundles.items()} == builtin_hashes()
    for name, bundle in bundles.items():
        data = bytearray(firmware_app(b""))
        data[65536:] = detector_parts(board, name)[1]
        data[0x8000:0x8020] = struct.pack("<HBBII16sI", 0x50AA, 0, 0, 0x10000, len(data) // 4096 * 4096 - 0x10000, b"factory", 0)
        data[0x8030:0x8040] = hashlib.md5(data[0x8000:0x8020]).digest()
        assert contents(bytes(data)) == (name, bundle)
    head, app = detector_parts(board, "strix_4.0")
    boot, table, start = head[:0x8000], head[0x8000:], boot_offset(board)
    with pytest.raises(ValueError, match="at least 4 MB"):
        detector_parts(dict(board, chip="esp32c3"), "strix_4.0")

    actual, writes = bytearray(), []

    def write(esp, chunks, **kwargs):
        for offset, body in chunks:
            assert not offset % 4096 and not len(body) % 4096
            writes.append((offset, len(body)))
            actual[offset:offset+len(body)] = body

    monkeypatch.setattr(flash, "matches", lambda _, i, buf: actual[i:i+len(buf)] == buf)
    monkeypatch.setattr(esptool, "write_flash", write)

    blank = flash.blank(board["size"])
    foreign = bytearray(blank)
    foreign[start:start+4], foreign[0x8000:0x8020], foreign[0x200000:0x200100] = b"\xe9old", bytes(32), bytes(256)
    ours = bytearray(blank)
    ours[:len(boot)], ours[0x8000:0x8000+len(table)], ours[0x9000:0x9010] = boot, table, b"settings saved  "
    ours[0x12000:0x12010], ours[0x20000:0x120000] = b"network settings", b"\xe9" + bytes(0xfffff)
    # An update that has not confirmed itself can still be undone by the bootloader.
    updated = bytearray(ours)
    updated[0x10000:0x10020] = ota_entry(2, 1)
    # RSED 0.24 had one app of 15 MiB. A board of another project can have settings at the same place.
    older = bytearray(ours)
    older[0x8000:0x9000], older[0x10000:0x120000] = single_app(b"factory"), b"\xe9" + bytes(0x10ffff)
    other = bytearray(older)
    other[0x8000:0x9000] = single_app(b"other")
    # The bootloader of a smaller flash cannot reach the whole layout.
    smaller = bytearray(ours)
    smaller[start+3] ^= 0x10

    for name, before, boot_area, settings in (
            ("blank", blank, True, ()), ("foreign", bytes(foreign), True, ()), ("ours", bytes(ours), False, (0x9000, 0x12000)),
            ("updated", bytes(updated), True, (0x9000, 0x12000)), ("smaller", bytes(smaller), True, (0x9000, 0x12000)),
            ("older", bytes(older), True, (0x9000,)), ("other", bytes(other), True, ())):
        if name in ("older", "other") and board != N16R8:
            continue
        actual[:], writes[:] = before, []
        folder = None if name == "blank" else keep(tmp_path/name, before, board=board)
        assert (len(detector_chunks(board, before, "strix_4.0")) > 1) == boot_area
        flash.install(None, board, folder, "strix_4.0", print)
        assert contents(bytes(actual)) == ("strix_4.0", bundles["strix_4.0"]) and app_slot(actual)
        assert actual[0x20000:0x20000+len(app)] == app and actual[:len(boot)] == boot
        assert actual[0x8000:0x8000+len(table)] == table and actual[0x10000:0x12000] == b"\xff" * 0x2000
        assert (writes[-1][0] == 0) == boot_area
        for start in (0x9000, 0x12000):
            kept = before[start:start+16] if start in settings else b"\xff" * 16
            assert actual[start:start+16] == kept, name
        if not boot_area:
            assert actual[:0x20000] == before[:0x20000]
        if not folder:
            continue
        if boot_area:
            count = len(writes)
            with pytest.raises(ValueError, match="outside"):
                flash.restore(None, board, folder, print)
            assert len(writes) == count
        flash.restore(None, board, folder, print, everything=boot_area)
        assert actual == before

    # The user can decline a backup. The write must still keep what the same board holds.
    reads = []

    def read(self, offset, size):
        reads.append(size)
        return bytes(actual[offset:offset+size])

    chip = type("Esp", (), dict(read_flash=read))()
    for before in (bytes(foreign), bytes(ours)):
        actual[:], writes[:] = before, []
        with pytest.raises(ValueError, match="Another board"):
            flash.install(chip, board, None, "strix_4.0", print, dict(board, mac="bb"))
        with pytest.raises(ValueError, match="changed since backup"):
            flash.install(chip, board, None, "strix_4.0", print)
        assert not writes
        flash.install(chip, board, None, "strix_4.0", print, board)
        assert contents(bytes(actual))[0] == "strix_4.0" and sum(reads) < 2 * 65536
        if before[0x8000:0x8000+len(table)] == table:
            assert actual[:0x20000] == before[:0x20000]
            end = 0x20000 + len(app)
            assert actual[end:] == before[end:]


def test_alerts_that_the_board_saves_do_not_change_a_backup(tmp_path, monkeypatch):
    """The board writes to its alert partition at any time, also between a backup and the next write."""
    esptool = pytest.importorskip("esptool")
    from rsed.deployment.image import detector_parts
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    board = N16R8
    head, app = detector_parts(board, "strix_4.0")
    source = bytearray(flash.blank(board["size"]))
    source[:len(head)], source[0x20000:0x20000+len(app)] = head, app
    folder = keep(flash.backups() / "a", bytes(source))
    actual = bytearray(source)

    def write(esp, chunks, **kwargs):
        for offset, body in chunks:
            actual[offset:offset+len(body)] = body

    monkeypatch.setattr(esptool, "write_flash", write)
    chip = type("Esp", (), dict(flash_md5sum=lambda self, i, n: hashlib.md5(actual[i:i+n]).hexdigest(),
                                read_flash=lambda self, i, n: bytes(actual[i:i+n])))()
    actual[0xc20000:0xc20008] = b"an alert"
    assert flash.saved_copy(board, flash.checksums(chip, bytes(actual))) == folder
    flash.install(chip, board, folder, "strix_3.5", print)
    flash.restore(chip, board, folder, print)
    assert actual[0xc20000:0xc20008] == b"an alert" and actual[0x20000:0xc20000] == source[0x20000:0xc20000]
    flash.restore(chip, board, folder, print, everything=True)
    assert actual == source
    for changed in (0x9000, 0x12000, 0xc60000):  # Settings, and the flash behind the alerts.
        actual[:] = source
        actual[changed] = 0
        assert flash.saved_copy(board, flash.checksums(chip, bytes(actual))) is None
        with pytest.raises(ValueError, match="changed since backup"):
            flash.install(chip, board, folder, "strix_3.5", print)


def test_erase_needs_a_backup_or_an_explicit_choice(tmp_path, monkeypatch):
    esptool = pytest.importorskip("esptool")
    board = dict(chip="esp32s3", mac="aa", size=2**20, revision=2, octal=True)
    actual, erased = bytearray(factory()), []

    def clear(esp):
        erased.append(1)
        actual[:] = flash.blank(len(actual))

    monkeypatch.setattr(flash, "matches", lambda _, i, buf: actual[i:i+len(buf)] == buf)
    monkeypatch.setattr(esptool, "erase_flash", clear)
    folder = keep(tmp_path/"copy", factory())
    (folder/"board.json").write_text(json.dumps(dict(board, sha256=flash.digest(factory()))))
    actual[70000] = 0
    for source, unsaved in ((folder, None), (None, None), (None, dict(board, mac="bb"))):
        with pytest.raises(ValueError):
            flash.erase(None, board, source, print, unsaved)
    assert not erased
    flash.erase(None, board, None, print, board)
    assert erased and actual == flash.blank(len(actual))
    actual[:] = factory()
    flash.erase(None, board, folder, print)
    assert len(erased) == 2
    monkeypatch.setattr(esptool, "erase_flash", lambda esp: None)
    actual[:] = factory()
    with pytest.raises(ValueError, match="not empty"):
        flash.erase(None, board, folder, print)


def test_erase_board_asks_twice_without_a_backup(tmp_path, monkeypatch):
    import asyncio
    pytest.importorskip("textual")
    from rsed.deployment import jobs
    from rsed.tui import connection, firmware
    from rsed.tui.app import RsedApp
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    monkeypatch.setattr(connection, "board_mac", lambda port: "aa")
    s3 = dict(chip="esp32s3", octal=True, size=1 << 24, mac="aa")
    calls, ready = [], dict(folder="", port="manual", blank=False, boot=False, board=s3)

    def run(action, port, watch, **kwargs):
        calls.append((action, *kwargs.values()))
        return dict(ready, folder="fresh") if action == "backup" else dict(ready)

    monkeypatch.setattr(jobs, "run", run)
    strix = dict(detector="Strix 4.0", serial_port="manual", hazards=[], sites=[])
    monkeypatch.setattr(firmware, "identity", lambda port: strix)

    async def exercise():
        app = RsedApp(store="check", port="manual", lang="en")
        async with app.run_test(size=(80, 24)) as pilot:
            async def click(key):
                assert await pilot.click("#" + key)
                await pilot.pause()
                await app.workers.wait_for_complete()
                await pilot.pause()

            await pilot.press("5")
            for answer, source in (("backup-yes", [("backup",), ("erase", "fresh")]), ("backup-no", [("erase", s3)])):
                calls.clear()
                app.device_result(strix)
                await pilot.pause()
                await click("erase-board")
                assert "Strix 4.0" in app.screen.title_text and "Erase the bootloader" in app.screen.detail
                await click(answer)
                assert "Erase the whole board?" in app.screen.title_text and app.focused.id == "cancel"
                assert ("No backup will be saved" in app.screen.detail) == (answer == "backup-no")
                assert calls == [("check",)]
                await pilot.press("escape")
                assert calls == [("check",)] and app.board_info
                await click("erase-board")
                await click(answer)
                await click("write-now")
                assert calls[2:] == source and "Board erased" in app.screen.title_text and not app.board_info
                await pilot.press("escape")
                await pilot.pause()

            calls.clear()
            ready.update(folder="copy", board=dict(s3, chip="esp32c3"))
            await click("erase-board")
            assert "already has a backup" in app.screen.detail and "no bootloader for this board" in app.screen.detail
            await click("write-now")
            assert calls == [("check",), ("erase", "copy")]
            await pilot.press("escape")
            await pilot.pause()
            ready.update(folder="", blank=True)
            await click("erase-board")
            assert "already empty" in app.screen.body.plain and calls[-1] == ("check",)

    asyncio.run(exercise())


def test_install_and_whole_flash_restore_ask_first(tmp_path, monkeypatch):
    import asyncio
    pytest.importorskip("textual")
    from rsed.deployment import archive, jobs
    from rsed.deployment.image import detector_manifest
    from rsed.tui import connection, firmware
    from rsed.tui.app import RsedApp
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    monkeypatch.setattr(connection, "board_mac", lambda port: "aa")
    strix = dict(detector="Strix 4.0", bundle_sha256=detector_manifest()["bundles"]["strix_4.0"], model_ok="1",
                 serial_port="manual", hazards=[], sites=[], mic="none")
    calls, ready = [], dict(folder="", port="manual", blank=True, boot=True, keeps=False, board=dict(mac="aa"))

    def run(action, port, watch, folder=None, block=None, model=None, unsaved=None):
        calls.append((action, folder or unsaved))
        if action == "check":
            return dict(ready)
        assert model == ("strix_4.0" if action == "install" else None)
        if action == "backup":
            return dict(ready, folder="fresh", reused=False)
        if action == "install":
            return dict(info=strix)
        if action == "restore":
            raise RuntimeError(flash.OUTSIDE)

    monkeypatch.setattr(jobs, "run", run)
    monkeypatch.setattr(firmware, "identity", lambda port: {})

    async def exercise():
        app = RsedApp(store="check", port="manual", lang="en")
        async with app.run_test(size=(80, 24)) as pilot:
            async def click(key):
                assert await pilot.click("#" + key)
                await pilot.pause()
                await app.workers.wait_for_complete()
                await pilot.pause()

            async def choose():
                await pilot.press("2")
                grid.move_cursor(row=grid.get_row_index("strix_4.0"))
                await pilot.press("f")
                await pilot.pause()
                await app.workers.wait_for_complete()
                await pilot.pause()

            grid = app.query_one("#models")
            await pilot.press("2")
            assert str(grid.get_row("strix_4.0")[1]) == str(grid.get_row("strix_3.5")[1]) == "Can install"
            app.device_result(dict(standalone="1", model_id="x", chip="esp32c3"))
            assert str(grid.get_row("strix_4.0")[1]) == "PC only"
            app.device_result({})

            # A blank or saved board needs one confirmation. Any other board also needs a decision about the backup.
            board = ready["board"]
            for saved, blank, boot, keeps, answer, words, expected in (
                    ("", True, True, False, "write-now", "blank", [("install", None)]),
                    ("copy", False, True, False, "write-now", "clears settings", [("install", "copy")]),
                    ("copy", False, True, True, "write-now", "settings stay", [("install", "copy")]),
                    ("", False, False, False, "backup-yes", "Replace the current app", [("backup", None), ("install", "fresh")]),
                    ("", False, False, False, "backup-no", "Without a backup", [("install", board)])):
                ready.update(blank=blank, boot=boot, keeps=keeps, folder=saved)
                await choose()
                assert words in app.screen.detail and calls == [("check", None)]
                assert bool(app.screen.query("#backup-yes")) == answer.startswith("backup")
                assert ("already has a backup" in app.screen.detail) == bool(saved)
                await pilot.press("escape")
                assert calls == [("check", None)]
                await choose()
                await click(answer)
                assert calls[2:] == expected and "strix_4.0 is running" in app.screen.body.plain
                await pilot.press("escape", "2")
                assert str(grid.get_row("strix_4.0")[1]) == "Running"
                calls.clear()
                app.device_result({})

            # A build without the microphone can be updated. A backup of that old build must not win over the new one.
            old = {key: value for key, value in strix.items() if key != "mic"}
            copy = archive.Backup(flash.backups(), dict(chip="esp32s3", octal=True, size=1 << 24), "strix_4.0", "")
            ready.update(blank=False, boot=False, folder="copy")
            with monkeypatch.context() as patch:
                patch.setattr(app, "board_backup", lambda name: copy)
                app.device_result(old)
                assert str(grid.get_row("strix_4.0")[1]) == "Running · F updates"
                await choose()
                await click("write-now")
                assert calls == [("check", None), ("install", "copy")]
                await pilot.press("escape")
                assert str(grid.get_row("strix_4.0")[1]) == "Running"
                await choose()
                assert len(calls) == 2 and app.screen is app.screen_stack[0]
            calls.clear()
            ready.update(folder="")

            async def restore(answer):
                calls.clear()
                await pilot.press("5")
                await click("restore-firmware")
                await pilot.press("enter")
                await pilot.pause()
                await app.workers.wait_for_complete()
                await pilot.pause()
                await click(answer)

            folder = keep(flash.backups()/"zz", standalone("mine"), "20261220T141229Z")
            await restore("backup-no")
            assert calls == [("check", None), ("restore", folder)] and "Nothing was written" in app.screen.detail
            await pilot.press("escape")
            assert len(calls) == 2
            await restore("backup-yes")
            await click("restore-all")
            assert calls == [("check", None), ("backup", None), ("restore", folder), ("restore-all", folder)]
            assert "Restored" in app.screen.title_text
            await pilot.press("escape")
            ready.update(blank=True, folder="")  # Nothing to keep, so write the whole backup at once.
            await restore("write-now")
            assert calls == [("check", None), ("restore-all", folder)] and "Restored" in app.screen.title_text

    asyncio.run(exercise())


def test_every_firmware_message_has_a_vietnamese_text():
    import ast
    from pathlib import Path
    pytest.importorskip("textual")
    import rsed
    from rsed.tui.i18n import Translator
    tr, missing = Translator("vi"), []
    root = Path(rsed.__file__).parent
    for path in (*(root/"deployment").glob("*.py"), root/"adapters/waveform_board.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "id", getattr(node.func, "attr", ""))
            args = node.args[1:2] if name == "require" else node.args[:1] if name in ("ValueError", "RuntimeError", "progress") else []
            for text in [branch for arg in args for branch in ((arg.body, arg.orelse) if isinstance(arg, ast.IfExp) else (arg,))]:
                while isinstance(text, ast.BinOp):  # A fixed sentence followed by device details.
                    text = text.left
                if isinstance(text, ast.Constant) and tr.error(text.value) == text.value:
                    missing.append(f"{path.name}:{node.lineno} {text.value}")
    assert [line for line in missing if "Unknown operation" not in line] == []


def test_connection_failure_is_one_actionable_line(monkeypatch):
    esptool = pytest.importorskip("esptool")
    pytest.importorskip("textual")
    from rsed.tui.i18n import Translator

    def fail(**kwargs):
        raise esptool.FatalError("Failed to connect to ESP32-S3: No serial data received.\nFor troubleshooting steps visit: https://x")
    monkeypatch.setattr(esptool, "connect_esp", fail)
    with pytest.raises(RuntimeError) as error:
        with flash.connection("/dev/ttyACM0"):
            pass
    text = Translator("vi").error(str(error.value))
    assert "giữ nút BOOT" in text and text.endswith("No serial data received.") and "\n" not in text


def test_packaged_images():
    pytest.importorskip("esptool")
    from rsed.deployment.image import firmware, IMAGES
    profiles = json.loads((IMAGES / "images.json").read_text())
    assert {"esp32", "esp32s3", "esp32s3-octal", "esp32c3"} <= profiles.keys()
    for profile in profiles:
        chip = profile.split("-")[0]
        raw = (IMAGES / (profile + ".bin")).read_bytes()
        rev = int.from_bytes(raw[15:17], "little")
        assert b"usb_invoke 1" in raw
        assert firmware(dict(chip=chip, octal=profile.endswith("-octal"), revision=rev)) == raw
    with pytest.raises(ValueError, match="No firmware"):
        firmware(dict(chip="esp8266", octal=False, revision=0))


def test_int8_block(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    from rsed.demo import PACKAGE, FOLDER
    from rsed.adapters.quantize import convert
    from rsed.packages import install_package
    from rsed.deployment.image import HEADER, pack
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "models"))
    doc = install_package(PACKAGE)
    with pytest.raises(ValueError, match="Convert to INT8"):
        pack(doc)
    doc, _ = convert(doc)
    blob = pack(doc)
    values = HEADER.unpack_from(blob)
    assert HEADER.size == 144
    assert values[0] == b"RSEDPCM1"
    assert values[2:8] == (16000, 8000, 800, 800, 1, 15200)
    assert flash.digest(blob[144:144+values[1]]) == values[-1].hex()
    assert HEADER.unpack_from(pack(doc, FOLDER / "quiet.wav"))[2] == 8000
    from rsed.deployment.image import OFFSET, saved_block
    original = bytearray(factory())
    pos = 65536 + OFFSET
    original[pos:pos + len(blob)] = blob
    assert saved_block(original, doc) == blob
    original[pos + HEADER.size] ^= 1
    with pytest.raises(ValueError, match="checksum"):
        saved_block(original, doc)


def test_inference_requires_progress(monkeypatch):
    from types import SimpleNamespace
    from rsed.deployment import jobs
    monkeypatch.setattr(jobs.time, "sleep", lambda _: None)
    reading = dict(standalone="1", model_ok="1", model_sha256="abc", windows="2", uptime_ms="300", hop_us="100000")
    board = SimpleNamespace(info=lambda: reading)
    with pytest.raises(ValueError, match="No new"):
        jobs.check_progress(board, reading)
    with pytest.raises(ValueError, match="checksum"):
        jobs.check_progress(board, reading, "def")
    board.info = lambda: dict(reading, windows="22", uptime_ms="2300")
    assert jobs.check_progress(board, reading, "abc")["previous_windows"] == "2"


def test_desktop_flash_flow(tmp_path, monkeypatch):
    import asyncio
    pytest.importorskip("textual")
    pytest.importorskip("ai_edge_litert")
    from rsed.tui.app import RsedApp
    from rsed.demo import PACKAGE
    from rsed.packages import install_package
    from rsed.adapters.quantize import convert
    from rsed.deployment import jobs, image
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "models"))
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    doc, _ = convert(install_package(PACKAGE))
    folder = flash.backups()/"test"
    folder.mkdir(parents=True)
    data = factory()
    meta = dict(chip="esp32", mac="aa", revision=0, octal=False, size=len(data),
                sha256=flash.digest(data), created="now")
    (folder/"flash.bin").write_bytes(data)
    (folder/"board.json").write_text(json.dumps(meta))
    calls = []

    def run(action, port, watch, **kwargs):
        calls.append(action)
        if action in ("backup", "check"):
            return dict(folder=str(folder), board=meta, port="manual", blank=False)
        assert str(kwargs["folder"]) == str(folder)
        if action == "restore":
            return meta
        assert kwargs["block"].startswith(b"RSEDPCM1")
        return dict(info=dict(identity(port), windows="32", hits="20", previous_windows="11",
                              peak_us="500", hop_us="100000"))

    from rsed.tui import firmware
    def identity(port):
        if calls and calls[-1] == "deploy":
            return dict(detector="Standalone INT8", standalone="1", model_id=doc["id"], model_ok="1",
                        usb_invoke="1", model_sha256=doc["artifacts"][doc["model"]], serial_port=port)
        return dict(serial_port=port)

    monkeypatch.setattr(firmware, "identity", identity)
    monkeypatch.setattr(jobs, "run", run)
    monkeypatch.setattr(image, "assemble", lambda *args: (65536, b"example"))

    async def exercise():
        app = RsedApp(store="check", model=doc["id"], port="manual", lang="vi")
        async with app.run_test(size=(80, 24)) as pilot:
            async def click(key):
                assert await pilot.click("#"+key)
                await pilot.pause()
                await app.workers.wait_for_complete()
                await pilot.pause()

            await pilot.press("5")
            await click("backup-firmware")
            await click("backup-now")
            assert str(folder) in app.screen.body.plain
            await pilot.press("escape", "8")
            await click("deploy-model")
            await click("flash-demo")
            await pilot.press("escape")
            assert calls == ["backup", "check"]
            await click("deploy-model")
            await click("flash-demo")
            app.model = "strix_4.0"
            await click("write-now")
            assert app.model == doc["id"] and app.board_model() == doc["id"]
            assert app.page == 5 and "thành công" in app.screen.title_text
            assert doc["id"] in app.screen.body.plain
            await pilot.press("escape")
            assert "sha256" not in str(app.query_one("#device").content)
            await click("board-details")
            assert "11 → 32" in app.screen.body.plain
            await pilot.press("escape", "8")
            assert "Đã nạp" in str(app.query_one("#deploy-model").label)
            await click("deploy-model")
            assert "Không nạp lại" in app.screen.title_text
            assert calls[-1] == "deploy"
            await pilot.press("escape", "5")
            await pilot.press("escape")
            await click("restore-firmware")
            await pilot.press("enter")
            await pilot.pause()
            await app.workers.wait_for_complete()
            await pilot.pause()
            await click("write-now")
            assert "SHA-256" not in app.screen.body.plain
            assert calls == ["backup", "check", "check", "deploy", "check", "restore"]

    asyncio.run(exercise())


def test_pinned_model_needs_matching_graph_and_usb():
    from rsed.adapters.waveform_board import compatible, installed
    doc = dict(id="demo", model="graph", artifacts={"graph": "123"})
    info = dict(standalone="1", model_id="demo", model_sha256="123", model_ok="1")
    assert installed(doc, info) and not compatible(doc, info)
    info.update(usb_invoke="1")
    assert compatible(doc, info)
    for change in (dict(model_id="other"), dict(model_sha256="456"), dict(model_ok="0")):
        assert not compatible(doc, dict(info, **change))
    assert compatible(doc, {"waveform": "1"})


def test_paired_portable_events_keep_separate_indexes():
    from rsed.tui.comparison import portable_alerts
    from rsed.tui.events import group_events

    a = dict(start_s=0, end_s=1, label="a")
    b = dict(start_s=0, end_s=2, label="b")
    rows = portable_alerts(dict(pc=dict(events=[a, b]), board=dict(events=[b])))
    assert [row.verdict for row in rows] == ["PC only", "Match"]
    assert group_events(rows, "board")[0].hits[0].event_index == 0
    assert group_events(rows, "pc")[1].hits[0].event_index == 1


def test_hybrid_queue_benchmark_and_comparison(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    import numpy as np
    from contextlib import contextmanager
    from threading import Event
    from rsed.adapters.external import output_path
    from rsed.adapters.quantize import convert
    from rsed.adapters.waveform_board import BoardWaveform
    from rsed.comparisons.engine import inventory
    from rsed.demo import FOLDER, PACKAGE
    from rsed.packages import install_package
    from rsed.recordings import RecordingStore, write_json
    from rsed.recordings.benchmarks import collect, unpack
    from rsed.recordings.dataset import scan
    from rsed.recordings.dataset_runs import run_dataset
    from rsed.tui import services
    from rsed.tui.batch import Queue, Runner

    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    doc, _ = convert(install_package(PACKAGE))
    name = doc["id"]
    store = RecordingStore("demo", tmp_path/"data", tmp_path/"labels")
    slug = store.prepare(FOLDER/"tone.wav", parts=1)
    write_json(store.labels / (slug + ".json"), {"events": [dict(hazard="alarm", start=0, end=1)]})

    class Board:
        def info(self):
            return dict(standalone="1", model_id=name, model_ok="1", usb_invoke="1", arena="1234",
                        model_sha256=doc["artifacts"][doc["model"]])

    @contextmanager
    def connected(port):
        yield port, Board()

    calls = []

    def infer(adapter, x):
        calls.append(x.shape)
        scale, zero = adapter.source["quantization"]
        samples = np.clip(np.rint(x / scale) + zero, -128, 127).astype(np.int8)
        adapter.reference.set_tensor(adapter.source["index"], samples)
        adapter.reference.invoke()
        adapter.times.append(0.1)
        scale, zero = adapter.target["quantization"]
        return (adapter.reference.get_tensor(adapter.target["index"]).astype(np.float32) - zero) * scale

    monkeypatch.setattr(services, "connected", connected)
    monkeypatch.setattr(BoardWaveform, "infer", infer)
    queue = Queue(store)
    queue.add([slug], name, True)
    Runner(queue, "manual", Event(), {}, lambda *_: None).run(queue.tasks)
    assert queue.tasks[0].state == "Done" and len(calls) == 10
    assert output_path(store, slug, doc).is_file() and output_path(store, slug, doc, "board").is_file()
    assert len(inventory(store)[0]) == 2
    for board in (False, True):
        result = collect(store, name, board=board)
        assert result["device"] == ("ESP32" if board else "PC")
        assert unpack(result)["class_aware_any"]["home"].f1 == 1
    result = run_dataset(store, scan(FOLDER)[0], name, board=Board())
    assert len(calls) == 30 and result.benchmark["device"] == "ESP32"
