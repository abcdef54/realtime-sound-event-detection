"""Replay the early Strix heads on the same streams as 4.0.

See scripts/real_life_run.py at af00510 for the original decision order.
Only frozen data files are read from Git. The early FP32 models have Quiet thresholds only.
"""
from functools import cache
import hashlib
import io
import json
from pathlib import Path
import subprocess

import numpy as np
import torch

from rsed.detector import Decisions, EvidenceFallback, FeatureLayout, KofN, episode_starts
from rsed.detector.head import LinearHead
from rsed.detector.sources import sigmoid, with_context
from rsed.models.extractor import EfficientATExtractor
from rsed.recordings import SR, episodes

REVISION = "d6d961c59010c1449ce2ba2a2cdc9c3f3b19d047"
FOLDER = "src/rsed/metadata/hazard_models/"
FILES = {"Base": "strix_base_fp32", "1": "strix_1_fp32", "2": "gen2_int8", "2.1": "strix21_int8",
         "2.2": "strix22_int8", "3": "strix3_int8", "3.1": "strix31_int8"}


@cache
def archived(path):
    return subprocess.check_output(["git", "show", f"{REVISION}:{path}"])


@cache
def head(filename, sha):
    raw = archived(FOLDER + filename)
    assert hashlib.sha256(raw).hexdigest() == sha
    return LinearHead.load(io.BytesIO(raw))


def float_features(extractor, pcm, starts):
    audio = torch.from_numpy(pcm.astype(np.float32) / 32768)
    indices = [round(t * SR) for t in starts]
    if len(audio) < 2 * SR:
        audio = torch.nn.functional.pad(audio, (0, 2 * SR - len(audio)))
    batches = []
    for i in range(0, len(indices), 32):
        out = extractor(torch.stack([audio[t:t+2*SR] for t in indices[i:i+32]]))
        batches.append(torch.cat([out["blocks"], out["logits"]], dim=1).numpy())
    return np.vstack(batches)


def probabilities(spec, fp, features):
    main = head(spec["head_file"], spec["head_sha256"])
    rules = spec["hazards"]
    if "feature_model" not in spec:
        assert main.feature == "blocks+audioset_logits"
        logits = np.column_stack([fp[:, -527:], main.logits(fp)])
        return {k: sigmoid(logits[:, h["classes"]].max(1)) for k, h in rules.items()}

    x = features.x[:, :features.layout.n_main]
    learned = dict(zip(main.keys, main.logits(x).T))
    scores = {}
    for k, h in rules.items():
        if h["source"] == "head":
            z = learned[k]
        elif h["source"] == "audioset":
            z = features.direct([int(c.split(":")[1]) for c in h["column"]]).max(1)
        elif h["source"] == "baby_head":
            z = head(spec["baby_head_file"], spec["baby_head_sha256"]).logits(x)[:, 0]
        else:
            assert h["source"] == "head_context"
            inputs = features.x if h.get("extra_inputs") == "cry4" else x
            context = with_context(inputs, features.row, h["context_windows"])
            z = head(spec["context_head_file"], spec["context_head_sha256"]).logits(context)[:, 0]
        scores[k] = sigmoid(z)
    return scores


def replay(spec, scores, starts):
    rules = spec["hazards"]
    thresholds = {"home": {k: (h["primary_threshold"], h.get("fallback_threshold", np.inf))
                           for k, h in rules.items()}}
    if "hospital_like_draw2_thresholds" in spec:
        thresholds["hospital"] = spec["hospital_like_draw2_thresholds"]
    fallback = EvidenceFallback() if spec.get("fallback_rule") else EvidenceFallback(3, "decay0.7", "prob")
    row = np.zeros(len(starts), np.int64)
    # Keep unsupported adult crying in the denominator. Merge fireworks only AFTER decisions.
    keys = list(dict.fromkeys([k for k in rules if k != "fireworks"] + ["adult_cry"]))
    scores.setdefault("adult_cry", np.zeros(len(starts), np.float32))
    doc = dict(window_seconds=2, window_starts=starts, hazards=keys, label_map={"fireworks": "explosion"},
               scores_by_set={}, decisions={}, episodes={})
    for site, limits in thresholds.items():
        fires = {}
        for k, h in rules.items():
            t, u = limits[k]
            primary = KofN(*h["rule"])(scores[k] >= t, row)
            fires[k] = primary | (fallback.score(scores[k], row, primary) >= u)
        renames = spec.get("arbitration", [])
        for rule in ([renames] if isinstance(renames, dict) else renames):
            a, b = rule["rename"], rule["to"]
            mask = fires[a] & (scores[b] >= rule["theta"])
            fires[a][mask] = False
            fires[b][mask] = True
        fires["explosion"] |= fires["fireworks"]
        fires.setdefault("adult_cry", np.zeros(len(starts), bool))
        p = np.column_stack([scores[k] for k in keys])
        fired = np.column_stack([fires[k] for k in keys])
        d = Decisions(keys, p, fired, fired, episode_starts(fired.any(1), row))
        doc["scores_by_set"][site] = np.round(p.astype(float), 6).tolist()
        doc["decisions"][site] = {"fired": fired.tolist()}
        doc["episodes"][site] = episodes(d, starts, 2)
    return doc


def historical_runs():
    specs = {}
    for v, filename in FILES.items():
        models = json.loads(archived(FOLDER + filename + "_site24h.json"))["models"]
        specs[v] = models["mn04" if "fp32" in filename else "Strix " + v]
    examples = Path(__file__).resolve().parent.parent / "2026-11-30/examples.json"
    specs["2"]["hospital_like_draw2_thresholds"] = json.loads(examples.read_text())["thresholds"]["hospital"]
    layout = FeatureLayout.from_metadata(json.loads(archived(specs["3.1"]["feature_model_metadata"])))
    # 3 added four outputs. The first 211 cached values still use the Strix 2 layout.
    old = FeatureLayout.from_metadata(json.loads(archived(specs["2"]["feature_model_metadata"])))
    assert old.direct_classes == layout.direct_classes and old.block_order == layout.block_order
    for attr in ("scale", "zero_point"):
        np.testing.assert_array_equal(getattr(old, attr), getattr(layout, attr)[:old.width])
    checkpoint = Path("checkpoints/mn04_as_mAP_432.pt")
    assert hashlib.sha256(checkpoint.read_bytes()).hexdigest() == specs["1"]["backbone_checkpoint_sha256"]
    extractor = EfficientATExtractor.from_pretrained("mn04", device="cpu")

    def run(store, slug, starts):
        with np.load(store.path(slug) / "features_strix_3.2.npz") as z:
            assert str(z["feature_model_sha256"]) == specs["3.1"]["feature_model_sha256"]
            features = layout.dequantise(z["main"], z["extra"])
        assert len(features) == len(starts)
        fp = float_features(extractor, store.pcm(slug), starts)
        return {v: replay(s, probabilities(s, fp, features), starts) for v, s in specs.items()}

    return run
