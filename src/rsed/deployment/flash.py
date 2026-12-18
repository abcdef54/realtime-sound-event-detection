"""Use one esptool connection for board identification, transfer and verification."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import mkdtemp

from ..workspace import home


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
    esp = esptool.connect_esp(port=port, connect_attempts=4)
    try:
        chip = esp.CHIP_NAME.lower().replace("-", "")
        require(re.fullmatch("esp32[a-z0-9]*", chip), "Unsupported chip")
        require(not esp.secure_download_mode and not esp.get_secure_boot_enabled()
                and not esp.get_flash_encryption_enabled(), "Protected board. No read or write.")
        mac = bytes(esp.read_mac())
        require(len(mac) == 6 and any(mac) and mac != b"\xff"*6, "Invalid board identity")
        octal = chip == "esp32s3" and esp.get_psram_cap() in (1, 3)
        esp = esptool.run_stub(esp)
        esptool.attach_flash(esp)
        size = flash_size_bytes(esptool.detect_flash_size(esp) or "0MB")
        require(size in {2**n for n in range(20, 27)}, "Unknown flash size")
        esp.flash_set_parameters(size)
        esp.change_baud(460800)
        yield esp, dict(chip=chip, mac=mac.hex(":"), size=size, octal=octal,
                        revision=esp.get_chip_revision())
    finally:
        try:
            esptool.reset_chip(esp)
        finally:
            esp._port.close()


def matches(esp, offset, data):
    # ROM/stub checksums detect transfer errors. Stored images also have a SHA-256.
    return esp.flash_md5sum(offset, len(data)).lower() == hashlib.md5(data, usedforsecurity=False).hexdigest()


def snapshot(esp, board, progress):
    import esptool
    base = backups()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder = Path(mkdtemp(prefix=stamp + "-" + board["mac"].replace(":", "") + "-", dir=base))
    progress("Read complete flash")
    data = esptool.read_flash(esp, 0, board["size"], no_progress=True)
    require(len(data) == board["size"], "Incomplete flash read")
    save(folder / "flash.bin", data)
    progress("Verify backup against board")
    require(matches(esp, 0, data), "Flash verification failed")
    meta = dict(board, sha256=digest(data), created=stamp)
    require(digest((folder / "flash.bin").read_bytes()) == meta["sha256"], "Backup checksum mismatch")
    save(folder / "board.json", json.dumps(meta, indent=2).encode())
    return folder


def restore(esp, board, folder, progress):
    """Restore only changed app sectors and check flash against the full snapshot."""
    import esptool
    from .layout import app_slot, same_board, SECTOR

    meta, original = load_backup(folder)
    same_board(meta, board)
    offset, size = app_slot(original)
    progress("Check unchanged bootloader and data")
    require(matches(esp, 0, original[:offset]) and
            (offset+size == len(original) or matches(esp, offset+size, original[offset+size:])),
            "Flash outside the app has changed. No write.")
    # Find the last changed sector without downloading the whole device again.
    lo, hi = 0, size // SECTOR
    receipt = folder / "deployment.json"
    if receipt.exists():
        written = json.loads(receipt.read_text(encoding="utf-8"))
        end = offset + written["size"]
        require(written["offset"] == offset and offset < end <= offset+size and end % SECTOR == 0,
                "Invalid deployment record")
        require(end == offset+size or matches(esp, end, original[end:offset+size]),
                "Unexpected changes outside the deployment")
        lo = hi = written["size"] // SECTOR
    elif matches(esp, offset, original[offset:offset+size]):
        hi = 0
    while hi - lo > 1:
        mid = (lo + hi) // 2
        start = offset + mid * SECTOR
        if matches(esp, start, original[start:offset + size]):
            hi = mid
        else:
            lo = mid
    if hi:
        progress("Restore original app")
        esptool.write_flash(esp, [(offset, original[offset:offset+hi*SECTOR])], no_progress=True)
    progress("Verify entire flash")
    require(matches(esp, 0, original), "Restored flash verification failed")
    return dict(restored=hi*SECTOR, sha256=meta["sha256"])


def deploy(esp, board, folder, block, progress):
    """A full verified snapshot of this exact device state is a write prerequisite."""
    import esptool
    from .image import assemble, OFFSET
    from .layout import same_board
    meta, original = load_backup(folder)
    same_board(meta, board)
    offset, image = assemble(board, original, block)
    # Upgrade older firmware without erasing the matching model or its audio.
    if original[offset+OFFSET:offset+OFFSET+len(block)] == block:
        image = image[:OFFSET]
    progress("Check current flash against backup")
    require(matches(esp, 0, original), "Flash changed since backup. Back up again.")
    save(folder / "deployment.json", json.dumps(dict(offset=offset, size=len(image), sha256=digest(image))).encode())
    progress("Write standalone app")
    esptool.write_flash(esp, [(offset, image)], no_progress=True)
    progress("Verify written sectors")
    require(matches(esp, offset, image), "Flash verification failed")
    return dict(offset=offset, size=len(image), sha256=digest(image))
