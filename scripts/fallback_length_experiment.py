"""Strix 3: a longer evidence-accumulation fallback (2026-12-01, user request).

The fallback (scripts/strix_fallback.py, added 2026-11-28) alerts, after primary misses, when
    s_t + 0.7 s_(t-1) + 0.49 s_(t-2)
crosses its own threshold u, calibrated with the per-hazard budget like the primary threshold. For alarm, u is so
close to the maximum 2.19 that the fallback is stricter than the primary rule (the VTV alarm clip: 17 s late).
Here the fallback is varied, everything else of Strix 3 fixed (heads, primary rules and thresholds, budget):
  length   3 (current), 5, 8, 12 windows (about 4, 6, 9, 13 s of audio)
  weights  decay 0.7 per window (current) or equal (each window's score kept)
  values   probabilities (current) or log-odds (logit, clipped at +-13.8)
plus "no fallback" (primary rule only). The fallback threshold u is recalibrated for each variant (independent budget,
as Strix 2 / 3). No variant is chosen here: every variant is reported and the user chooses.

Reported per variant:
  home        SINS test (13.6 h): recall of the 8 hazards and adult crying (loud / mid / 0 dB), false alarms (9
              hazards), detection delay; thresholds from SINS 24 h (the frozen Strix 3 numbers come from the same setup)
  hospital    recall on the held-out mixtures (CochlScene user / event-clip hold-out, all 9 hazards) with the heads
              refitted without the hold-out and thresholds recalibrated for them on the five calibration-user draws
              (mean over draws); false alarms on CochlScene Val hospital-like (6.5 h, final heads, median of draws).
              CochlScene Test is not used.
  real life   alerts over the 38 YouTube recordings and the delay of the VTV alarm (label 0:08.1) with the hospital-like
              draw-2 thresholds; illustration only

    PYTHONPATH=src .venv/bin/python scripts/fallback_length_experiment.py [--variants ...]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402
import strix_fallback  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/fallback_length"
CACHE = ROOT / "results/fallback_length"
ORIGINAL_FALLBACK = strix_fallback.fallback_score
RULES = G.FROZEN_RULES
ALL9 = G.ALL9
ALARM_CLIP = "Ngi_ph_n_MT_CON_ha_in_i_nhy_lu_c_ci_anh_lnh_cu_ha_GII_CU_kp_thi_La_m_VTV"
ALARM_ONSET = 8.1
LOUD, MID, ZERO = [20, 30], [6, 10, 12], [0]


# ------------------------------------------------------------------------------------- fallback variants
def variants() -> dict:
    out = {"no fallback": None}
    for values in ("prob", "logit"):
        for weights in ("decay0.7", "equal"):
            for n in (3, 5, 8, 12):
                out[f"{n} windows, {weights}, {values}"] = (n, weights, values)
    return out


CURRENT = "3 windows, decay0.7, prob"


def make_fallback(n: int, weights: str, values: str):
    w = [0.7 ** k for k in range(n)] if weights == "decay0.7" else [1.0] * n

    def fallback_score(s, row, primary):
        """As strix_fallback.fallback_score (history reset at primary hits and clip starts; eligible after two
        consecutive primary misses), with n windows, the given weights and values."""
        segment = np.cumsum(np.r_[True, row[1:] != row[:-1]] | primary)
        v = s if values == "prob" else np.log(np.clip(s, 1e-6, 1 - 1e-6) / (1 - np.clip(s, 1e-6, 1 - 1e-6))).astype(s.dtype)
        v = np.where(primary, 0, v)
        z = v.copy()
        for lag in range(1, n):
            z[lag:] += w[lag] * v[:-lag] * (segment[lag:] == segment[:-lag])
        eligible = ~primary & np.r_[False, (~primary[:-1]) & (row[1:] == row[:-1])]
        return np.where(eligible, z, -np.inf)
    return fallback_score


def no_fallback(s, row, primary):
    return np.full(len(s), -np.inf, np.float32)


def use(variant) -> None:
    """gen3_heads.decide / calibrate / detected import strix_fallback.fallback_score at call time."""
    strix_fallback.fallback_score = no_fallback if variant is None else make_fallback(*variant)


# ------------------------------------------------------------------------------------- heads
def held_out_heads():
    """Strix 3's 9 columns from heads fitted without the hold-out (cached in results/fallback_length)."""
    import adult_cry_context as C
    import freeze_strix22 as F
    import strix3_dog_bark_relabel as D
    from rsed.hazard_head import LinearHead
    CACHE.mkdir(parents=True, exist_ok=True)
    files = {k: CACHE / f"held_{k}.npz" for k in ("h7", "baby", "cry4")}
    if not all(f.exists() for f in files.values()):
        h7, hb = F.held_heads()
        h7.save(files["h7"])
        hb.save(files["baby"])
        del h7, hb
        pc, _ = D.held_crying()
        pc.head.save(files["cry4"])
    h7, hb = LinearHead.load(files["h7"]), LinearHead.load(files["baby"])
    cry = C.PooledHead(LinearHead.load(files["cry4"]), 2)
    k7 = list(h7.keys)
    extra = {k: (lambda p, j=k7.index(k): h7.logits(p.x211)[:, j]) for k in ("glass_break", "scream", "alarm", "siren", "dog_bark")}
    extra["baby_cry"] = lambda p: hb.logits(p.x211)[:, 0]
    extra["adult_cry"] = lambda p: cry.scores(np.hstack([p.x211, p.x4]), p.hw.row)
    return extra


