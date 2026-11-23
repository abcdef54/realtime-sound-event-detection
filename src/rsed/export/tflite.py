"""PyTorch EfficientAT MobileNetV3 -> TensorFlow graph -> TFLite (float32 / full-int8) for TFLite Micro.

Requires TensorFlow (run in the separate export environment, see README). The TF graph is built
directly from the PyTorch weights instead of going through ONNX converters, so the layout is
NHWC end-to-end with no transposes:

  * input: normalised log-mel (1, n_mels=128, n_frames, 1), i.e. H = mel bins, W = time frames
    (the mel front-end is NOT in the model; it runs as C code on the device);
  * BatchNorm is folded into the preceding conv (exact in float64, then cast to float32);
  * Hardswish is written as x * relu6(x + 3) / 6 (the TFLite converter fuses it to HARD_SWISH);
  * Linear layers (SE, AudioSet head) are 1x1 CONV_2D (per-channel int8 weights; FULLY_CONNECTED
    weights are per-tensor), and global average pooling is MEAN (own output scale);
  * no CONCATENATION (it forces one shared scale on all inputs) - pooled blocks are separate outputs;
  * stride-1 convs use 'SAME' (identical to PyTorch's symmetric padding for odd kernels);
    stride-2 convs use an explicit symmetric PAD + 'VALID', because TF 'SAME' pads
    asymmetrically for even input sizes and would shift the sampling grid.

Outputs (by name, via the TFLite signature):
  b5, b11, b13, b15 : avg-pooled block outputs; [mel_avgs | b5 | b11 | b13 | b15] with mel_avgs
              computed on the device is exactly the HEAR `*_all_b_mel_avgs` embedding (mn01: 184);
  pooled    : globally pooled final conv features ('clf1');
  logits    : AudioSet head (only in the `with_audioset_head=True` variant, used for evaluation).
"""
from __future__ import annotations

import numpy as np
import tensorflow as tf
import torch
from torch import nn

from ..models.mobilenetv3 import ConcurrentSEBlock, Conv2dNormActivation, InvertedResidual, MobileNetV3


def _fold_conv(cna: Conv2dNormActivation) -> dict:
    conv, bn = cna[0], cna[1]
    assert isinstance(conv, nn.Conv2d) and isinstance(bn, nn.BatchNorm2d) and conv.dilation == (1, 1)
    assert conv.kernel_size[0] == conv.kernel_size[1] and conv.kernel_size[0] % 2 == 1
    w = conv.weight.detach().double()
    scale = bn.weight.detach().double() / torch.sqrt(bn.running_var.detach().double() + bn.eps)
    bias = bn.bias.detach().double() - bn.running_mean.detach().double() * scale
    w = (w * scale[:, None, None, None]).numpy()
    depthwise = conv.groups > 1
    if depthwise:
        assert conv.groups == conv.in_channels == conv.out_channels
        tf_w = w.transpose(2, 3, 0, 1)  # (C,1,kh,kw) -> (kh,kw,C,1)
    else:
        tf_w = w.transpose(2, 3, 1, 0)  # (O,I,kh,kw) -> (kh,kw,I,O)
    act = None
    if len(cna) > 2:
        act = "hardswish" if isinstance(cna[2], nn.Hardswish) else "relu"
    return {"type": "conv", "w": tf.constant(tf_w.astype(np.float32)), "b": tf.constant(bias.numpy().astype(np.float32)),
            "stride": conv.stride[0], "k": conv.kernel_size[0], "depthwise": depthwise, "act": act}


def _dense(lin: nn.Linear) -> tuple[tf.Tensor, tf.Tensor]:
    """Linear layer as a 1x1 conv kernel (1, 1, in, out): TFLite quantizes CONV_2D weights
    per output channel, FULLY_CONNECTED weights only per tensor (which wrecks the small SE layers)."""
    w = lin.weight.detach().numpy().T.astype(np.float32)[None, None]
    return tf.constant(w), tf.constant(lin.bias.detach().numpy().astype(np.float32))


