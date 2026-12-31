"""Use one esptool connection for board identification, transfer and verification."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from shutil import rmtree
from tempfile import mkdtemp

from ..workspace import home

BLOCK = 0x10000
READ = 1 << 20  # A lost byte costs one part of this size, not the whole copy.
OUTSIDE = "Flash outside the app has changed. No write."


def backups():
    return home() / "firmware-backups"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def load_backup(folder):
    meta = json.loads((folder / "board.json").read_text(encoding="utf-8"))
    size = (folder / "flash.bin").stat().st_size
    require(size in {2**n for n in range(20, 27)} and size == meta["size"], "Invalid flash size")
    data = (folder / "flash.bin").read_bytes()
    require(len(data) == size and digest(data) == meta["sha256"], "Backup checksum mismatch")
    return meta, data


@contextmanager
def connection(port):
    import esptool
    from esptool.util import flash_size_bytes

    require(port and "://" not in port and port != "auto", "Choose a local serial port")
    try:
        esp = esptool.connect_esp(port=port, connect_attempts=4)
    except (esptool.FatalError, OSError) as exc:
        detail = next(iter(str(exc).splitlines()), type(exc).__name__)
        raise RuntimeError("Cannot reach the ESP32 bootloader. Close other serial apps. If it still fails, hold BOOT "
                           "while you reconnect USB, then try again. " + detail) from exc
    try:
        chip = esp.CHIP_NAME.lower().replace("-", "")
        require(re.fullmatch("esp32[a-z0-9]*", chip), "Unsupported chip")
        require(not esp.secure_download_mode and not esp.get_secure_boot_enabled()
                and not esp.get_flash_encryption_enabled(), "Protected board. No read or write.")
        mac = bytes(esp.read_mac())
        require(len(mac) == 6 and any(mac) and mac != b"\xff"*6, "Invalid board identity")
        octal = chip == "esp32s3" and esp.get_psram_cap() in (1, 3)
        octal_flash = chip == "esp32s3" and bool(esp.flash_type())
        cores = 1 if any("Single Core" in feature for feature in esp.get_chip_features()) else 2
        esp = esptool.run_stub(esp)
        esptool.attach_flash(esp)
        size = flash_size_bytes(esptool.detect_flash_size(esp) or "0MB")
        require(size in {2**n for n in range(20, 27)}, "Unknown flash size")
        esp.flash_set_parameters(size)
        esp.change_baud(460800)
        yield esp, dict(chip=chip, mac=mac.hex(":"), size=size, octal=octal,
                        octal_flash=octal_flash, cores=cores, revision=esp.get_chip_revision())
    finally:
        try:
            esptool.reset_chip(esp)
        finally:
            esp._port.close()


def read(esp, start, length, tries=5):
    """Read a part of the flash. Read it again when the serial port loses bytes, as it can on a busy computer."""
    import esptool

    def drain():
        esp._port.timeout = 0.2
        while esp._port.read(BLOCK):
            pass

    for left in reversed(range(tries)):
        try:
            return esp.read_flash(start, length)
        except esptool.FatalError:
            if not left:
                raise
            # The chip still waits in the old read. An answer of the wrong length ends it.
            drain()
            esp.write(b"x")
            drain()
            esp.flush_input()


def matches(esp, offset, data):
    # ROM/stub checksums detect transfer errors. Stored images also have a SHA-256.
    return esp.flash_md5sum(offset, len(data)).lower() == hashlib.md5(data, usedforsecurity=False).hexdigest()


def checksums(esp, data):
    """The MD5 that the board reports for every part that a backup must match."""
    from .layout import compared
    return {(start, end): esp.flash_md5sum(start, end - start).lower() for start, end in compared(data)}


def unchanged(esp, data):
    from .layout import compared
    return all(matches(esp, start, data[start:end]) for start, end in compared(data))


def blank(size):
    return b"\xff" * size


class Live:
    """Read only the bytes that are asked for, when no backup holds the flash of this board."""
    def __init__(self, esp, size):
        self.esp, self.size = esp, size

    def __len__(self):
        return self.size

    def __getitem__(self, key):
        if not isinstance(key, slice):
            return self[key:key+1][0]
        start, stop, _ = key.indices(self.size)
        return read(self.esp, start, stop - start) if stop > start else b""


def current_flash(esp, board, folder, progress, unsaved=None):
    """The flash that a write must fit. Without a backup, only a blank board or an explicit choice may continue."""
    from .layout import same_board
    if unsaved:
        require(unsaved == board, "Another board is connected. Nothing was written.")
        return Live(esp, board["size"])
    if folder:
        meta, original = load_backup(folder)
        same_board(meta, board)
    else:
        original = blank(board["size"])
    progress("Check current flash against backup")
    require(unchanged(esp, original), "Flash changed since backup. Back up again.")
    return original


def saved_copy(board, current):
    """Find a verified backup with the checksums of the board."""
    from .layout import compared, same_board
    for path in sorted(backups().glob("*/board.json"), reverse=True):
        try:
            meta, data = load_backup(path.parent)
            same_board(meta, board)
        except (KeyError, TypeError, ValueError, OSError):
            continue
        if current == {(start, end): hashlib.md5(data[start:end], usedforsecurity=False).hexdigest()
                       for start, end in compared(data)}:
            return path.parent
    return None


def snapshot(esp, board, progress):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    progress("Read complete flash")
    data = b"".join(read(esp, start, READ) for start in range(0, board["size"], READ))
    require(len(data) == board["size"], "Incomplete flash read")
    progress("Verify backup against board")
    require(matches(esp, 0, data), "Flash verification failed")
    meta = dict(board, sha256=digest(data), created=stamp)
    base = backups()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = Path(mkdtemp(prefix=stamp + "-" + board["mac"].replace(":", "") + "-", dir=base))
    try:
        save(folder / "flash.bin", data)
        require(digest((folder / "flash.bin").read_bytes()) == meta["sha256"], "Backup checksum mismatch")
        save(folder / "board.json", json.dumps(meta, indent=2).encode())
    except BaseException:
        rmtree(folder, ignore_errors=True)  # A full disk must not leave an unusable copy behind.
        raise
    return folder


def restore(esp, board, folder, progress, everything=False):
    """Restore changed blocks and check flash against the full snapshot. Leave the app slot only when asked."""
    import esptool
    from .layout import app_slot, compared, same_board

    meta, original = load_backup(folder)
    same_board(meta, board)
    try:
        offset, size = app_slot(original)
    except ValueError:
        offset = size = 0  # Another layout. Every write needs the explicit choice.
    if not everything:
        progress("Check unchanged bootloader and data")
        outside = [part for start, end in compared(original)
                   for part in ((start, min(end, offset)), (max(start, offset+size), end)) if part[0] < part[1]]
        require(size and all(matches(esp, start, original[start:end]) for start, end in outside), OUTSIDE)
    # Any number of models may have been flashed since this backup. Compare every block on the board.
    first, end = (0, len(original)) if everything else (offset, offset+size)
    changed = []
    for start in range(first, end, BLOCK):
        block = original[start:min(start+BLOCK, end)]
        if not matches(esp, start, block):
            changed.append((start, block))
    if changed:
        progress("Restore entire flash" if everything else "Restore original app")
        esptool.write_flash(esp, changed, no_progress=True)
    progress("Verify entire flash")
    require(matches(esp, 0, original) if everything else unchanged(esp, original), "Restored flash verification failed")
    return dict(restored=sum(len(block) for _, block in changed), sha256=meta["sha256"])


def deploy(esp, board, folder, block, progress, unsaved=None):
    """Write the standalone app, the model and its audio into the current app slot."""
    import esptool
    from .image import assemble, OFFSET
    offset, image = assemble(board, current_flash(esp, board, folder, progress, unsaved), block)
    # Upgrade older firmware without erasing the matching model or its audio.
    if matches(esp, offset+OFFSET, block):
        image = image[:OFFSET]
    progress("Write standalone app")
    esptool.write_flash(esp, [(offset, image)], no_progress=True)
    progress("Verify written sectors")
    require(matches(esp, offset, image), "Flash verification failed")
    return dict(offset=offset, size=len(image), sha256=digest(image))


def erase(esp, board, folder, progress, unsaved=None):
    """Clear the whole flash, including the bootloader and saved settings."""
    import esptool
    current_flash(esp, board, folder, progress, unsaved)
    progress("Erase entire flash")
    esptool.erase_flash(esp)
    progress("Verify entire flash")
    require(matches(esp, 0, blank(board["size"])), "The flash is not empty after the erase. Try again.")


def install(esp, board, folder, name, progress, unsaved=None):
    """Write the packaged detector."""
    import esptool
    from .image import detector_chunks
    chunks = detector_chunks(board, current_flash(esp, board, folder, progress, unsaved), name)
    for offset, body in chunks:
        progress("Write detector firmware" if offset else "Write bootloader and partition table")
        esptool.write_flash(esp, [(offset, body)], no_progress=True)
    progress("Verify written sectors")
    require(all(matches(esp, offset, body) for offset, body in chunks), "Flash verification failed")
