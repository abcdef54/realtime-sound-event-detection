"""Read official split ZIPs (FSD50K, CochlScene volumes .z01 ... .zip) without joining them into one archive."""

import bisect
import csv
import io
import os
import struct
from itertools import accumulate
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

import soundfile as sf


END = struct.Struct("<4s4H2IH")
END64 = struct.Struct("<4sQ2H2I4Q")
LOCATOR64 = struct.Struct("<4sIQI")
ZIP_END = b"PK\x05\x06"
ZIP_END64 = b"PK\x06\x06"
ZIP_LOCATOR64 = b"PK\x06\x07"
EVENTS = {"Screaming", "Shatter", "Crying_and_sobbing"}


class VolumeReader(io.RawIOBase):
    def __init__(self, volumes):
        super().__init__()
        self.offsets = list(accumulate((path.stat().st_size for path in volumes), initial=0))
        self.handles = [path.open("rb") for path in volumes]
        self.position = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=os.SEEK_SET):
        base = {os.SEEK_SET: 0, os.SEEK_CUR: self.position, os.SEEK_END: self.offsets[-1]}[whence]
        self.position = base + offset
        if self.position < 0:
            raise OSError("Negative seek in ZIP volumes")
        return self.position

    def read(self, size=-1):
        if size is None or size < 0:
            size = self.offsets[-1] - self.position
        size = min(size, self.offsets[-1] - self.position)
        chunks = []
        while size > 0:
            disk = bisect.bisect_right(self.offsets, self.position) - 1
            length = min(size, self.offsets[disk + 1] - self.position)
            handle = self.handles[disk]
            offset = self.position - self.offsets[disk]
            if hasattr(os, "pread"):
                chunk = os.pread(handle.fileno(), length, offset)
            else:  # Native Windows. Each reader owns its handles.
                handle.seek(offset)
                chunk = handle.read(length)
            if not chunk:
                raise OSError("Truncated ZIP volume")
            self.position += len(chunk)
            size -= len(chunk)
            chunks.append(chunk)
        return b"".join(chunks)

    def close(self):
        for handle in self.handles:
            handle.close()
        super().close()


class SplitZip(ZipFile):
    def _RealGetContents(self):
        fp = self.fp
        tail_size = min(fp.offsets[-1], 65535 + END.size + LOCATOR64.size)
        fp.seek(-tail_size, os.SEEK_END)
        tail = fp.read(tail_size)
        position = tail.rfind(ZIP_END)
        if position < 0:
            raise BadZipFile("Missing split ZIP end of central directory")
        _, disk, directory_disk, _, count, directory_size, directory_offset, comment_size = END.unpack_from(tail, position)
        if position + END.size + comment_size != len(tail):
            raise BadZipFile("Invalid split ZIP end of central directory")
        locator_position = position - LOCATOR64.size
        if locator_position >= 0 and tail[locator_position:locator_position + 4] == ZIP_LOCATOR64:
            _, end_disk, end_offset, disks = LOCATOR64.unpack_from(tail, locator_position)
            if disks != len(fp.handles):
                raise BadZipFile("Missing split ZIP volume")
            fp.seek(fp.offsets[end_disk] + end_offset)
            signature, _, _, _, disk, directory_disk, _, count, directory_size, directory_offset = END64.unpack(fp.read(END64.size))
            if signature != ZIP_END64:
                raise BadZipFile("Invalid split ZIP64 directory")
        if disk + 1 != len(fp.handles):
            raise BadZipFile("Unsupported split archive layout")
        self.start_dir = fp.offsets[directory_disk] + directory_offset
        fp.seek(self.start_dir)
        directory = fp.read(directory_size)

        # The directory records keep their original per-volume offsets. Parse
        # those records using zipfile, then map them into the joined stream.
        if count < 0xFFFF and directory_size < 0xFFFFFFFF:
            fake_footer = END.pack(ZIP_END, 0, 0, count, count, directory_size, 0, 0)
        else:  # more than 65534 entries (e.g. CochlScene): the footer must be ZIP64
            fake_footer = (END64.pack(ZIP_END64, END64.size - 12, 45, 45, 0, 0, count, count, directory_size, 0)
                           + LOCATOR64.pack(ZIP_LOCATOR64, 0, len(directory), 1)
                           + END.pack(ZIP_END, 0, 0, 0xFFFF, 0xFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0))
        with ZipFile(io.BytesIO(directory + fake_footer)) as index:
            self.filelist = index.infolist()
        if len(self.filelist) != count:
            raise BadZipFile("Central directory entry count mismatch")
        self.NameToInfo = {entry.filename: entry for entry in self.filelist}
        for entry in self.filelist:
            entry.header_offset += fp.offsets[entry.volume]
        limit = self.start_dir
        for entry in sorted(self.filelist, key=lambda item: item.header_offset, reverse=True):
            # Earlier CPython maintenance releases have no ZipInfo._end_offset slot.
            if entry.header_offset < 0 or entry.header_offset + 30 + entry.compress_size > limit:
                raise BadZipFile("Invalid split ZIP member bounds")
            if hasattr(entry, "_end_offset"):
                entry._end_offset = limit
            limit = entry.header_offset


def verify_split(base, split, volume_count):
    with (base / "FSD50K.ground_truth" / f"{split}.csv").open(newline="") as handle:
        rows = {row["fname"]: row for row in csv.DictReader(handle)}
    stem = base / "downloads" / f"FSD50K.{split}_audio"
    volumes = [Path(f"{stem}.z{value:02d}") for value in range(1, volume_count)]
    volumes.append(Path(f"{stem}.zip"))

    selected = []
    with VolumeReader(volumes) as joined, SplitZip(joined) as archive:
        files = {PurePosixPath(member).stem: member for member in archive.namelist() if member.endswith(".wav")}
        if files.keys() != rows.keys():
            raise BadZipFile(f"Audio IDs and metadata differ for {split}")
        for source_id, metadata in rows.items():
            if not (EVENTS & set(metadata["labels"].split(","))):
                continue
            waveform = archive.read(files[source_id])
            info = sf.info(io.BytesIO(waveform))
            if info.frames < 1:
                raise ValueError(f"Empty WAV: {source_id}")
            selected.append(metadata)

    return {"split": split, "clips": len(rows), "selected_clips_verified": len(selected)}
