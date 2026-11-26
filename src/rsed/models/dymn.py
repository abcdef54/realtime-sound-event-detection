"""Dynamic MobileNet (DyMN), ported from EfficientAT/models/dymn/{model,dy_block,utils}.py.

Used only as an offline AudioSet *teacher tagger* (logits + pooled features); it is not exported to
TFLite: the per-sample dynamic convolution (batch folded into conv groups) has no TFLM equivalent.

Port notes (numerically equivalent to the original in eval mode, checked against the official code):
  * Only the configuration of the released AudioSet checkpoints: dynamic blocks at all 15 positions
    (`use_dy_blocks="all"`), Dy-ReLU-B (M=2), Dy-Conv (K=4), Coordinate Attention, 'mlp' head.
  * Dy-Conv temperature is fixed to 1.0. The official `get_model()` sets `T_max = pretrain_final_temp
    = 1.0` whenever pretrained weights are loaded; instantiating `DyMN(...)` directly would keep the
    training default 30, and a strict state-dict load cannot catch that (temperature is a plain
    attribute). The temperature schedule (`update_params`) is training-only and not ported.
  * `torchvision.ops.misc.ConvNormActivation` -> local `Conv2dNormActivation` (same submodule layout).
  * Parameters are allocated uninitialised: weights always come from the checkpoint (`strict=True`).
  * The logits keep shape (B, num_classes) (the original squeezes and re-unsqueezes for B == 1).
"""
from __future__ import annotations

from functools import partial

import numpy as np
import torch
import torch.nn.functional as F
from torch import Tensor, nn

from .mobilenetv3 import Conv2dNormActivation, make_divisible

_BN = partial(nn.BatchNorm2d, eps=0.001, momentum=0.01)


class DynamicInvertedResidualConfig:
    def __init__(self, input_channels: int, kernel: int, expanded_channels: int, out_channels: int,
                 activation: str, stride: int, dilation: int, width_mult: float):
        self.input_channels = make_divisible(input_channels * width_mult, 8)
        self.kernel = kernel
        self.expanded_channels = make_divisible(expanded_channels * width_mult, 8)
        self.out_channels = make_divisible(out_channels * width_mult, 8)
        self.use_hs = activation == "HS"
        self.stride = stride
        self.dilation = dilation
        self.width_mult = width_mult