def global_avg_pool(x):
    """(1, H, W, C) -> (1, 1, 1, C) as MEAN. MEAN requantizes to its own (fine) output scale;
    AVERAGE_POOL_2D would keep the coarse scale of the full feature map, which destroyed the SE
    squeeze vectors and the pooled embeddings (measured: emb cosine 0.63)."""
    return tf.reduce_mean(x, axis=[1, 2], keepdims=True)


def dense_1x1(x, wb):
    """x: (1, 1, 1, in) -> (1, 1, 1, out) via CONV_2D."""
    return tf.nn.bias_add(tf.nn.conv2d(x, wb[0], strides=1, padding="VALID"), wb[1])


def hardswish(x):
    return x * tf.nn.relu6(x + 3.0) / 6.0


def hardswish_unfused(x):
    """Same function as x * min(max(x/6 + 1/2, 0), 1), written so the converter does not fuse it into
    HARD_SWISH (which has no 16x8 quantization support); lowers to ADD(+ReLU) / MINIMUM / MUL."""
    return x * tf.minimum(tf.maximum(x * (1.0 / 6.0) + 0.5, 0.0), 1.0)


class TFMobileNetV3(tf.Module):
    def __init__(self, net: MobileNetV3, with_audioset_head: bool = False, fuse_hardswish: bool = True):
        super().__init__()
        self.hswish = hardswish if fuse_hardswish else hardswish_unfused
        net = net.eval()
        self.collect = tuple(net.collect_component_ids)
        self.with_audioset_head = with_audioset_head
        self.components: list[list[dict]] = []
        for comp in net.features:
            if isinstance(comp, InvertedResidual):
                layers = []
                for layer in comp.block:
                    if isinstance(layer, Conv2dNormActivation):
                        layers.append(_fold_conv(layer))
                    elif isinstance(layer, ConcurrentSEBlock):
                        se = layer.conc_se_layers[0]
                        layers.append({"type": "se", "fc1": _dense(se.fc1), "fc2": _dense(se.fc2)})
                    else:
                        raise TypeError(type(layer))
                self.components.append([{"type": "block", "layers": layers, "residual": comp.use_res_connect}])
            else:
                self.components.append([_fold_conv(comp)])
        self.fc1 = _dense(net.classifier[2])
        self.fc2 = _dense(net.classifier[5])

    def _conv(self, x, L):
        s, k = L["stride"], L["k"]
        if s == 1:
            pad = "SAME"
        else:
            p = (k - 1) // 2
            x = tf.pad(x, [[0, 0], [p, p], [p, p], [0, 0]])
            pad = "VALID"
        if L["depthwise"]:
            y = tf.nn.depthwise_conv2d(x, L["w"], strides=[1, s, s, 1], padding=pad)
        else:
            y = tf.nn.conv2d(x, L["w"], strides=s, padding=pad)
        y = tf.nn.bias_add(y, L["b"])
        if L["act"] == "relu":
            y = tf.nn.relu(y)
        elif L["act"] == "hardswish":
            y = self.hswish(y)
        return y

    def _se(self, x, L):
        s = global_avg_pool(x)
        s = tf.nn.relu(dense_1x1(s, L["fc1"]))
        s = tf.sigmoid(dense_1x1(s, L["fc2"]))
        return x * s  # (1,H,W,C) * (1,1,1,C) broadcast MUL

    def __call__(self, mel):
        x = mel
        pooled_blocks = []
        for cid, comp in enumerate(self.components):
            for L in comp:
                if L["type"] == "conv":
                    x = self._conv(x, L)
                else:  # inverted residual block
                    inp = x
                    for sub in L["layers"]:
                        x = self._conv(x, sub) if sub["type"] == "conv" else self._se(x, sub)
                    if L["residual"]:
                        x = x + inp
            if cid in self.collect:
                pooled_blocks.append(global_avg_pool(x))
        pooled = global_avg_pool(x)
        # No CONCATENATION in the graph: TFLite forces all concat inputs to share one scale, and
        # AVERAGE_POOL_2D passes its scale upstream, which clipped the residual streams of blocks
        # 5/11 (measured). Each pooled block is a separate output; concatenate on the device.
        out = {f"b{cid}": tf.reshape(p, [-1, p.shape[-1]]) for cid, p in zip(self.collect, pooled_blocks)}
        out["pooled"] = tf.reshape(pooled, [-1, pooled.shape[-1]])
        if self.with_audioset_head:
            h = self.hswish(dense_1x1(pooled, self.fc1))
            out["logits"] = tf.reshape(dense_1x1(h, self.fc2), [-1, self.fc2[0].shape[-1]])
        return out




