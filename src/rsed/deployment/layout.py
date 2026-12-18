"""Only touch the current app slot. Reject ambiguous or unsupported partition layouts."""
import hashlib
import struct

from .flash import require

SECTOR = 4096
TABLE = 0x8000


def app_slot(data):
    table = data[TABLE:TABLE + SECTOR]
    regions = []
    apps = {}
    ota = None
    for pos in range(0, 0xc00, 32):
        entry = table[pos:pos+32]
        if entry.startswith(b"\xeb\xeb" + b"\xff"*14):
            require(hashlib.md5(table[:pos], usedforsecurity=False).digest() == entry[16:],
                    "Partition checksum mismatch")
            require(table[pos+32:0xc00].strip(b"\xff") == b"", "Unexpected partition entries")
            break
        magic, kind, subtype, offset, size, _, flags = struct.unpack("<HBBII16sI", entry)
        require(magic == 0x50AA and offset >= TABLE+SECTOR and size and not offset % SECTOR
                and not size % SECTOR and offset+size <= len(data)
                and all(offset >= end or offset+size <= start for start, end in regions),
                "Invalid or overlapping partitions")
        regions.append((offset, offset+size))
        if kind == 0:
            require(subtype not in apps and not offset % 65536 and not flags, "Invalid app partition")
            apps[subtype] = (offset, size)
        if (kind, subtype) == (1, 0):
            require(ota is None and size == 8192, "Invalid OTA partition")
            ota = data[offset:offset+size]
    else:
        raise ValueError("Missing partition checksum")
    # With empty OTA settings, ESP-IDF selects factory or the first OTA app.
    # Never guess an active slot on a device with an OTA history.
    require(ota is None or not ota.strip(b"\xff"), "Active OTA layout is not supported")
    slot = apps.get(0) or apps.get(0x10)
    require(slot is not None, "No bootable application slot")
    return slot


def same_board(expected, actual):
    require(all(expected[k] == actual[k] for k in ("chip", "mac", "size", "revision", "octal")),
            "Backup belongs to a different board")
