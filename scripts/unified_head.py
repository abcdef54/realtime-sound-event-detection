"""One linear head for all trainable hazards + adult crying (8 outputs), with 2 s or 3 s of context.

Strix 2.1 has two heads: the 7-output Generation 2 head (211 int8 features of the 2 s window) and a separate
adult crying head (422 inputs: the window + its mean with the previous one, i.e. 3 s), trained on different data.
Here one head with 8 outputs (explosion, glass break, scream, alarm, siren, fireworks, dog bark, adult crying) is
trained on one data set, once on the 2 s window (k = 1) and once with 3 s of context for every output (k = 2):
  the other hazards' CochlScene Train mixtures (labels as Generation 2), the adult crying and laughter mixtures
  (scripts/adult_cry_head.py), every window of the hospital-like CochlScene Train background (contiguous, so the
  context can be pooled); hold-out by CochlScene user / event clip for the weight decay.
Everything else is Strix 2.1: which hazards use a head (glass break, scream, alarm, siren, dog bark, adult crying;
explosion, fireworks and baby cry use their AudioSet outputs), the k-of-n rules of the 8 hazards, fallback, budgets
(0.5/8 per hour each, crying its own share). Crying's rule is chosen as for Strix 2.1 (held-out mixtures, head fitted
on the training part, hospital-like draws). All thresholds recalibrated: SINS 24 h (home), the five hospital-like
CochlScene Train draws. Tests: SINS test, CochlScene Test hospital-like, crying test mixtures, the VTV clip.

    PYTHONPATH=src .venv/bin/python scripts/unified_head.py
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
import adult_cry_context as C  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402
import strix21_crying_negatives as S  # noqa: E402

KEYS = E.trainable_keys() + [A.KEY]
OUT = A.HEADS / "unified"


def training_parts():
    """[(name, x (W, 211), y (W, 8), val (W,), row (W,), use (W,))], rows contiguous within each part."""
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import window_labels
    from rsed.hazard_mix import HazardWindows, MixRow
    deq = A.E_meta("strix")
    parts = []
    hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{E.TRAIN[0]}.npz")
    hw = replace(hw, logits=hw.logits[:, :1], extra={})
    y7, use = window_labels(hw, E.trainable_keys())
    review = {f"dev/{r['fname']}" for r in A._review() if r["label"] == A.KEY}
    use &= np.array([not (r.hazard and r.event_clip in review) for r in hw.rows])[hw.row]
    win, b, d = E.int8_features("strix", E.TRAIN[0])
    assert np.array_equal(win, np.arange(len(hw.row)))
    val = np.array([held(user_of(r)) or (bool(r.hazard) and held(r.event_clip)) for r in hw.rows])[hw.row]
    parts.append(("other hazards", np.column_stack([b, d]), np.column_stack([y7, np.zeros(len(y7), np.uint8)]), val, hw.row, use))
    for part in ("train", "laughter_train"):
        rows, w = A.load_part(part)
        y = np.zeros((len(w["row"]), len(KEYS)), np.uint8)
        use = np.ones(len(w["row"]), bool)
        if part == "train":
            yc, use = A.crying_labels(w)
            y[:, -1] = yc
        val = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
        parts.append((part, deq(w["strix"]), y, val, w["row"], use))
    m = E.manifest(E.TRAIN[1])
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        win, raw = z["windows"], z["strix"]
    val = np.array([held(user_of(m.rows[i])) for i in m.row[win]])
    parts.append(("hospital-like background", deq(raw), np.zeros((len(win), len(KEYS)), np.uint8), val, m.row[win],
                  np.ones(len(win), bool)))
    return parts


def train(parts, k, keep=None):
    from rsed.hazard_head import train_linear_head
    xs = [C.with_context(x, row, k)[use] for _, x, _, _, row, use in parts]
    x = np.concatenate(xs)
    y = np.concatenate([p[2][p[5]] for p in parts])
    val = np.concatenate([p[3][p[5]] for p in parts])
    head, rep = train_linear_head(x[~val], y[~val], KEYS, x[val], y[val], feature="blocks+selected_logits")
    held_head, _ = train_linear_head(x[~val], y[~val], KEYS, weight_decays=(rep["weight_decay"],),
                                     feature="blocks+selected_logits")
    from sklearn.metrics import average_precision_score as ap
    z = held_head.logits(x[val])
    aps = {kk: float(ap(y[val, j], z[:, j])) for j, kk in enumerate(KEYS) if y[val, j].any()}
    return head, held_head, rep["weight_decay"], aps


def scored(head, k, hw, raw):
    """logits = [19 direct AudioSet logits, the 8 head outputs] with the head's context pooled over hw.row."""
    x = A.E_meta("strix")(raw)
    z = head.logits(C.with_context(x, hw.row, k))
    return replace(hw, logits=np.column_stack([x[:, -19:], z]).astype(np.float32), extra={})


