"""Static checks for the RSED Waveform v1 resolver, separate from the Strix firmware."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
from zipfile import ZipFile

from .external import config
from ..packages import inspect_package, package_dir

CAPACITY = 2 * 1024**2
OPERATORS = set("""
FULLY_CONNECTED RESHAPE SOFTMAX CONV_2D DEPTHWISE_CONV_2D MEAN MAX_POOL_2D
AVERAGE_POOL_2D ADD MUL LOGISTIC RELU RELU6 PAD QUANTIZE CONCATENATION
REDUCE_MAX REDUCE_MIN NEG ABS HARD_SWISH
""".split())


@dataclass(frozen=True)
class Check:
    state: str
    reason: str


def payload(doc):
    if doc["runtime"] != "tflite":
        raise ValueError("Requires a TFLite waveform package")
    config(doc)
    path = package_dir() / (doc["id"] + ".zip")
    if inspect_package(path) != doc:
        raise ValueError("Package changed during validation")
    with ZipFile(path) as z:
        if z.getinfo(doc["model"]).file_size > 4 * CAPACITY:
            raise ValueError("Model exceeds the conversion limit")
        data = z.read(doc["model"])
    if hashlib.sha256(data).hexdigest() != doc["artifacts"][doc["model"]]:
        raise ValueError("Model checksum mismatch")
    return data


def analyze(doc, data):
    from ai_edge_litert import schema_py_generated as fb

    config(doc)
    if data[4:8] != b"TFL3":
        raise ValueError("Invalid TFLite model")
    model = fb.Model.GetRootAsModel(data)
    if model.Version() != 3 or model.SubgraphsLength() != 1:
        raise ValueError("Requires a single TFLite v3 graph")
    graph = model.Subgraphs(0)
    if graph.InputsLength() != 1 or graph.OutputsLength() != 1:
        raise ValueError("Expected one input and one output.")
    width = doc["windowing"]["window_frames"]
    shape = [1, width] + ([1] if doc["preprocessing"]["layout"] == "NTC" else [])
    tensors = graph.TensorsLength()
    if not 0 < tensors <= 8192 or not 0 < graph.OperatorsLength() <= 4096:
        raise ValueError("Invalid graph size")
    io = [graph.Inputs(0), graph.Outputs(0)]
    if not all(0 <= i < tensors for i in io):
        raise ValueError("Invalid tensor index")
    for index, expected in zip(io, (shape, [1, len(doc["labels"])])):
        t = graph.Tensors(index)
        if (list(t.ShapeAsNumpy()) != expected or
                t.ShapeSignatureLength() and list(t.ShapeSignatureAsNumpy()) != expected):
            raise ValueError(f"Expected fixed tensor {expected}")
    supported = {getattr(fb.BuiltinOperator, k) for k in OPERATORS}
    for i in range(graph.OperatorsLength()):
        index = graph.Operators(i).OpcodeIndex()
        if index >= model.OperatorCodesLength():
            raise ValueError("Invalid opcode index")
        op = model.OperatorCodes(index)
        code = max(op.BuiltinCode(), op.DeprecatedBuiltinCode())
        if code not in supported:
            name = next((k for k, v in vars(fb.BuiltinOperator).items() if v == code), str(code))
            raise ValueError(f"Waveform v1 · unsupported op {name}")
    types = fb.TensorType
    for i in range(tensors):
        t = graph.Tensors(i)
        if t.IsVariable() or t.Type() not in (types.FLOAT32, types.INT8, types.INT32):
            raise ValueError("Unsupported tensor type or state")
        if t.ShapeLength() and math.prod(map(int, t.ShapeAsNumpy())) > CAPACITY:
            raise ValueError("Tensor exceeds 2 MiB")
    if all(graph.Tensors(i).Type() == types.FLOAT32 for i in io):
        return Check("FP32", "Convert to INT8")
    if len(data) > CAPACITY or any(graph.Tensors(i).Type() == types.FLOAT32 for i in range(tensors)):
        raise ValueError("Requires full INT8 and a model up to 2 MiB")
    for index in io:
        t = graph.Tensors(index)
        q = t.Quantization()
        if (t.Type() != types.INT8 or not q or q.ScaleLength() != 1 or q.ZeroPointLength() != 1
                or not math.isfinite(q.Scale(0)) or q.Scale(0) <= 0 or not -128 <= q.ZeroPoint(0) <= 127):
            raise ValueError("Requires signed INT8 input and output")
    return Check("INT8", "Waveform v1 · verify on ESP32")


def inspect_model(doc):
    try:
        return analyze(doc, payload(doc))
    except Exception as exc:
        return Check("Blocked", str(exc) or "Invalid TFLite model")
