"""Calibrate a trusted float waveform graph with bounded audio in a child process."""
from __future__ import annotations

import hashlib
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
import soundfile
import soxr

from ..demo import FOLDER
from ..packages import discover, install_package, int8_id
from .embedded import analyze, payload
from .external import WaveformDetector, fingerprint


def representative(doc, audio):
    prep = doc["preprocessing"]
    rate = doc["audio"]["sample_rate"]
    n = doc["windowing"]["window_frames"]
    shape = (1, n) + ((1,) if prep["layout"] == "NTC" else ())
    for path in ([audio] if audio else sorted(FOLDER.glob("*.wav"))):
        with soundfile.SoundFile(path) as stream:
            if stream.channels > 8 or stream.samplerate > 384000:
                raise ValueError("Unsupported calibration audio")
            pcm = stream.read(min(stream.samplerate * 20, 2_000_000), dtype="float32", always_2d=True)
            x = soxr.resample(pcm.mean(axis=1), stream.samplerate, rate)
        for offset in range(0, min(len(x), n * 32), n):
            part = x[offset:offset+n]
            window = np.pad(part, (0, n - len(part)))
            yield ((window - prep.get("mean", 0)) / prep.get("std", 1)).reshape(shape)


def build(doc, audio, target, step):
    try:
        from ai_edge_litert._pywrap_tensorflow_lite_calibration_wrapper import CalibrationWrapper
    except ImportError as exc:
        raise RuntimeError("LiteRT calibration unavailable. Install ai-edge-litert 2.4.1.") from exc
    data = payload(doc)
    if analyze(doc, data).state != "FP32":
        raise ValueError("Choose a float32 TFLite graph")
    original = WaveformDetector(doc, data)
    calibrator = CalibrationWrapper(data, [], [])
    calibrator.Prepare()
    step.write_text("2/5 Calibrate with audio", encoding="utf-8")
    count = 0
    for window in representative(doc, audio):
        calibrator.FeedTensor([window])
        count += 1
    if not count:
        raise ValueError("Empty calibration audio")
    q = np.dtype(np.int8).num
    step.write_text("3/5 Quantize weights and activations", encoding="utf-8")
    binary = calibrator.QuantizeModel(q, q, False, q, np.dtype(np.int32).num, False, False)
    if analyze(doc, binary).state != "INT8":
        raise ValueError("Conversion did not produce full INT8")
    result = dict(doc, id=int8_id(doc["id"]), name=doc["name"] + " INT8",
                  model="model.tflite", artifacts={"model.tflite": hashlib.sha256(binary).hexdigest()})
    step.write_text("4/5 Compare FP32 and INT8 scores", encoding="utf-8")
    converted = WaveformDetector(result, binary)
    errors = []
    for window in representative(doc, audio):
        errors.append(float(np.max(np.abs(converted.invoke(window) - original.invoke(window)))))
    if not np.isfinite(errors).all():
        raise ValueError("Non-finite scores")
    with ZipFile(target, "x") as z:
        z.writestr("manifest.json", json.dumps(result, allow_nan=False))
        z.writestr(result["model"], binary)
    print(json.dumps(dict(windows=count, max_error=max(errors))))


def convert(doc, audio=None, *, watch=None):
    """Never overwrite an installed detector. Publish only after both runtimes ran."""
    with TemporaryDirectory() as folder, ExitStack() as cleanup:
        target = Path(folder) / "converted.zip"
        step = target.with_name("step")
        if watch:
            step.write_text("1/5 Check the FP32 model", encoding="utf-8")
            watch(step)
            cleanup.callback(watch, None)
        proc = subprocess.run([sys.executable, "-m", __name__, doc["id"], fingerprint(doc),
                               str(audio or ""), str(target)], capture_output=True, timeout=150)
        if proc.returncode:
            lines = proc.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError(lines[-1] if lines else f"LiteRT exit {proc.returncode}")
        stats = json.loads(proc.stdout.splitlines()[-1])
        step.write_text("5/5 Install the INT8 copy", encoding="utf-8")
        return install_package(target), stats


if __name__ == "__main__":
    _, name, expected, source, output = sys.argv
    package = discover()[0][name]
    if fingerprint(package) != expected:
        raise ValueError("Package changed during validation")
    build(package, Path(source) if source else None, Path(output), Path(output).with_name("step"))
