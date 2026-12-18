"""Package verified IDF app images from <build_root>/<profile>/build for Desktop."""
from pathlib import Path
import hashlib
import json
import sys

root = Path(sys.argv[1])
dest = Path(__file__).resolve().parents[2] / "src/rsed/resources/standalone"
dest.mkdir(exist_ok=True)
hashes = {}
for app in sorted(root.glob("esp32*/build/rsed_standalone.bin")):
    profile = app.parents[1].name
    config = json.loads((app.parent / "config/sdkconfig.json").read_text())
    binary = app.read_bytes()
    if (config["IDF_TARGET"] != profile.split("-")[0] or
            bool(config.get("SPIRAM_MODE_OCT")) != profile.endswith("-octal") or
            not 0 < len(binary) <= 0x90000 or b"RSEDPCM1" not in binary):
        raise ValueError(profile)
    (dest / (profile + ".bin")).write_bytes(binary)
    hashes[profile] = hashlib.sha256(binary).hexdigest()
if not hashes:
    raise SystemExit("No standalone binaries")
(dest / "images.json").write_text(json.dumps(hashes, indent=2) + "\n")
print(*hashes)
