"""Analysis phase of the listener-context study (teacher.py analyse).

Every arm gets the zero-shot study's decision layer (zero_shot_listener/analyse.py): per hazard one threshold on the
hospital-like device draw of CochlScene Train at 1 and 2 alarms per day per hazard and a k-of-n rule. The trained arms
choose their rules on the held-out development mixtures; Strix 3.6 keeps its own rules. Home thresholds come from
the first 24 h of SINS tune.

Fixed before any result was read:
  headline   timely (<= 5 s) class-aware recall of all 8 hazards (355 labelled events) on the real recordings with
             the hospital thresholds; adult crying is also reported apart, every class with its median delay
  bar        >= 5 points with the 95 % interval above 0 at both budgets (as the zero-shot study)
  contrasts  context   dymn20 with 10 s of history minus dymn20 with 2 s
             listener  dymn20 2 s (and 10 s) minus Strix 3.6 under the same decision layer
             diagnostics: MN04 10 s minus MN04 2 s (the student's backbone), dymn20 2 s minus MN04 2 s (backbone under
             the same network), MN04 2 s minus Strix 3.6 (this network against Strix's heads)
  verdict    context passes -> build the temporal student; else a listener contrast passes -> the better
             representation is the direction; both listener intervals below 5 points -> stop this direction and
             look at the training data; otherwise inconclusive. A passing gain whose real false-alarm interval is
             above 0 is inconclusive.
Intervals: paired bootstrap over source videos and over the five calibration draws.
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np

import teacher as T
import analyse as zsa  # zero_shot_listener/analyse.py (teacher.py put its directory on the path)
from rsed.build.splits import HOSPITAL_DRAW, held_row
from rsed.build.system import stream_hours
from rsed.detector.decision import KofN
from rsed.detector.sources import CalibratedOr
from rsed.hazards.mixtures import HazardWindows
from rsed.reallife.evaluate import labelled_events
from rsed.recordings import RecordingStore

KEYS = T.KEYS
BUDGETS = zsa.BUDGETS
BAR_POINTS = zsa.BAR_POINTS
LINEAR = ("mn04_linear", "dymn20_linear")  # Strix's head recipe on FP32 feature vectors (linear.py)
SEQ = tuple(T.SEQ_ARMS)  # the trained arms again, trained on the realistic sequences (sequences.py)
ARMS = (T.STRIX, "mn04_2s", "mn04_10s", "dymn20_2s", "dymn20_10s") + LINEAR + SEQ
TRAINED = tuple(T.ALL_ARMS)
CONTRASTS = {"context": ("dymn20_10s", "dymn20_2s"), "listener": ("dymn20_2s", T.STRIX),
             "listener_10s": ("dymn20_10s", T.STRIX)}
DIAGNOSTICS = {"student_backbone_context": ("mn04_10s", "mn04_2s"), "backbone_same_network": ("dymn20_2s", "mn04_2s"),
               "network_against_strix_heads": ("mn04_2s", T.STRIX)}
# Follow-up, fixed before its results were read: Strix's head recipe on both backbones (same bar)
STRIX_RECIPE = {"recipe_check": ("mn04_linear", T.STRIX), "listener_strix_recipe": ("dymn20_linear", "mn04_linear"),
                "dymn20_strix_recipe_vs_strix": ("dymn20_linear", T.STRIX)}
# Context retry on realistic training sequences, fixed before its results were read: the same bar and the same decision
# rule, with the sequence-trained arms in place of the mixture-trained ones (context_seq is the primary contrast)
SEQUENCE_RETRY = {"context_seq": ("dymn20_10s_seq", "dymn20_2s_seq"), "listener_seq": ("dymn20_2s_seq", T.STRIX),
                  "listener_10s_seq": ("dymn20_10s_seq", T.STRIX),
                  "sequences_vs_mixtures_2s": ("dymn20_2s_seq", "dymn20_2s")}
SEQUENCE_DIAGNOSTICS = {"student_backbone_context_seq": ("mn04_10s_seq", "mn04_2s_seq"),
                        "sequences_vs_mixtures_10s": ("dymn20_10s_seq", "dymn20_10s"),
                        "student_backbone_seq_vs_strix": ("mn04_2s_seq", T.STRIX)}
IDENTITY = {k: CalibratedOr((k,), ((-1,),)) for k in KEYS}  # one raw column per hazard: the score is its logit
STRIX_SOURCES = {**IDENTITY, "explosion": zsa.SOURCES["explosion"]}  # Strix's explosion: calibrated OR of 4 logits


def strix_layout(arm: str) -> bool:
    """Arms whose raw scores are in Strix's layout (explosion's two AudioSet parts, then one logit per hazard)."""
    return arm == T.STRIX or arm.removesuffix("_held") in LINEAR


def _raw(arm: str, z: np.lib.npyio.NpzFile, seed: int | None) -> dict[str, np.ndarray]:
    if strix_layout(arm):
        r = z["raw"]
        return {"explosion": r[:, :2], **{k: r[:, 1 + j:2 + j] for j, k in enumerate(KEYS) if k != "explosion"}}
    logits = z["logits"]
    x = logits.mean(0) if seed is None else logits[seed]
    return {k: x[:, j:j + 1] for j, k in enumerate(KEYS)}


def load_part(arm: str, name: str, seed: int | None = None) -> zsa.Part:
    """The part's windows with the arm's raw scores (trained arms: the seed ensemble, mean logit, unless `seed`)."""
    hw = T.windows(name)
    with np.load(T.score_file(arm, name)) as z:
        assert np.array_equal(z["row"], hw.row), f"{arm} {name}: windows differ"
        raw = _raw(arm, z, seed)
    return zsa.Part(hw, raw, STRIX_SOURCES if strix_layout(arm) else IDENTITY)


def real_recordings(arm: str, store: RecordingStore, seed: int | None = None,
                    name: str = "real") -> list[SimpleNamespace]:
    with np.load(T.score_file(arm, name)) as z:
        if strix_layout(arm):
            index = json.loads(str(z["index"]))
        else:
            with np.load(T.tagger_file(T.ALL_ARMS[arm][0], "real")) as e:
                index = json.loads(str(e["index"]))
        raw = _raw(arm, z, seed)
    recs = []
    for slug in sorted(index):
        a, b = index[slug]
        starts = store.window_starts(slug, 2, 1)
        assert len(starts) == b - a
        hw = HazardWindows(np.zeros((b - a, 0), np.float16), np.zeros(b - a, np.int32), np.asarray(starts, np.float32),
                           np.full(1, np.nan, np.float32), np.full(1, np.nan, np.float32), [], {"window_seconds": 2.0})
        part = zsa.Part(hw, {k: v[a:b] for k, v in raw.items()}, STRIX_SOURCES if strix_layout(arm) else IDENTITY)
        recs.append(SimpleNamespace(slug=slug, part=part, starts=starts,
                                    events=labelled_events(store.labels_of(slug), {"label_map": T.LABEL_MAP}),
                                    seconds=store.meta(slug)["duration"], group=zsa.source_group(store, slug)))
    return recs


def held_rows(part: zsa.Part) -> zsa.Part:
    return part.select(np.array([held_row(r) for r in part.hw.rows]))


def development(arm: str, seed: int | None = None) -> list[tuple[zsa.Part, set]]:
    """The held-out development mixtures (never trained on): hazard mixtures, baby and adult crying."""
    return [(held_rows(load_part(arm, "train_mix", seed)), set(KEYS) - {"baby_cry", "adult_cry"}),
            (held_rows(load_part(arm, "dev_baby", seed)), {"baby_cry"}),
            (held_rows(load_part(arm, "dev_cry", seed)), {"adult_cry"})]


def strix_rules() -> dict[str, KofN]:
    from rsed.detector import Detector, bundle_path
    det = Detector.load(bundle_path(T.STRIX))
    return {h.key: h.rule for h in det.spec.hazards}


def draws_of(arm: str, seed: int | None = None) -> list[zsa.Part]:
    cal = load_part(arm, "hosp_cal", seed)
    return [cal.select(np.array([r.bg_key in keys for r in cal.hw.rows])) for keys in T.draw_keys()]


def summary_counts(s: dict) -> dict:
    return {k: s["classes"][k]["hits_5s"] for k in s["classes"]}


def evaluate(arm: str, store: RecordingStore) -> tuple[dict, dict, dict, np.ndarray, dict]:
    """The arm's results; its timely hits and inferred false alerts per draw on the real recordings (hospital)."""
    draws = draws_of(arm)
    dev_device = None
    if arm == T.STRIX:
        rules, rule_report, dev = strix_rules(), "Strix 3.6's own rules", None
    elif arm in LINEAR:  # rules and development results from the heads fitted without the hold-out
        dev = development(f"{arm}_held")
        dev_device = draws_of(f"{arm}_held")[HOSPITAL_DRAW]
        rules, rule_report = zsa.choose_rules(dev, dev_device)
    else:
        dev = development(arm)
        rules, rule_report = zsa.choose_rules(dev, draws[HOSPITAL_DRAW])
    hosp_tests = {"cochlscene_val": load_part(arm, "hosp_val"), "cochlscene_test": load_part(arm, "test_bg")}
    test_mix = [(load_part(arm, "test_mix"), set(KEYS) - {"adult_cry"})]
    if arm != T.STRIX:  # Strix 3.6's INT8 features were never extracted for the CochlScene Test crying mixtures
        test_mix.append((load_part(arm, "test_cry"), {"adult_cry"}))
    home_cal, home_bg = load_part(arm, "home_cal"), load_part(arm, "home_bg")
    home_mix = [(load_part(arm, "home_mix"), set(KEYS) - {"adult_cry"}), (load_part(arm, "home_cry"), {"adult_cry"})]
    recs = real_recordings(arm, store)
    result = dict(rules={k: [r.k, r.n] for k, r in rules.items()}, rule_selection=rule_report)
    hits, false = {}, {}
    events = None
    for budget in BUDGETS:
        cals = [zsa.calibrate(d, rules, budget) for d in draws]
        device = cals[HOSPITAL_DRAW]
        reals = [zsa.real(recs, c, rules) for c in cals]
        events = reals[0]["hazards"]
        hits[budget] = np.stack([r["delays"] <= 5 for r in reals])
        false[budget] = np.stack([r["false"] for r in reals])
        hospital = dict(
            real=reals[HOSPITAL_DRAW]["summary"],
            real_recall_by_draw=[r["summary"]["all"]["recall_5s"] for r in reals],
            background={k: zsa.background(p, device, rules) for k, p in hosp_tests.items()},
            background_median_episodes_over_draws={
                k: float(np.median([zsa.background(p, c, rules)["episodes"] for c in cals]))
                for k, p in hosp_tests.items()},
            calibration_background=zsa.background(draws[HOSPITAL_DRAW], device, rules),
            test_mixtures=zsa.mixtures(test_mix, device, rules),
            development_mixtures=(zsa.mixtures(dev, zsa.calibrate(dev_device, rules, budget) if dev_device else device,
                                               rules) if dev else None),
            thresholds={k: device.thresholds[k] for k in KEYS})
        home_c = zsa.calibrate(home_cal, rules, budget)
        home = dict(real=zsa.real(recs, home_c, rules)["summary"], background=zsa.background(home_bg, home_c, rules),
                    calibration_background=zsa.background(home_cal, home_c, rules),
                    test_mixtures=zsa.mixtures(home_mix, home_c, rules),
                    thresholds={k: home_c.thresholds[k] for k in KEYS})
        result[f"budget_{budget}"] = dict(
            hospital=hospital, home=home,
            allowed_episodes_per_hazard=dict(
                hospital=round(zsa.budget_per_hour(draws[HOSPITAL_DRAW], budget) * stream_hours(draws[HOSPITAL_DRAW].hw)),
                home=round(zsa.budget_per_hour(home_cal, budget) * stream_hours(home_cal.hw))))
        print(arm, budget, "hospital real", hospital["real"]["all"], "classes",
              summary_counts(hospital["real"]), "FA/h", round(hospital["real"]["alerts"]["inferred_false_per_hour"], 1),
              "test episodes", hospital["background"]["cochlscene_test"]["episodes"], flush=True)
    return result, hits, false, events, rules


