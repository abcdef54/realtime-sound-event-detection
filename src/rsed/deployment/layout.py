"""Only touch the current app slot. Reject ambiguous or unsupported partition layouts."""
import hashlib
import struct
import zlib

from .flash import require

SECTOR = 4096
TABLE = 0x8000


# RSED 0.24 and older: one app of 15 MiB and no space for updates.
SINGLE_APP = {"nvs": (1, 2, 0x9000, 0x6000), "phy_init": (1, 1, 0xf000, 0x1000), "factory": (0, 0, 0x10000, 0xf00000)}
SETTINGS = ("nvs", "site_cfg")


def partitions(data):
    """{name: (type, subtype, offset, size)} from the partition table of a flash image."""
    table = data[TABLE:TABLE + SECTOR]
    regions = []
    found = {}
    for pos in range(0, 0xc00, 32):
        entry = table[pos:pos+32]
        if entry.startswith(b"\xeb\xeb" + b"\xff"*14):
            require(hashlib.md5(table[:pos], usedforsecurity=False).digest() == entry[16:],
                    "Partition checksum mismatch")
            require(table[pos+32:0xc00].strip(b"\xff") == b"", "Unexpected partition entries")
            break
        magic, kind, subtype, offset, size, name, flags = struct.unpack("<HBBII16sI", entry)
        require(magic == 0x50AA and offset >= TABLE+SECTOR and size and not offset % SECTOR
                and not size % SECTOR and offset+size <= len(data)
                and all(offset >= end or offset+size <= start for start, end in regions),
                "Invalid or overlapping partitions")
        regions.append((offset, offset+size))
        require(kind or not offset % 65536 and not flags, "Invalid app partition")
        name = name.rstrip(b"\0").decode("utf-8", "replace")
        require(name not in found, "Invalid or overlapping partitions")
        found[name] = (kind, subtype, offset, size)
    else:
        raise ValueError("Missing partition checksum")
    return found


def active_ota(ota, count):
    """The number of the OTA app that the ESP-IDF bootloader starts, or None while the OTA data is empty."""
    if not ota.strip(b"\xff"):
        return None
    entries = []
    for pos in (0, SECTOR):
        number, state, checksum = struct.unpack_from("<I20xII", ota, pos)
        if number not in (0, 0xffffffff) and checksum == zlib.crc32(ota[pos:pos+4], 0xffffffff) and state not in (3, 4):
            entries.append((number, state))  # 3 and 4 mark an update that failed.
    # 0 and 1 mark an update that has not confirmed itself yet. The next start can return to the other app.
    require(entries and max(entries)[1] in (2, 0xffffffff), "Active OTA layout is not supported")
    return (max(entries)[0] - 1) % count


def app_slot(data):
    apps = {}
    ota = None
    for kind, subtype, offset, size in partitions(data).values():
        if kind == 0:
            require(subtype not in apps, "Invalid app partition")
            apps[subtype] = (offset, size)
        if (kind, subtype) == (1, 0):
            require(ota is None and size == 8192, "Invalid OTA partition")
            ota = data[offset:offset+size]
    updates = [apps[subtype] for subtype in sorted(apps) if 0x10 <= subtype < 0x20]
    active = active_ota(ota, len(updates)) if ota and updates else None
    # With empty OTA data, ESP-IDF selects factory or the first OTA app. Without factory, it then stores that choice.
    slot = updates[active] if active is not None else apps.get(0) or apps.get(0x10)
    require(slot is not None, "No bootable application slot")
    return slot


def kept_settings(data, table):
    """Where a board that ran RSED holds settings that also fit the new partition table. Other firmware has none."""
    try:
        old = partitions(data)
    except ValueError:
        return []
    if old != SINGLE_APP and data[TABLE:TABLE+len(table)] != table:
        return []
    new = partitions(b"\xff" * TABLE + table.ljust(1 << 24, b"\xff"))
    return [(new[name][2], sum(new[name][2:])) for name in SETTINGS if name in new and old.get(name) == new[name]]


def compared(data):
    """The parts of the flash that a backup must match. The board itself adds alerts to its alert partition."""
    try:
        own = partitions(data).get("alerts")
    except ValueError:
        own = None
    if not own or own[:2] != (1, 0x40):
        return [(0, len(data))]
    start, end = own[2], own[2] + own[3]
    return [part for part in ((0, start), (end, len(data))) if part[0] < part[1]]


def same_board(expected, actual):
    require(all(expected[k] == actual[k] for k in ("chip", "mac", "size", "revision", "octal")),
            "Backup belongs to a different board")