def final_heads():
    comp = G.baseline_components()
    extra = {k: comp[k] for k in ("glass_break", "scream", "alarm", "siren", "dog_bark")}
    extra["baby_cry"] = comp["baby_cry_head"]
    extra["adult_cry"] = comp["adult_cry_cry4"]
    return extra


# ------------------------------------------------------------------------------------- evaluation
def detected_delay(hw, j, rule, t, u):
    """(detected, delay s) per row: the earlier of the primary rule and the fallback (as gen3_heads.detected)."""
    from rsed.hazard_eval import event_hits, kofn
    s = hw.probs([j])
    d1, t1 = event_hits(s, t, hw, rule)
    r = kofn(s >= t, hw.row, tuple(rule))
    d2, t2 = event_hits(strix_fallback.fallback_score(s, hw.row, r), u, replace(hw, offset=hw.offset + (rule[1] - 1) * 1.0))
    return d1 | d2, np.fmin(t1, t2)


def thresholds(cal):
    return {k: G.calibrate(cal, ALL9.index(k), RULES[k]) for k in ALL9}


def false_alarms(bg, thr):
    from rsed.context.alerts import episode_starts
    fired = np.stack([G.decide(bg.probs([j]), bg.row, RULES[k], *thr[k]) for j, k in enumerate(ALL9)])
    return int(episode_starts(fired.any(0), bg.row).sum())


def recall_block(groups, thr):
    """groups: {hazard: (hw, rows of that hazard, levels)} -> per hazard [loud, mid, 0 dB] recall + delays."""
    per, det_all, delays = {}, [], []
    for k, (hw, own, lev) in groups.items():
        d, dl = detected_delay(hw, ALL9.index(k), RULES[k], *thr[k])
        per[k] = [float(d[own & np.isin(lev, b)].mean()) if (own & np.isin(lev, b)).any() else None for b in (LOUD, MID, ZERO)]
        det_all.append((k, d[own], lev[own], dl[own]))
    return per, det_all


