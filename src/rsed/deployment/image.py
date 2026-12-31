"""Pack a model, its decision thresholds and local audio into a single app slot."""
from __future__ import annotations

import hashlib
import json
import lzma
from pathlib import Path
import struct

from ..adapters.embedded import CAPACITY, analyze, payload
from ..adapters.external import config
from ..demo import FOLDER
from ..detector import bundle_path
from .flash import digest, require
from .layout import app_slot, kept_settings, SECTOR, TABLE

IMAGES = Path(__file__).resolve().parents[1] / "resources/standalone"
DETECTOR = IMAGES.parent / "esp32"
HEADER = struct.Struct("<8s7I2f68s32s")
OFFSET = 0x90000


def detector_manifest():
    return json.loads((DETECTOR / "manifest.json").read_text(encoding="utf-8"))


def detector_build(board):
    """The kind of detector firmware for a board, and the megabytes of flash that its layout uses. None: nothing fits."""
    chip, size = board["chip"], min(board["size"] >> 20, 16)
    if chip not in ("esp32", "esp32s3") or size < 4 or board.get("cores", 2) < 2 or board.get("octal_flash"):
        return None
    # The octal PSRAM of a smaller module stays unused, because only the layout of 16 MB has room for this firmware.
    return ("esp32s3-psram" if chip == "esp32s3" and board["octal"] and size == 16 else chip), size


def unpack(name, expected):
    data = lzma.decompress((DETECTOR / (name + ".xz")).read_bytes())
    require(expected is None or digest(data) == expected, "Invalid firmware image")
    return data


def detector_parts(board, name):
    """The start of the flash, up to the end of the partition table, and the detector app."""
    build = detector_build(board)
    require(build, "This firmware needs an ESP32-S3 or an ESP32 with two cores and at least 4 MB of flash.")
    kind, size = build
    manifest = detector_manifest()
    layout = f"{board['chip']}-{size}mb"
    head = unpack(layout, manifest["boot"][layout])
    # The apps are stored without their feature models, which the PC detectors already ship.
    entry, model = manifest["builds"][kind][name], (bundle_path(name) / "features_int8.tflite").read_bytes()
    if kind != "esp32s3-psram":
        from .network import convert, layout_of
        model = convert(model, layout_of(kind))[0]
    rest = unpack(kind, None)[entry["start"]:entry["start"] + entry["size"]]
    app = rest[:entry["model_at"]] + model + rest[entry["model_at"]:]
    require(digest(app) == entry["sha256"], "Invalid firmware image")
    minimum, maximum = struct.unpack_from("<HH", head, boot_offset(board) + 15)
    require(minimum <= board["revision"] <= maximum, "Unsupported chip revision")
    return head, app


def boot_offset(board):
    from esptool.targets import CHIP_DEFS
    return CHIP_DEFS[board["chip"]].BOOTLOADER_FLASH_OFFSET


def detector_chunks(board, original, name):
    """Replace only the app when the board already has this partition table. Otherwise write a new layout, boot area
    last. The settings of an older RSED firmware stay in place."""
    head, app = detector_parts(board, name)
    boot, table = boot_offset(board), head[TABLE:]
    n = (len(app) + SECTOR-1) // SECTOR * SECTOR
    offset, size = app_slot(head.ljust(board["size"], b"\xff"))
    require(n <= size, "Invalid firmware image")
    # The bootloader fits when it has the same magic number, flash settings and chip.
    if original[TABLE:TABLE+len(table)] == table and all(
            original[boot+a:boot+b] == head[boot+a:boot+b] for a, b in ((0, 1), (2, 4), (12, 14))):
        try:
            app_slot(original)
            return [(offset, app + original[offset+len(app):offset+n])]
        except ValueError:  # The app that starts is not certain. Begin again with the first one.
            pass
    head = bytearray(head.ljust(offset, b"\xff"))
    for start, end in kept_settings(original, table):
        head[start:end] = original[start:end]
    return [(offset, app.ljust(n, b"\xff")), (0, bytes(head))]


def keeps_settings(board, original):
    """Whether the board has saved settings that stay when detector_chunks writes a new layout"""
    kind, size = detector_build(board)
    return bool(kept_settings(original, unpack(f"{board['chip']}-{size}mb", None)[TABLE:]))