def seed_hits(arm: str, store: RecordingStore, rules: dict[str, KofN]) -> dict:
    """Per seed (rules of the ensemble, device-draw thresholds): timely hits on the real recordings, hospital."""
    out = {}
    for s in T.SEEDS:
        device = draws_of(arm, s)[HOSPITAL_DRAW]
        recs = real_recordings(arm, store, s)
        out[s] = {b: zsa.real(recs, zsa.calibrate(device, rules, b), rules)["delays"] <= 5 for b in BUDGETS}
    return out


def positions() -> dict:
    """Positive training windows of each hazard by their index in the 10 s mixture (0-8): the 10 s arms know the index
    from how many windows of history they see, so a skewed table lets them learn where events tend to be."""
    out = {}
    for name in ("train_mix", "dev_cry", "dev_baby"):
        hw = T.windows(name)
        y, m, _ = T.labels(name, hw)
        first = np.r_[0, np.flatnonzero(hw.row[1:] != hw.row[:-1]) + 1]
        index = np.arange(len(hw.row)) - np.repeat(first, np.diff(np.r_[first, len(hw.row)]))
        for j, k in enumerate(KEYS):
            sel = (y[:, j] == 1) & m[:, j]
            if sel.any():
                out[k] = (np.asarray(out.get(k, np.zeros(9, int))) + np.bincount(index[sel], minlength=9)[:9]).tolist()
    return out


