"""Hospital replay of normal negatives crossed with the frozen, gain-augmented N1."""
import json

from fit import HERE
from fit_combined import WORK
from normal_head import GLASS, WORK as NORMAL, evaluate_site
from rsed.detector import Detector, bundle_path
from rsed.detector.head import LinearHead

GAIN = NORMAL / "gain" / "hospital"
OTHER = ("main", "baby_cry", "adult_cry")


def detector(prefix, glass):
    det = Detector.load(bundle_path("strix_3.6"))
    folder = HERE / "separate_heads" if prefix == "legacy" else WORK
    for key in OTHER:
        tag = "normal" if prefix == "legacy" else prefix
        det.heads[key] = LinearHead.load(folder / f"{tag}_{key}.npz")
    path = HERE / "hospital_heads" / f"{GLASS}.npz" if glass == "B" else folder / f"{glass}.npz"
    det.heads["glass"] = LinearHead.load(path)
    return det


def main():
    n1 = LinearHead.load(GAIN / "N1_0_gain.npz")
    assert n1.meta["fractions"] == [.05, .85, .10]
    heads = {"off": None, "previous_unaugmented": LinearHead.load(GAIN / "N1_0.npz"),
             "previous_N1": n1, "previous_N_all": None}
    detectors = {"previous_N_all": detector("legacy", "N")}
    refs = {"previous_N1": "previous_unaugmented"}
    for tag, prefix, glass in (("legacy_B", "legacy", "B"),
                               ("control", "base", "B"), ("fixed_B", "normal", "B"),
                               ("refit_B", "normal", "B_normal"), ("N_all", "normal", "N_all")):
        det = detector(prefix, glass)
        heads[tag] = None
        heads[tag + "_N1"] = n1
        detectors[tag] = detectors[tag + "_N1"] = det
        refs[tag + "_N1"] = tag
        refs[tag] = {"legacy_B": "previous_N_all", "control": "off"}.get(tag, "control")
    comparisons = [("fixed_B_N1", name) for name in
                   ("control", "control_N1", "refit_B_N1", "N_all", "N_all_N1", "previous_N1", "previous_N_all")]
    result = evaluate_site("hospital", heads, references=refs, detectors=detectors, comparisons=comparisons)
    gain = json.loads((GAIN / "report.json").read_text())
    old = json.loads((HERE / "separate.json").read_text())["hospital"]["arms"]["N_all"]
    assert result["arms"]["previous_N1"] == gain["arms"]["N1_0_gain"]
    for mode in ("1", "2"):
        check = result["arms"]["previous_N_all"][mode]
        # The older report also stored distinct glass onsets under real.
        old[mode]["real"].pop("fresh_glass")
        for src, dest in (("real", "real"), ("normal_clips", "normal_clips"), ("bg", "background"),
                          ("challenge", "glass_trials"), ("calibration", "calibration")):
            assert check[dest] == old[mode][src], (mode, dest, check[dest], old[mode][src])
        for tag in ("fixed_B", "refit_B", "N_all"):
            for suffix in ("", "_N1"):
                m = result["arms"][tag + suffix][mode]
                b = result["arms"]["fixed_B" + suffix][mode]
                assert all(v == b["real"]["by_class"][k] for k, v in m["real"]["by_class"].items()
                           if k != "glass_break")
    result.update(split=json.loads((WORK / "split.json").read_text()), references=refs,
                  training={p.stem: LinearHead.load(p).meta for p in sorted(WORK.glob("*.npz"))})
    (WORK / "combined.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