def firmware(board):
    from esptool.targets import CHIP_DEFS
    profile = board["chip"] + ("-octal" if board["octal"] else "")
    hashes = json.loads((IMAGES / "images.json").read_text())
    require(profile in hashes and board["chip"] in CHIP_DEFS, "No firmware for this chip")
    image = (IMAGES / (profile + ".bin")).read_bytes()
    chip = CHIP_DEFS[board["chip"]]
    require(len(image) <= OFFSET and digest(image) == hashes[profile] and image[0] == 0xe9
            and int.from_bytes(image[12:14], "little") == chip.IMAGE_CHIP_ID, "Invalid firmware image")
    minimum, maximum = struct.unpack_from("<HH", image, 15)
    require(minimum <= board["revision"] <= (maximum or 65535), "Unsupported chip revision")
    return image


def local_audio(rate, audio):
    import numpy as np
    import soundfile as sf
    import soxr
    from ..audio import to_int16
    chunks = []
    for path in ([audio] if audio else [FOLDER/"tone.wav", FOLDER/"quiet.wav"]):
        with sf.SoundFile(path) as f:
            require(f.channels <= 8 and f.samplerate <= 384000 and 0 < f.frames <= 4_000_000
                    and f.frames * rate <= CAPACITY * f.samplerate, "Choose a shorter audio file")
            pcm = f.read(dtype="float32", always_2d=True).mean(axis=1)
            require(np.isfinite(pcm).all(), "Invalid audio samples")
            chunks.append(to_int16(soxr.resample(pcm, f.samplerate, rate)))
    return np.concatenate(chunks).astype("<i2")


def pack(doc, audio=None):
    graph = payload(doc)
    require(analyze(doc, graph).state == "INT8", "Convert to INT8")
    spec = config(doc)
    plan, rate = spec.windowing, spec.audio.sample_rate
    samples = local_audio(rate, audio)
    last = plan.processed_frames(len(samples)) - plan.window_frames
    require(0 <= last < len(samples), "Audio shorter than one complete window")
    thresholds = doc["outputs"]["thresholds"]
    prep = doc["preprocessing"]
    require(0 < len(thresholds) <= 4096 and len(doc["id"].encode()) <= 64, "Unsupported model metadata")
    header = HEADER.pack(b"RSEDPCM1", len(graph), len(samples), rate, plan.window_frames, plan.hop_frames,
                         len(thresholds), last, prep.get("mean", 0), prep.get("std", 1),
                         doc["id"].encode(), hashlib.sha256(graph).digest())
    require(struct.unpack_from("<f", header, 40)[0] > 0, "Normalization is too small for float32")
    return header + graph + bytes(-len(graph) % 16) + struct.pack(f"<{len(thresholds)}f", *thresholds) + samples.tobytes()


def assemble(board, original, block):
    from esptool.targets import CHIP_DEFS
    binary = firmware(board)
    require(original[TABLE:TABLE+2] == b"\xaa\x50", "Expected a matching ESP-IDF bootloader and application")
    offset, size = app_slot(original)
    boot = CHIP_DEFS[board["chip"]].BOOTLOADER_FLASH_OFFSET
    require(original[boot] == 0xe9 and original[boot+12:boot+14] == binary[12:14]
            and original[offset] == 0xe9 and original[offset+12:offset+14] == binary[12:14],
            "Expected a matching ESP-IDF bootloader and application")
    image = binary.ljust(OFFSET, b"\xff") + block
    n = (len(image) + SECTOR-1) // SECTOR * SECTOR
    require(n <= size, "The model and its audio do not fit the app partition of this board. Choose a shorter audio file.")
    return offset, image + original[offset+len(image):offset+n]


def saved_block(original, doc):
    """Recover a matching RSED payload for a firmware-only upgrade."""
    offset, size = app_slot(original)
    start = offset + OFFSET
    header = HEADER.unpack_from(original, start)
    length = HEADER.size + ((header[1] + 15) & ~15) + 4 * header[6] + 2 * header[2]
    block = original[start:start + length]
    require(header[0] == b"RSEDPCM1" and header[10].rstrip(b"\0") == doc["id"].encode()
            and OFFSET + length <= size and len(block) == length
            and digest(block[HEADER.size:HEADER.size + header[1]]) == header[11].hex()
            == doc["artifacts"][doc["model"]], "Model checksum mismatch")
    return block
