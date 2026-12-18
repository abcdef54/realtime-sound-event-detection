"""Copy a verified release build of the Strix 4.0 detect firmware into Desktop.

    python rsed_c/firmware/package.py rsed_c/firmware/build_release
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
DETECTOR = "strix_4.0"
build = Path(sys.argv[1])
dest = ROOT / "src/rsed/resources/esp32s3"
config = json.loads((build / "config/sdkconfig.json").read_text())
bundle = hashlib.sha256((ROOT / "src/rsed/resources/detectors" / DETECTOR / "spec.json").read_bytes()).hexdigest()
parts = {"bootloader.bin": build / "bootloader/bootloader.bin", "partitions.bin": build / "partition_table/partition-table.bin",
         f"{DETECTOR}.bin": build / "rsed_fw.bin"}
data = {name: path.read_bytes() for name, path in parts.items()}
if (config["IDF_TARGET"] != "esp32s3" or config["ESPTOOLPY_FLASHSIZE"] != "16MB" or not config.get("SPIRAM_MODE_OCT")
        or not config.get("APP_REPRODUCIBLE_BUILD") or bundle.encode() not in data[f"{DETECTOR}.bin"]
        or len(data["bootloader.bin"]) > 0x8000 or any(b"/home/" in body for body in data.values())):
    raise SystemExit("Not a release build of " + DETECTOR)
dest.mkdir(exist_ok=True)
for name, body in data.items():
    (dest / name).write_bytes(body)
manifest = dict(detector=DETECTOR, bundle_sha256=bundle, files={name: hashlib.sha256(body).hexdigest() for name, body in data.items()})
(dest / "images.json").write_text(json.dumps(manifest, indent=2) + "\n")
print(*(f"{name} {len(body)}" for name, body in data.items()))
