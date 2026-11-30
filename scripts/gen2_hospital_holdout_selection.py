"""Head vs AudioSet output per hazard on the hospital-like CochlScene Train users held out of head training.

    PYTHONPATH=src .venv/bin/python scripts/gen2_hospital_holdout_selection.py

The evidence behind the Strix 2 / Tyto 2 head choice (2026-11-29). Heads are refit on the training users only
(weight decay from gen2_heads/training_report.json); average precision is measured on the held-out users whose
background scene is hospital-like (Cafe, CrowdedIndoor, Elevator, Restaurant), for the FP32 and the int8
features. Writes research/benchmark_results/labelled_hazards/gen2_heads/hospital_holdout_selection.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import hazard_heads_int8_experiment as E  # noqa: E402

HOSPITAL = {"Cafe", "CrowdedIndoor", "Elevator", "Restaurant"}


def main() -> None:
    from sklearn.metrics import average_precision_score
    from rsed.hazard_head import train_linear_head, window_labels
    from rsed.hazard_mix import HazardWindows
    cfg = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix_1_fp32_site24h.json").read_text())["models"]
    rep = json.loads((E.HEADS / "training_report.json").read_text())
    result = {}
    for name, model in E.MODELS.items():
        d = E.training_set(name, model)
        mix = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{E.TRAIN[0]}.npz")
        stream = HazardWindows.load(ROOT / f"cache/v6/hazards_{model}_{E.TRAIN[1]}.npz")
        _, use = window_labels(mix, d["keys"])
        pick = np.sort(np.random.default_rng(0).choice(len(stream.row), E.N_BACKGROUND, replace=False))
        scene = np.r_[[mix.rows[i].scene for i in mix.row[use]], [stream.rows[i].scene for i in stream.row[pick]]]
        del mix, stream
        hv = d["val"] & np.isin(scene, list(HOSPITAL))
        for kind in ("fp32", "int8"):
            x = d[kind]
            head, _ = train_linear_head(x[~d["val"]], d["labels"][~d["val"]], d["keys"],
                                        weight_decays=(rep[f"{name}_{kind}"]["weight_decay"],),
                                        feature="blocks+selected_logits")
            z = head.logits(x[hv])
            direct = x[hv][:, -len(d["tags"]):]
            table = {}
            for j, k in enumerate(d["keys"]):
                y = d["labels"][hv][:, j]
                cls = [c for c in cfg[model]["hazards"][k]["classes"] if c < 527]
                ah = float(average_precision_score(y, z[:, j]))
                aa = (float(average_precision_score(y, direct[:, [d["tags"].index(c) for c in cls]].max(1)))
                      if cls else None)
                table[k] = {"val_positives": int(y.sum()), "ap_head": ah, "ap_audioset": aa}
            result[f"{name}_{kind}"] = {"windows": int(hv.sum()), "hazards": table}
            print(name, kind, {k: (round(v["ap_head"], 3), v["ap_audioset"] and round(v["ap_audioset"], 3))
                               for k, v in table.items()}, flush=True)
    out = E.HEADS / "hospital_holdout_selection.json"
    out.write_text(json.dumps(result, indent=2) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
