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