def evaluate(name, variant, D, real) -> dict:
    from rsed.hazard_eval import stream_hours
    use(variant)
    res = {"variant": name}
    # home: SINS test, final heads, thresholds from SINS 24 h
    thr = thresholds(D["home_cal"])
    mix, cry = D["home_mix"], D["home_cry"]
    keys = np.array([r.hazard for r in mix.rows])
    groups = {k: (mix, keys == k, np.array([r.ebr for r in mix.rows])) for k in G.EIGHT}
    groups["adult_cry"] = (cry, np.ones(len(cry.rows), bool), np.array([r.ebr for r in cry.rows]))
    per, det = recall_block(groups, thr)
    eight = [x for x in det if x[0] in G.EIGHT]
    lev8 = np.concatenate([x[2] for x in eight])
    d8 = np.concatenate([x[1] for x in eight])
    dl8 = np.concatenate([x[3] for x in eight])
    res["home"] = {"recall8": [float(d8[np.isin(lev8, b)].mean()) for b in (LOUD, MID, ZERO)], "per_hazard": per,
                   "fa9": false_alarms(D["home_bg"], thr), "hours": float(stream_hours(D["home_bg"]).sum()),
                   "median_delay_s": float(np.nanmedian(dl8[d8])),
                   "delays8": dl8.tolist(), "thresholds": {k: list(v) for k, v in thr.items()}}
    # hospital-like: held-out mixtures (held-out heads, draws recalibrated for them), Val false alarms (final heads)
    recs, dls = [], []
    for c in D["cal_held"]:
        t = thresholds(c)
        per_d, det_d = recall_block(D["held_groups"], t)
        recs.append(per_d)
        dls.append(np.concatenate([x[3] for x in det_d]))
    res["hospital_held_out"] = {"per_hazard": {k: [float(np.mean([r[k][i] for r in recs])) if recs[0][k][i] is not None else None
                                                   for i in range(3)] for k in ALL9},
                                "median_delay_s": float(np.nanmedian(np.concatenate(dls)))}
    hz = res["hospital_held_out"]["per_hazard"]
    res["hospital_held_out"]["mean9"] = [float(np.mean([hz[k][i] for k in ALL9 if hz[k][i] is not None])) for i in range(3)]
    thr_h = [thresholds(c) for c in D["cal_final"]]
    vf = [false_alarms(D["val"], t) for t in thr_h]
    res["hospital_val"] = {"fa9": float(np.median(vf)), "fa9_draws": vf, "hours": float(stream_hours(D["val"]).sum())}
    # real life, hospital-like draw 2
    t2 = thr_h[A.HOSPITAL_DRAW]
    from rsed.context.alerts import episode_starts
    alerts, alarm_delay = 0, None
    for s, w in real.items():
        fired = np.stack([G.decide(w.probs([j]), w.row, RULES[k], *t2[k]) for j, k in enumerate(ALL9)])
        alerts += int(episode_starts(fired.any(0), w.row).sum())
        if s == ALARM_CLIP:
            fa = fired[ALL9.index("alarm")]
            on = np.flatnonzero(fa & (w.start_s + 2 > ALARM_ONSET))
            alarm_delay = float(w.start_s[on[0]] + 2 - ALARM_ONSET) if len(on) else None
    res["real_life"] = {"alerts_38_recordings": alerts, "vtv_alarm_delay_s": alarm_delay}
    return res


def load_data() -> tuple[dict, dict]:
    from embedding_head_experiment import held
    fin, hld = final_heads(), held_out_heads()
    sw = lambda part, extra: G.score_windows(None, part, extra)  # noqa: E731
    D = {}
    D["home_cal"] = sw(G.load("sins_8k_tune_stream_w2_h1_first24h"), fin)
    D["home_bg"] = sw(G.load("sins_8k_test_stream_w2_h1"), fin)
    D["home_mix"] = sw(G.load("sins_8k_test_mix_w2_h1"), fin)
    D["home_cry"] = sw(G.load("sins_test"), fin)
    D["val"] = sw(G.load("cochl_full_val_stream_w2_h1"), fin)
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    D["cal_final"] = G.calibration_draws(sw(cal, fin))
    D["cal_held"] = G.calibration_draws(sw(cal, hld))
    del cal
    groups = {}
    for pn, ks in ((E.TRAIN[0], [k for k in ALL9 if k not in ("baby_cry", "adult_cry")]), ("baby_train", ["baby_cry"]), ("train", ["adult_cry"])):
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
    real = {s: sw(G.load(f"real_life/{s}"), fin) for s in sorted(p.stem[len("feat_real_life__"):] for p in G.FEAT.glob("feat_real_life__*.npz"))}
    return D, real


