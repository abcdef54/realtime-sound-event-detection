"""Reconcile the 30 November Strix 2 SINS headline with the five-second Quiet replay."""
import hashlib
import io
import json
import subprocess

import numpy as np

from combined import GAIN, detector
from fit import HERE, view
from normal_head import adjust
from rsed.build import data
from rsed.detector import Detector, bundle_path
from rsed.detector.decision import EvidenceFallback, KofN, episode_starts
from rsed.detector.features import FeatureLayout, Features
from rsed.detector.head import LinearHead
from rsed.reallife.evaluate import LAG_S
from separate import decide

REVISION = "e14d6b0cf3146bb148190d257b65a79ff4ce8d4c"
BANDS = {"loud": (20, 30), "mid": (6, 10, 12), "zero": (0,)}


def archived(path):
    return subprocess.check_output(["git", "show", f"{REVISION}:{path}"])


def strix2(hw, x, layout):
    """Reproduce freeze_gen2 and strix_int8_board_benchmark.evaluate at the report revision."""
    folder = "src/rsed/metadata/hazard_models/"
    spec = json.loads(archived(folder + "gen2_int8_site24h.json"))["models"]["Strix 2"]
    raw = archived(folder + spec["head_file"])
    assert hashlib.sha256(raw).hexdigest() == spec["head_sha256"]
    head = LinearHead.load(io.BytesIO(raw))
    old = FeatureLayout.from_metadata(json.loads(archived(spec["feature_model_metadata"])))
    assert old.direct_classes == layout.direct_classes and old.block_order == layout.block_order
    for attr in ("scale", "zero_point"):
        np.testing.assert_array_equal(getattr(old, attr), getattr(layout, attr)[:old.width])
    logits = head.logits(x[:, :old.width])
    fallback = EvidenceFallback(windows=3, weights="decay0.7", values="prob")
    original, fired = {}, {}
    for key, rule in spec["hazards"].items():
        if rule["source"] == "head":
            z = logits[:, head.keys.index(key)]
        else:
            cols = [old.direct_column(int(c.split(":")[1])) for c in rule["column"]]
            z = x[:, cols].max(1)
        p = 1 / (1 + np.exp(-z))
        confirm = KofN(*rule["rule"])
        primary = confirm(p >= rule["primary_threshold"], hw.row)
        aux = fallback.score(p, hw.row, primary) >= rule["fallback_threshold"]
        fired[key] = primary | aux
        # Historical scoring tests the onset of each branch separately, with one-second hops.
        onset = episode_starts(primary, hw.row) | episode_starts(aux, hw.row)
        original[key] = onset & (hw.start_s < hw.offset[hw.row] + confirm.span)
    return original, fired, spec["sins_24h"]


def measure(hw, outputs, historical=False):
    labels = np.array([r.hazard for r in hw.rows])
    if "fireworks" not in outputs:
        labels[labels == "fireworks"] = "explosion"
    levels = np.array([r.ebr for r in hw.rows])
    delay = hw.start_s + 2 - hw.onset[hw.row]
    valid = delay > 0
    if not historical:
        valid &= (delay <= 5) & (hw.start_s < hw.offset[hw.row] + LAG_S)
    hit = np.zeros(len(labels), bool)
    for key, fired in outputs.items():
        hit[hw.row[valid & fired & (labels[hw.row] == key)]] = True
    return levels, labels, np.isin(labels, list(outputs)), hit


def summarize(*parts):
    levels, _, keep, hit = (np.concatenate(fields) for fields in zip(*parts))
    result = {}
    for name, band in BANDS.items():
        use = keep & np.isin(levels, band)
        result[name] = [int(hit[use].sum()), int(use.sum())]
    result["all"] = [int(hit[keep].sum()), int(keep.sum())]
    assert np.array_equal(np.sum([result[name] for name in BANDS], axis=0), result["all"])
    return result


def main():
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    cache = view(quiet)
    baseline = json.loads((HERE / "quiet_combined.json").read_text())
    n1 = LinearHead.load(GAIN / "N1_0_gain.npz")
    inputs = []
    for part in (data.SINS_PARTS["home_mix"], "sins_test"):
        inputs.append((data._windows_of(part), cache.windows(part)))
    hw, x = inputs[0]
    onset, fired, published = strix2(hw, x, quiet.layout)
    original = measure(hw, onset, historical=True)
    old = summarize(original)
    for name, recall in zip(BANDS, published["recall_loud_mid_0db"], strict=True):
        hits, total = old[name]
        assert hits / total == recall
    levels, labels, keep, hits = original
    for key, recall in published["per_hazard_loud_recall"].items():
        assert hits[(labels == key) & np.isin(levels, BANDS["loud"])].mean() == recall
    # Match today's target for both fireworks and explosions. Keep the original split for comparison.
    merged = fired.copy()
    merged["explosion"] = fired["explosion"] | merged.pop("fireworks")
    report = {"revision": REVISION, "published_rule": old, "strix2_separate_5s": summarize(measure(hw, fired)),
              "common_5s": {"strix2": summarize(measure(hw, merged))}, "current_5s": {}}
    for name, det, normal in (("quiet37", quiet, None), ("legacy_B_N1", detector("legacy", "B"), n1),
                              ("legacy_B", detector("legacy", "B"), None),
                              ("previous_N_all", detector("legacy", "N"), None)):
        parts = []
        for batch, wide in inputs:
            features = Features(det.layout, np.ascontiguousarray(wide[:, :det.layout.width]), batch.row)
            if name == "quiet37":
                decision = quiet.run(features, "home")
                ref = baseline["legacy_B"]["mixtures"]["arms"]["quiet37"]
            else:
                shifts = baseline[name]["quiet_shifts"]
                z = adjust(det, det.logits(features, "home"), features.x, normal)
                decision = decide(det, z, batch.row, "home", [shifts[k] for k in det.keys])
                ref = baseline[name]["mixtures"]["arms"]["recalibrated"]
            parts.append(measure(batch, dict(zip(det.keys, decision.fired.T))))
        np.testing.assert_array_equal(parts[0][2], keep)
        report["common_5s"][name] = summarize(parts[0])
        report["current_5s"][name] = summarize(*parts)
        assert report["current_5s"][name]["all"] == [ref["hits"], 2275]
    print(json.dumps(report, indent=2))
    (GAIN / "quiet_levels.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