def main() -> None:
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import event_hits, rules as candidate_rules
    from rsed.hazard_mix import MixRow
    from rsed.hazards import by_key
    from embedding_head_experiment import held, user_of
    from strix_int8_board_benchmark import evaluate
    OUT.mkdir(parents=True, exist_ok=True)
    spec = json.loads(A.FROZEN.read_text())["models"]["Strix 2"]
    rules, cols = S.setup(spec, KEYS)  # head columns follow KEYS (adult_cry is the last head output)
    ci = 19 + KEYS.index(A.KEY)
    home_parts = [(hw, raw) for hw, raw in _load(E.SINS)]
    hosp_parts = _load(["cochl_full_tune_stream_w2_h1", "cochl_full_test_stream_w2_h1", "cochl_full_test_mix_w2_h1"], A.SCENES)
    parts = training_parts()
    vtv_raw = np.load(ROOT / f"results/real_life/{A.VTV}/features_pc.npy")
    mdl = json.loads((ROOT / f"results/real_life/{A.VTV}/model_pc.json").read_text())
    st = np.array(mdl["window_starts"])
    crying = [e for e in json.loads((ROOT / f"research/real_life_labels/{A.VTV}.json").read_text())["events"]
              if "khóc" in e["note"].lower()]
    results = {}
    for k in (1, 2):
        head, held_head, wd, aps = train(parts, k)
        head.meta.update({"context_windows": k, "keys": KEYS})
        head.save(OUT / f"unified_{k + 1}s_int8.npz")
        r = {"weight_decay": wd, "hold_out_ap": aps}
        # crying rule (Strix 2.1 protocol)
        cal_h = A.hospital_draws(scored(held_head, k, *hosp_parts[0]))
        rows, w = A.load_part("train")
        mix = A.mixtures("strix", C._Identity(), "train")
        mix = scored(held_head, k, mix, w["strix"])
        hold = np.array([held(user_of(MixRow(**q))) or held(q["event_clip"]) for q in rows])
        mix = mix.select_rows(hold)
        best = None
        for rule in candidate_rules(by_key()[A.KEY].kind, 1.0):
            rec = float(np.mean([event_hits(mix.probs([ci]), A.calibrate_one(replace(h, logits=h.logits[:, ci:ci + 1]), rule)[0],
                                            mix, rule)[0].mean() for h in cal_h]))
            if best is None or rec > best[1] + 0.005:
                best = (rule, rec)
        crule = list(best[0])
        r["crying_rule"] = crule
        for env, (calp, bgp, mixp), cpart in (("home", home_parts, "sins_test"), ("hospital", hosp_parts, "cochl_test")):
            cal, bg, mx = (scored(head, k, hw, raw) for hw, raw in (calp, bgp, mixp))
            cals = [cal] if env == "home" else A.hospital_draws(cal)
            rows, w = A.load_part(cpart)
            cm = scored(head, k, A.mixtures("strix", C._Identity(), cpart), w["strix"])
            loud = np.isin(np.array([q.ebr for q in cm.rows]), (20, 30))
            mid = np.isin(np.array([q.ebr for q in cm.rows]), (6, 10))
            inev = (cm.start_s < cm.offset[cm.row] + 2) & (cm.start_s + 2 > cm.onset[cm.row])
            runs = []
            for c in cals:
                ev = evaluate([c, bg, mx], rules, cols, recal=set(rules))
                t, u = A.calibrate_one(replace(c, logits=c.logits[:, ci:ci + 1]), crule)
                f8 = S.fired_on(bg, rules, cols, ev["thresholds"])
                any8 = np.any(list(f8.values()), 0)
                fc = A.cry_fired(bg.probs([ci]), bg.row, crule, t, u)
                det = A.cry_detected(replace(cm, logits=cm.logits[:, ci:ci + 1]), crule, t, u)
                fm = S.fired_on(cm, rules, cols, ev["thresholds"])
                conf = {}
                for kk in ("scream", "dog_bark"):
                    hit = np.zeros(len(cm.rows), bool)
                    np.logical_or.at(hit, cm.row, fm[kk] & inev)
                    conf[kk] = float(hit[loud].mean())
                runs.append({"recall8": ev["recall"], "per_hazard_loud": {kk: v[0] for kk, v in ev["per_hazard_recall"].items()},
                             "fa8": int(episode_starts(any8, bg.row).sum()), "fa9": int(episode_starts(any8 | fc, bg.row).sum()),
                             "cry_loud": float(det[loud].mean()), "cry_mid": float(det[mid].mean()), "on_crying_loud": conf,
                             "thr8": ev["thresholds"], "thr_cry": [t, u]})
            med = lambda f: float(np.median([f(x) for x in runs]))  # noqa: E731
            r[env] = {"loud8": med(lambda x: x["recall8"][0]), "mid8": med(lambda x: x["recall8"][1]),
                      "cry_loud": med(lambda x: x["cry_loud"]), "cry_mid": med(lambda x: x["cry_mid"]),
                      "fa8": med(lambda x: x["fa8"]), "fa9": med(lambda x: x["fa9"]), "fa9_draws": [x["fa9"] for x in runs],
                      "per_hazard_loud": {kk: med(lambda x, kk=kk: x["per_hazard_loud"][kk] or 0) for kk in runs[0]["per_hazard_loud"]},
                      "scream_on_crying_loud": med(lambda x: x["on_crying_loud"]["scream"]),
                      "dog_on_crying_loud": med(lambda x: x["on_crying_loud"]["dog_bark"])}
            sel = runs[0] if env == "home" else runs[A.HOSPITAL_DRAW]
            # VTV with this environment's thresholds (dog bark -> crying arbitration at 0.9)
            from rsed.hazard_mix import HazardWindows
            vhw = HazardWindows(None, np.zeros(len(vtv_raw), np.int64), st.astype(np.float32), np.array([np.nan]),
                                np.array([np.nan]), [None], {"window_seconds": 2.0, "hop_seconds": 1.0})
            v = scored(head, k, vhw, vtv_raw)
            fv = S.fired_on(v, rules, cols, sel["thr8"])
            vc = v.probs([ci])
            fcry = A.cry_fired(vc, v.row, crule, *sel["thr_cry"])
            ren = fv["dog_bark"] & (vc >= 0.9)
            fv["dog_bark"] &= ~ren
            fv[A.KEY] = fcry | ren
            anyf = np.any(list(fv.values()), 0)
            on = np.flatnonzero(episode_starts(anyf, v.row))
            seg = sum(bool(np.any(fv[A.KEY] & (st < e["end"] + 2) & (st + 2 > e["start"]))) for e in crying)
            wrong = sum(1 for i in on if any(e["start"] - 2 <= st[i] + 2 <= e["end"] + 4 for e in crying)
                        and (fv["dog_bark"][i:i + 8].any() or fv["scream"][i:i + 8].any()))
            r[env]["vtv"] = {"alerts": int(len(on)), "crying_segments": seg, "alerts_on_crying_with_dog_or_scream": wrong}
        results[f"{k + 1} s"] = r
        for env in ("home", "hospital"):
            x = r[env]
            print(f"unified {k + 1} s {env:8s}: 8 hazards loud {x['loud8']:.1%} mid {x['mid8']:.1%} | crying loud {x['cry_loud']:.0%} "
                  f"mid {x['cry_mid']:.0%} | FA 8 -> 9 {x['fa8']:.0f} -> {x['fa9']:.0f} {x['fa9_draws']} | on crying: scream "
                  f"{x['scream_on_crying_loud']:.0%} dog {x['dog_on_crying_loud']:.0%} | VTV {x['vtv']}", flush=True)
            print("    per hazard loud: " + ", ".join(f"{kk} {vv:.0%}" for kk, vv in x["per_hazard_loud"].items()), flush=True)
        print(f"    hold-out AP: " + ", ".join(f"{kk} {vv:.3f}" for kk, vv in aps.items()) + f"; crying rule {crule}", flush=True)
    (OUT / "results.json").write_text(json.dumps(results, indent=1) + "\n")


def _load(parts, scenes=None):
    from cochl_report import keep_scenes
    from rsed.hazard_mix import HazardWindows
    res = []
    for part in parts:
        hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz")
        hw = replace(hw, logits=hw.logits[:, :1], extra={})
        with np.load(E.FEAT / f"feat_{part}{'_hospital' if scenes else ''}.npz") as z:
            raw = z["strix"]
        if scenes:
            hw = keep_scenes(hw, set(scenes))
        assert len(hw.row) == len(raw), part
        res.append((hw, raw))
    return res


if __name__ == "__main__":
    main()
