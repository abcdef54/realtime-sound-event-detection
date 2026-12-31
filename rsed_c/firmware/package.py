"""Copy the builds of release.sh into Desktop.

    python rsed_c/firmware/package.py build/firmware

Desktop already holds each feature model, so an app is stored without it and completed before it is flashed. The apps of
one kind of board are almost equal, so they share one file.
"""
from pathlib import Path
import hashlib
import json
import lzma
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
DETECTORS = ROOT / "src/rsed/resources/detectors"
DEST = ROOT / "src/rsed/resources/esp32"
sys.path.insert(0, str(ROOT / "src"))
from rsed.deployment.network import convert, layout_of  # noqa: E402


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def store(name, data):
    (DEST / name).write_bytes(lzma.compress(data, filters=[dict(id=lzma.FILTER_LZMA2, preset=9 | lzma.PRESET_EXTREME,
                                                                dict_size=1 << 24)]))
    print(name, len(data), "stored as", (DEST / name).stat().st_size)


def boot_area(folder, kind, size):
    """The start of the flash, up to the end of the partition table"""
    offset, chip = (0x1000, 0) if kind == "esp32" else (0, 9)
    boot, table = ((folder / f"{name}_{size}.bin").read_bytes() for name in ("bootloader", "partitions"))
    if (boot[0] != 0xe9 or struct.unpack_from("<H", boot, 12)[0] != chip or 1 << (boot[3] >> 4) != size
            or offset + len(boot) > 0x8000 or b"/home/" in boot + table):
        raise SystemExit(f"Not a boot area for {kind} with {size} MB")
    return (b"\xff" * offset + boot).ljust(0x8000, b"\xff") + table


DEST.mkdir(exist_ok=True)
builds, boots, bundles = {}, {}, {}
for folder in sorted(path.parent for path in Path(sys.argv[1]).glob("*/sdkconfig.json")):
    kind, config = folder.name, json.loads((folder / "sdkconfig.json").read_text())
    psram = kind == "esp32s3-psram"
    if (config["IDF_TARGET"] != kind.removesuffix("-psram") or bool(config.get("SPIRAM_MODE_OCT")) != psram
            or bool(config.get("SPIRAM")) != psram or not config.get("APP_REPRODUCIBLE_BUILD")):
        raise SystemExit("Not a release build for " + kind)
    apps, packed = {}, b""
    for model in sorted(DETECTORS.glob("*/features_int8.tflite")):
        name = model.parent.name
        if not (folder / (name + ".bin")).exists():
            print("no build of", name, "for", kind)
            continue
        bundles[name] = sha256((model.parent / "spec.json").read_bytes())
        part = model.read_bytes() if psram else convert(model.read_bytes(), layout_of(kind))[0]
        app = (folder / (name + ".bin")).read_bytes()
        if app.count(bundles[name].encode()) != 1 or app.count(part) != 1 or b"/home/" in app:
            raise SystemExit(f"Not a release build of {name} for {kind}")
        at = app.index(part)
        rest = app[:at] + app[at+len(part):]
        apps[name] = dict(sha256=sha256(app), start=len(packed), size=len(rest), model_at=at)
        packed += rest
    store(kind + ".xz", packed)
    builds[kind] = apps
    for size in (16,) if psram else (4, 8, 16):
        area, name = boot_area(folder, kind, size), f"{kind.removesuffix('-psram')}-{size}mb"
        if sha256(area) != boots.setdefault(name, sha256(area)):
            raise SystemExit("Two builds need different boot areas for " + name)
        store(name + ".xz", area)
(DEST / "manifest.json").write_text(json.dumps(dict(bundles=bundles, boot=boots, builds=builds), indent=2) + "\n")
