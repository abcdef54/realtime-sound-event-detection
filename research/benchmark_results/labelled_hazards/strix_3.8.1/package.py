"""Freeze Strix 3.8.1 and build the GitHub model asset from an explicit file list."""
import hashlib
import json
import shutil
import zipfile
from dataclasses import replace
from pathlib import Path

from rsed.detector import BUNDLES, Detector, bundle_path
from rsed.detector.decision import EarlyAlert
from rsed.detector.spec import sha256
from rsed.runtime import cdetector

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "strix_3.8"
NAME = "strix_3.8.1"
REFERENCE = PREVIOUS / "hospital_early.json"


def build():
    parent = Detector.load(bundle_path("strix_3.8"))
    evidence = json.loads(REFERENCE.read_text())
    assert evidence["release_sha256"] == sha256(parent.bundle / "spec.json")
    assert evidence["arms"]["both_5.6"]["real"]["hits"] == 251
    spec = parent.spec
    site = parent.site("hospital")
    early = dict(site.early_alerts)
    early["scream"] = replace(early["scream"], threshold=5.6)
    early["baby_cry"] = EarlyAlert(5.6)
    sites = {**spec.sites, "hospital": replace(site, early_alerts=early)}
    info = {**spec.info, "parent": "strix_3.8", "selection": "strix_3.8/hospital_early.json, both_5.6",
            "selection_sha256": sha256(REFERENCE),
            "description": "Shared MN04 INT8 N_all heads with Hospital early alerts for screams and baby crying"}
    path = BUNDLES / NAME
    path.mkdir(exist_ok=True)
    for filename in spec.files:
        shutil.copyfile(parent.bundle / filename, path / filename)
    metadata = path / spec.feature_metadata
    metadata.write_text(json.dumps({**json.loads(metadata.read_text()), "name": NAME}, indent=2) + "\n")
    replace(spec, name="Strix 3.8.1", sites=sites, info=info).save(path)
    packaged = Detector.load(path)
    assert packaged.site("home") == parent.site("home")
    print(path, cdetector.write_header(NAME), sep="\n")
    return packaged


def archive(det):
    files = {f"{NAME}/{name}": det.bundle / name for name in ("spec.json", *det.spec.files)}
    header = cdetector.OUT / "strix_3_8_1.h"
    files["rsed_c/core/models/" + header.name] = header
    for name in ("rsed_detector.c", "rsed_detector.h", "rsed_mel.c", "rsed_mel.h", "rsed_mel_tables.h"):
        files["rsed_c/core/" + name] = cdetector.CORE / name
    files["README.md"] = HERE / "README.md"
    target = Path("exports/strix_3.8.zip")
    target.parent.mkdir(exist_ok=True)
    payload = {name: path.read_bytes() for name, path in sorted(files.items())}
    payload["SHA256SUMS"] = "".join(f"{hashlib.sha256(buf).hexdigest()}  {name}\n"
                                     for name, buf in payload.items()).encode()
    with zipfile.ZipFile(target, "w") as z:
        for name, buf in payload.items():
            entry = zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            z.writestr(entry, buf, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    checksum = f"{sha256(target)}  {target.name}\n"
    target.with_suffix(".zip.sha256").write_text(checksum)
    print(checksum, end="")


if __name__ == "__main__":
    archive(build())
