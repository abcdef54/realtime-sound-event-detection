"""Rebuild the tiny waveform detector and two labeled recordings with Desktop."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import flatbuffers
import numpy as np
import soundfile
from ai_edge_litert import schema_py_generated as schema

ROOT = Path(__file__).resolve().parents[2] / "src/rsed/resources/demo"
RATE, WIDTH = 8000, 800


def tensor(name, shape, buffer=0):
    t = schema.TensorT()
    t.name, t.shape, t.buffer = name, shape, buffer
    return t


def build():
    ROOT.mkdir(exist_ok=True)
    tone = np.sin(2 * np.pi * 440 * np.arange(WIDTH) / RATE)
    model = schema.ModelT()
    model.version = 3
    code = schema.OperatorCodeT()
    code.builtinCode = code.deprecatedBuiltinCode = schema.BuiltinOperator.FULLY_CONNECTED
    model.operatorCodes = [code]
    graph = schema.SubGraphT()
    graph.name = "tone"
    graph.inputs, graph.outputs = [0], [3]
    graph.tensors = [tensor("audio", [1, WIDTH]), tensor("weights", [1, WIDTH], 1),
                     tensor("bias", [1], 2), tensor("correlation", [1, 1])]
    op = schema.OperatorT()
    op.inputs, op.outputs = [0, 1, 2], [3]
    op.builtinOptionsType = schema.BuiltinOptions.FullyConnectedOptions
    op.builtinOptions = schema.FullyConnectedOptionsT()
    graph.operators = [op]
    model.subgraphs = [graph]
    model.buffers = [schema.BufferT() for _ in range(3)]
    model.buffers[1].data = (tone * (2 / WIDTH)).astype("<f4").view("u1")
    model.buffers[2].data = np.zeros(4, "u1")
    builder = flatbuffers.Builder(4096)
    builder.Finish(model.Pack(builder), b"TFL3")
    data = builder.Output()
    manifest = dict(manifest_version=1, api_version=1, id="rsed_demo_tone", name="Demo 440 Hz",
                    version="1", runtime="tflite", model="tone.tflite",
                    artifacts={"tone.tflite": hashlib.sha256(data).hexdigest()},
                    audio=dict(sample_rate=RATE, channels=1), labels=["alarm"], profiles=["home"],
                    preprocessing=dict(type="waveform", layout="NT"),
                    windowing=dict(window_frames=WIDTH, hop_frames=WIDTH, tail="pad"),
                    outputs=dict(type="window_scores", score_kind="raw", thresholds=[0.35]),
                    capabilities=["window_scores"])
    with ZipFile(ROOT / "tone.zip", "w") as z:
        z.writestr(ZipInfo("manifest.json"), json.dumps(manifest))
        z.writestr(ZipInfo("tone.tflite"), data)
    for name, amplitude in [("tone", 0.75), ("quiet", 0.05)]:
        soundfile.write(ROOT / (name + ".wav"), amplitude * np.tile(tone, 10), RATE)
        events = [dict(hazard="alarm", start=0, end=1)] if name == "tone" else []
        (ROOT / (name + ".json")).write_text(json.dumps(dict(events=events)) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
