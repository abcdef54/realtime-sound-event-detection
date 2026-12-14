"""Freeze Strix 3.8 from the selected N_all heads and two archived calibration runs."""
from dataclasses import replace
import json
from pathlib import Path
import shutil

from rsed.detector import BUNDLES, Detector, bundle_path
from rsed.detector.spec import sha256
from rsed.runtime.cdetector import write_header

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "glass_retrain"
NAME = "strix_3.8"


def build():
    parent = Detector.load(bundle_path("strix_3.6"))
    path = BUNDLES / NAME
    path.mkdir(exist_ok=True)
    evidence = STUDY / "components.json"
    results = json.loads(evidence.read_text())
    spec = parent.spec
    shutil.copyfile(parent.bundle / spec.feature_model, path / spec.feature_model)
    metadata = json.loads((parent.bundle / spec.feature_metadata).read_text())
    metadata["name"] = NAME
    (path / spec.feature_metadata).write_text(json.dumps(metadata, indent=2) + "\n")
    for name, filename in spec.heads.items():
        source = "N" if name == "glass" else "normal_" + name
        shutil.copyfile(STUDY / "separate_heads" / f"{source}.npz", path / filename)

    sites = {}
    for name, original in spec.sites.items():
        arm = results[name]["arms"]["base"]
        assert arm["calibration"]["episodes"] == (12 if name == "home" else 15)
        shifts = arm["shifts"]
        assert set(shifts) == set(spec.keys) and shifts["explosion"] == 0
        params = dict(original.params)
        for hazard in spec.hazards:
            if hazard.source.heads():
                params[hazard.key] = dict(logit_shift=shifts[hazard.key])
        sites[name] = replace(original, params=params)
    info = dict(parent="strix_3.6", description="MN04 INT8 with N_all heads shared by Quiet and Hospital",
                selection="glass_retrain/components.json, base", selection_sha256=sha256(evidence),
                calibration="SINS Tune 12 episodes, CochlScene Train draw 2 with 15 episodes",
                limitation="Hospital calibration and training share background recordings")
    replace(spec, name="Strix 3.8", sites=sites, info=info).save(path)
    Detector.load(path)
    print(path, write_header(NAME), sep="\n")


if __name__ == "__main__":
    build()
