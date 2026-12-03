"""Tyto 3.2: the Strix 3.2 recipe on the MN02 backbone (user request 2026-12-03: several model sizes in parallel).

Same data, splits, rules and selection protocols as Strix 3.2; only the backbone (and so every head) changes:
  features   exports/features/tyto_w2s_int8_cry4.tflite (rsed_c/host/export_features_cry4.py tyto): the Tyto 2 int8
             feature model (114 values, byte-identical) + the 4 int8 AudioSet outputs crying / whimper / wail / groan;
             every window extracted by scripts/gen3_features.py (GEN3_NAME=tyto) into results/gen3_tyto
  7-output head  as the Strix 2.1 heads: strix21_crying_negatives.training_set on the Tyto features (Generation 2
             mixtures + 150,000 CochlScene Train background windows + the adult crying mixtures as negatives),
             Tyto 2's int8 weight decay; used for glass break, scream, alarm, siren, dog bark (the Strix sources)
  baby cry head  as scripts/baby_cry_head.py: that training set + the baby cry mixtures
  crying head    as adult_cry_audioset_inputs.py compare_int8 (+ cry4): [x, cry4] pooled over 2 windows, weight decay
             chosen on the hold-out
  explosion  the calibrated OR of the Explosion and Fireworks AudioSet outputs (Strix 3.2)
  rules      Strix 3.2 rules (k of n per class) and fallback (3 windows, equal, log-odds)
  relabelling  scream -> baby cry and dog bark -> adult crying thresholds chosen again on the hold-out with the Strix
             protocols (freeze_strix22.choose_theta, strix3_dog_bark_relabel.choose)
Held-out versions of the three heads (refitted without the CochlScene user / event-clip hold-out) are used for the
held-out recall and the relabelling choice, as for Strix. CochlScene Test is not used.

    PYTHONPATH=src .venv/bin/python scripts/tyto32.py heads     # train and save the heads (final + held-out)
    PYTHONPATH=src .venv/bin/python scripts/tyto32.py freeze    # relabelling, calibration, evaluation, frozen spec
    PYTHONPATH=src .venv/bin/python scripts/tyto32.py real      # the reviewed real-life recordings
"""
from __future__ import annotations

import json
import math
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

NAME = "tyto"
G.FEAT = ROOT / "results/gen3_tyto"
G.META = ROOT / "rsed_c/deployed/tyto_cry4_features.json"
G.D211, G.D4 = G.dequant()
G.TAGS = json.loads(G.META.read_text())["direct_audioset_classes"]
import adult_cry_audioset_inputs as AI  # noqa: E402  (int8_cry4 reads G.FEAT / G.D4)
import fallback_length_experiment as FL  # noqa: E402
import freeze_strix22 as F22  # noqa: E402
import freeze_strix32 as S32  # noqa: E402
import strix3_dog_bark_relabel as DB  # noqa: E402

CACHE = ROOT / "results/tyto32"
MODELS = ROOT / "src/rsed/metadata/hazard_models"
OUT = ROOT / "research/benchmark_results/labelled_hazards/tyto32"
HEAD5 = ["glass_break", "scream", "alarm", "siren", "dog_bark"]


def sig(z):
    return (1 / (1 + np.exp(-np.asarray(z, np.float64)))).astype(np.float32)


# ------------------------------------------------------------------------------------------------ heads
def training_set():
    """strix21_crying_negatives.training_set for the Tyto int8 features."""
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import window_labels
    from rsed.hazard_mix import HazardWindows, MixRow
    keys = E.trainable_keys()
    mix, stream = E.manifest(E.TRAIN[0]), E.manifest(E.TRAIN[1])
    hwm = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{E.TRAIN[0]}.npz")
    y, use = window_labels(replace(hwm, logits=hwm.logits[:, :1], extra={}), keys)
    pick = np.sort(np.random.default_rng(0).choice(len(stream.row), E.N_BACKGROUND, replace=False))
    val = np.r_[[held(user_of(mix.rows[i])) or (bool(mix.rows[i].hazard) and held(mix.rows[i].event_clip))
                 for i in mix.row[use]], [held(user_of(stream.rows[i])) for i in stream.row[pick]]].astype(bool)
    labels = np.concatenate([y[use], np.zeros((len(pick), len(keys)), np.uint8)])
    w_mix, b_mix, d_mix = E.int8_features(NAME, E.TRAIN[0])
    w_st, b_st, d_st = E.int8_features(NAME, E.TRAIN[1])
    assert np.array_equal(w_mix, np.arange(len(mix.row))) and np.array_equal(w_st, pick)
    x = np.concatenate([np.column_stack([b_mix[use], d_mix[use]]), np.column_stack([b_st, d_st])])
    rows, w = A.load_part("train")
    xc = A.E_meta(NAME)(w[NAME])
    vc = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    return {"x": np.concatenate([x, xc]), "labels": np.concatenate([labels, np.zeros((len(xc), len(keys)), np.uint8)]),
            "val": np.concatenate([val, vc]), "keys": keys}


