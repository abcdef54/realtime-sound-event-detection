"""Score compact FP32 projections against the frozen 24h Strix 1 independent-budget detectors."""
from dataclasses import replace
import argparse
from pathlib import Path

import numpy as np
import torch

from rsed.context.alerts import episode_starts
from rsed.hazard_eval import choose_threshold_rule, event_hits, kofn, stream_hours
from rsed.hazard_head import LinearHead
from rsed.hazards import canonical_key, enabled_hazards
from rsed.models.extractor import EfficientATExtractor
from strix_compact_train import CONFIG, OUT, model_specs, direct_columns, load
from strix_fallback import calibrate, fallback_score

PARTS = ["sins_8k_tune_stream_w2_h1_first24h", "sins_8k_test_stream_w2_h1", "sins_8k_test_mix_w2_h1"]
VARIANTS = ["Reference", "1A sliced", "1B refit", "2 folded", "Matched full"]
BANDS = [[20, 30], [6, 10, 12], [0]]


@torch.inference_mode()
def project(hw, net, full, trained, tags, weak):
    """All projections use the same cached block features. Reconstruct FC1 from pooled features."""
    cols = [full.keys.index(k) for k in weak]
    blocks = hw.extra["blocks"]
    dim = blocks.shape[1]
    inputs = np.r_[np.arange(dim), dim + np.asarray(tags)]
    sliced = replace(full, keys=weak, mean=full.mean[inputs], std=full.std[inputs],
                     weight=full.weight[np.ix_(inputs, cols)], bias=full.bias[cols])
    refit = replace(trained, keys=weak, weight=trained.weight[:, cols], bias=trained.bias[cols])
    reduced = np.column_stack([blocks, hw.logits[:, tags]])
    original = full.logits(full.inputs(hw))[:, cols]
    direct = hw.logits[:, tags]
    outputs = [np.column_stack([direct, z]).astype(np.float16) for z in
               (original, sliced.logits(reduced), refit.logits(reduced))]

    last = net.classifier[5]
    weights = last.weight.numpy()
    bias = last.bias.numpy()
    coeff = full.weight[:, cols].astype(np.float64) / full.std[:, None]
    folded_w = (coeff[dim:].T @ weights).astype(np.float32)
    folded_b = (full.bias[cols] - full.mean @ coeff + bias @ coeff[dim:]).astype(np.float32)
    pooled = hw.extra["clf1"]
    folded, matched = [], []
    max_error = 0.
    for i in range(0, len(pooled), 2048):
        sl = slice(i, i + 2048)
        h = net.classifier[2:5](torch.from_numpy(pooled[sl].astype(np.float32))).numpy()
        raw = h @ weights.T + bias
        reference = full.logits(np.column_stack([blocks[sl], raw]))[:, cols]
        compact = h @ folded_w.T + blocks[sl].astype(np.float32) @ coeff[:dim].astype(np.float32) + folded_b
        compact_direct = h @ weights[tags].T + bias[tags]
        max_error = max(max_error, float(np.abs(compact - reference).max()),
                        float(np.abs(compact_direct - raw[:, tags]).max()))
        folded.append(np.column_stack([compact_direct, compact]))
        matched.append(np.column_stack([raw[:, tags], reference]))
    outputs.extend(np.concatenate(rows).astype(np.float16) for rows in (folded, matched))
    return outputs, max_error


def evaluate(windows, rules, columns, refit_thresholds):
    cal, bg, mix = windows
    hours = stream_hours(cal).sum()
    flags = np.zeros((len(rules), len(bg.row)), bool)
    keys = np.array([canonical_key(r.hazard) for r in mix.rows])
    levels = np.array([r.ebr for r in mix.rows])
    detected = np.zeros(len(keys), bool)
    thresholds = {}
    for i, (key, detector) in enumerate(rules.items()):
        rule = tuple(detector["rule"])
        s, b, x = [hw.probs(columns[key]) for hw in windows]
        t, u = detector["primary_threshold"], detector["fallback_threshold"]
        if refit_thresholds and detector["classes"][0] >= 527:
            budget = 0.5 / len(rules)
            t = choose_threshold_rule(s, cal.row, hours, budget, rule)
            p = kofn(s >= t, cal.row, rule)
            u = calibrate(np.zeros_like(p), fallback_score(s, cal.row, p), cal.row, hours, budget)
        thresholds[key] = [float(t), float(u)]
        q = kofn(b >= t, bg.row, rule)
        flags[i] = q | (fallback_score(b, bg.row, q) >= u)
        r = kofn(x >= t, mix.row, rule)
        primary, _ = event_hits(x, t, mix, rule)
        extended = replace(mix, offset=mix.offset + (rule[1]-1)*mix.meta["hop_seconds"])
        fallback, _ = event_hits(fallback_score(x, mix.row, r), u, extended)
        own = keys == key
        detected[own] = (primary | fallback)[own]
    scored = np.isin(keys, [h.key for h in enabled_hazards() if h.recall_scored])
    masks = [scored & np.isin(levels, band) for band in BANDS]
    recalls = [f"{detected[m].mean():.1%}" for m in masks]
    n = int(episode_starts(flags.any(0), bg.row).sum())
    return recalls, n, n / stream_hours(bg).sum(), detected, flags, thresholds


