import numpy as np
import pytest

tf = pytest.importorskip("tensorflow")  # export env only (.venv-export)

from rsed.export.tflite import TFLiteRunner, TFMobileNetV3, convert, hardswish, hardswish_unfused  # noqa: E402
from rsed.models import EfficientATExtractor  # noqa: E402


@pytest.fixture(scope="module")
def mn01():
    return EfficientATExtractor.from_pretrained("mn01", device="cpu")


def test_tf_graph_matches_torch(mn01):
    import torch
    mel = np.random.default_rng(0).normal(size=(4, 128, 100)).astype(np.float32)
    logits, feats = mn01.net(torch.from_numpy(mel).unsqueeze(1))
    out = TFMobileNetV3(mn01.net, with_audioset_head=True)(tf.constant(mel[..., None]))
    np.testing.assert_allclose(out["logits"].numpy(), logits.detach().numpy(), atol=1e-4)
    for c, f in zip(mn01.net.collect_component_ids, feats["block_features"]):
        np.testing.assert_allclose(out[f"b{c}"].numpy(), f.detach().numpy(), atol=1e-4)


def test_hardswish_forms_equal():
    x = tf.constant(np.linspace(-8, 8, 10001, dtype=np.float32))
    assert float(tf.reduce_max(tf.abs(hardswish(x) - hardswish_unfused(x)))) < 1e-6


@pytest.mark.parametrize("mode", ["int8", "int16x8"])
def test_integer_export_runs(mn01, mode):
    cal = np.random.default_rng(1).normal(size=(16, 128, 100)).astype(np.float32)
    b = convert(TFMobileNetV3(mn01.net, False, fuse_hardswish=mode == "int8"), 128, 100, cal, mode)
    r = TFLiteRunner(b)
    assert not any(t["dtype"] == np.float32 for t in r.interp.get_tensor_details())
    assert "CONCATENATION" not in r.op_names(b) and "FULLY_CONNECTED" not in r.op_names(b)
    out = r(cal[0])
    assert set(out) == {"b5", "b11", "b13", "b15", "pooled"} and out["b5"].shape == (8,)
