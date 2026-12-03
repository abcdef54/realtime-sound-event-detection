"""Strix 2.1 candidate: the Generation 2 heads retrained with adult crying as a negative.

On the VTV clip a woman crying raised Strix 2 "dog bark" (6:07-6:36) and "scream" alerts: the Generation 2 heads
never saw crying (it was not a class). Here the int8 head of Strix 2 is retrained with the same recipe and weight
decay (hazard_heads_int8_experiment training set, int8 features only) plus the adult crying training mixtures
(scripts/adult_cry_head.py, part "train": 660 mixtures of the 33 reviewed FSD50K dev clips) as negatives for every
head. Everything else is Strix 2: which hazards use a head, k-of-n rules, fallback, budget. All 8 thresholds are
recalibrated on the new scores (SINS 24 h for home, the five 24 h hospital-like CochlScene Train draws), and the
frozen Strix 2 is scored the same way as a reference (its numbers must equal the published ones).

Reported: home (SINS test) and hospital-like (CochlScene Test) recall and false alarms of the whole 8-hazard system,
how often dog bark / scream fire on the crying test events, and the VTV clip.

    PYTHONPATH=src .venv/bin/python scripts/strix21_crying_negatives.py
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

OUT = A.HEADS / "strix21"
FROZEN_DIR = ROOT / "src/rsed/metadata/hazard_models"


def training_set():
    """hazard_heads_int8_experiment.training_set (int8 part only) + the crying mixtures as negatives."""
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import window_labels
    from rsed.hazard_mix import MixRow
    keys = E.trainable_keys()
    mix = E.manifest(E.TRAIN[0])
    stream = E.manifest(E.TRAIN[1])
    from rsed.hazard_mix import HazardWindows
    hwm = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{E.TRAIN[0]}.npz")
    y, use = window_labels(replace(hwm, logits=hwm.logits[:, :1], extra={}), keys)
    pick = np.sort(np.random.default_rng(0).choice(len(stream.row), E.N_BACKGROUND, replace=False))
    val = np.r_[[held(user_of(mix.rows[i])) or (bool(mix.rows[i].hazard) and held(mix.rows[i].event_clip))
                 for i in mix.row[use]], [held(user_of(stream.rows[i])) for i in stream.row[pick]]].astype(bool)
    labels = np.concatenate([y[use], np.zeros((len(pick), len(keys)), np.uint8)])
    w_mix, b_mix, d_mix = E.int8_features("strix", E.TRAIN[0])
    w_st, b_st, d_st = E.int8_features("strix", E.TRAIN[1])
    assert np.array_equal(w_mix, np.arange(len(mix.row))) and np.array_equal(w_st, pick)
    x = np.concatenate([np.column_stack([b_mix[use], d_mix[use]]), np.column_stack([b_st, d_st])])
    rows, w = A.load_part("train")  # crying: every window is a negative for every head
    xc = A.E_meta("strix")(w["strix"])
    vc = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    return {"x": np.concatenate([x, xc]), "labels": np.concatenate([labels, np.zeros((len(xc), len(keys)), np.uint8)]),
            "val": np.concatenate([val, vc]), "keys": keys, "n_crying": len(xc)}


def scored(head, keys, part_windows):
    """HazardWindows with logits = [direct AudioSet logits, head outputs] (as hazard_heads_int8_experiment.score)."""
    tags = E.meta("strix")["direct_audioset_classes"]
    out = []
    for hw, raw in part_windows:
        x = A.E_meta("strix")(raw)
        z = head.logits(x)
        out.append(replace(hw, logits=np.column_stack([x[:, -len(tags):], z]).astype(np.float32), extra={}))
    return out


def setup(spec, keys):
    tags = E.meta("strix")["direct_audioset_classes"]
    rules = {k: {"rule": h["rule"], "classes": [], "primary_threshold": h["primary_threshold"],
                 "fallback_threshold": h["fallback_threshold"]} for k, h in spec["hazards"].items()}
    cols = {k: ([len(tags) + keys.index(k)] if h["source"] == "head" else
                [tags.index(int(c.split(":")[1])) for c in h["column"]]) for k, h in spec["hazards"].items()}
    return rules, cols


def fired_on(hw, rules, cols, thresholds):
    from rsed.hazard_eval import kofn
    from strix_fallback import fallback_score
    f = {}
    for k, d in rules.items():
        s = hw.probs(cols[k])
        t, u = thresholds[k]
        q = kofn(s >= t, hw.row, tuple(d["rule"]))
        f[k] = q | (fallback_score(s, hw.row, q) >= u)
    return f


def main() -> None:
    from cochl_report import keep_scenes
    from rsed.hazard_head import LinearHead, train_linear_head
    from rsed.hazard_mix import HazardWindows, MixRow
    from strix_int8_board_benchmark import evaluate
    OUT.mkdir(parents=True, exist_ok=True)
    spec = json.loads(A.FROZEN.read_text())["models"]["Strix 2"]
    frozen = LinearHead.load(FROZEN_DIR / spec["head_file"])
    wd = json.loads((E.HEADS / "training_report.json").read_text())["strix_int8"]["weight_decay"]
    d = training_set()
    keys = d["keys"]
    assert keys == list(frozen.keys), (keys, frozen.keys)
    x, y, val = d["x"], d["labels"], d["val"]
    new, _ = train_linear_head(x, y, keys, weight_decays=(wd,), feature="blocks+selected_logits")
    new.meta.update({"trained_on": "int8", "audioset_columns": E.meta("strix")["direct_audioset_classes"],
                     "note": "Generation 2 Strix int8 head + adult crying mixtures as negatives"})
    new.save(OUT / "strix21_heads_int8.npz")
    print(f"trained on {len(x)} windows ({d['n_crying']} crying-mixture windows added), weight decay {wd}", flush=True)
    rules, cols = setup(spec, keys)

    def load_parts(parts, scenes=None):
        res = []
        for part in parts:
            hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz")
            hw = replace(hw, logits=hw.logits[:, :1], extra={})
            sub = "_hospital" if scenes and part.startswith("cochl") else ""
            with np.load(E.FEAT / f"feat_{part}{sub}.npz") as z:
                raw = z["strix"]
            if scenes:
                hw = keep_scenes(hw, set(scenes))
            assert len(hw.row) == len(raw), part
            res.append((hw, raw))
        return res
    home_parts = load_parts(E.SINS)
    hosp_parts = load_parts(["cochl_full_tune_stream_w2_h1", "cochl_full_test_stream_w2_h1", "cochl_full_test_mix_w2_h1"],
                            A.SCENES)
    cry = {"home": "sins_test", "hospital": "cochl_test"}
    results = {}
    m = json.loads((ROOT / f"results/real_life/{A.VTV}/model_pc.json").read_text())
    st = np.array(m["window_starts"])
    vtv_raw = np.load(ROOT / f"results/real_life/{A.VTV}/features_pc.npy")
    cry_head = LinearHead.load(A.HEADS / "strix_int8.npz")
    cry_of = lambda raw: 1 / (1 + np.exp(-cry_head.logits(A.E_meta("strix")(raw))[:, 0]))  # noqa: E731
    for label, head in (("Strix 2 (frozen)", frozen), ("Strix 2.1 (crying negatives)", new)):
        r = {}
        # home: recalibrated on SINS 24 h (for the frozen head this reproduces the published thresholds)
        cal, bg, mix = scored(head, keys, home_parts)
        h = evaluate([cal, bg, mix], rules, cols, recal=set(rules))
        r["home"] = {k: h[k] for k in ("recall", "false_alarms", "fa_per_hour", "per_hazard_recall", "thresholds")}
        # hospital-like: the five 24 h draws (gen2_hospital_report protocol)
        calh, bgh, mixh = scored(head, keys, hosp_parts)
        runs = [evaluate([c, bgh, mixh], rules, cols, recal=set(rules)) for c in A.hospital_draws(calh)]
        med = lambda f: float(np.median([f(x) for x in runs]))  # noqa: E731
        r["hospital"] = {"recall": [med(lambda x, i=i: x["recall"][i]) for i in range(3)],
                         "false_alarms": med(lambda x: x["false_alarms"]),
                         "per_hazard_loud": {k: med(lambda x, k=k: x["per_hazard_recall"][k][0] or 0) for k in rules},
                         "draws_false_alarms": [x["false_alarms"] for x in runs],
                         "draw_thresholds": [x["thresholds"] for x in runs]}
        # dog bark / scream on the crying test events
        for env, thr in (("home", h["thresholds"]), ("hospital", runs[A.HOSPITAL_DRAW]["thresholds"])):
            rows, w = A.load_part(cry[env])
            hw = HazardWindows(None, w["row"], w["start_s"], w["onset"], w["offset"], [MixRow(**q) for q in rows],
                               {"window_seconds": 2.0, "hop_seconds": 1.0})
            (hw,) = scored(head, keys, [(hw, w["strix"])])
            f = fired_on(hw, rules, cols, thr)
            inev = (hw.start_s < hw.offset[hw.row] + 2) & (hw.start_s + 2 > hw.onset[hw.row])
            loud = np.isin(np.array([q["ebr"] for q in rows]), (20, 30))
            on_cry = {}
            for k in ("dog_bark", "scream"):
                hit = np.zeros(len(rows), bool)
                np.logical_or.at(hit, hw.row, f[k] & inev)
                on_cry[k] = [float(hit.mean()), float(hit[loud].mean())]
            r[env]["fires_on_crying_all_loud"] = on_cry
            # VTV
            vhw = HazardWindows(None, np.zeros(len(vtv_raw), np.int64), st.astype(np.float32), np.array([np.nan]),
                                np.array([np.nan]), [None], {"window_seconds": 2.0, "hop_seconds": 1.0})
            (vhw,) = scored(head, keys, [(vhw, vtv_raw)])
            fv = fired_on(vhw, rules, cols, thr)
            r[env]["vtv_voice_windows"] = {k: [int(t + 2) for t in st[fv[k]]] for k in ("dog_bark", "scream")}
            r[env]["vtv_all_windows"] = {k: int(v.sum()) for k, v in fv.items()}
            # label arbitration (scripts/adult_cry_arbitration.py rule) on top of this head and these thresholds
            omix, oraw = (mix, home_parts[2][1]) if env == "home" else (mixh, hosp_parts[2][1])
            fo = fired_on(omix, rules, cols, thr)
            co, cc, cv = cry_of(oraw), cry_of(w["strix"]), cry_of(vtv_raw)
            ino = (omix.start_s < omix.offset[omix.row] + 2) & (omix.start_s + 2 > omix.onset[omix.row])
            okeys = np.array([q.hazard for q in omix.rows])
            arb = {}
            for theta in (0.9, 0.95):
                a = {}
                for k in ("dog_bark", "scream"):
                    voice = f[k] & inev
                    got = np.zeros(len(rows), bool)
                    np.logical_or.at(got, hw.row, voice)
                    ren = np.zeros(len(rows), bool)
                    np.logical_or.at(ren, hw.row, voice & (cc >= theta))
                    own = fo[k] & ino
                    det = np.zeros(len(omix.rows), bool)
                    np.logical_or.at(det, omix.row, own)
                    kept = np.zeros(len(omix.rows), bool)
                    np.logical_or.at(kept, omix.row, own & (co < theta))
                    mk = okeys == k
                    a[k] = {"crying_events_alerted": int(got.sum()), "renamed_crying": int(ren.sum()),
                            "real_detected": int((det & mk).sum()), "real_renamed": int((det & ~kept & mk).sum()),
                            "vtv_left": [int(t + 2) for t in st[fv[k] & (cv < theta)]]}
                arb[str(theta)] = a
            r[env]["arbitration"] = arb
        results[label] = r
        print(f"{label}: home loud {r['home']['recall'][0]:.1%} mid {r['home']['recall'][1]:.1%} FA {r['home']['false_alarms']} | "
              f"hospital loud {r['hospital']['recall'][0]:.1%} mid {r['hospital']['recall'][1]:.1%} FA {r['hospital']['false_alarms']:.0f} "
              f"{r['hospital']['draws_false_alarms']}", flush=True)
        for env in ("home", "hospital"):
            print(f"    {env}: fires on crying (all / loud): " + ", ".join(f"{k} {a:.0%}/{b:.0%}" for k, (a, b) in
                                                                     r[env]["fires_on_crying_all_loud"].items())
                  + f" | VTV dog/scream windows {r[env]['vtv_voice_windows']}", flush=True)
            for theta, a in r[env]["arbitration"].items():
                print(f"      arbitration {theta}: " + "; ".join(
                    f"{k}: crying renamed {v['renamed_crying']}/{v['crying_events_alerted']}, real renamed "
                    f"{v['real_renamed']}/{v['real_detected']}, VTV left {v['vtv_left']}" for k, v in a.items()), flush=True)
        print("    loud recall per hazard home: " + ", ".join(f"{k} {v[0]:.0%}" for k, v in r["home"]["per_hazard_recall"].items()
                                                         if v[0] is not None), flush=True)
        print("    loud recall per hazard hospital: " + ", ".join(f"{k} {v:.0%}" for k, v in r["hospital"]["per_hazard_loud"].items()), flush=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