def main(include_mn01=False):
    lines = ["# Compact Strix 1 on SINS, 24h independent fallback budget", "",
             "All variants use the frozen per-hazard k-of-n rules, SINS Node1 first-day calibration, "
             "and the same held-out mixtures and 13.58 h of background. 1A and 1B recalibrate only the "
             "three supervised hazards (both thresholds). Folded uses all original thresholds. "
             "Fire contributes to false alarms only. Mid includes +12 dB for scream.", "",
             "| Backbone | Variant | Parameters | Loud | Mid | 0 dB | False alarms | FA/h |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    split_ids = {}
    checks = []
    detail = []
    for model, spec in model_specs(include_mn01).items():
        rules = spec["hazards"]
        tags = direct_columns(rules)
        weak = [k for k, d in rules.items() if d["classes"][0] >= 527]
        full = LinearHead.load(CONFIG.parent / spec["head_file"])
        trained = LinearHead.load(OUT / f"{model}.npz")
        assert trained.meta["audioset_columns"] == tags and trained.keys == full.keys
        net = EfficientATExtractor.from_pretrained(model, device="cpu").net
        cols = {k: [len(tags) + weak.index(k)] if k in weak else [tags.index(i) for i in d["classes"]]
                for k, d in rules.items()}
        windows = [[] for _ in VARIANTS]
        max_error = 0.
        for part in PARTS:
            hw = load(model, part)
            if include_mn01:
                identity = hw.meta["manifest_sha256"], len(hw.row)
                assert identity == split_ids.setdefault(part, identity), (model, part)
            outputs, error = project(hw, net, full, trained, tags, weak)
            max_error = max(max_error, error)
            for data, logits in zip(windows, outputs, strict=True):
                data.append(replace(hw, logits=logits, extra={}))
        cal, bg, mix = windows[0]
        assert len(cal.rows) == 1440 and max(r.bg_key for r in cal.rows) < min(r.bg_key for r in bg.rows + mix.rows)
        base = sum(p.numel() for p in net.parameters())
        last = net.classifier[5]
        block_dim = len(full.mean) - 527
        trunk = base - sum(p.numel() for p in last.parameters())
        small = trunk + (last.in_features+1)*len(tags) + (block_dim+len(tags)+1)*len(weak)
        folded = trunk + (last.in_features+1)*(len(tags)+len(weak)) + block_dim*len(weak)
        results = []
        for name, data, size in zip(VARIANTS, windows, [base+full.n_params, small, small, folded, base+full.n_params]):
            result = evaluate(data, rules, cols, name in ("1A sliced", "1B refit"))
            results.append(result)
            rec, n, rate = result[:3]
            if name != "Matched full":
                lines.append(" | ".join(["| "+model.upper(), name, f"{size:,}", *rec, str(n), f"{rate:.2f} |"]))
        keys = np.array([canonical_key(r.hazard) for r in mix.rows])
        levels = np.array([r.ebr for r in mix.rows])
        for key in weak:
            masks = [(keys == key) & np.isin(levels, band) for band in BANDS]
            for name, result in zip(VARIANTS[:4], results[:4], strict=True):
                counts = [f"{result[3][m].sum()}/{m.sum()}" for m in masks]
                alarms = episode_starts(result[4][list(rules).index(key)], bg.row).sum()
                detail.append(" | ".join(["| "+model.upper(), key, name, *counts, f"{alarms} |"]))
        expected = {"mn02": (["60.2%", "20.3%", "5.9%"], 3), "mn04": (["77.5%", "41.2%", "17.5%"], 6)}
        if model in expected:
            assert results[0][:2] == expected[model]
        for i, label in ((0, "published-cache reference"), (4, "matched full projection")):
            event_delta = np.count_nonzero(results[i][3] != results[3][3])
            flag_delta = np.count_nonzero(results[i][4] != results[3][4])
            checks.append(f"- {model.upper()} folded vs {label}: {event_delta} changed event decisions "
                          f"(including fire), {flag_delta} changed per-hazard background window decisions.")
        checks.append(f"- {model.upper()} maximum absolute FP32 logit difference from the matched full "
                      f"projection across all three splits: {max_error:.6g}.")
        print(*lines[-4:], sep="\n", flush=True)
    lines += ["", "## Projection and decision checks", "", *checks, "",
              "The backbone ran in FP32 when the caches were created. The historical cache stores "
              "logits, pooled features and block features in float16. 1A and 1B slice cached direct logits. "
              "Folded computes the selected direct outputs and three fused outputs from cached pooled and block "
              "features in FP32. Matched full recomputes all 527 outputs from the same pooled features before "
              "applying the original linear head. Detector inputs use the original float16 cache convention.", "",
              "## Supervised hazards", "",
              "| Backbone | Hazard | Variant | Loud hits | Mid hits | 0 dB hits | Background episodes |",
              "|---|---|---|---:|---:|---:|---:|", *detail, "",
              "1B repeats the original CochlScene Train recipe, user/event holdout for weight-decay selection, "
              "150,000 background windows, and final refit. Only the three deployed supervised outputs count "
              "toward compact inference parameters. This is a cached-feature benchmark on one home.", "",
              "Run `scripts/strix_compact_benchmark.py` with the project Python and committed refitted weights. To repeat training, run `scripts/strix_compact_train.py` first."]
    path = Path("research/benchmark_results/labelled_hazards/strix_compact_24h.md")
    if include_mn01:
        path = path.with_stem("strix_compact_24h_with_mn01")
        lines[2:2] = ["MN03 is unmeasured. No pretrained AudioSet checkpoint was available. "
                      "All measured backbones use identical SINS manifests and window counts.", ""]
        lines[-1] += " For MN01, run `scripts/strix_mn01_train.py` and benchmark with `--include-mn01`."
    path.write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-mn01", action="store_true")
    main(parser.parse_args().include_mn01)