def reset_context(arm: str, short: str, rules: dict[str, KofN], hits: dict, false: dict, store: RecordingStore,
                  event_groups, rec_groups, rec_hours) -> dict:
    """The 10 s arm on the real recordings with its history cut every 10 s (each window sees only the windows of its
    own 10 s block, as in training and calibration), against the 2 s arm as analysed."""
    with np.load(T.score_file(short, "real")) as a, np.load(T.score_file(short, "real_reset10")) as b:
        assert np.array_equal(a["logits"], b["logits"]), "a 2 s arm must not depend on the history"
    draws = draws_of(arm)
    recs = real_recordings(arm, store, name="real_reset10")
    out = {}
    for budget in BUDGETS:
        reals = [zsa.real(recs, zsa.calibrate(d, rules, budget), rules) for d in draws]
        h = np.stack([r["delays"] <= 5 for r in reals])
        f = np.stack([r["false"] for r in reals])
        hb, fb = hits[short][budget], false[short][budget]
        out[f"budget_{budget}"] = dict(
            real=reals[HOSPITAL_DRAW]["summary"]["all"], classes=summary_counts(reals[HOSPITAL_DRAW]["summary"]),
            inferred_false_per_hour=reals[HOSPITAL_DRAW]["summary"]["alerts"]["inferred_false_per_hour"],
            against_2s=dict(delta_points=float(100 * (h[HOSPITAL_DRAW].mean() - hb[HOSPITAL_DRAW].mean())),
                            ci95=zsa.bootstrap(h, hb, event_groups, np.ones(h.shape[1])),
                            real_inferred_fa_per_h_delta=float((f[HOSPITAL_DRAW].sum() - fb[HOSPITAL_DRAW].sum())
                                                               / rec_hours.sum()),
                            real_inferred_fa_per_h_delta_ci95=zsa.bootstrap(f, fb, rec_groups, rec_hours, scale=1)))
    return out


