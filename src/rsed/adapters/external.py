"""Single-input waveform classifiers. Opening a runtime is an explicit inference operation."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from zipfile import ZipFile

import numpy as np
import soxr

from ..audio import to_int16
from ..packages import discover, inspect_package, package_dir
from ..recordings import SR
from ..recordings.results import result_document
from ..sdk import (Audio, AudioFormat, Capability, Detection, DetectorInfo, Prediction,
                   TailPolicy, Windowing, WindowScores, check_cancelled, validate_prediction)

RUNTIMES = {"onnx": "onnxruntime", "tflite": "ai_edge_litert"}


def fingerprint(doc):
    return hashlib.sha256(json.dumps(doc, sort_keys=True, allow_nan=False).encode()).hexdigest()


def output_path(store, slug, doc, source="pc"):
    key = fingerprint(doc)
    if source == "board":
        key = hashlib.sha256(("ESP32:" + key).encode()).hexdigest()
    return store.portable(slug) / (key + ".json")


def config(doc):
    audio, prep, out = doc["audio"], doc["preprocessing"], doc["outputs"]
    if doc["runtime"] not in RUNTIMES:
        raise ValueError("Unsupported runtime. Choose ONNX or TFLite.")
    if (audio["channels"] != 1 or prep["type"] != "waveform" or prep.get("layout") not in ("NT", "NTC")
            or out["type"] != "window_scores" or len(doc.get("profiles", [])) > 1):
        raise ValueError("Expected mono NT or NTC waveform, window scores and at most one profile.")
    if set(doc["capabilities"]) - {"window_scores", "evidence"}:
        raise ValueError("This adapter supports window scores and evidence only.")
    if set(prep) - {"type", "layout", "mean", "std"} or set(out) - {"type", "score_kind", "thresholds"}:
        raise ValueError("Unsupported preprocessing or output options.")
    thresholds = out.get("thresholds")
    if not isinstance(thresholds, list) or len(thresholds) != len(doc["labels"]):
        raise ValueError("Specify one threshold per label in outputs.thresholds.")
    numbers = [*thresholds, prep.get("mean", 0), prep.get("std", 1)]
    if any(type(x) not in (int, float) or not math.isfinite(x) for x in numbers) or numbers[-1] <= 0:
        raise ValueError("Expected finite thresholds and normalization with positive std.")
    plan = doc["windowing"]
    if audio["sample_rate"] > 384000 or plan["window_frames"] > 16_000_000:
        raise ValueError("Unsupported sample rate or window length.")
    return DetectorInfo(doc["id"], doc["version"], fingerprint(doc), tuple(doc["labels"]),
                        AudioFormat(audio["sample_rate"]), tuple(doc.get("profiles", [])), out["score_kind"],
                        Windowing(plan["window_frames"], plan["hop_frames"], TailPolicy(plan["tail"])),
                        frozenset({Capability.WINDOW_SCORES, Capability.EVIDENCE}))


def unavailable(doc):
    """Metadata-only availability. Never load a graph just to list packages."""
    try:
        if doc["runtime"] == "python":
            from .plugin import interpreter
            interpreter(doc, fingerprint(doc))
            return ""
        config(doc)
    except ValueError as exc:
        return str(exc)
    runtime = RUNTIMES[doc["runtime"]]
    if importlib.util.find_spec(runtime) is None:
        return ("Install ONNX Runtime with the onnx extra." if runtime == "onnxruntime"
                else "Install LiteRT with the lite extra.")
    return ""


def restriction(action):
    """Actions unavailable for file-based waveform adapters, regardless of runtime."""
    if action in ("both", "replay", "view", "differences"):
        return "External detectors support PC inference only."
    if action in ("microphone", "record_mic"):
        return "This detector cannot stream live audio. Run a recording on page 3."
    if action in ("mode", "deadline", "profile"):
        return "This detector uses same-class interval overlap and a fixed profile."
    return ""


def _shape(actual, expected):
    if tuple(actual) != expected:
        raise ValueError(f"Expected tensor shape {expected}, got {tuple(actual)}")


def _onnx(data, shape, output):
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(data, options, providers=["CPUExecutionProvider"])
    if len(session.get_inputs()) != 1 or len(session.get_outputs()) != 1:
        raise ValueError("Expected one input and one output.")
    source, target = session.get_inputs()[0], session.get_outputs()[0]
    _shape(source.shape, shape)
    _shape(target.shape, output)
    if source.type != "tensor(float)" or target.type != "tensor(float)":
        raise ValueError("ONNX requires float32 input and output.")
    return lambda x: session.run([target.name], {source.name: x})[0]


def _quantization(detail):
    dtype = detail["dtype"]
    if dtype == np.float32:
        return None
    scale, zero = detail["quantization"]
    if (dtype not in (np.int8, np.uint8) or not math.isfinite(scale) or scale <= 0
            or len(detail["quantization_parameters"]["scales"]) != 1):
        raise ValueError("Expected float32 or per-tensor int8/uint8 quantization.")
    return scale, zero


def _tflite(data, shape, output):
    from ai_edge_litert.interpreter import Interpreter
    model = Interpreter(model_content=data, num_threads=1)
    inputs, outputs = model.get_input_details(), model.get_output_details()
    if len(inputs) != 1 or len(outputs) != 1:
        raise ValueError("Expected one input and one output.")
    source, target = inputs[0], outputs[0]
    _shape(source["shape_signature"], shape)
    _shape(target["shape_signature"], output)
    before, after = _quantization(source), _quantization(target)
    model.allocate_tensors()

    def invoke(x):
        if before:
            scale, zero = before
            bounds = np.iinfo(source["dtype"])
            x = np.clip(np.rint(x / scale) + zero, bounds.min, bounds.max).astype(source["dtype"])
        model.set_tensor(source["index"], x)
        model.invoke()
        y = model.get_tensor(target["index"])
        if after:
            scale, zero = after
            y = (y.astype(np.float32) - zero) * scale
        return y
    return invoke


class RecordingAdapter:
    def recording(self, pcm, slug, *, progress=None, cancel=None):
        rate = self.info.audio.sample_rate
        if not len(pcm):
            raise ValueError("empty audio file")
        samples = pcm
        if rate != SR:
            samples = to_int16(soxr.resample(pcm.astype(np.float32) / 32768, SR, rate, quality="HQ"))
            frames = max(1, round(len(pcm) / SR * rate))
            samples = np.pad(samples[:frames], (0, max(0, frames - len(samples))))
        result = self.predict(Audio(samples, rate), cancel=cancel, progress=progress)
        validate_prediction(self.info, result, len(samples))
        return result_document(self.info, result, slug, len(pcm) / SR, runtime=self.doc["runtime"], hardware="CPU")


class WaveformDetector(RecordingAdapter):
    def __init__(self, doc, data):
        self.doc = doc
        self.info = config(doc)
        prep = doc["preprocessing"]
        self.mean, self.std = prep.get("mean", 0), prep.get("std", 1)
        self.shape = (1, self.info.windowing.window_frames) + ((1,) if prep["layout"] == "NTC" else ())
        factory = _onnx if doc["runtime"] == "onnx" else _tflite
        self.invoke = factory(data, self.shape, (1, len(self.info.labels)))

    def close(self):
        self.invoke = None

    def predict(self, audio: Audio, *, cancel=None, progress=None) -> Prediction:
        if not self.invoke or audio.format != self.info.audio:
            raise ValueError("Closed detector or wrong audio format")
        check_cancelled(cancel)
        rate, plan = audio.sample_rate, self.info.windowing
        profile = self.info.profiles[0] if self.info.profiles else None
        thresholds = self.doc["outputs"]["thresholds"]
        active, events, windows = {}, [], []

        def finish(index):
            start, end, alert, peak = active.pop(index)
            events.append(Detection(self.info.labels[index], start, end, profile, alert, peak,
                                    (f"≥ {thresholds[index]:g}",)))

        frames = len(audio.samples)
        last = plan.processed_frames(frames) - plan.window_frames
        total = 0 if last < 0 else 1 + math.ceil(last / plan.hop_frames)
        for n, offset in enumerate(plan.starts(frames), 1):
            check_cancelled(cancel)
            piece = audio.samples[offset:offset + plan.window_frames, 0]
            x = np.zeros(plan.window_frames, np.float32)
            x[:len(piece)] = piece.astype(np.float32) / 32768
            x = (x - self.mean) / self.std
            raw = self.invoke(x.reshape(self.shape))
            _shape(raw.shape, (1, len(self.info.labels)))
            values = tuple(map(float, raw[0]))
            if self.info.score_kind == "probability" and not all(0 <= v <= 1 for v in values):
                raise ValueError("Probability outside [0, 1]")
            start, end = offset / rate, (offset + plan.window_frames) / rate
            windows.append(WindowScores(start, end, values, profile))
            for i, value in enumerate(values):
                if value >= thresholds[i]:
                    first, _, alert, peak = active.get(i, (start, end, end, value))
                    active[i] = (first, end, alert, max(peak, value))
                elif i in active:
                    finish(i)
            if progress:
                progress(n, total)
        for i in list(active):
            finish(i)
        check_cancelled(cancel)
        return Prediction(tuple(sorted(events, key=lambda e: e.start_s)), tuple(windows))


def load_external(name: str) -> RecordingAdapter:
    doc = discover()[0].get(name)
    if not doc:
        raise ValueError(f"Unknown detector {name!r}")
    if reason := unavailable(doc):
        raise ValueError(reason)
    path = package_dir() / (name + ".zip")
    try:
        if inspect_package(path) != doc:
            raise ValueError("Package changed during validation")
        if doc["runtime"] == "python":
            from .plugin import Plugin
            return Plugin(doc, fingerprint(doc), path)
        with ZipFile(path) as archive:
            data = archive.read(doc["model"])
        if hashlib.sha256(data).hexdigest() != doc["artifacts"][doc["model"]]:
            raise ValueError("Model checksum mismatch")
        return WaveformDetector(doc, data)
    except Exception as exc:
        raise ValueError(f"{name}: cannot load {doc['runtime']} model. {exc}") from exc
