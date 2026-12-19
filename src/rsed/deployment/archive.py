"""List the saved firmware and name the model in each copy without a connected board."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
import json
from mmap import ACCESS_READ, mmap
from pathlib import Path
from shutil import rmtree
import struct

from ..recordings import write_json
from .flash import backups, require
from .image import HEADER, OFFSET
from .layout import app_slot


@dataclass(frozen=True)
class Backup:
    folder: Path
    meta: dict
    name: str  # detector or package ID, else the firmware's own name, empty when unreadable
    model: str  # SHA-256 of the custom graph or the built-in bundle, empty for other firmware

    @property
    def label(self) -> str:
        value = self.meta.get("label")
        return value if isinstance(value, str) else ""

    @property
    def created(self) -> datetime | None:
        try:
            return datetime.strptime(self.meta["created"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone()
        except ValueError:
            return None


@lru_cache(maxsize=1)
def builtin_hashes():
    from ..detector import bundle_names, bundle_path
    from ..detector.spec import SPEC_FILE, sha256
    return {sha256(bundle_path(name) / SPEC_FILE): name for name in bundle_names()}


def image_size(data, offset):
    """Length of one ESP-IDF image, so leftovers of older firmware behind it are ignored."""
    pos = offset + 24
    for _ in range(data[offset + 1]):
        pos += 8 + struct.unpack("<I", data[pos+4:pos+8])[0]
    return pos - offset


@lru_cache(maxsize=256)
def file_contents(path, modified):
    with path.open("rb") as f, mmap(f.fileno(), 0, access=ACCESS_READ) as data:
        return contents(data)


def contents(data) -> tuple[str, str]:
    """Return the model name and hash stored in a flash image."""
    try:
        offset, size = app_slot(data)
        header = data[offset+OFFSET:offset+OFFSET+HEADER.size]
        if header.startswith(b"RSEDPCM1"):
            fields = HEADER.unpack(header)
            return fields[10].rstrip(b"\0").decode(), fields[11].hex()
        if data[offset] != 0xe9:
            return "", ""
        app = data[offset:offset + min(size, image_size(data, offset))]
        for key, name in builtin_hashes().items():
            if key.encode() in app:
                return name, key
        # ESP-IDF stores the project version and name at fixed offsets in every app.
        if app[32:36] == struct.pack("<I", 0xABCD5432):
            version, project = (app[i:i+32].split(b"\0")[0].decode() for i in (48, 80))
            return f"{project} {version}".strip(), ""
    except (ValueError, IndexError, struct.error):
        pass
    return "", ""


def saved() -> list[Backup]:
    """Newest first. Folders without a complete, verified copy are skipped."""
    found = []
    for path in sorted(backups().glob("*/board.json"), reverse=True):
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
            if not all(isinstance(meta[key], str) for key in ("created", "chip", "mac", "sha256")):
                continue
            image = path.parent / "flash.bin"
            stat = image.stat()
            if stat.st_size and stat.st_size == meta["size"]:
                found.append(Backup(path.parent, meta, *file_contents(image, stat.st_mtime_ns)))
        except (KeyError, TypeError, ValueError, OSError):
            continue
    return found


def own_folder(item):
    require(item.folder.parent == backups() and item.folder.is_dir() and not item.folder.is_symlink(),
            "This backup is not in the backup folder.")


def rename(item: Backup, label: str):
    own_folder(item)
    label = " ".join(label.split())
    require(len(label) <= 60 and label.isprintable(), "Use a name of up to 60 characters.")
    write_json(item.folder / "board.json", {**item.meta, "label": label})


def remove(item: Backup):
    own_folder(item)
    rmtree(item.folder)