def contrast(a: str, b: str, hits, false, events, event_groups, rec_groups, rec_hours, results) -> dict:
    out = {}
    for budget in BUDGETS:
        ha, hb = hits[a][budget], hits[b][budget]
        fa, fb = false[a][budget], false[b][budget]
        ra, rb = (results[t][f"budget_{budget}"] for t in (a, b))
        per_class = {k: int(ha[HOSPITAL_DRAW, events == k].sum() - hb[HOSPITAL_DRAW, events == k].sum())
                     for k in KEYS}
        out[f"budget_{budget}"] = dict(
            delta_points=float(100 * (ha[HOSPITAL_DRAW].mean() - hb[HOSPITAL_DRAW].mean())),
            ci95=zsa.bootstrap(ha, hb, event_groups, np.ones(len(events))),
            hits=[int(ha[HOSPITAL_DRAW].sum()), int(hb[HOSPITAL_DRAW].sum())],
            adult_cry_delta_points=float(100 * (ha[HOSPITAL_DRAW, events == "adult_cry"].mean()
                                                - hb[HOSPITAL_DRAW, events == "adult_cry"].mean())),
            per_class_delta_hits=per_class,
            real_inferred_fa_per_h_delta=float((fa[HOSPITAL_DRAW].sum() - fb[HOSPITAL_DRAW].sum()) / rec_hours.sum()),
            real_inferred_fa_per_h_delta_ci95=zsa.bootstrap(fa, fb, rec_groups, rec_hours, scale=1),
            background_episodes={t: dict(cochlscene_val=r["hospital"]["background"]["cochlscene_val"]["episodes"],
                                         cochlscene_test=r["hospital"]["background"]["cochlscene_test"]["episodes"],
                                         sins_test=r["home"]["background"]["episodes"])
                                 for t, r in ((a, ra), (b, rb))})
    return out


