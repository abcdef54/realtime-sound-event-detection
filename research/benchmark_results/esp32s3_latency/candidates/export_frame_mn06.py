"""Export the official frame_mn06 backbone for the ESP32-S3 timing benchmark."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import soxr
import tensorflow as tf
import torch
from torch import nn
from torch.nn import functional as F

from rsed.build.export import hazard_windows, io_details
from rsed.export.tflite import _dense, _fold_conv, convert, dense_1x1, global_avg_pool, hardswish
from rsed.models.frontend import kaldi_mel_banks
from rsed.models.mobilenetv3 import ConcurrentSEBlock, MobileNetV3

CHECKPOINT_SHA = "5b8be0664ee194c0413010ae0c6886560f4fd98a9ca1a0c2825e409dfdf33472"
# PretrainedSED models/frame_mn/model.py, commit 1aa47e4. The stem stays at (2, 2).
FREQUENCY_STRIDES = (1, 2, 2, 1, 1, 2, 1, 2, 1, 1, 2, 1, 1, 1, 2)
TIME_STRIDES = (1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1)
MELS, FRAMES = 128, 200


def load_backbone(checkpoint):
    if hashlib.sha256(checkpoint.read_bytes()).hexdigest() != CHECKPOINT_SHA:
        raise ValueError(f"unexpected frame_mn06 checkpoint SHA-256 at {checkpoint}")
    backbone = MobileNetV3(.6).features
    for block, f_stride, t_stride in zip(backbone[1:-1], FREQUENCY_STRIDES, TIME_STRIDES, strict=True):
        depthwise = next(layer[0] for layer in block.block
                         if not isinstance(layer, ConcurrentSEBlock) and layer[0].groups > 1)
        depthwise.stride = (f_stride, t_stride)
        block.use_res_connect = depthwise.stride == (1, 1) and block.block[0][0].in_channels == block.out_channels
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    prefix = "model.frame_mn.features."
    backbone.load_state_dict({k.removeprefix(prefix): v for k, v in state.items() if k.startswith(prefix)}, strict=True)
    return backbone.eval()


def frame_mel(waveforms):
    return frame_mel_16k(soxr.resample(waveforms.T, 32000, 16000, quality="HQ").T)


def frame_mel_16k(waveforms):
    """PretrainedSED evaluation frontend on 16 kHz audio."""
    x = torch.from_numpy(waveforms)
    x = x[:, 1:] - .97 * x[:, :-1]
    stft = torch.stft(x, n_fft=512, hop_length=160, win_length=400, center=True,
                      window=torch.hann_window(400, periodic=False), return_complex=True)
    mel_banks = F.pad(kaldi_mel_banks(MELS, 512, 16000, 0., 7000.), (0, 1))
    mel = (mel_banks @ stft.abs().square()).clamp_min(1e-7).log()
    return ((mel + 4.5) / 5).numpy()


def conv(layer):
    folded = _fold_conv(layer)
    stride = (1, *layer[0].stride, 1)
    pad = (folded["k"] - 1) // 2
    kernel = tf.nn.depthwise_conv2d if folded["depthwise"] else tf.nn.conv2d

    def apply(x):
        if pad and stride != (1, 1, 1, 1):
            x = tf.pad(x, [[0, 0], [pad, pad], [pad, pad], [0, 0]])
            y = kernel(x, folded["w"], strides=stride, padding="VALID")
        else:
            y = kernel(x, folded["w"], strides=stride, padding="SAME")
        y = tf.nn.bias_add(y, folded["b"])
        if folded["act"] == "hardswish":
            return hardswish(y)
        if folded["act"] == "relu":
            return tf.nn.relu(y)
        return y

    return apply


def squeeze_excitation(layer):
    se, = layer.conc_se_layers
    fc1, fc2 = _dense(se.fc1), _dense(se.fc2)

    def apply(x):
        squeezed = tf.nn.relu(dense_1x1(global_avg_pool(x), fc1))
        return x * tf.sigmoid(dense_1x1(squeezed, fc2))

    return apply


class FrameBackbone(tf.Module):
    def __init__(self, backbone, strong_head=None):
        super().__init__()
        self.stem, self.last = conv(backbone[0]), conv(backbone[-1])
        self.blocks = [
            ([squeeze_excitation(x) if isinstance(x, ConcurrentSEBlock) else conv(x) for x in block.block],
             block.use_res_connect)
            for block in backbone[1:-1]
        ]
        self.head = _dense(strong_head) if strong_head is not None else None

    def __call__(self, mel):
        x = self.stem(mel)
        for layers, residual in self.blocks:
            start = x
            for layer in layers:
                x = layer(x)
            if residual:
                x = x + start
        frames = self.last(x)
        return {"frames": dense_1x1(frames, self.head) if self.head is not None else frames}


def conv_macs(backbone, mel):
    macs = []

    def count(layer, _inputs, output):
        macs.append(output.numel() * layer.weight[0].numel())

    hooks = [layer.register_forward_hook(count) for layer in backbone.modules() if isinstance(layer, nn.Conv2d)]
    try:
        with torch.inference_mode():
            backbone(mel)
    finally:
        for hook in hooks:
            hook.remove()
    return sum(macs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--strong-head", action="store_true", help="include all 447 native frame logits")
    args = parser.parse_args()

    torch.set_num_threads(1)
    backbone = load_backbone(args.checkpoint)
    head = None
    if args.strong_head:
        state = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
        head = nn.Linear(backbone[-1][0].out_channels, 447)
        head.load_state_dict({k: state[f"strong_head.{k}"] for k in ("weight", "bias")})
        head.eval()
    model = FrameBackbone(backbone, head)
    mel = frame_mel(hazard_windows(64, seed=6))
    assert mel.shape == (64, MELS, FRAMES)
    test = torch.from_numpy(mel[::16, None])
    with torch.inference_mode():
        reference = backbone(test).permute(0, 2, 3, 1)
        if head is not None:
            reference = head(reference)
        reference = reference.numpy()
    actual = np.concatenate([model(row[None, ..., None])["frames"].numpy() for row in mel[::16]])
    np.testing.assert_allclose(actual, reference, atol=2e-4, rtol=2e-4)

    raw = convert(model, MELS, FRAMES, mel, mode="int8")
    details = io_details(raw)
    assert details["input"]["shape"] == [1, MELS, FRAMES, 1]
    assert details["input"]["dtype"] == "int8"
    assert details["outputs"]["frames"]["dtype"] == "int8"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(raw)
    strix = MobileNetV3(.4).features.eval()
    print(f"FP32 max export difference {np.abs(reference - actual).max():.6g}")
    print(f"Convolution MACs per 2 s input. Strix {conv_macs(strix, test[:1]):,}, "
          f"frame_mn06 {conv_macs(backbone, test[:1]):,}")
    print(f"Model bytes {len(raw):,}, sha256 {hashlib.sha256(raw).hexdigest()}")
    print(details)


if __name__ == "__main__":
    main()
