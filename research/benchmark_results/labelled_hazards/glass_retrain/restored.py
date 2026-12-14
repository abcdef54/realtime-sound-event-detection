"""Measure the effect of restoring real background counts with Hospital B and N1 frozen."""
import json

from combined import GAIN, OTHER
from fit import HERE
from normal_head import GLASS, evaluate_site
from restore_pool import RESTORED
from rsed.detector import Detector, bundle_path
from rsed.detector.head import LinearHead


def build(prefix, expanded):
    det = Detector.load(bundle_path("strix_3.6"))
    det.heads["glass"] = LinearHead.load(HERE / "hospital_heads" / f"{GLASS}.npz")
    for key in OTHER:
        folder = RESTORED if key in expanded else HERE / "combined_heads"
        head = LinearHead.load(folder / f"{prefix}_{key}.npz")
        if key in expanded:
            old = det.heads[key].meta
            total = old["n_train"] + old.get("n_val", 0) + (1502 if prefix == "normal" else 0)
            assert head.meta["n_train"] + head.meta.get("n_val", 0) == total
        det.heads[key] = head
    return det


def main():
    n1 = LinearHead.load(GAIN / "N1_0_gain.npz")
    previous = json.loads((HERE / "combined.json").read_text())
    heads, detectors, refs, comparisons = {"off": None}, {}, {}, []
    for prefix, ref in (("base", "off"), ("normal", "base_small")):
        for stage, keys in (("small", ()), ("partial", OTHER[:2]), ("full", OTHER)):
            tag = f"{prefix}_{stage}"
            det = build(prefix, keys)
            heads[tag] = None
            heads[tag + "_N1"] = n1
            detectors[tag] = detectors[tag + "_N1"] = det
            refs[tag] = ref if stage == "small" else prefix + "_small"
            refs[tag + "_N1"] = tag
        comparisons.append((prefix + "_partial_N1", prefix + "_small_N1"))
        for other in ("small", "partial"):
            comparisons.append((prefix + "_full_N1", f"{prefix}_{other}_N1"))
    comparisons.append(("normal_full_N1", "base_full_N1"))
    result = evaluate_site("hospital", heads, references=refs, detectors=detectors, comparisons=comparisons)
    for prefix, old in (("base", "control"), ("normal", "fixed_B")):
        for suffix in ("", "_N1"):
            assert result["arms"][prefix + "_small" + suffix] == previous["arms"][old + suffix]
            for mode in ("1", "2"):
                ref = previous["arms"][old + suffix][mode]
                for stage in ("partial", "full"):
                    m = result["arms"][f"{prefix}_{stage}{suffix}"][mode]
                    assert m["glass_trials"] == ref["glass_trials"]
                    assert m["real"]["by_class"]["glass_break"] == ref["real"]["by_class"]["glass_break"]
    result.update(split=json.loads((RESTORED / "split.json").read_text()), references=refs,
                  training={p.stem: LinearHead.load(p).meta for p in sorted(RESTORED.glob("*.npz"))})
    (RESTORED / "restored.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
