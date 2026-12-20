"""Pre-adapter reference. See docs/en/7-development/4-tests.md for reproduction and tolerances."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pytest

from rsed.audio import load_audio, tile_starts, to_int16
from rsed.detector import Detector, bundle_names, bundle_path
from rsed.detector.spec import sha256
from rsed.detector.identity import bundle_info
from rsed.recordings.results import validate_result, version_native
from rsed.reallife.run import detect, int8_stream, run
from rsed.recordings import SR, RecordingStore, write_json
from rsed.recordings.document import episodes
from rsed.recordings.metrics import local_results, scores
from rsed.tui.services import SAMPLE

GOLD = Path(__file__).parent / "golden"
MODELS = ("bubo_3.5", "strix_3.5", "strix_3.6", "strix_3.7_quiet", "strix_3.8",
          "strix_4.0", "tyto_3.5", "tyto_3.6")
METRICS = ("class_aware_any", "class_aware_at_5s", "class_agnostic_any", "class_agnostic_at_5s")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def samples():
    pcm = to_int16(load_audio(SAMPLE, SR))
    return {"short": np.zeros(SR, dtype=np.int16), "glass": pcm, "tail": pcm[:-137]}


def capture_samples(path):
    arrays = {}
    for model in MODELS:
        det = Detector.load(bundle_path(model))
        for case, pcm in samples().items():
            key = f"{model}/{case}"
            starts = tile_starts(len(pcm), int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR))
            main, extra = int8_stream(det, pcm, starts)
            arrays[key + "/main"], arrays[key + "/extra"] = main, extra
            arrays[key + "/document"] = np.array(json.dumps(detect(det, pcm)))
    np.savez_compressed(path, **arrays)


def test_baseline_covers_original_detectors():
    baseline = json.loads((GOLD / "detector_corpus.json").read_text())
    assert set(MODELS) <= set(bundle_names())
    for model in MODELS:
        assert sha256(bundle_path(model) / "spec.json") == baseline["bundles"][model]


@pytest.mark.parametrize("model", MODELS)
def test_saved_features_reproduce_predictions(model):
    """Works without audio files, LiteRT, the native frontend or the private corpus."""
    det = Detector.load(bundle_path(model))
    with np.load(GOLD / "detector_samples.npz") as data:
        for case in ("short", "glass", "tail"):
            key = f"{model}/{case}"
            features = det.features(data[key + "/main"], data[key + "/extra"])
            doc = json.loads(str(data[key + "/document"]))
            assert det.keys == doc["hazards"]
            assert list(det.spec.sites) == list(doc["decisions"])
            for site, expected in doc["decisions"].items():
                actual = det.run(features, site, trace=True)
                # JSON rounds scores to six places. Allow float32 summation differences.
                np.testing.assert_allclose(actual.scores, doc["scores_by_set"][site], atol=2.5e-6, rtol=0)
                np.testing.assert_array_equal(actual.fired, expected["fired"])
                np.testing.assert_array_equal(actual.onset, expected["onset"])
                assert episodes(actual, doc["window_starts"], det.spec.window_seconds) == doc["episodes"][site]


@pytest.mark.parametrize("model", MODELS)
def test_audio_reproduces_predictions(model):
    pytest.importorskip("ai_edge_litert")
    det = Detector.load(bundle_path(model))
    with np.load(GOLD / "detector_samples.npz") as data:
        for case, pcm in samples().items():
            want = json.loads(str(data[f"{model}/{case}/document"]))
            got = detect(det, pcm)
            for site in want["scores_by_set"]:
                np.testing.assert_allclose(got["scores_by_set"][site], want["scores_by_set"][site],
                                           atol=3e-6, rtol=0)
            for field in ("window_starts", "decisions", "episodes"):
                assert got[field] == want[field], (model, case, field)


def corpus(label_sets: list[Path], reference: Path):
    """Read the original 98 cached feature sets. Never replace a user's saved run."""
    original = RecordingStore.named()
    slugs = sorted(json.loads((reference / "real_life_digest.json").read_text())["Strix 3.5"])
    assert len(slugs) == 98
    result = {"bundles": {}, "runs": {}, "recordings": len(slugs), "evaluations": {}}
    stores = {}
    with TemporaryDirectory() as folder:
        for labels in label_sets:
            store = RecordingStore("reference", Path(folder), labels)
            digest = hashlib.sha256(canonical({s: store.labels_of(s) for s in slugs})).hexdigest()
            stores[digest] = store
            result["evaluations"][digest] = {}
        for slug in slugs:
            write_json(Path(folder) / slug / "meta.json", original.meta(slug))
        for model in MODELS:
            det = Detector.load(bundle_path(model))
            info = bundle_info(det)
            result["bundles"][model] = sha256(det.bundle / "spec.json")
            keys = [model, model + "_board"] if model == "strix_4.0" else [model]
            for key in keys:
                print("Checking", key, flush=True)
                hashes = {f: hashlib.sha256() for f in ("window_starts", "scores_by_set", "decisions", "episodes")}
                for slug in slugs:
                    target = Path(folder) / slug / original.model_file(slug, key).name
                    if key == model:
                        doc = run(original, slug, det, model, extract=False, out=target)
                    else:
                        doc = json.loads(original.model_file(slug, key).read_text(encoding="utf-8"))
                        assert doc["source"] == "board"
                        version_native(doc, info, slug, original.meta(slug)["duration"],
                                       runtime="TFLite Micro", hardware="ESP32-S3")
                        write_json(target, doc, indent=None)
                    validate_result(doc, slug, original.meta(slug)["duration"])
                    assert len(doc["events"]) == sum(len(ep["hazards"])
                                                     for site in doc["episodes"].values() for ep in site)
                    for field, digest in hashes.items():
                        digest.update(canonical([slug, doc[field]]))
                result["runs"][key] = {field: digest.hexdigest() for field, digest in hashes.items()}
            for digest, store in stores.items():
                for source, (report, judgments) in local_results(store, model).items():
                    assert report["recordings"] == len(slugs)
                    key = model if source == "Local PC" else model + "_board"
                    result["runs"][key]["windows"] = report["windows"]
                    metrics = result["evaluations"][digest][key] = {}
                    for metric in METRICS:
                        for row in scores(model, source, report, judgments, metric):
                            metrics.setdefault(row.profile, {})[metric] = {
                                "hits": row.hits, "events": row.events, "recall": row.recall,
                                "precision": row.precision, "f1": row.f1, "inferred": row.inferred}
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True, help="Folder with the full reference JSON files")
    parser.add_argument("--labels", type=Path, nargs="+", required=True)
    parser.add_argument("--capture", type=Path, help="Write a new baseline in a new directory instead of verifying")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so reference assertions are enabled")
    if args.capture:
        args.capture.mkdir(parents=True)
        capture_samples(args.capture / "detector_samples.npz")
        write_json(args.capture / "detector_corpus.json", corpus(args.labels, args.reference), sort_keys=True)
    else:
        expected = json.loads((args.reference / "detector_corpus.json").read_text())
        actual = corpus(args.labels, args.reference)
        for field in ("recordings", "bundles"):
            assert actual[field] == expected[field], field
        for model, reference in expected["runs"].items():
            for field, value in reference.items():
                assert actual["runs"][model][field] == value, (model, field)
        for digest, metrics in actual["evaluations"].items():
            assert digest in expected["evaluations"], f"Unrecognized label set {digest}"
            reference = expected["evaluations"][digest]
            assert metrics.keys() == reference.keys(), digest
            for key, values in metrics.items():
                assert reference[key] == values, (digest, key)
        print("All reference runs match.")
