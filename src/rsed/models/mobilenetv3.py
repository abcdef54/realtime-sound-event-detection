"""MobileNetV3 for audio, ported from EfficientAT_HEAR/hear_mn/models/{MobileNetV3,block_types,utils}.py.

Port notes (all numerically equivalent to the original in eval mode):
  * `torchvision.ops.misc.ConvNormActivation` is replaced by a local `Conv2dNormActivation` with the
    same submodule layout (0=conv, 1=bn, 2=act), so official state-dict keys load with strict=True.
    This drops the torchvision dependency (ConvNormActivation is deprecated upstream).
  * Only the configuration used by the released AudioSet checkpoints is supported:
    channel-wise Squeeze-and-Excitation (se_dims='c', se_agg='max', se_r=4) and the 'mlp' head.
    With a single SE branch, the original `max` over a stack of one tensor is the identity, so it
    is skipped (fewer ops; friendlier to TFLite Micro conversion).
  * The original logits are `.squeeze()`d and re-unsqueezed for batch size 1; here they keep shape
    (B, num_classes) directly.
  * SE-bottleneck feature collection (modes 'se5', ...) is not ported: the `*_all_b_mel_avgs`
    configs do not use it.
"""
from __future__ import annotations

from functools import partial
from typing import Callable

import torch
import torch.nn.functional as F
from torch import Tensor, nn


