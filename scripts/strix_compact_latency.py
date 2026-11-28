"""Batch-one CPU FP32 latency of the selected compact Strix 1 models."""
import argparse
import os
from pathlib import Path
from time import perf_counter_ns

import numpy as np
import torch
from torch.nn import functional as F

from rsed.hazard_head import LinearHead
from rsed.models.extractor import EfficientATExtractor
from strix_compact_train import CONFIG, OUT, model_specs, direct_columns


def projections(net, name, spec, include_refit):
    rules = spec["hazards"]
    tags = direct_columns(rules)
    full = LinearHead.load(CONFIG.parent / spec["head_file"])
    weak = [full.keys.index(k) for k, d in rules.items() if d["classes"][0] >= 527]
    fc = net.classifier[5]
    idx = torch.tensor(tags)
    w, b = fc.weight[idx], fc.bias[idx]
    dim = len(full.mean) - 527

    def affine(head, cols):
        coeff = head.weight[:, cols].astype(np.float64) / head.std[:, None]
        return coeff, head.bias[cols] - head.mean @ coeff

    def tensor(array):
        return torch.from_numpy(np.ascontiguousarray(array, dtype=np.float32))

    # Absorb input standardization into the linear projections for every variant.
    coeff, bias = affine(full, list(range(len(full.keys))))
    full_w, full_b = tensor(coeff.T), tensor(bias)
    use = torch.tensor(weak)

    def original(h, blocks):
        tags_full = fc(h)
        hazards = F.linear(torch.cat([blocks, tags_full], 1), full_w, full_b)
        return torch.cat([tags_full.index_select(1, idx), hazards.index_select(1, use)], 1)

    coeff, bias = affine(full, weak)
    tag_coeff = coeff[dim:].T
    combined_w = torch.cat([w, tensor(tag_coeff @ fc.weight.numpy())])
    combined_b = torch.cat([b, tensor(bias + tag_coeff @ fc.bias.numpy())])
    block_w = tensor(coeff[:dim].T)

    def folded(h, blocks):
        out = F.linear(h, combined_w, combined_b)
        out[:, len(tags):].add_(F.linear(blocks, block_w))
        return out

    methods = {"Original": original, "Folded": folded}
    if include_refit:
        trained = LinearHead.load(OUT / f"{name}.npz")
        assert trained.meta["audioset_columns"] == tags and trained.keys == full.keys
        coeff, bias = affine(trained, weak)
        refit_w, refit_b = tensor(coeff.T), tensor(bias)

        def refit(h, blocks):
            direct = F.linear(h, w, b)
            pred = F.linear(torch.cat([blocks, direct], 1), refit_w, refit_b)
            return torch.cat([direct, pred], 1)

        methods["1B"] = refit
    return methods


def features(model, first_fc, audio):
    x = model.frontend(audio).unsqueeze(1)
    blocks = []
    for i, layer in enumerate(model.net.features):
        x = layer(x)
        if i in model.net.collect_component_ids:
            blocks.append(x.mean((2, 3)))
    return first_fc(x), torch.cat(blocks, 1)


def compare(funcs, audio, repeats):
    times = {key: [] for key in funcs}
    win = {key: 0 for key in funcs}
    rng = np.random.default_rng(25)
    for i in range(30 + repeats):
        durations = {}
        for key in rng.permutation(list(funcs)):
            inp = audio[i % len(audio)]
            start = perf_counter_ns()
            funcs[key](inp)
            durations[key] = (perf_counter_ns() - start) / 1e6
        if i >= 30:
            for key, value in durations.items():
                times[key].append(value)
                win[key] += int(value < durations["Original"])
    return {key: (*np.percentile(values, [50, 95]), win[key] / repeats) for key, values in times.items()}


