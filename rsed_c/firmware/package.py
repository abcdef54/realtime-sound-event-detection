"""Copy the builds of release.sh into Desktop.

    python rsed_c/firmware/package.py build/firmware

Desktop already holds each feature model, so an app is stored without it and completed before it is flashed.
"""
from pathlib import Path
import hashlib
import json
import lzma
import sys

ROOT = Path(__file__).resolve().parents[2]
DETECTORS = ROOT / "src/rsed/resources/detectors"
DEST = ROOT / "src/rsed/resources/esp32s3"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


boot, apps = {}, {}
for folder in sorted(Path(sys.argv[1]).iterdir()):
    name, build = folder.name, folder / "rsed_c/firmware/build"
    config = json.loads((build / "config/sdkconfig.json").read_text())
    bundle = sha256((DETECTORS / name / "spec.json").read_bytes())
    model = (DETECTORS / name / "features_int8.tflite").read_bytes()
    app = (build / "rsed_fw.bin").read_bytes()
    parts = {"bootloader.bin": (build / "bootloader/bootloader.bin").read_bytes(),
             "partitions.bin": (build / "partition_table/partition-table.bin").read_bytes()}
    if (config["IDF_TARGET"] != "esp32s3" or config["ESPTOOLPY_FLASHSIZE"] != "16MB" or not config.get("SPIRAM_MODE_OCT")
            or not config.get("APP_REPRODUCIBLE_BUILD") or len(parts["bootloader.bin"]) > 0x8000
            or app.count(bundle.encode()) != 1 or app.count(model) != 1 or parts != (boot or parts)
            or any(b"/home/" in data for data in (app, *parts.values()))):
        raise SystemExit("Not a release build of " + name)
    boot = parts
    at = app.index(model)
    apps[name] = dict(bundle_sha256=bundle, sha256=sha256(app), model_offset=at)
    DEST.mkdir(exist_ok=True)
    (DEST / f"{name}.xz").write_bytes(lzma.compress(app[:at] + app[at+len(model):], preset=9))
    print(name, len(app), "stored as", (DEST / f"{name}.xz").stat().st_size)
for name, data in boot.items():
    (DEST / name).write_bytes(data)
(DEST / "manifest.json").write_text(json.dumps(dict(
    files={name: sha256(data) for name, data in boot.items()}, apps=apps), indent=2) + "\n")
