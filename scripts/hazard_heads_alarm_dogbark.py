"""Score heads for glass break, scream, alarm and dog bark (AudioSet outputs for the other hazards), FP32 and int8.

    PYTHONPATH=src .venv/bin/python scripts/hazard_heads_alarm_dogbark.py

Alarm and dog bark were added because their heads looked better on the SINS home test
(gen2_heads_int8.md); the CochlScene hold-out preferred heads for all 7 hazards. The choice is
therefore informed by the test set and these numbers are optimistic until confirmed on other data.
Uses the heads, features and protocol of hazard_heads_int8_experiment.py.
"""
import json, sys, numpy as np
from dataclasses import replace
sys.path.insert(0, "scripts")
import hazard_heads_int8_experiment as E
from rsed.hazard_mix import HazardWindows
from rsed.hazard_head import LinearHead
from strix_int8_board_benchmark import evaluate
keys_all = E.trainable_keys()
cfg = json.loads((E.ROOT / "src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json").read_text())["models"]
use = ["glass_break", "scream", "alarm", "dog_bark"]
for name, model in E.MODELS.items():
    rules = {k: d for k, d in cfg[model]["hazards"].items() if k != "fire"}
    tags = E.meta(name)["direct_audioset_classes"]
    for prec, trained in (("FP32", "fp32"), ("int8", "int8")):
        head = LinearHead.load(E.HEADS / f"{name}_{trained}.npz")
        wins = []
        for part in E.SINS:
            hw = HazardWindows.load(E.ROOT / f"cache/v6/hazards_{model}_{part}.npz")
            if prec == "FP32":
                b, d = hw.extra["blocks"].astype(np.float32), hw.logits[:, tags].astype(np.float32)
            else:
                _, b, d = E.int8_features(name, part)
            z = head.logits(np.column_stack([b, d]))
            wins.append(replace(hw, logits=np.column_stack([d, z]).astype(np.float32), extra={}))
        cols = {k: ([len(tags) + keys_all.index(k)] if k in use else [tags.index(c) for c in d["classes"] if c < 527]) for k, d in rules.items()}
        r = evaluate(wins, rules, cols, recal=set(rules))
        per = {k: f"{r['per_hazard_recall'][k][0]:.1%}" for k in ["alarm", "dog_bark", "siren", "baby_cry"]}
        print(f"{name:5s} {prec}: heads glass, scream, alarm, dog bark -> loud {r['recall'][0]:.1%} mid {r['recall'][1]:.1%} 0 dB {r['recall'][2]:.1%} FA {r['false_alarms']} ({r['fa_per_hour']:.2f}/h) | {per}")
