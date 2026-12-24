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
DETECTOR = IMAGES.parent / "esp32s3"
HEADER = struct.Struct("<8s7I2f68s32s")
OFFSET = 0x90000


def detector_manifest():
    return json.loads((DETECTOR / "manifest.json").read_text(encoding="utf-8"))


def detector_board(board):
    return board["chip"] == "esp32s3" and board["octal"] and board["size"] == 1 << 24


def detector_parts(board, name):
    """The packaged bootloader, partition table and detector app, for the one board they were built for."""
    require(detector_board(board), "This firmware needs an ESP32-S3 N16R8 with 16 MB flash and octal PSRAM.")
    manifest = detector_manifest()
    boot, table = ((DETECTOR / file).read_bytes() for file in ("bootloader.bin", "partitions.bin"))
    # The app is stored without its feature model, which the PC detector already ships.
    entry = manifest["apps"][name]
    rest = lzma.decompress((DETECTOR / (name + ".xz")).read_bytes())
    at = entry["model_offset"]
    app = rest[:at] + (bundle_path(name) / "features_int8.tflite").read_bytes() + rest[at:]
    require(digest(app) == entry["sha256"] and digest(boot) == manifest["files"]["bootloader.bin"]
            and digest(table) == manifest["files"]["partitions.bin"], "Invalid firmware image")
    minimum, maximum = struct.unpack_from("<HH", boot, 15)
    require(minimum <= board["revision"] <= maximum, "Unsupported chip revision")
    return boot, table, app


def detector_chunks(board, original, name):
    """Replace only the app when the board already has this partition table. Otherwise write a new layout, boot area
    last. The settings of an older RSED firmware stay in place."""
    boot, table, app = detector_parts(board, name)
    n = (len(app) + SECTOR-1) // SECTOR * SECTOR
    head = boot.ljust(TABLE, b"\xff") + table
    offset, size = app_slot(head.ljust(board["size"], b"\xff"))
    require(n <= size, "Invalid firmware image")
    if original[TABLE:TABLE+len(table)] == table and original[0] == 0xe9 and original[12:14] == boot[12:14]:
        try:
            app_slot(original)
            return [(offset, app + original[offset+len(app):offset+n])]
        except ValueError:  # An update over the network chose the slot. Start again from the first one.
            pass
    head = bytearray(head.ljust(offset, b"\xff"))
    for start, end in kept_settings(original, table):
        head[start:end] = original[start:end]
    return [(offset, app.ljust(n, b"\xff")), (0, bytes(head))]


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
