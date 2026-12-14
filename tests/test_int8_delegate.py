"""Host delegate parity. Build the shared library and set RSED_INT8_DELEGATE to run."""
import os
from pathlib import Path

import numpy as np
import pytest


pytestmark = pytest.mark.skipif(not os.environ.get("RSED_INT8_DELEGATE"), reason="requires the built CPU delegate")
BUNDLES = Path(__file__).resolve().parents[1] / "src/rsed/metadata/detectors"


def inputs(shape):
    rng = np.random.default_rng(44)
    for value in (-128, 0, 127):
        yield np.full(shape, value, np.int8)
    for _ in range(5):
        yield rng.integers(-128, 128, shape, dtype=np.int8)


@pytest.mark.parametrize("name", ["tyto_3.5", "tyto_3.6", "strix_3.5", "strix_3.8", "strix_3.8.1", "bubo_3.5"])
def test_feature_outputs_against_micro(name):
    from rsed.detector.features import FeatureLayout
    from rsed.runtime.tflm import TFLiteRefFeatureModel, TFLMFeatureModel

    bundle = BUNDLES / name
    path = bundle / "features_int8.tflite"
    layout = FeatureLayout.load(bundle / "features.json")
    host = TFLiteRefFeatureModel(path, layout)
    micro = TFLMFeatureModel(path, layout)
    assert any(op["op_name"] == "DELEGATE" for op in host.interp._get_ops_details())
    for q in inputs(host.interp.get_input_details()[0]["shape"]):
        for actual, expected in zip(host._invoke(q), micro._invoke(q), strict=True):
            np.testing.assert_array_equal(actual, expected)


def test_convolution_outputs_before_downstream_rounding():
    import flatbuffers
    from ai_edge_litert import schema_py_generated as schema
    from ai_edge_litert.interpreter import Interpreter, OpResolverType, load_delegate

    raw = (BUNDLES / "strix_3.5/features_int8.tflite").read_bytes()
    model = schema.ModelT.InitFromObj(schema.Model.GetRootAsModel(raw, 0))
    graph = model.subgraphs[0]
    # Expose intermediate outputs so later activation clamps cannot hide an error.
    codes = {schema.BuiltinOperator.CONV_2D, schema.BuiltinOperator.DEPTHWISE_CONV_2D}
    graph.outputs = [op.outputs[0] for op in graph.operators if model.operatorCodes[op.opcodeIndex].builtinCode in codes]
    builder = flatbuffers.Builder(1024)
    builder.Finish(model.Pack(builder), file_identifier=b"TFL3")
    options = dict(model_content=bytes(builder.Output()), num_threads=1,
                   experimental_op_resolver_type=OpResolverType.BUILTIN_REF)
    ref = Interpreter(**options)
    fast = Interpreter(**options, experimental_delegates=[load_delegate(os.environ["RSED_INT8_DELEGATE"])])
    for it in (ref, fast):
        it.allocate_tensors()
    assert any(op["op_name"] == "DELEGATE" for op in fast._get_ops_details())
    inp = ref.get_input_details()[0]
    for q in inputs(inp["shape"]):
        for it in (ref, fast):
            it.set_tensor(inp["index"], q)
            it.invoke()
        for index in graph.outputs:
            np.testing.assert_array_equal(fast.get_tensor(index), ref.get_tensor(index), err_msg=f"tensor {index}")