def heads() -> None:
    from sklearn.metrics import average_precision_score as ap
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import train_linear_head
    from rsed.hazard_mix import MixRow
    CACHE.mkdir(parents=True, exist_ok=True)
    wd = json.loads((E.HEADS / "training_report.json").read_text())["tyto_int8"]["weight_decay"]
    rep = json.loads((CACHE / "heads.json").read_text()) if (CACHE / "heads.json").exists() else {}
    if not (CACHE / "baby_held.npz").exists():
        rep = {**rep, **heads_7_and_baby(wd)}
        (CACHE / "heads.json").write_text(json.dumps(rep, indent=1) + "\n")
    if not all((G.FEAT / f"feat_{p}.npz").exists() for p in ("train", "laughter_train", *E.TRAIN)):
        print("crying head: waiting for the Tyto cry4 features (scripts/gen3_features.py)", flush=True)
        return
    rep["crying"] = crying_head()
    (CACHE / "heads.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1), flush=True)


def heads_7_and_baby(wd) -> dict:
    from sklearn.metrics import average_precision_score as ap
    from embedding_head_experiment import held, user_of
    from rsed.hazard_head import train_linear_head
    from rsed.hazard_mix import MixRow
    d = training_set()
    x, y, val = d["x"], d["labels"], d["val"]
    rep = {"weight_decay_7_and_baby": wd}
    for tag, keep in (("final", np.ones(len(x), bool)), ("held", ~val)):
        h7, _ = train_linear_head(x[keep], y[keep], d["keys"], weight_decays=(wd,), feature="blocks+selected_logits")
        h7.meta.update({"trained_on": "int8 (Tyto)", "note": "Tyto 3.2 7-output head: Strix 2.1 recipe on the MN02 features"})
        h7.save(CACHE / f"h7_{tag}.npz")
    # baby cry head
    rows, w = A.load_part("baby_train")
    yb, use = A.crying_labels(w)
    vb = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    xb = np.concatenate([x, A.E_meta(NAME)(w[NAME])[use]])
    ybb = np.concatenate([np.zeros(len(x), np.uint8), yb[use]])[:, None]
    vbb = np.concatenate([val, vb[use]])
    for tag, keep in (("final", np.ones(len(xb), bool)), ("held", ~vbb)):
        hb, _ = train_linear_head(xb[keep], ybb[keep], ["baby_cry"], weight_decays=(wd,), feature="blocks+selected_logits")
        hb.save(CACHE / f"baby_{tag}.npz")
        if tag == "held":
            tags = G.TAGS
            rep["baby_hold_out_ap"] = {"head": float(ap(ybb[vbb, 0], hb.logits(xb[vbb])[:, 0])),
                                       "audioset": float(ap(ybb[vbb, 0], xb[vbb][:, -len(tags) + tags.index(23)]))}
    return rep


def crying_head() -> dict:
    """With the 4 extra outputs, 2-window context (adult_cry_audioset_inputs.compare, source int8)."""
    from sklearn.metrics import average_precision_score as ap
    from rsed.hazard_head import train_linear_head
    # crying head with the 4 extra outputs, 2-window context (adult_cry_audioset_inputs.compare, source int8)
    import adult_cry_context as C
    parts = C.data(NAME)
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        bwin = z["windows"]
    extras = [AI.int8_cry4("train"), AI.int8_cry4("laughter_train"),
              AI.int8_cry4(E.TRAIN[0], E.int8_features(NAME, E.TRAIN[0])[0]), AI.int8_cry4(E.TRAIN[1], bwin)]
    xs, ys, vs = [], [], []
    for (_, xx, yy, vv, row, u), ex in zip(parts, extras):
        xs.append(C.with_context(np.hstack([xx, ex]), row, AI.K)[u])
        ys.append(yy[u])
        vs.append(vv[u])
    del parts, extras
    x, y, val = np.concatenate(xs), np.concatenate(ys)[:, None], np.concatenate(vs)
    del xs
    head, r = train_linear_head(x[~val], y[~val], [A.KEY], x[val], y[val], feature="blocks+selected_logits")
    held_head, _ = train_linear_head(x[~val], y[~val], [A.KEY], weight_decays=(r["weight_decay"],), feature="blocks+selected_logits")
    head.save(CACHE / "cry_final.npz")
    held_head.save(CACHE / "cry_held.npz")
    return {"weight_decay": r["weight_decay"], "hold_out_ap": float(ap(y[val, 0], held_head.logits(x[val])[:, 0]))}


def head_fns(held: bool) -> dict:
    """ALL9 extra columns (logits) for G.score_windows: the 5 head classes, baby cry, adult crying."""
    import adult_cry_context as C
    from rsed.hazard_head import LinearHead
    tag = "held" if held else "final"
    h7, hb = LinearHead.load(CACHE / f"h7_{tag}.npz"), LinearHead.load(CACHE / f"baby_{tag}.npz")
    cry = C.PooledHead(LinearHead.load(CACHE / f"cry_{tag}.npz"), AI.K)
    k7 = list(h7.keys)
    out = {k: (lambda p, j=k7.index(k): h7.logits(p.x211)[:, j]) for k in HEAD5}
    out["baby_cry"] = lambda p: hb.logits(p.x211)[:, 0]
    out["adult_cry"] = lambda p: cry.scores(np.hstack([p.x211, p.x4]), p.hw.row)
    return out


# ------------------------------------------------------------------------------------------------ data
def load_data() -> dict:
    """fallback_length_experiment.load_data with the Tyto features and heads (ALL9 columns)."""
    from embedding_head_experiment import held
    fin, hld = head_fns(False), head_fns(True)
    sw = lambda part, extra: G.score_windows(None, part, extra)  # noqa: E731
    D = {}
    for key, part in (("home_cal", "sins_8k_tune_stream_w2_h1_first24h"), ("home_bg", "sins_8k_test_stream_w2_h1"),
                      ("home_mix", "sins_8k_test_mix_w2_h1"), ("home_cry", "sins_test"), ("val", "cochl_full_val_stream_w2_h1")):
        p = G.load(part)
        D[key] = sw(p, fin)
        if key == "home_cal":
            D["home_cal_held"] = sw(p, hld)
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    D["cal_final"] = G.calibration_draws(sw(cal, fin))
    D["cal_held"] = G.calibration_draws(sw(cal, hld))
    del cal
    groups = {}
    for pn, ks in ((E.TRAIN[0], [k for k in G.ALL9 if k not in ("baby_cry", "adult_cry")]), ("baby_train", ["baby_cry"]), ("train", ["adult_cry"])):
        p = G.load(pn)
        p = p.select_rows(np.array([bool(r.hazard) and (held(G.user(r)) or held(r.event_clip)) for r in p.hw.rows]))
        w = sw(p, hld)
        keys = np.array([r.hazard for r in w.rows])
        lev = np.array([r.ebr for r in w.rows])
        for k in ks:
            own = keys == k
            if own.any():
                groups[k] = (w, own, lev)
    D["held_groups"] = groups
    return D


# ------------------------------------------------------------------------------------------ relabelling
def choose_thetas(D) -> dict:
    """The two relabelling thresholds on the hold-out, with the Strix protocols (held-out heads and thresholds)."""
    i = G.ALL9.index
    res = {}
    # scream -> baby cry (freeze_strix22.choose_theta): smallest theta with <= 2 % of detected held-out screams relabelled
    w, _, _ = D["held_groups"]["scream"]
    mix = w.select_rows(np.array([r.hazard == "scream" for r in w.rows]))
    w, _, _ = D["held_groups"]["baby_cry"]
    wb = w.select_rows(np.array([r.hazard == "baby_cry" for r in w.rows]))
    rule = G.FROZEN_RULES["scream"]
    thr = {"home": [G.calibrate(D["home_cal_held"], i("scream"), rule)],
           "hospital": [G.calibrate(c, i("scream"), rule) for c in D["cal_held"]]}
    by = {}
    for theta in F22.THETAS:
        r = {}
        for env, ts in thr.items():
            lost, gain = [], []
            for t, u in ts:
                d, k = F22.label_kept(mix, mix.probs([i("scream")]), mix.probs([i("baby_cry")]), rule, t, u, theta)
                lost.append(float((d & ~k).sum() / max(d.sum(), 1)))
                d2, k2 = F22.label_kept(wb, wb.probs([i("scream")]), wb.probs([i("baby_cry")]), rule, t, u, theta)
                gain.append(float((d2 & ~k2).sum() / max(d2.sum(), 1)))
            r[f"{env}_screams_relabelled"], r[f"{env}_baby_scream_labels_removed"] = float(np.median(lost)), float(np.median(gain))
        by[str(theta)] = r
    ok = [t for t in F22.THETAS if by[str(t)]["home_screams_relabelled"] <= F22.MAX_LOST and by[str(t)]["hospital_screams_relabelled"] <= F22.MAX_LOST]
    res["scream_to_baby_cry"] = {"theta": min(ok) if ok else None, "by_theta": by, "rule": "freeze_strix22.choose_theta"}
    # dog bark -> adult crying (strix3_dog_bark_relabel.choose)
    w, _, _ = D["held_groups"]["dog_bark"]
    bark = w.select_rows(np.array([r.hazard == "dog_bark" for r in w.rows]))
    w, own, _ = D["held_groups"]["adult_cry"]
    wc = w.select_rows(np.array([r.hazard == "adult_cry" for r in w.rows]))
    rule = G.FROZEN_RULES["dog_bark"]
    thr = {"home": [G.calibrate(D["home_cal_held"], i("dog_bark"), rule)],
           "hospital": [G.calibrate(c, i("dog_bark"), rule) for c in D["cal_held"]]}
    by = {}
    for theta in DB.THETAS:
        r = {}
        for env, ts in thr.items():
            lost, gain = [], []
            for t, u in ts:
                d, k = DB.label_kept(bark, bark.probs([i("dog_bark")]), bark.probs([i("adult_cry")]), rule, t, u, theta)
                lost.append(float((d & ~k).sum() / max(d.sum(), 1)))
                d2, k2 = DB.label_kept(wc, wc.probs([i("dog_bark")]), wc.probs([i("adult_cry")]), rule, t, u, theta)
                gain.append(float((d2 & ~k2).sum() / max(d2.sum(), 1)))
            r[f"{env}_dog_barks_relabelled"], r[f"{env}_crying_dog_bark_labels_removed"] = float(np.median(lost)), float(np.median(gain))
        by[str(theta)] = r
    ok = [t for t in DB.THETAS if by[str(t)]["home_dog_barks_relabelled"] <= DB.MAX_LOST and by[str(t)]["hospital_dog_barks_relabelled"] <= DB.MAX_LOST]
    gain = lambda t: (by[str(t)]["home_crying_dog_bark_labels_removed"] + by[str(t)]["hospital_crying_dog_bark_labels_removed"]) / 2  # noqa: E731
    cost = lambda t: (by[str(t)]["home_dog_barks_relabelled"] + by[str(t)]["hospital_dog_barks_relabelled"]) / 2  # noqa: E731
    res["dog_bark_to_adult_cry"] = {"theta": min(ok, key=lambda t: (-gain(t), cost(t), t)) if ok else None, "by_theta": by,
                                    "rule": "strix3_dog_bark_relabel.choose"}
    return res


# ------------------------------------------------------------------------------------------------ freeze
def freeze() -> None:
    import shutil
    from rsed.memguard import start_memory_guard
    start_memory_guard(7000)
    FL.use((3, "equal", "logit"))
    D = load_data()
    thetas = choose_thetas(D)
    print(f"relabelling: scream -> baby cry theta {thetas['scream_to_baby_cry']['theta']}, dog bark -> adult crying theta "
          f"{thetas['dog_bark_to_adult_cry']['theta']}", flush=True)
    res = S32.evaluate(D)
    s32 = json.loads((MODELS / "strix32_int8_site24h.json").read_text())
    m32 = s32["models"]["Strix 3.2"]
    th, hd = res["home_sins_test"]["thresholds"], res["hospital_like"]["thresholds_draws"][A.HOSPITAL_DRAW]
    for f, tag in (("h7_final", "tyto32_heads_int8.npz"), ("baby_final", "tyto32_baby_cry_head_int8.npz"),
                   ("cry_final", "tyto32_adult_cry_cry4_context3s_int8.npz")):
        shutil.copyfile(CACHE / f"{f}.npz", MODELS / tag)
    feat_meta = json.loads(G.META.read_text())
    hz = {}
    for k in S32.HAZ8:
        h = dict(m32["hazards"][k])
        h.update(primary_threshold=th[k][0], fallback_threshold=th[k][1])
        if k == "explosion":
            h["offsets"] = res["home_sins_test"]["explosion_offsets"]
        if k in HEAD5:
            h["column"] = f"head:{k}"
        hz[k] = h
    arb = [{**a, "theta": thetas["dog_bark_to_adult_cry" if a["rename"] == "dog_bark" else "scream_to_baby_cry"]["theta"],
            "chosen_on": "held-out mixtures, scripts/tyto32.py (Strix protocols)"} for a in m32["arbitration"]]
    # a rule whose protocol accepts no theta is not applied (as fixed for Strix: nothing changes when no theta passes)
    dropped = [f"{a['rename']} -> {a['to']}" for a in arb if a["theta"] is None]
    arb = [{**a, "when": f"{a['to']} score >= {a['theta']} in the same window"} for a in arb if a["theta"] is not None]
    sha = lambda p: __import__("hashlib").sha256(p.read_bytes()).hexdigest()  # noqa: E731
    model = {
        "backbone": "mn02", "codename": "Tyto 3.2", "frozen": "2026-12-03", "deployed": "PC only (not on the ESP32 yet)",
        "feature_model": "exports/features/tyto_w2s_int8_cry4.tflite",
        "feature_model_sha256": sha(ROOT / "exports/features/tyto_w2s_int8_cry4.tflite"),
        "feature_model_metadata": "rsed_c/deployed/tyto_cry4_features.json",
        "head_file": "tyto32_heads_int8.npz", "head_sha256": sha(MODELS / "tyto32_heads_int8.npz"), "head_keys": E.trainable_keys(),
        "head_input": m32["head_input"],
        "context_head_file": "tyto32_adult_cry_cry4_context3s_int8.npz", "context_head_input": m32["context_head_input"],
        "baby_head_file": "tyto32_baby_cry_head_int8.npz", "baby_head_input": m32["baby_head_input"],
        "direct_audioset_classes": feat_meta["direct_audioset_classes"],
        "arbitration": arb, "arbitration_not_applied": dropped, "fallback_rule": m32["fallback_rule"], "hazards": hz,
        "hospital_like_draw2_thresholds": {k: list(hd[k]) for k in S32.HAZ8},
        "hospital_like_draw2_offsets": {"explosion": res["hospital_like"]["explosion_offsets_draws"][A.HOSPITAL_DRAW]},
        "results": {"note": "scripts/tyto32.py: the Strix 3.2 protocol (scripts/freeze_strix32.py) on the Tyto features and heads",
                    "tyto32": {k: {kk: vv for kk, vv in v.items() if kk not in ("thresholds", "thresholds_draws")} for k, v in res.items()},
                    "heads": json.loads((CACHE / "heads.json").read_text()), "relabelling": thetas},
        "provenance": ["scripts/tyto32.py", "scripts/freeze_strix32.py", "rsed_c/host/export_features_cry4.py", "scripts/gen3_features.py"],
    }
    doc = {**{k: v for k, v in s32.items() if k != "models"},
           "name": "Tyto 3.2: the Strix 3.2 recipe on the MN02 backbone", "frozen": "2026-12-03", "models": {"Tyto 3.2": model}}
    (MODELS / "tyto32_int8_site24h.json").write_text(json.dumps(doc, indent=1) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({**res, "relabelling": thetas}, indent=1, default=float) + "\n")
    S32.OUT = OUT
    S32.write_readme(res)
    readme = (OUT / "README.md").read_text().replace("# Strix 3.2: explosion and fireworks merged (8 classes)", "# Tyto 3.2: the Strix 3.2 recipe on MN02 (8 classes)")
    readme = readme.replace("Produced by `scripts/freeze_strix32.py` (2026-12-03). Strix 3.1 with the two classes merged",
                            "Produced by `scripts/tyto32.py` (2026-12-03) with the protocol of `scripts/freeze_strix32.py`: the Strix 3.2 recipe on the "
                            f"MN02 int8 features (relabelling thetas chosen again on the hold-out: scream -> baby cry {thetas['scream_to_baby_cry']['theta']}, "
                            f"dog bark -> adult crying {thetas['dog_bark_to_adult_cry']['theta']}; a rule with no passing theta is not applied). As Strix 3.2: the two classes merged")
    readme = readme.replace("The other 7 classes are unchanged. ", "The heads of the other 7 classes are Tyto's own (same recipe as Strix). ")
    (OUT / "README.md").write_text(readme)
    print(readme)


# --------------------------------------------------------------------------------------------- real life
REAL = ROOT / "results/real_life_tyto32"  # one folder per recording, as results/real_life (meta.json copied)


def real() -> None:
    """Tyto 3.2 on every reviewed recording (results/real_life): features of the same TFLite Micro pipeline
    (results/gen3_tyto/feat_real_life__<slug>.npz), one continuous stream per recording, decisions as
    real_life_run.write_model (both threshold sets, relabelling), then scripts/real_life_event_eval.py on them."""
    import os
    import shutil
    import subprocess
    import adult_cry_context as C
    import real_life_run as RR
    from rsed.hazard_head import LinearHead
    FL.use((3, "equal", "logit"))
    spec = json.loads((MODELS / "tyto32_int8_site24h.json").read_text())["models"]["Tyto 3.2"]
    h7 = LinearHead.load(MODELS / spec["head_file"])
    hb = LinearHead.load(MODELS / spec["baby_head_file"])
    cry = C.PooledHead(LinearHead.load(MODELS / spec["context_head_file"]), AI.K)
    keys = ["explosion", "glass_break", "scream", "alarm", "siren", "dog_bark", "adult_cry", "baby_cry"]
    rules = {k: h["rule"] for k, h in spec["hazards"].items()}
    sets = {"home": {k: [h["primary_threshold"], h["fallback_threshold"]] for k, h in spec["hazards"].items()},
            "hospital": {k: list(v) for k, v in spec["hospital_like_draw2_thresholds"].items()}}
    offs = {"home": spec["hazards"]["explosion"]["offsets"], "hospital": spec["hospital_like_draw2_offsets"]["explosion"]}
    ex = spec["hazards"]["explosion"]["parts"]
    k7 = list(h7.keys)
    for d in sorted((ROOT / "results/real_life").glob("*/model_pc.json")):
        slug = d.parent.name
        p = G.load(f"real_life/{slug}")
        strix = json.loads(d.read_text())
        assert len(p.x211) == len(strix["window_starts"]), slug
        x, row = p.x211, np.zeros(len(p.x211), np.int64)
        direct = x[:, -len(G.TAGS):]
        z = {n: direct[:, [G.TAGS.index(int(c.split(":")[1])) for c in cs]].max(1) for n, cs in ex.items()}
        base = {k: sig(h7.logits(x)[:, k7.index(k)]) for k in HEAD5}
        base["adult_cry"] = sig(cry.scores(np.hstack([x, p.x4]), row))
        base["baby_cry"] = sig(hb.logits(x)[:, 0])
        doc = {"model": "Tyto 3.2 (int8)", "source": "pc", "hazards": keys, "rules": rules, "thresholds": sets,
               "window_seconds": 2.0, "hop_seconds": 1.0, "window_starts": strix["window_starts"], "decisions": {},
               "scores_by_set": {}}
        for env in ("hospital", "home"):
            base["explosion"] = sig(np.maximum(z["explosion"] - offs[env][0], z["fireworks"] - offs[env][1]))
            sc = np.column_stack([base[k] for k in keys])
            dd = RR.decide(sc, keys, rules, sets[env], spec["fallback_rule"])
            for arb in spec["arbitration"]:
                i, j = keys.index(arb["rename"]), keys.index(arb["to"])
                moved = dd["fired"][:, i] & (sc[:, j] >= arb["theta"])
                dd["fired"][moved, i] = False
                dd["fired"][moved, j] = True
            doc["decisions"][env] = {"fired": dd["fired"].astype(int).tolist(), "onset": dd["onset"].astype(int).tolist()}
            doc["scores_by_set"][env] = [[round(float(v), 6) for v in r] for r in sc]
        doc["scores"] = doc["scores_by_set"]["hospital"]
        out = REAL / slug
        out.mkdir(parents=True, exist_ok=True)
        (out / "model_pc.json").write_text(json.dumps(doc) + "\n")
        shutil.copyfile(d.parent / "meta.json", out / "meta.json")
    env = {**os.environ, "RSED_REAL_RUNS": str(REAL), "RSED_REAL_MODEL": str(MODELS / "tyto32_int8_site24h.json"),
           "RSED_REAL_OUT": str(ROOT / "research/benchmark_results/real_life_review/tyto32")}
    subprocess.run([sys.executable, str(ROOT / "scripts/real_life_event_eval.py")], check=True, env=env)


if __name__ == "__main__":
    {"heads": heads, "freeze": freeze, "real": real}[sys.argv[1]]()
