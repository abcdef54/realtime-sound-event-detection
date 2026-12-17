"""Entry point for an explicitly trusted Python package. Runs with the plugin interpreter."""
from __future__ import annotations

from contextlib import closing
from dataclasses import asdict
import importlib.util
import json
from pathlib import Path
import sys


def python_info(doc, fingerprint):
    from rsed.sdk import AudioFormat, Capability, DetectorInfo, TailPolicy, Windowing

    if doc["audio"]["channels"] != 1 or doc["preprocessing"] != {"type": "none"}:
        raise ValueError("Python adapters require mono PCM and preprocessing type none.")
    if doc["audio"]["sample_rate"] > 384000 or len(doc.get("profiles", [])) > 1:
        raise ValueError("Expected at most one profile and a sample rate up to 384 kHz.")
    if not doc["model"].endswith(".py"):
        raise ValueError("The Python entry file must end in .py.")
    plan = doc.get("windowing")
    return DetectorInfo(doc["id"], doc["version"], fingerprint, tuple(doc["labels"]),
                        AudioFormat(doc["audio"]["sample_rate"]), tuple(doc.get("profiles", [])),
                        doc["outputs"]["score_kind"],
                        Windowing(plan["window_frames"], plan["hop_frames"], TailPolicy(plan["tail"])) if plan else None,
                        frozenset(map(Capability, doc["capabilities"])))


def run():
    if sys.prefix == sys.base_prefix or Path(sys.prefix).resolve() == Path(sys.argv[1]).resolve():
        raise ValueError("Use a separate Python virtual environment.")
    # Use the host SDK sources, with dependencies supplied entirely by the plugin venv.
    # In a wheel, adding the parent of rsed would also expose the host site-packages.
    host = importlib.util.spec_from_file_location("rsed", Path(__file__).resolve().parents[1] / "__init__.py")
    sys.modules["rsed"] = importlib.util.module_from_spec(host)
    host.loader.exec_module(sys.modules["rsed"])
    import numpy as np
    from rsed.sdk import Audio, Detector, check_detector, validate_prediction

    doc, fingerprint, operation = json.loads(Path("request.json").read_text(encoding="utf-8"))
    info = python_info(doc, fingerprint)
    spec = importlib.util.spec_from_file_location("rsed_plugin", Path("package") / doc["model"])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    with closing(module.build(info)) as detector:
        if not isinstance(detector, Detector) or detector.info != info:
            raise ValueError("build(info) must return a detector with the declared metadata and label order")
        if operation == "probe":
            return {}
        if operation == "test":
            return check_detector(detector, labels=doc["labels"])
        audio = Audio(np.load("input.npy", allow_pickle=False), info.audio.sample_rate)
        result = detector.predict(audio, cancel=None)
        validate_prediction(info, result, len(audio.samples))
        return asdict(result)


if __name__ == "__main__":
    Path("response.json").write_text(json.dumps(run(), allow_nan=False), encoding="utf-8")