def make_divisible(v: float, divisor: int, min_value: int | None = None) -> int:
    if min_value is None:
        min_value = divisor
    new_v = max(min_value, int(v + divisor / 2) // divisor * divisor)
    if new_v < 0.9 * v:  # make sure that round down does not go down by more than 10%
        new_v += divisor
    return new_v


class Conv2dNormActivation(nn.Sequential):
    """Same structure/semantics as torchvision's ConvNormActivation (bias only without norm)."""

    def __init__(self, in_ch: int, out_ch: int, kernel_size: int = 3, stride: int = 1,
                 groups: int = 1, dilation: int = 1,
                 norm_layer: Callable[..., nn.Module] | None = nn.BatchNorm2d,
                 activation_layer: Callable[..., nn.Module] | None = nn.ReLU):
        padding = (kernel_size - 1) // 2 * dilation
        layers: list[nn.Module] = [
            nn.Conv2d(in_ch, out_ch, kernel_size, stride, padding, dilation=dilation, groups=groups,
                      bias=norm_layer is None)
        ]
        if norm_layer is not None:
            layers.append(norm_layer(out_ch))
        if activation_layer is not None:
            layers.append(activation_layer(inplace=True))
        super().__init__(*layers)


class SqueezeExcitation(nn.Module):
    """Channel-wise SE (se_dim=1): pools over frequency and time."""

    def __init__(self, input_dim: int, squeeze_dim: int):
        super().__init__()
        self.fc1 = nn.Linear(input_dim, squeeze_dim)
        self.fc2 = nn.Linear(squeeze_dim, input_dim)
        self.activation = nn.ReLU()
        self.scale_activation = nn.Sigmoid()

    def forward(self, x: Tensor) -> Tensor:
        scale = x.mean(dim=(2, 3))
        scale = self.scale_activation(self.fc2(self.activation(self.fc1(scale))))
        return x * scale[:, :, None, None]


class ConcurrentSEBlock(nn.Module):
    """Kept as a container so state-dict keys (`conc_se_layers.0.fc1...`) match the original."""

    def __init__(self, c_dim: int, se_r: int = 4):
        super().__init__()
        self.conc_se_layers = nn.ModuleList([SqueezeExcitation(c_dim, make_divisible(c_dim // se_r, 8))])

    def forward(self, x: Tensor) -> Tensor:
        return self.conc_se_layers[0](x)


class InvertedResidualConfig:
    def __init__(self, input_channels: int, kernel: int, expanded_channels: int, out_channels: int,
                 use_se: bool, activation: str, stride: int, dilation: int, width_mult: float):
        self.input_channels = self.adjust_channels(input_channels, width_mult)
        self.kernel = kernel
        self.expanded_channels = self.adjust_channels(expanded_channels, width_mult)
        self.out_channels = self.adjust_channels(out_channels, width_mult)
        self.use_se = use_se
        self.use_hs = activation == "HS"
        self.stride = stride
        self.dilation = dilation

    @staticmethod
    def adjust_channels(channels: int, width_mult: float) -> int:
        return make_divisible(channels * width_mult, 8)


class InvertedResidual(nn.Module):
    def __init__(self, cnf: InvertedResidualConfig, norm_layer: Callable[..., nn.Module]):
        super().__init__()
        if not (1 <= cnf.stride <= 2):
            raise ValueError("illegal stride value")
        self.use_res_connect = cnf.stride == 1 and cnf.input_channels == cnf.out_channels
        act = nn.Hardswish if cnf.use_hs else nn.ReLU
        layers: list[nn.Module] = []
        if cnf.expanded_channels != cnf.input_channels:  # expand
            layers.append(Conv2dNormActivation(cnf.input_channels, cnf.expanded_channels, kernel_size=1,
                                               norm_layer=norm_layer, activation_layer=act))
        stride = 1 if cnf.dilation > 1 else cnf.stride
        layers.append(Conv2dNormActivation(cnf.expanded_channels, cnf.expanded_channels,  # depthwise
                                           kernel_size=cnf.kernel, stride=stride, dilation=cnf.dilation,
                                           groups=cnf.expanded_channels, norm_layer=norm_layer,
                                           activation_layer=act))
        if cnf.use_se:
            layers.append(ConcurrentSEBlock(cnf.expanded_channels))
        layers.append(Conv2dNormActivation(cnf.expanded_channels, cnf.out_channels, kernel_size=1,  # project
                                           norm_layer=norm_layer, activation_layer=None))
        self.block = nn.Sequential(*layers)
        self.out_channels = cnf.out_channels

    def forward(self, x: Tensor) -> Tensor:
        result = self.block(x)
        if self.use_res_connect:
            result = result + x
        return result


def mobilenet_v3_config(width_mult: float, strides: tuple[int, int, int, int] = (2, 2, 2, 2)):
    bneck = partial(InvertedResidualConfig, width_mult=width_mult)
    # input_channels, kernel, expanded_channels, out_channels, use_se, activation, stride, dilation
    setting = [
        bneck(16, 3, 16, 16, False, "RE", 1, 1),
        bneck(16, 3, 64, 24, False, "RE", strides[0], 1),
        bneck(24, 3, 72, 24, False, "RE", 1, 1),
        bneck(24, 5, 72, 40, True, "RE", strides[1], 1),
        bneck(40, 5, 120, 40, True, "RE", 1, 1),
        bneck(40, 5, 120, 40, True, "RE", 1, 1),
        bneck(40, 3, 240, 80, False, "HS", strides[2], 1),
        bneck(80, 3, 200, 80, False, "HS", 1, 1),
        bneck(80, 3, 184, 80, False, "HS", 1, 1),
        bneck(80, 3, 184, 80, False, "HS", 1, 1),
        bneck(80, 3, 480, 112, True, "HS", 1, 1),
        bneck(112, 3, 672, 112, True, "HS", 1, 1),
        bneck(112, 5, 672, 160, True, "HS", strides[3], 1),
        bneck(160, 5, 960, 160, True, "HS", 1, 1),
        bneck(160, 5, 960, 160, True, "HS", 1, 1),
    ]
    last_channel = InvertedResidualConfig.adjust_channels(1280, width_mult)
    return setting, last_channel


class MobileNetV3(nn.Module):
    """EfficientAT MobileNetV3 ('mlp' head). Input: (B, 1, n_mels, T) normalised log-mel."""

    def __init__(self, width_mult: float, num_classes: int = 527,
                 collect_component_ids: tuple[int, ...] = (5, 11, 13, 15), dropout: float = 0.2):
        super().__init__()
        setting, last_channel = mobilenet_v3_config(width_mult)
        norm_layer = partial(nn.BatchNorm2d, eps=0.001, momentum=0.01)
        layers: list[nn.Module] = [
            Conv2dNormActivation(1, setting[0].input_channels, kernel_size=3, stride=2,
                                 norm_layer=norm_layer, activation_layer=nn.Hardswish)
        ]
        layers += [InvertedResidual(cnf, norm_layer) for cnf in setting]
        lastconv_in = setting[-1].out_channels
        lastconv_out = 6 * lastconv_in
        layers.append(Conv2dNormActivation(lastconv_in, lastconv_out, kernel_size=1,
                                           norm_layer=norm_layer, activation_layer=nn.Hardswish))
        self.features = nn.Sequential(*layers)
        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(start_dim=1),
            nn.Linear(lastconv_out, last_channel),
            nn.Hardswish(inplace=True),
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(last_channel, num_classes),
        )
        self.collect_component_ids = tuple(collect_component_ids)
        # channel count of every collected block output (component 0 is the input conv)
        self.block_feature_dims = tuple(layers[i].out_channels if i > 0 else setting[0].input_channels
                                        for i in self.collect_component_ids)
        self.pooled_dim = lastconv_out  # 'clf1' in the HEAR wrapper
        self.num_classes = num_classes

    def forward(self, x: Tensor) -> tuple[Tensor, dict[str, list[Tensor]]]:
        block_features: list[Tensor] = []
        for component_id, component in enumerate(self.features):
            x = component(x)
            if component_id in self.collect_component_ids:
                # avg_ch_pool: global average over (freq, time)
                block_features.append(x.mean(dim=(2, 3)))
        pooled = F.adaptive_avg_pool2d(x, 1).flatten(1)
        logits = self.classifier(x)
        return logits, {"block_features": block_features, "classifier_features": [pooled]}