class DynamicConv(nn.Module):
    """Convolution whose kernel is an attention-weighted mix of K kernels, per sample (Eq. 5-6)."""

    def __init__(self, in_channels: int, out_channels: int, context_dim: int, kernel_size: int, stride: int = 1,
                 dilation: int = 1, padding: int = 0, groups: int = 1, k: int = 4, temperature: float = 1.0):
        super().__init__()
        self.in_channels, self.out_channels, self.kernel_size = in_channels, out_channels, kernel_size
        self.stride, self.padding, self.dilation, self.groups, self.k = stride, padding, dilation, groups, k
        self.temperature = temperature
        self.residuals = nn.Sequential(nn.Linear(context_dim, k))  # att_groups = 1
        n = out_channels * (in_channels // groups) * kernel_size * kernel_size
        self.weight = nn.Parameter(torch.empty(1, 1, k, n))

    def forward(self, x: Tensor, g: tuple[Tensor, Tensor, Tensor]) -> Tensor:
        b, _, f, t = x.size()
        attention = F.softmax(self.residuals(g[0].view(b, -1)).view(b, 1, 1, -1) / self.temperature, dim=-1)
        w = (attention @ self.weight).transpose(1, 2).reshape(
            b * self.out_channels, self.in_channels // self.groups, self.kernel_size, self.kernel_size)
        # every sample has its own kernel: fold the batch into the channel/group dimension
        out = F.conv2d(x.reshape(1, -1, f, t), weight=w, bias=None, stride=self.stride, padding=self.padding,
                       dilation=self.dilation, groups=self.groups * b)
        return out.view(b, self.out_channels, out.size(-2), out.size(-1))


class DyReLUB(nn.Module):
    """Dynamic ReLU, variant B: M linear pieces per channel, coefficients from the context (Eq. 4)."""

    def __init__(self, channels: int, context_dim: int, M: int = 2):
        super().__init__()
        self.channels, self.M = channels, M
        self.coef_net = nn.Sequential(nn.Linear(context_dim, 2 * M * channels))
        self.register_buffer("lambdas", torch.tensor([1.0] * M + [0.5] * M))
        self.register_buffer("init_v", torch.tensor([1.0] + [0.0] * (2 * M - 1)))

    def forward(self, x: Tensor, g: tuple[Tensor, Tensor, Tensor]) -> Tensor:
        b = x.size(0)
        theta = 2 * torch.sigmoid(self.coef_net(g[0].view(b, -1))) - 1
        coefs = theta.view(-1, self.channels, 1, 1, 2 * self.M) * self.lambdas + self.init_v
        mapped = x.unsqueeze(-1) * coefs[..., :self.M] + coefs[..., self.M:]
        if self.M == 2:
            return torch.maximum(mapped[..., 0], mapped[..., 1])
        return mapped.max(dim=-1).values


class ContextGen(nn.Module):
    """Context vector H (for Dy-ReLU / Dy-Conv) + frequency/time sequences (for Coordinate Attention)."""

    def __init__(self, context_dim: int, in_ch: int, exp_ch: int, stride: int = 1):
        super().__init__()
        self.joint_conv = nn.Conv2d(in_ch, context_dim, kernel_size=1, bias=False)
        self.joint_norm = _BN(context_dim)
        self.joint_act = nn.Hardswish(inplace=True)
        self.conv_f = nn.Conv2d(context_dim, exp_ch, kernel_size=1)
        self.conv_t = nn.Conv2d(context_dim, exp_ch, kernel_size=1)
        if stride > 1:
            self.pool_f = nn.AvgPool2d(kernel_size=(3, 1), stride=(stride, 1), padding=(1, 0))
            self.pool_t = nn.AvgPool2d(kernel_size=(1, 3), stride=(1, stride), padding=(0, 1))
        else:
            self.pool_f = nn.Sequential()
            self.pool_t = nn.Sequential()

    def forward(self, x: Tensor) -> tuple[Tensor, Tensor, Tensor]:
        cf = F.adaptive_avg_pool2d(x, (None, 1))
        ct = F.adaptive_avg_pool2d(x, (1, None)).permute(0, 1, 3, 2)
        f, t = cf.size(2), ct.size(2)
        g_cat = self.joint_act(self.joint_norm(self.joint_conv(torch.cat([cf, ct], dim=2))))
        h_cf, h_ct = torch.split(g_cat, [f, t], dim=2)
        h_ct = h_ct.permute(0, 1, 3, 2)
        h_c = torch.mean(g_cat, dim=2, keepdim=True)
        return h_c, self.conv_f(self.pool_f(h_cf)), self.conv_t(self.pool_t(h_ct))


class DyBlock(nn.Module):
    """Dynamic inverted residual block. Submodule names match the original `DY_Block`."""

    def __init__(self, cnf: DynamicInvertedResidualConfig, context_ratio: int = 4, max_context_size: int = 128,
                 min_context_size: int = 32, dyrelu_k: int = 2, dyconv_k: int = 4, temperature: float = 1.0):
        super().__init__()
        if not (1 <= cnf.stride <= 2):
            raise ValueError("illegal stride value")
        self.use_res_connect = cnf.stride == 1 and cnf.input_channels == cnf.out_channels
        self.context_dim = int(np.clip(make_divisible(cnf.expanded_channels // context_ratio, 8),
                                       make_divisible(min_context_size * cnf.width_mult, 8),
                                       make_divisible(max_context_size * cnf.width_mult, 8)))
        act = nn.Hardswish if cnf.use_hs else nn.ReLU
        dyconv = partial(DynamicConv, context_dim=self.context_dim, k=dyconv_k, temperature=temperature)
        self.has_expansion = cnf.expanded_channels != cnf.input_channels
        if self.has_expansion:
            self.exp_conv = dyconv(cnf.input_channels, cnf.expanded_channels, kernel_size=1)
            self.exp_norm = _BN(cnf.expanded_channels)
            self.exp_act = act(inplace=True)
        stride = 1 if cnf.dilation > 1 else cnf.stride
        self.depth_conv = dyconv(cnf.expanded_channels, cnf.expanded_channels, kernel_size=cnf.kernel,
                                 groups=cnf.expanded_channels, stride=stride, dilation=cnf.dilation,
                                 padding=(cnf.kernel - 1) // 2 * cnf.dilation)
        self.depth_norm = _BN(cnf.expanded_channels)
        self.depth_act = DyReLUB(cnf.expanded_channels, self.context_dim, M=dyrelu_k)
        self.proj_conv = dyconv(cnf.expanded_channels, cnf.out_channels, kernel_size=1)
        self.proj_norm = _BN(cnf.out_channels)
        self.context_gen = ContextGen(self.context_dim, cnf.input_channels, cnf.expanded_channels, stride=stride)
        self.out_channels = cnf.out_channels

    def forward(self, x: Tensor) -> Tensor:
        inp = x
        g = self.context_gen(x)
        if self.has_expansion:
            x = self.exp_act(self.exp_norm(self.exp_conv(x, g)))
        x = self.depth_act(self.depth_norm(self.depth_conv(x, g)), g)
        x = x * g[1].sigmoid() * g[2].sigmoid()  # Coordinate Attention
        x = self.proj_norm(self.proj_conv(x, g))
        if self.use_res_connect:
            x = x + inp
        return x


def dymn_config(width_mult: float, strides: tuple[int, int, int, int] = (2, 2, 2, 2)):
    c = partial(DynamicInvertedResidualConfig, width_mult=width_mult)
    # input_channels, kernel, expanded_channels, out_channels, activation, stride, dilation
    setting = [
        c(16, 3, 16, 16, "RE", 1, 1),
        c(16, 3, 64, 24, "RE", strides[0], 1),
        c(24, 3, 72, 24, "RE", 1, 1),
        c(24, 5, 72, 40, "RE", strides[1], 1),
        c(40, 5, 120, 40, "RE", 1, 1),
        c(40, 5, 120, 40, "RE", 1, 1),
        c(40, 3, 240, 80, "HS", strides[2], 1),
        c(80, 3, 200, 80, "HS", 1, 1),
        c(80, 3, 184, 80, "HS", 1, 1),
        c(80, 3, 184, 80, "HS", 1, 1),
        c(80, 3, 480, 112, "HS", 1, 1),
        c(112, 3, 672, 112, "HS", 1, 1),
        c(112, 5, 672, 160, "HS", strides[3], 1),
        c(160, 5, 960, 160, "HS", 1, 1),
        c(160, 5, 960, 160, "HS", 1, 1),
    ]
    return setting, make_divisible(1280 * width_mult, 8)


class DyMN(nn.Module):
    """Input: (B, 1, n_mels, T) normalised log-mel. Output: logits (B, num_classes), pooled (B, 6*C_last)."""

    def __init__(self, width_mult: float, num_classes: int = 527, dropout: float = 0.2, temperature: float = 1.0):
        super().__init__()
        setting, last_channel = dymn_config(width_mult)
        self.in_c = Conv2dNormActivation(1, setting[0].input_channels, kernel_size=3, stride=2,
                                         norm_layer=_BN, activation_layer=nn.Hardswish)
        self.layers = nn.ModuleList(DyBlock(cnf, temperature=temperature) for cnf in setting)
        lastconv_out = 6 * setting[-1].out_channels
        self.out_c = Conv2dNormActivation(setting[-1].out_channels, lastconv_out, kernel_size=1,
                                          norm_layer=_BN, activation_layer=nn.Hardswish)
        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(start_dim=1),
            nn.Linear(lastconv_out, last_channel),
            nn.Hardswish(inplace=True),
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(last_channel, num_classes),
        )
        self.pooled_dim = lastconv_out
        self.num_classes = num_classes

    def forward(self, x: Tensor) -> tuple[Tensor, Tensor]:
        x = self.in_c(x)
        for layer in self.layers:
            x = layer(x)
        x = self.out_c(x)
        pooled = F.adaptive_avg_pool2d(x, 1).flatten(1)
        return self.classifier(x), pooled
