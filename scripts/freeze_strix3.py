"""Freeze Strix 3 (PC only; 2026-12-01): Strix 2.2 with the adult crying head that also reads the 4 new int8 AudioSet
outputs (Crying, sobbing 22; Whimper 24; Wail, moan 25; Groan 38) of the re-exported feature model.

  feature model           exports/features/strix_w2s_int8_cry4.tflite: the Strix 2 int8 model + 4 one-element output
                          tensors (rsed_c/host/export_features_cry4.py); its 211 old outputs are byte-identical to Strix 2
  adult crying            the Strix 2.1 crying head recipe (3 s context, same data, scripts/adult_cry_audioset_inputs.py
                          compare_int8) on [x_t, cry4_t, mean of both over the last 2 windows]; it beat the Strix 2.1
                          crying head on the hold-out (AP 0.519 vs 0.508, held-out recall 0.467 vs 0.424), the adoption
                          rule fixed before running
  everything else         as Strix 2.2: Strix 2.1 head (glass break, scream, alarm, siren, dog bark), AudioSet outputs
                          (explosion, fireworks), baby cry head, relabelling scream -> baby cry (baby cry >= 0.99)
  dog bark -> adult crying  relabelling when the crying score >= theta; theta chosen again for the new crying head on
                          held-out data by scripts/strix3_dog_bark_relabel.py (read from its relabelling.json; Strix 2.1
                          and 2.2 keep 0.9)
  one layer               the 7 linear outputs folded into one 430 x 7 matrix over [x_t (211), cry4_t (4), mean(x_{t-1},
                          x_t) (211), mean(cry4_{t-1}, cry4_t) (4)]; zero rows for the outputs that do not read them
Rules and thresholds: gen3_heads.py "baseline-Strix 2.1 + baby head + 4-logit crying head" (home SINS 24 h,
hospital-like calibration-user draw 2); its numbers are the reported results.

    PYTHONPATH=src .venv/bin/python scripts/freeze_strix3.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import freeze_strix22 as F  # noqa: E402
import gen3_heads as G  # noqa: E402
import strix3_dog_bark_relabel as D  # noqa: E402

MODELS = F.MODELS
BASE = "baseline-Strix 2.1 + baby head + 4-logit crying head"
FEATURE_MODEL = "exports/features/strix_w2s_int8_cry4.tflite"
FEATURE_META = "rsed_c/deployed/strix_cry4_features.json"


def main() -> None:
    from adult_cry_context import PooledHead
    from rsed.hazard_head import LinearHead
    R = json.loads((G.OUT / "results.json").read_text())
    base = R[BASE]
    assert base["rules"] == G.FROZEN_RULES
    h21, baby, cry_old, _ = F.components()
    cry = LinearHead.load(A.HEADS / "crying_head_cry4_int8.npz")
    assert cry.hidden_weight is None and len(cry.mean) == 2 * (211 + 4)
    pooled = PooledHead(cry, 2)
    W211, b = F.fold(h21, baby, cry_old)  # rows 0..210 hold the 2 s heads; the crying column is replaced below
    d = 211 + 4
    W = np.zeros((2 * d, len(F.LINEAR)), np.float32)
    W[:211, :] = W211[:211, :]
    j = F.LINEAR.index("adult_cry")
    w = cry.weight[:, 0].astype(np.float64) / cry.std.astype(np.float64)
    W[:, j] = w
    b[j] = float(cry.bias[0]) - float(cry.mean.astype(np.float64) @ w)
    worst = 0.0
    for f in sorted(G.FEAT.glob("feat_real_life__*.npz")):
        p = G.load("real_life/" + f.stem[len("feat_real_life__"):])
        X = G.inputs(p, 2, use4=True)  # [x211, cry4, mean x211, mean cry4]
        ref = np.column_stack([h21.logits(p.x211)[:, [list(h21.keys).index(k) for k in F.HEAD7]],
                               baby.logits(p.x211)[:, 0], pooled.scores(np.hstack([p.x211, p.x4]), p.hw.row)])
        worst = max(worst, float(np.abs(X @ W + b - ref).max()))
    print(f"folded layer {W.shape} vs the three heads on the real-life recordings: max |logit difference| {worst:.2e}", flush=True)
    assert worst < 1e-3
    shutil.copyfile(A.HEADS / "crying_head_cry4_int8.npz", MODELS / "strix3_adult_cry_cry4_context3s_int8.npz")
    np.savez(MODELS / "strix3_linear_int8.npz", weight=W, bias=b, outputs=np.array(F.LINEAR),
             input=np.array("[x_t (211), cry4_t (4), mean(x_{t-1}, x_t) (211), mean(cry4_{t-1}, cry4_t) (4)]; x = dequantised "
                            "int8 features (pooled blocks in block_order, then the direct AudioSet logits), cry4 = the "
                            "dequantised as22, as24, as25, as38 outputs; first window of a stream: mean = current"))
    s22 = json.loads((MODELS / "strix22_int8_site24h.json").read_text())
    m22 = s22["models"]["Strix 2.2"]
    relabel = json.loads((F.OUT / "relabelling.json").read_text())
    theta = relabel["held_out_choice"]["theta"]
    choice = json.loads((A.HEADS / "audioset_inputs_int8.json").read_text())
    home = base["home"]["thresholds"][0]
    hosp = base["hospital"]["thresholds"][A.HOSPITAL_DRAW]
    hazards = {}
    for k in G.ALL9:
        h = dict(m22["hazards"][k])
        if k == "adult_cry":
            h.update({"column": "context_head:adult_cry", "extra_inputs": "cry4"})
        h.update({"primary_threshold": home[k][0], "fallback_threshold": home[k][1]})
        hazards[k] = h
    hh, mm = base["home"], base["hospital"]

    def env_res(r):
        return {"eight_hazards_loud_mid_0db": r["recall8"], "per_hazard_loud_mid_0db": r["per_hazard"],
                "adult_cry_loud_mid_0db": r["adult_cry"], "false_alarms_8_then_9_hazards": [r["fa8"], r["fa9"]],
                "false_alarms_9_per_hour": r["fa9"] / r["hours"], "hours": r["hours"], "test_events": r["n_events"]}
    model = {
        **{k: v for k, v in m22.items() if k not in ("codename", "frozen", "results", "hazards", "arbitration",
                                                     "hospital_like_draw2_thresholds", "provenance")},
        "codename": "Strix 3", "frozen": "2026-12-01", "deployed": "PC only (not on the ESP32 yet)",
        "feature_model": FEATURE_MODEL, "feature_model_sha256": F.sha(ROOT / FEATURE_MODEL),
        "feature_model_metadata": FEATURE_META,
        "feature_model_note": "the Strix 2 int8 model + 4 one-element outputs (as22, as24, as25, as38); the 211 old "
                              "outputs are byte-identical to Strix 2",
        "context_head_file": "strix3_adult_cry_cry4_context3s_int8.npz",
        "context_head_sha256": F.sha(MODELS / "strix3_adult_cry_cry4_context3s_int8.npz"),
        "context_head_input": "[x_t, cry4_t, mean(x_{t-1}, x_t), mean(cry4_{t-1}, cry4_t)]; x = the 211 head inputs, "
                              "cry4 = the 4 extra outputs dequantised; at the first window of a stream the mean is the current",
        "linear_layer_file": "strix3_linear_int8.npz", "linear_layer_sha256": F.sha(MODELS / "strix3_linear_int8.npz"),
        "linear_layer": {"outputs": F.LINEAR, "shape": list(W.shape), "max_abs_logit_difference_vs_heads": worst,
                         "note": "5 Strix 2.1 head outputs, the baby cry head and the 4-logit adult crying head folded "
                                 "into one layer; explosion and fireworks = max of two direct AudioSet logits"},
        "arbitration": [m22["arbitration"][0], {**m22["arbitration"][1], "theta": theta}],
        "hazards": hazards,
        "hospital_like_draw2_thresholds": hosp,
        "crying_head_choice": {k: {kk: v[kk] for kk in ("ap_val", "held_recall", "rule", "quiet", "crowded")}
                               for k, v in choice.items()},
        "results": {"sins_home_test": env_res(hh), "hospital_like_cochlscene_test_median_of_5_draws": env_res(mm),
                    "cochlscene_val_hospital_like_false_alarms_9": base["val_fa9"], "val_hours": base["val_hours"],
                    "vtv_crying_segments_hospital_thresholds": base["real_life"].get(A.VTV, {}).get("crying_segments"),
                    "relabelling_on_test_mixtures": m22["results"]["relabelling_on_test_mixtures"],
                    "note": "numbers of gen3_heads.py run 2 ('" + BASE + "'); hospital-like thresholds from the "
                            "calibration users; the 2 s heads were trained on CochlScene Train clips of every user, so "
                            "the hospital-like numbers lean in their favour"},
        "provenance": ["scripts/freeze_strix3.py", "scripts/adult_cry_audioset_inputs.py", "scripts/freeze_strix22.py",
                       "rsed_c/host/export_features_cry4.py", "scripts/gen3_features.py", "scripts/gen3_heads.py"],
    }
    D.apply_to(model)  # the dog bark -> adult crying theta chosen for this crying head
    doc = {**{k: v for k, v in s22.items() if k != "models"},
           "name": "Strix 3: Strix 2.2 with the adult crying head on the 4 new int8 AudioSet outputs",
           "frozen": "2026-12-01", "models": {"Strix 3": model}}
    (MODELS / "strix3_int8_site24h.json").write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote src/rsed/metadata/hazard_models/strix3_int8_site24h.json, strix3_linear_int8.npz, "
          "strix3_adult_cry_cry4_context3s_int8.npz", flush=True)


if __name__ == "__main__":
    main()