def passes(c: dict) -> bool:
    return all(c[f"budget_{b}"]["delta_points"] >= BAR_POINTS and c[f"budget_{b}"]["ci95"][0] > 0 for b in BUDGETS)


def more_false_alarms(c: dict) -> bool:
    return any(c[f"budget_{b}"]["real_inferred_fa_per_h_delta_ci95"][0] > 0 for b in BUDGETS)


def below_bar(c: dict) -> bool:
    return all(c[f"budget_{b}"]["ci95"][1] < BAR_POINTS for b in BUDGETS)


def verdict(c: dict[str, dict], suffix: str = "") -> str:
    context, listeners = f"context{suffix}", (f"listener{suffix}", f"listener_10s{suffix}")
    if passes(c[context]):
        return ("inconclusive: the context gain comes with more false alarms on the real recordings"
                if more_false_alarms(c[context]) else "longer context wins: build the temporal student")
    won = [n for n in listeners if passes(c[n])]
    if won:
        return ("inconclusive: the listener gain comes with more false alarms on the real recordings"
                if all(more_false_alarms(c[n]) for n in won)
                else "a stronger listener wins without a clear context gain: a better representation is the direction")
    if all(below_bar(c[n]) for n in listeners):
        return "neither teacher wins: stop this direction and look at the training data"
    return "inconclusive"


