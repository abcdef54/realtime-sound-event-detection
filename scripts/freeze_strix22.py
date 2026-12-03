"""Freeze Strix 2.2 (PC only; user decision 2026-12-01): Strix 2.1 + the baby cry head + scream -> baby cry relabelling,
packed as one linear layer.

  glass break, scream, alarm, siren, dog bark  the Strix 2.1 int8 head (strix21_heads_int8.npz)
  explosion, fireworks    AudioSet outputs of the feature model (max of two classes each), as Strix 2 / 2.1
  baby cry                the linear baby cry head (scripts/baby_cry_head.py) instead of AudioSet output 23
  adult crying            the Strix 2.1 3 s context head
  relabelling             dog bark -> adult crying when the crying score >= 0.9 (Strix 2.1, unchanged);
                          scream -> baby cry when the baby cry score >= theta (new; alerts unchanged, only the label)
  one layer               the 7 linear outputs folded (standardisation into the weights) into one 422 x 7 matrix over
                          [x_t, mean(x_{t-1}, x_t)] (x = the 211 dequantised int8 features of a 2 s window), zero rows in
                          the context half for the 2 s outputs; explosion / fireworks stay max(two direct logits)
Rules and thresholds: the Generation 3 comparison's "baseline-Strix 2.1 + baby head" (scripts/gen3_heads.py, run 2):
home = SINS 24 h, hospital-like = calibration-user draw 2; its numbers are the reported results.

theta (fixed before computing): the smallest theta of THETAS for which at most 2 % of the detected held-out screams
would lose their scream label, with the home and the hospital-like thresholds (median of the five draws). Measured on
the CochlScene user / event-clip hold-out (embedding_head_experiment.held) with heads refitted without it: screams from
the Generation 2 training mixtures, baby cries from the FSD50K baby cry mixtures; thresholds recalibrated for the
held-out heads. Test numbers (SINS test, CochlScene Test hospital-like) are reported, not used to choose.

    PYTHONPATH=src .venv/bin/python scripts/freeze_strix22.py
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
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

MODELS = ROOT / "src/rsed/metadata/hazard_models"
OUT = ROOT / "research/benchmark_results/labelled_hazards/strix22"
BASE = "baseline-Strix 2.1 + baby head"
THETAS = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99)
MAX_LOST = 0.02
LINEAR = ["glass_break", "scream", "alarm", "siren", "dog_bark", "baby_cry", "adult_cry"]
HEAD7 = ["glass_break", "scream", "alarm", "siren", "dog_bark"]


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sig(z):
    return (1.0 / (1.0 + np.exp(-np.asarray(z, np.float64)))).astype(np.float32)


# ------------------------------------------------------------------------------------- held-out heads
def held_heads():
    """The Strix 2.1 7-output head and the baby cry head refitted without the hold-out (same data, recipe, weight decay)."""
    import strix21_crying_negatives as S
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import train_linear_head
    from rsed.hazard_mix import MixRow
    wd = json.loads((E.HEADS / "training_report.json").read_text())["strix_int8"]["weight_decay"]
    d = S.training_set()
    x, y, val = d["x"], d["labels"], d["val"]
    h7, _ = train_linear_head(x[~val], y[~val], d["keys"], weight_decays=(wd,), feature="blocks+selected_logits")
    rows, w = A.load_part("baby_train")
    yb, use = A.crying_labels(w)
    vb = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    xb = np.concatenate([x, A.E_meta("strix")(w["strix"])[use]])
    ybb = np.concatenate([np.zeros(len(x), np.uint8), yb[use]])[:, None]
    vbb = np.concatenate([val, vb[use]])
    hb, _ = train_linear_head(xb[~vbb], ybb[~vbb], ["baby_cry"], weight_decays=(wd,), feature="blocks+selected_logits")
    print(f"held-out heads refitted on {int((~val).sum())} / {int((~vbb).sum())} windows (weight decay {wd})", flush=True)
    return h7, hb


def label_kept(hw, scream_p, baby_p, rule, t, u, theta):
    """Per row: (scream fired on its event, scream label survives the relabelling at theta)."""
    inev = (hw.start_s < hw.offset[hw.row] + 2) & (hw.start_s + 2 > hw.onset[hw.row])
    f = G.decide(scream_p, hw.row, rule, t, u) & inev
    det = np.zeros(len(hw.rows), bool)
    keep = np.zeros(len(hw.rows), bool)
    np.logical_or.at(det, hw.row, f)
    np.logical_or.at(keep, hw.row, f & (baby_p < theta))
    return det, keep


def choose_theta(rule) -> dict:
    from embedding_head_experiment import held
    h7, hb = held_heads()
    js = list(h7.keys).index("scream")
    cal_home = G.load("sins_8k_tune_stream_w2_h1_first24h")
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    mix = G.load(E.TRAIN[0])
    mix = mix.select_rows(np.array([r.hazard == "scream" and (held(G.user(r)) or held(r.event_clip)) for r in mix.hw.rows]))
    baby = G.load("baby_train")
    baby = baby.select_rows(np.array([bool(r.hazard) and (held(G.user(r)) or held(r.event_clip)) for r in baby.hw.rows]))

    def scream_hw(p):
        return replace(p.hw, logits=h7.logits(p.x211)[:, [js]].astype(np.float32))
    thr = {"home": [G.calibrate(scream_hw(cal_home), 0, rule)],
           "hospital": [G.calibrate(d, 0, rule) for d in G.calibration_draws(scream_hw(cal))]}
    sm, bm = sig(h7.logits(mix.x211)[:, js]), sig(hb.logits(mix.x211)[:, 0])
    sb, bb = sig(h7.logits(baby.x211)[:, js]), sig(hb.logits(baby.x211)[:, 0])
    res = {"held_out_screams": len(mix.hw.rows), "held_out_baby_cries": len(baby.hw.rows), "thresholds_held_heads": thr,
           "by_theta": {}}
    for theta in THETAS:
        r = {}
        for env, ts in thr.items():
            lost, gain = [], []
            for t, u in ts:
                d, k = label_kept(mix.hw, sm, bm, rule, t, u, theta)
                lost.append(float((d & ~k).sum() / max(d.sum(), 1)))
                d2, k2 = label_kept(baby.hw, sb, bb, rule, t, u, theta)
                gain.append(float((d2 & ~k2).sum() / max(d2.sum(), 1)))
                r[f"{env}_screams_detected"], r[f"{env}_baby_with_scream"] = int(d.sum()), int(d2.sum())
            r[f"{env}_screams_relabelled"] = float(np.median(lost))
            r[f"{env}_baby_scream_labels_removed"] = float(np.median(gain))
        res["by_theta"][str(theta)] = r
        print(f"theta {theta}: real screams relabelled home {r['home_screams_relabelled']:.1%} hospital "
              f"{r['hospital_screams_relabelled']:.1%} | scream labels removed from baby cries home "
              f"{r['home_baby_scream_labels_removed']:.1%} hospital {r['hospital_baby_scream_labels_removed']:.1%}", flush=True)
    ok = [t for t in THETAS if res["by_theta"][str(t)]["home_screams_relabelled"] <= MAX_LOST
          and res["by_theta"][str(t)]["hospital_screams_relabelled"] <= MAX_LOST]
    res["theta"] = min(ok) if ok else None
    res["rule"] = f"smallest theta of {list(THETAS)} with <= {MAX_LOST:.0%} of the detected held-out screams relabelled (home and hospital-like)"
    print(f"chosen theta: {res['theta']}", flush=True)
    return res


# ------------------------------------------------------------------------------------- frozen system
def components():
    from adult_cry_context import PooledHead
    from rsed.hazard_head import LinearHead
    h21 = LinearHead.load(MODELS / "strix21_heads_int8.npz")
    baby = LinearHead.load(A.HEADS / "baby_cry/baby_cry_head_int8.npz")
    cry = LinearHead.load(MODELS / "strix21_adult_cry_context3s_int8.npz")
    for h in (h21, baby, cry):
        assert h.hidden_weight is None
    return h21, baby, cry, PooledHead(cry, 2)


def fold(h21, baby, cry):
    """One (422, 7) matrix + bias over [x_t, mean(x_{t-1}, x_t)] giving the logits of LINEAR."""
    d = len(h21.mean)
    W = np.zeros((2 * d, len(LINEAR)), np.float64)
    b = np.zeros(len(LINEAR), np.float64)
    for j, k in enumerate(LINEAR):
        h, c = (h21, list(h21.keys).index(k)) if k in HEAD7 else (baby, 0) if k == "baby_cry" else (cry, 0)
        w = h.weight[:, c].astype(np.float64) / h.std.astype(np.float64)
        W[:len(w), j] = w
        b[j] = float(h.bias[c]) - float(h.mean.astype(np.float64) @ w)
    return W.astype(np.float32), b.astype(np.float32)


def test_relabel(h21, baby, R, theta) -> dict:
    """Reported only: the effect of the relabelling on the test mixtures (final heads, frozen thresholds)."""
    th = {"home": R[BASE]["home"]["thresholds"], "hospital": R[BASE]["hospital"]["thresholds"]}
    out = {}
    for env, part in (("home", "sins_8k_test_mix_w2_h1"), ("hospital", "cochl_full_test_mix_w2_h1")):
        p = G.load(part)
        keys = np.array([r.hazard for r in p.hw.rows])
        loud = np.isin(np.array([r.ebr for r in p.hw.rows]), [20, 30])
        s = sig(h21.logits(p.x211)[:, list(h21.keys).index("scream")])
        bp = sig(baby.logits(p.x211)[:, 0])
        rows = []
        for t in th[env]:
            d, k = label_kept(p.hw, s, bp, G.FROZEN_RULES["scream"], *t["scream"], theta)
            rows.append({"baby_loud_with_scream_label_before": float(d[(keys == "baby_cry") & loud].mean()),
                         "baby_loud_with_scream_label_after": float((d & k)[(keys == "baby_cry") & loud].mean()),
                         "screams_detected": int(d[keys == "scream"].sum()),
                         "screams_relabelled": int((d & ~k)[keys == "scream"].sum())})
        out[env] = {key: float(np.median([r[key] for r in rows])) for key in rows[0]}
        print(f"test {env}: loud baby cries with a scream label {out[env]['baby_loud_with_scream_label_before']:.0%} -> "
              f"{out[env]['baby_loud_with_scream_label_after']:.0%}; real screams relabelled "
              f"{out[env]['screams_relabelled']:.0f}/{out[env]['screams_detected']:.0f}", flush=True)
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    R = json.loads((G.OUT / "results.json").read_text())
    base = R[BASE]
    assert base["rules"] == G.FROZEN_RULES
    choice = choose_theta(G.FROZEN_RULES["scream"])
    theta = choice["theta"]
    h21, baby, cry, pooled = components()
    W, b = fold(h21, baby, cry)
    # check: the folded layer = the three heads, on the 38 real-life recordings (contiguous streams)
    worst = 0.0
    for f in sorted(G.FEAT.glob("feat_real_life__*.npz")):
        p = G.load("real_life/" + f.stem[len("feat_real_life__"):])
        X = G.inputs(p, 2, use4=False)
        ref = np.column_stack([h21.logits(p.x211)[:, [list(h21.keys).index(k) for k in HEAD7]],
                               baby.logits(p.x211)[:, 0], pooled.scores(p.x211, p.hw.row)])
        worst = max(worst, float(np.abs(X @ W + b - ref).max()))
    print(f"folded layer {W.shape} vs the three heads on the real-life recordings: max |logit difference| {worst:.2e}", flush=True)
    assert worst < 1e-3
    test = test_relabel(h21, baby, R, theta) if theta is not None else {}
    # files
    shutil.copyfile(A.HEADS / "baby_cry/baby_cry_head_int8.npz", MODELS / "strix22_baby_cry_head_int8.npz")
    np.savez(MODELS / "strix22_linear_int8.npz", weight=W, bias=b, outputs=np.array(LINEAR),
             input=np.array("[x_t (211), mean(x_{t-1}, x_t) (211)]; x = dequantised int8 features: pooled blocks in "
                            "block_order, then the direct AudioSet logits; first window of a stream: mean = x_t"))
    s21 = json.loads((MODELS / "strix21_int8_site24h.json").read_text())
    m21 = s21["models"]["Strix 2.1"]
    home = base["home"]["thresholds"][0]
    hosp = base["hospital"]["thresholds"][A.HOSPITAL_DRAW]
    hazards = {}
    for k in G.ALL9:
        h = dict(m21["hazards"][k])
        if k == "baby_cry":
            h = {"source": "baby_head", "column": "baby_head:baby_cry", "rule": G.FROZEN_RULES[k]}
        h.update({"rule": G.FROZEN_RULES[k], "primary_threshold": home[k][0], "fallback_threshold": home[k][1]})
        hazards[k] = h
    h, m = base["home"], base["hospital"]

    def env_res(r):
        return {"eight_hazards_loud_mid_0db": r["recall8"], "per_hazard_loud_mid_0db": r["per_hazard"],
                "adult_cry_loud_mid_0db": r["adult_cry"], "false_alarms_8_then_9_hazards": [r["fa8"], r["fa9"]],
                "false_alarms_9_per_hour": r["fa9"] / r["hours"], "hours": r["hours"], "test_events": r["n_events"],
                "scream_fires_on_loud_baby_cries_before_relabelling": r["conf"]["scream_on_baby_loud"]}
    model = {
        "codename": "Strix 2.2", "backbone": "mn04", "frozen": "2026-12-01", "deployed": "PC only (not on the ESP32 yet)",
        "feature_model": m21["feature_model"], "feature_model_sha256": m21["feature_model_sha256"],
        "feature_model_metadata": m21["feature_model_metadata"],
        "head_file": m21["head_file"], "head_sha256": m21["head_sha256"], "head_keys": m21["head_keys"],
        "head_input": m21["head_input"],
        "context_head_file": m21["context_head_file"], "context_head_sha256": m21["context_head_sha256"],
        "context_head_input": m21["context_head_input"],
        "baby_head_file": "strix22_baby_cry_head_int8.npz", "baby_head_sha256": sha(MODELS / "strix22_baby_cry_head_int8.npz"),
        "baby_head_input": m21["head_input"],
        "linear_layer_file": "strix22_linear_int8.npz", "linear_layer_sha256": sha(MODELS / "strix22_linear_int8.npz"),
        "linear_layer": {"outputs": LINEAR, "shape": list(W.shape), "max_abs_logit_difference_vs_heads": worst,
                         "note": "the 5 Strix 2.1 head outputs, the baby cry head and the 3 s adult crying head folded "
                                 "into one layer (standardisation in the weights); explosion and fireworks = max of two "
                                 "direct AudioSet logits"},
        "direct_audioset_classes": m21["direct_audioset_classes"],
        "arbitration": [m21["arbitration"],
                        {"rename": "scream", "to": "baby_cry", "when": f"baby_cry score >= {theta} in the same window",
                         "theta": theta, "chosen_on": "held-out mixtures, see research/benchmark_results/labelled_hazards/strix22"}],
        "hazards": hazards,
        "hospital_like_draw2_thresholds": hosp,
        "results": {"sins_home_test": env_res(h), "hospital_like_cochlscene_test_median_of_5_draws": env_res(m),
                    "cochlscene_val_hospital_like_false_alarms_9": base["val_fa9"], "val_hours": base["val_hours"],
                    "relabelling_on_test_mixtures": test,
                    "note": "numbers of the Generation 3 comparison (gen3_heads run 2, 'baseline-Strix 2.1 + baby head'); "
                            "hospital-like thresholds from the calibration users (5 draws); the heads were trained on "
                            "CochlScene Train clips of every user, so the hospital-like numbers lean in their favour"},
        "provenance": ["scripts/freeze_strix22.py", "scripts/baby_cry_head.py", "scripts/gen3_heads.py",
                       "scripts/freeze_strix21.py", "research/benchmark_results/labelled_hazards/gen3_heads/README.md"],
    }
    doc = {"name": "Strix 2.2: Strix 2.1 + baby cry head + scream -> baby cry relabelling (int8 features, float heads)",
           "precision": s21["precision"], "window_seconds": 2.0, "hop_seconds": 1.0,
           "calibration": "home: first 24 h of SINS Node1; hospital-like: CochlScene Train calibration users, draw 2",
           "fallback": s21["fallback"], "budget": s21["budget"], "frozen": "2026-12-01", "models": {"Strix 2.2": model}}
    (MODELS / "strix22_int8_site24h.json").write_text(json.dumps(doc, indent=1) + "\n")
    (OUT / "relabelling.json").write_text(json.dumps({"held_out_choice": choice, "test_reported": test}, indent=1) + "\n")
    print("wrote src/rsed/metadata/hazard_models/strix22_int8_site24h.json, strix22_linear_int8.npz, "
          "strix22_baby_cry_head_int8.npz", flush=True)


if __name__ == "__main__":
    main()
