"""Freeze the Generation 2 int8 detectors (ESP32-S3): Tyto 2 / Strix 2 (main) and Tyto 2 All / Strix 2 All.

    PYTHONPATH=src .venv/bin/python scripts/freeze_gen2.py

Both run the int8 feature model on the board (exports/features/<tyto|strix>_w2s_int8.tflite: pooled block
features + the detectors' AudioSet logits) and linear heads in float on the dequantised features. The heads
were trained on those int8 features (research/benchmark_results/labelled_hazards/gen2_heads/<name>_int8.npz).
  main  heads for glass break, scream, alarm, siren, dog bark (chosen by the user on 2026-11-29 from the
        hospital-like CochlScene hold-out); AudioSet outputs for explosion, fireworks, baby cry
  All   heads for all 7 hazards with training events; AudioSet output for baby cry
Fire is disabled. Rules (k-of-n) and the fallback are those of Strix 1 / Tyto 1. Thresholds are chosen on
the first 24 h at the site; the stored thresholds are the SINS home example (SINS Node1 first day), and the
SINS results below use them. Writes src/rsed/metadata/hazard_models/gen2_int8_site24h.json and copies the
heads next to it.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hazard_heads_int8_experiment as E  # noqa: E402
from strix_int8_board_benchmark import evaluate  # noqa: E402

OUT = ROOT / "src/rsed/metadata/hazard_models"
VARIANTS = {"": ("glass_break", "scream", "alarm", "siren", "dog_bark"),
            " All": ("explosion", "glass_break", "scream", "alarm", "siren", "fireworks", "dog_bark")}
CODENAME = {"tyto": "Tyto 2", "strix": "Strix 2"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    from rsed.hazard_head import LinearHead
    from rsed.hazard_mix import HazardWindows
    keys_all = E.trainable_keys()
    cfg = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json").read_text())
    frozen = {"name": "Generation 2 int8 detectors (ESP32-S3)", "precision": "int8 features, float heads",
              "window_seconds": 2.0, "hop_seconds": 1.0, "calibration": "SINS Node1 first 24 hours (example site)",
              "fallback": cfg["fallback"], "budget": "0.5 false alarms per hour per branch, split over 8 hazards",
              "frozen": "2026-11-29", "models": {}}
    lines = []
    for name, model in E.MODELS.items():
        meta = E.meta(name)
        tags = meta["direct_audioset_classes"]
        rules = {k: d for k, d in cfg["models"][model]["hazards"].items() if k != "fire"}
        head_src = E.HEADS / f"{name}_int8.npz"
        head_dst = OUT / f"gen2_{name}_heads_int8.npz"
        shutil.copyfile(head_src, head_dst)
        head = LinearHead.load(head_dst)
        assert list(head.keys) == keys_all and head.meta["audioset_columns"] == tags
        windows = []
        for part in E.SINS:
            hw = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{part}.npz")
            _, b, d = E.int8_features(name, part)
            z = head.logits(np.column_stack([b, d]))
            windows.append(replace(hw, logits=np.column_stack([d, z]).astype(np.float32), extra={}))
        model_file = ROOT / f"exports/features/{name}_w2s_int8.tflite"
        for suffix, heads in VARIANTS.items():
            cols = {k: ([len(tags) + keys_all.index(k)] if k in heads else [tags.index(c) for c in d["classes"] if c < 527])
                    for k, d in rules.items()}
            r = evaluate(windows, rules, cols, recal=set(rules))
            codename = CODENAME[name] + suffix
            frozen["models"][codename] = {
                "backbone": model, "feature_model": str(model_file.relative_to(ROOT)), "feature_model_sha256": sha(model_file),
                "feature_model_metadata": f"rsed_c/deployed/{name}_features.json",
                "head_file": head_dst.name, "head_sha256": sha(head_dst), "head_keys": keys_all,
                "head_input": "[pooled blocks in block_order, then the direct AudioSet logits], standardised by the head",
                "direct_audioset_classes": tags,
                "hazards": {k: {"source": "head" if k in heads else "audioset",
                                "column": f"head:{k}" if k in heads else [f"direct:{c}" for c in d["classes"] if c < 527],
                                "rule": d["rule"], "primary_threshold": r["thresholds"][k][0],
                                "fallback_threshold": r["thresholds"][k][1]} for k, d in rules.items()},
                "sins_24h": {"recall_loud_mid_0db": r["recall"], "false_alarms": r["false_alarms"],
                             "fa_per_hour": r["fa_per_hour"], "per_hazard_loud_recall":
                             {k: v[0] for k, v in r["per_hazard_recall"].items()}}}
            lines.append(f"{codename:13s} heads {', '.join(heads)} | SINS loud {r['recall'][0]:.1%} mid {r['recall'][1]:.1%} "
                         f"0 dB {r['recall'][2]:.1%} FA {r['false_alarms']} ({r['fa_per_hour']:.2f}/h)")
            print(lines[-1], flush=True)
    (OUT / "gen2_int8_site24h.json").write_text(json.dumps(frozen, indent=2) + "\n")
    print(f"wrote {OUT / 'gen2_int8_site24h.json'}")


if __name__ == "__main__":
    main()
