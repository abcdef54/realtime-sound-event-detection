"""Fit the MN01 original and reduced Strix 1 heads on the same splits as MN02 and MN04.

Build the seven input caches using `rsed hazards extract --taggers mn01 --backends fp32 --device cuda
--checkpoint-dir checkpoints --cache-dir cache/v6 --window-seconds 2 --hop-seconds 1 --embeddings
--workers 8 --batch-size 16` with each set of arguments below.

    --conditions asc_8k --splits tune
    --conditions sins_8k --splits tune --kinds stream --sins-stride 1 --sins-first-hours 24 --cache-suffix _first24h
    --conditions sins_8k --splits test
    --conditions cochl_full --splits tune --kinds mix --repeats-tune 3 --cache-suffix _r3
    --conditions cochl_full --splits tune --kinds stream
"""
import json

import numpy as np

from rsed.checkpoints import sha256_of
from rsed.config import MODEL_SPECS
from rsed.hazard_eval import choose_threshold_rule, keep_hazards, kofn, scores, stream_hours, tune_detector
from rsed.hazard_head import apply_hybrid, hybrid_hazards, train_linear_head
from rsed.hazards import enabled_hazards
from strix_compact_train import CONFIG, MN01_CONFIG, OUT, direct_columns, load, training_data
from strix_fallback import calibrate, fallback_score


def train(columns, feature):
    x, y, val, keys = training_data("mn01", columns)
    print(f"MN01 fitting {feature}, {x.shape[0]} windows", flush=True)
    head, _ = train_linear_head(x[~val], y[~val], keys, x[val], y[val], feature=feature)
    return head


def main():
    head = train(list(range(527)), "blocks+audioset_logits")
    path = head.save(CONFIG.parent / "strix_mn01_head_blocks_logits_w2s.npz")
    hazards = hybrid_hazards(enabled_hazards(), head, {k: {"source": "head"} for k in ("glass_break", "scream", "fire")})
    mix = keep_hazards(apply_hybrid(load("mn01", "asc_8k_tune_mix_w2_h1"), head), [h.key for h in hazards])
    stream = apply_hybrid(load("mn01", "asc_8k_tune_stream_w2_h1"), head)
    site = apply_hybrid(load("mn01", "sins_8k_tune_stream_w2_h1_first24h"), head)
    assert len(site.rows) == 1440
    hours = stream_hours(site).sum()
    budget = 0.5 / len(hazards)
    rules = {}
    for hazard in hazards:
        det = tune_detector(hazard, mix, stream, budget, "n-shots")
        rule = tuple(det["rule"])
        s = scores(site, det["classes"])
        t = choose_threshold_rule(s, site.row, hours, budget, rule)
        primary = kofn(s >= t, site.row, rule)
        evidence = fallback_score(s, site.row, primary)
        u = calibrate(np.zeros_like(primary), evidence, site.row, hours, budget)
        # A threshold above the maximum possible three-window sum disables this branch.
        if np.isposinf(u):
            u = 3.0
        rules[hazard.key] = dict(classes=list(map(int, det["classes"])), rule=list(map(int, rule)),
                                 primary_threshold=float(t), fallback_threshold=float(u))
    spec = dict(head_file=path.name, head_sha256=sha256_of(path),
                backbone_checkpoint_sha256=MODEL_SPECS["mn01"].sha256, hazards=rules)
    MN01_CONFIG.write_text(json.dumps(spec, indent=2, allow_nan=False) + "\n")
    columns = direct_columns(rules)
    refit = train(columns, "blocks+selected_logits")
    refit.meta["audioset_columns"] = columns
    refit.save(OUT / "mn01.npz")


if __name__ == "__main__":
    main()