def analyse() -> None:
    store = RecordingStore.named()
    out = dict(arms={a: (dict(backbone=T.ALL_ARMS[a][0], windows_seen=T.ALL_ARMS[a][1],
                              trained_on="sequences" if a in SEQ else "10 s mixtures") if a in T.ALL_ARMS
                         else "Strix's head recipe" if a in LINEAR else "Strix 3.6 frozen") for a in ARMS},
               budgets_per_day_per_hazard=list(BUDGETS), rule_candidates=[list(r) for r in zsa.RULES],
               contrasts={k: list(v) for k, v in CONTRASTS.items()}, diagnostics={k: list(v) for k, v in DIAGNOSTICS.items()},
               bar_points=BAR_POINTS, labels=zsa.labels_digest(store),
               extraction=json.loads((T.WORK / "extract_log.json").read_text()),
               training={a: {s: {k: v for k, v in r.items() if k != "history"} for s, r in log.items()}
                         for a, log in json.loads((T.WORK / "train_log.json").read_text()).items() if a in T.ALL_ARMS},
               training_data=json.loads((T.WORK / "train_log.json").read_text())["data"],
               strix_features=json.loads((T.WORK / "strix_log.json").read_text()), results={})
    hits, false, rules, events = {}, {}, {}, None
    for arm in ARMS:
        out["results"][arm], hits[arm], false[arm], ev, rules[arm] = evaluate(arm, store)
        assert events is None or (ev == events).all()
        events = ev
    recs = real_recordings(T.STRIX, store)
    event_groups = np.array([r.group for r in recs for _ in r.events])
    rec_groups = np.array([r.group for r in recs])
    rec_hours = np.array([r.seconds / 3600 for r in recs])
    args = (hits, false, events, event_groups, rec_groups, rec_hours, out["results"])
    out["results_by_contrast"] = {n: contrast(a, b, *args) for n, (a, b) in CONTRASTS.items()}
    out["diagnostics_by_contrast"] = {n: contrast(a, b, *args) for n, (a, b) in DIAGNOSTICS.items()}
    recipe = {n: contrast(a, b, *args) for n, (a, b) in STRIX_RECIPE.items()}
    out["strix_recipe"] = dict(contrasts={k: list(v) for k, v in STRIX_RECIPE.items()}, results_by_contrast=recipe,
                               passes_bar={n: passes(c) for n, c in recipe.items()},
                               training=json.loads((T.WORK / "linear_log.json").read_text()))
    seq = {n: contrast(a, b, *args) for n, (a, b) in SEQUENCE_RETRY.items()}
    out["sequence_retry"] = dict(
        contrasts={k: list(v) for k, v in SEQUENCE_RETRY.items()}, results_by_contrast=seq,
        diagnostics_by_contrast={n: contrast(a, b, *args) for n, (a, b) in SEQUENCE_DIAGNOSTICS.items()},
        passes_bar={n: passes(c) for n, c in seq.items()}, verdict=verdict(seq, "_seq"),
        training_data=json.loads((T.WORK / "train_log.json").read_text())["data_sequences"],
        rendering=json.loads((T.WORK / "sequence_log.json").read_text()))
    seeds = {a: seed_hits(a, store, rules[a]) for a in ("dymn20_2s", "dymn20_10s", "dymn20_2s_seq", "dymn20_10s_seq")}
    out["context_by_seed"] = {f"{tag}budget_{b}": {str(s): float(100 * (seeds[f"dymn20_10s{sfx}"][s][b].mean()
                                                                         - seeds[f"dymn20_2s{sfx}"][s][b].mean()))
                                                   for s in T.SEEDS}
                              for sfx, tag in (("", ""), ("_seq", "sequences_")) for b in BUDGETS}
    out["verdict"] = verdict(out["results_by_contrast"])
    out["position_check"] = dict(
        positive_training_windows_by_index=positions(),
        reset_every_10s={a: reset_context(a, s, rules[a], hits, false, store, event_groups, rec_groups, rec_hours)
                         for a, s in (("dymn20_10s", "dymn20_2s"), ("mn04_10s", "mn04_2s"))})
    out["source_videos"] = int(len(np.unique(rec_groups)))
    out["strix_3_6_as_shipped"] = zsa.strix_reference(store)
    T.save_json(T.HERE / "results.json", zsa.finite(out))
    print(json.dumps(zsa.finite({k: out[k] for k in ("results_by_contrast", "context_by_seed", "verdict")}), indent=1),
          flush=True)
    print(json.dumps(zsa.finite({k: v for k, v in out["sequence_retry"].items() if k != "rendering"}), indent=1),
          flush=True)