def concrete_function(tf_model: TFMobileNetV3, n_mels: int, n_frames: int):
    fn = tf.function(tf_model.__call__, input_signature=[tf.TensorSpec([1, n_mels, n_frames, 1], tf.float32, name="mel")])
    return fn.get_concrete_function()


QUANT_MODES = ("float32", "int8", "int16x8")


def convert(tf_model: TFMobileNetV3, n_mels: int, n_frames: int, representative: np.ndarray | None = None,
            mode: str = "int8") -> bytes:
    """mode: 'float32' | 'int8' (full integer, int8 I/O) | 'int16x8' (int16 activations, int8 weights,
    int16 I/O). Integer modes need `representative` mel windows for calibration."""
    assert mode in QUANT_MODES
    cf = concrete_function(tf_model, n_mels, n_frames)
    conv = tf.lite.TFLiteConverter.from_concrete_functions([cf], tf_model)
    if mode != "float32":
        def gen():
            for x in representative:
                yield [x[None, ..., None].astype(np.float32)]
        conv.optimizations = [tf.lite.Optimize.DEFAULT]
        conv.representative_dataset = gen
        if mode == "int8":
            conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
            conv.inference_input_type = conv.inference_output_type = tf.int8
        else:
            conv.target_spec.supported_ops = [
                tf.lite.OpsSet.EXPERIMENTAL_TFLITE_BUILTINS_ACTIVATIONS_INT16_WEIGHTS_INT8]
            conv.inference_input_type = conv.inference_output_type = tf.int16
    return conv.convert()


class TFLiteRunner:
    """Run a (float or int8) TFLite model on float mel windows; outputs (by signature name) as float."""

    def __init__(self, model_bytes: bytes, num_threads: int = 4):
        self.interp = tf.lite.Interpreter(model_content=model_bytes, num_threads=num_threads)
        self.runner = self.interp.get_signature_runner()
        self.inp_name, self.inp = next(iter(self.runner.get_input_details().items()))
        self.outs = self.runner.get_output_details()

    def quantize_input(self, mel: np.ndarray) -> np.ndarray:
        x = mel[None, ..., None].astype(np.float32)
        dt = self.inp["dtype"]
        if dt in (np.int8, np.int16):
            s, z = self.inp["quantization"]
            info = np.iinfo(dt)
            x = np.clip(np.round(x / s + z), info.min, info.max).astype(dt)
        return x

    def raw(self, mel: np.ndarray) -> dict[str, np.ndarray]:
        return self.runner(**{self.inp_name: self.quantize_input(mel)})

    def __call__(self, mel: np.ndarray) -> dict[str, np.ndarray]:
        res = {}
        for n, y in self.raw(mel).items():
            d = self.outs[n]
            if d["dtype"] in (np.int8, np.int16):
                s, z = d["quantization"]
                y = (y.astype(np.float32) - z) * s
            res[n] = y[0].astype(np.float32)
        return res

    def op_names(self, model_bytes: bytes) -> list[str]:
        """Builtin ops in the flatbuffer (interpreter without delegates, so XNNPACK doesn't hide ops)."""
        it = tf.lite.Interpreter(model_content=model_bytes, experimental_op_resolver_type=
                                 tf.lite.experimental.OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES)
        it.allocate_tensors()
        return sorted({op["op_name"] for op in it._get_ops_details()})

    def float_tensors(self) -> int:
        return sum(1 for t in self.interp.get_tensor_details() if t["dtype"] == np.float32)

    def dtype_name(self) -> str:
        return np.dtype(self.inp["dtype"]).name