@torch.inference_mode()
def main(include_mn01=False):
    core = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {core})
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(16)
    audio = [torch.randn(1, 64000) * 0.03 for _ in range(8)]
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    lines = ["# Selected Strix 1 FP32 inference latency", "",
             f"{cpu}, WSL, PyTorch {torch.__version__}, one CPU thread pinned to logical CPU {core}. "
             "Each invocation uses one synthetic 2 s mono 32 kHz window. The variants use the same eight inputs "
             "in rotation. Within each trial the order is randomized. Each timing has 30 warmup trials.", "",
             "Waveform timing includes log-mel, the convolutional backbone, pooling, FC1 and the output heads "
             "through the required logits. Head timing starts after FC1 and block pooling. Both omit audio capture, "
             "thresholding and temporal alert logic. Standardization is absorbed into all heads before timing. "
             "Waveform: 600 timed windows per variant. Head: 3000 invocations per variant.", "",
             "| Backbone | Variant | Waveform p50 ms | p95 ms | Head p50 µs | Head p95 µs | Faster than original, paired windows |",
             "|---|---|---:|---:|---:|---:|---:|"]
    arithmetic = []
    for name, spec in model_specs(include_mn01).items():
        model = EfficientATExtractor.from_pretrained(name, device="cpu")
        funcs = projections(model.net, name, spec, include_mn01 or name == "mn02")
        conv_macs = []
        def count_conv(layer, inputs, output):
            conv_macs.append(output.numel() * layer.weight[0].numel())
        hooks = [layer.register_forward_hook(count_conv) for layer in model.net.features.modules()
                 if isinstance(layer, torch.nn.Conv2d)]
        model(audio[0])
        for hook in hooks:
            hook.remove()
        first_fc = model.net.classifier[:5]
        shared = [features(model, first_fc, x) for x in audio]
        full = LinearHead.load(CONFIG.parent / spec["head_file"])
        rules = spec["hazards"]
        tags = direct_columns(rules)
        weak = [full.keys.index(k) for k, d in rules.items() if d["classes"][0] >= 527]
        hidden = model.net.classifier[5].in_features
        dim = shared[0][1].shape[1]
        common = sum(conv_macs) + model.net.classifier[2].weight.numel()
        total = common + hidden * 527 + (dim + 527) * len(full.keys)
        compact = {"Folded": common + hidden * (len(tags) + len(weak)) + dim * len(weak),
                   "1B": common + hidden * len(tags) + (dim + len(tags)) * len(weak)}
        for key in funcs.keys() - {"Original"}:
            arithmetic.append(f"- {name.upper()} {key}: {total:,} to {compact[key]:,} convolution "
                              f"and dense MACs per window ({1 - compact[key]/total:.2%} reduction).")
        for x, pair in zip(audio, shared):
            reference = model(x)
            raw = reference["logits"].numpy()
            blocks = reference["blocks"].numpy()
            expected = np.column_stack([raw[:, tags], full.logits(np.column_stack([blocks, raw]))[:, weak]])
            for key, func in funcs.items():
                target = expected
                if key == "1B":
                    trained = LinearHead.load(OUT / f"{name}.npz")
                    direct = raw[:, tags]
                    target = np.column_stack([direct, trained.logits(np.column_stack([blocks, direct]))[:, weak]])
                np.testing.assert_allclose(func(*pair).numpy(), target, atol=1e-4, rtol=1e-5)
        end = compare({k: lambda x, f=f: f(*features(model, first_fc, x)) for k, f in funcs.items()}, audio, 600)
        heads = compare({k: lambda pair, f=f: f(*pair) for k, f in funcs.items()}, shared, 3000)
        for key in funcs:
            med, tail, win = end[key]
            hmed, htail, _ = heads[key]
            paired = "—" if key == "Original" else f"{win:.0%}"
            lines.append(f"| {name.upper()} | {key} | {med:.3f} | {tail:.3f} | {1000*hmed:.1f} | "
                         f"{1000*htail:.1f} | {paired} |")
    lines += ["", *sorted(arithmetic), "", "Reproduce with `.venv/bin/python scripts/strix_compact_latency.py`. "
              "Host latencies apply to this eager PyTorch CPU implementation. The ESP32-S3 deployment uses a "
              "different architecture, memory system and runtime."]
    path = Path("research/benchmark_results/labelled_hazards/strix_compact_latency.md")
    if include_mn01:
        path = path.with_stem("strix_compact_latency_with_mn01")
        lines[-1] = lines[-1].replace("latency.py`", "latency.py --include-mn01`")
    path.write_text("\n".join(lines) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-mn01", action="store_true")
    main(parser.parse_args().include_mn01)