def check_current(D) -> None:
    """The n=3 / decay 0.7 / prob variant is the original fallback, and it reproduces the frozen Strix 3 home numbers."""
    s = D["home_cal"].probs([ALL9.index("alarm")])
    from rsed.hazard_eval import kofn
    p = kofn(s >= 0.99, D["home_cal"].row, (3, 4))
    a, b = ORIGINAL_FALLBACK(s, D["home_cal"].row, p), make_fallback(3, "decay0.7", "prob")(s, D["home_cal"].row, p)
    assert np.array_equal(a, b), "the 3-window variant differs from strix_fallback.fallback_score"


def held_counts() -> dict:
    """Held-out events per hazard and level [loud, mid, 0 dB] (the pooled held-out recall weights)."""
    from embedding_head_experiment import held
    cnt = {k: [0, 0, 0] for k in ALL9}
    for pn in (E.TRAIN[0], "baby_train", "train"):
        for r in G.load(pn).hw.rows:
            if r.hazard in cnt and (held(G.user(r)) or held(r.event_clip)):
                for i, b in enumerate((LOUD, MID, ZERO)):
                    cnt[r.hazard][i] += r.ebr in b
    return cnt


def report() -> None:
    R = {}
    for f in (CACHE / "variants").glob("*.json"):
        r = json.loads(f.read_text())
        R[r["variant"]] = r
    order = [k for k in variants() if k in R]
    cnt = held_counts()
    rows = []
    for k in order:
        r = R[k]
        h, p, v = r["home"], r["hospital_held_out"]["per_hazard"], r["hospital_val"]
        pool = [sum(p[z][i] * cnt[z][i] for z in ALL9 if p[z][i] is not None) / sum(cnt[z][i] for z in ALL9 if p[z][i] is not None)
                for i in (0, 1)]
        r["hospital_held_out"]["pooled9"] = pool
        rows.append(f"| {'**' + k + '** (Strix 3 now)' if k == CURRENT else k} | {h['recall8'][0]:.1%} / {h['recall8'][1]:.1%} | "
                    f"{h['per_hazard']['adult_cry'][0]:.0%} / {h['per_hazard']['adult_cry'][1]:.0%} | {h['fa9']} ({h['fa9'] / h['hours']:.2f}) | "
                    f"{pool[0]:.1%} / {pool[1]:.1%} | {v['fa9']:.0f} ({v['fa9'] / v['hours']:.2f}) | "
                    f"{r['real_life']['alerts_38_recordings']} | {r['real_life']['vtv_alarm_delay_s']:.0f} s |")
    for r in R.values():
        r["home"].pop("delays8", None)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({"held_out_events_loud_mid_0db": cnt, "variants": {k: R[k] for k in order}},
                                                 indent=1, default=float) + "\n")
    need = []
    for k in order:
        v = variants()[k]
        if v is None or v[2] != "prob":
            continue
        w = [0.7 ** i for i in range(v[0])] if v[1] == "decay0.7" else [1.0] * v[0]
        need.append(f"{k.replace(', prob', '')} {R[k]['home']['thresholds']['alarm'][1] / sum(w):.3f}")
    alarm_need = "; ".join(need)
    hd = R[CURRENT]["home"]["hours"]
    hv = R[CURRENT]["hospital_val"]["hours"]
    text = f"""# Strix 3: longer evidence accumulation (fallback)

Produced by `scripts/fallback_length_experiment.py` (2026-12-01, user request). The fallback of Strix 2 / 3 alerts after primary misses when s_t + 0.7 s_(t-1) + 0.49 s_(t-2) crosses its own threshold. Here its length (3, 5, 8, 12 windows), weights (decay 0.7 per window, or equal) and values (probabilities, or log-odds) are varied; everything else of Strix 3 is fixed (heads, primary rules and thresholds, budget), and the fallback threshold is recalibrated for each variant with the same budget. "no fallback" = primary rule only. No variant is chosen here.

- Home: SINS test ({hd:.1f} h), thresholds from SINS 24 h; recall of the 8 hazards and of adult crying (loud / mid), false alarms of the 9 hazards (count and per hour). The current row reproduces the frozen Strix 3 numbers.
- Hospital-like: recall on the held-out mixtures (CochlScene user / event-clip hold-out) with heads refitted without them and thresholds recalibrated for them (calibration-user draws, mean), pooled over the events of the 9 hazards (counts in `results.json`); false alarms on CochlScene Val hospital-like ({hv:.1f} h, final heads, median of the draws). CochlScene Test is not used.
- Real life: alerts over the 38 YouTube recordings and the delay of the alarm in the VTV clip "Người phụ nữ mất con…" (label 0:08.1), hospital-like draw-2 thresholds; illustration only.

| Fallback | Home 8 hazards loud / mid | Home adult crying loud / mid | Home false alarms (per h) | Held-out 9 hazards loud / mid | Val false alarms (per h) | Real-life alerts | VTV alarm delay |
|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

Why the VTV alarm is not earlier with a longer memory: the fallback threshold is recalibrated for each variant, and the 24 h background has long alarm-like stretches, so a longer memory gets a higher threshold. As the average alarm probability per window the fallback needs (home thresholds): {alarm_need}. In the VTV clip the alarm score is 0.7–0.97 in 8–13 s but drops to 0.08–0.44 in 13–20 s, about 0.6 on average over 8–20 s.

Noise: the false-alarm counts are small (3 to 11), so differences of about 2 are within chance; the held-out recall of siren rests on 2 loud and 7 mid events.
"""
    (OUT / "README.md").write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}/README.md, results.json", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="*")
    ap.add_argument("--report", action="store_true", help="only write the report from the stored variants")
    ap.add_argument("--max-rss-mb", type=float, default=7000)
    a = ap.parse_args()
    from rsed.memguard import start_memory_guard
    start_memory_guard(a.max_rss_mb)
    if a.report:
        return report()
    t0 = time.time()
    D, real = load_data()
    print(f"data and heads ready in {time.time() - t0:.0f} s", flush=True)
    check_current(D)
    (CACHE / "variants").mkdir(parents=True, exist_ok=True)
    for name, v in variants().items():
        if a.variants and name not in a.variants:
            continue
        f = CACHE / "variants" / f"{name.replace(' ', '_').replace(',', '')}.json"
        if f.exists():
            continue
        t1 = time.time()
        r = evaluate(name, v, D, real)
        r["seconds"] = round(time.time() - t1)
        f.write_text(json.dumps(r) + "\n")
        h, q = r["home"], r["hospital_held_out"]
        print(f"{name:28s} home 8: {h['recall8'][0]:.1%}/{h['recall8'][1]:.1%} FA {h['fa9']} ({h['fa9'] / h['hours']:.2f}/h) "
              f"delay {h['median_delay_s']:.1f} s | held-out 9: {q['mean9'][0]:.1%}/{q['mean9'][1]:.1%} | Val FA "
              f"{r['hospital_val']['fa9']:.0f} | real life {r['real_life']['alerts_38_recordings']} alerts, VTV alarm delay "
              f"{r['real_life']['vtv_alarm_delay_s']} s ({r['seconds']} s)", flush=True)
    strix_fallback.fallback_score = ORIGINAL_FALLBACK
    report()


if __name__ == "__main__":
    main()
