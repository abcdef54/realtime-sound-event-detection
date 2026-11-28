"""Refit the Strix head on CochlScene Train with only the deployed AudioSet columns."""
import json
from pathlib import Path

import numpy as np

from embedding_head_experiment import held, user_of
from rsed.hazard_head import train_linear_head, window_labels
from rsed.hazard_mix import HazardWindows
from rsed.hazards import enabled_hazards

CONFIG = Path("src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json")
MN01_CONFIG = CONFIG.with_name("strix_1_mn01_fp32_site24h.json")
OUT = Path("research/benchmark_results/labelled_hazards/strix_compact_heads")


def model_specs(include_mn01=False):
    existing = json.loads(CONFIG.read_text())["models"]
    if include_mn01:
        return {"mn01": json.loads(MN01_CONFIG.read_text()), **existing}
    return existing


def direct_columns(rules):
    return sorted({i for d in rules.values() for i in d["classes"] if i < 527})


def load(model, part):
    hw = HazardWindows.load(f"cache/v6/hazards_{model}_{part}.npz")
    assert not hw.meta["errors"] and hw.meta["render_version"] == 4
    return hw


def training_data(model, columns):
    keys = [h.key for h in enabled_hazards()]
    mix = load(model, "cochl_full_tune_mix_w2_h1_r3")
    y, use = window_labels(mix, keys)
    x = np.column_stack([mix.extra["blocks"][use], mix.logits[np.ix_(use, columns)]])
    val = [held(user_of(mix.rows[i])) or (bool(mix.rows[i].hazard) and held(mix.rows[i].event_clip))
           for i in mix.row[use]]
    del mix
    stream = load(model, "cochl_full_tune_stream_w2_h1")
    pick = np.sort(np.random.default_rng(0).choice(len(stream.row), 150000, replace=False))
    negatives = np.column_stack([stream.extra["blocks"][pick], stream.logits[np.ix_(pick, columns)]])
    val.extend(held(user_of(stream.rows[i])) for i in stream.row[pick])
    return (np.concatenate([x, negatives]), np.concatenate([y[use], np.zeros((len(pick), len(keys)), np.uint8)]),
            np.asarray(val), keys)


if __name__ == "__main__":
    for model, config in json.loads(CONFIG.read_text())["models"].items():
        columns = direct_columns(config["hazards"])
        x, y, val, keys = training_data(model, columns)
        print(model, "fitting", x.shape, flush=True)
        head, report = train_linear_head(x[~val], y[~val], keys, x[val], y[val], feature="blocks+selected_logits")
        head.meta["audioset_columns"] = columns
        head.save(OUT / f"{model}.npz")
        print(model, report, flush=True)
