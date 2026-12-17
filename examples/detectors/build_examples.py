"""Rebuild the small CPU examples with onnx and tensorflow. No training data required."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import onnx
from onnx import TensorProto, helper
import tensorflow as tf

# Two independent peaks per second of audio, in the order positive then negative.
inputs = [helper.make_tensor_value_info("pcm", TensorProto.FLOAT, [1, 16000])]
outputs = [helper.make_tensor_value_info("peaks", TensorProto.FLOAT, [1, 2])]
graph = helper.make_graph([
    helper.make_node("Neg", ["pcm"], ["negative"]),
    helper.make_node("Concat", ["pcm", "negative"], ["merged"], axis=0),
    helper.make_node("ReduceMax", ["merged"], ["raw"], axes=[1], keepdims=0),
    helper.make_node("Relu", ["raw"], ["positive"]),
    helper.make_node("Unsqueeze", ["positive"], ["peaks"], axes=[0]),
], "peaks", inputs, outputs)
model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 12)], ir_version=9)
onnx.checker.check_model(model)


@tf.function(input_signature=[tf.TensorSpec([1, 16000], tf.float32)])
def peaks(x):
    return tf.nn.relu(tf.stack([tf.reduce_max(x, 1), tf.reduce_max(-x, 1)], 1))


converter = tf.lite.TFLiteConverter.from_concrete_functions([peaks.get_concrete_function()], peaks)
converter.optimizations = [tf.lite.Optimize.DEFAULT]
converter.representative_dataset = lambda: ([tf.fill([1, 16000], v)] for v in (-1., 0., 1.))
converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
converter.inference_input_type = tf.int8
converter.inference_output_type = tf.int8
for runtime, data in [("onnx", model.SerializeToString()), ("tflite", converter.convert())]:
    name = "peaks_" + runtime
    filename = "model." + runtime
    manifest = dict(manifest_version=1, api_version=1, id=name, name="Waveform peaks", version="1.0",
                    runtime=runtime, model=filename, artifacts={filename: hashlib.sha256(data).hexdigest()},
                    audio=dict(sample_rate=16000, channels=1), labels=["positive_peak", "negative_peak"],
                    profiles=["studio"], capabilities=["window_scores"],
                    windowing=dict(window_frames=16000, hop_frames=8000, tail="align_end"),
                    preprocessing=dict(type="waveform", layout="NT"),
                    outputs=dict(type="window_scores", score_kind="amplitude", thresholds=[0.5, 0.5]))
    with ZipFile(Path(__file__).with_name(name + ".zip"), "w") as package:
        package.writestr("manifest.json", json.dumps(manifest, indent=2))
        package.writestr(filename, data)
