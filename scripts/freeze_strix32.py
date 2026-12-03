"""Freeze Strix 3.2 (PC only; user decision 2026-12-03): Strix 3.1 with explosion and fireworks merged into one class
"explosion" (8 classes).

The merged class has one score, one threshold and one share of the false-alarm budget (0.0625 / h, primary and
fallback each), like every other class. Its score is the calibrated OR chosen in
research/benchmark_results/labelled_hazards/explosion_merge (candidate "cor"):
    z = max(z_e - c_e, z_f - c_f)
  z_e = max AudioSet logit of Explosion (426, 436), z_f = max AudioSet logit of Fireworks / Firecracker (432, 433),
  c_e, c_f = the logits of the thresholds the two old classes get on the same site's 24 h calibration background
  (rule 1 of 1, same budget). Both offsets and the threshold of z come from background only, at every site.
Rule 1 of 1 + the Strix 3.1 fallback (3 windows, equal weights, log-odds). The other 7 classes are Strix 3.1 unchanged
(heads, rules, thresholds, relabelling rules). Events labelled fireworks count as explosion.

Evaluated as Strix 3.1 (scripts/fallback_length_experiment.py data and protocol), plus delay limits (as
scripts/recall_delay_limits.py):
  quiet hospital   SINS: thresholds from the first 24 h; recall on the SINS test mixtures and the adult crying test
                   clips (loud / mid / 0 dB); false alarms of the 8 classes on the SINS test background
  crowded hospital CochlScene: held-out mixtures (heads refitted without the hold-out), thresholds of the 5
                   calibration-user draws (mean); false alarms on Val hospital-like (final heads, median of the draws).
                   CochlScene Test is not used.
Writes src/rsed/metadata/hazard_models/strix32_int8_site24h.json and
research/benchmark_results/labelled_hazards/strix32/{results.json, README.md}.

    PYTHONPATH=src .venv/bin/python scripts/freeze_strix32.py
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
import fallback_length_experiment as FL  # noqa: E402
import gen3_heads as G  # noqa: E402

MODELS = ROOT / "src/rsed/metadata/hazard_models"
OUT = ROOT / "research/benchmark_results/labelled_hazards/strix32"
HAZ8 = ["explosion", "glass_break", "scream", "alarm", "baby_cry", "siren", "dog_bark", "adult_cry"]
OTHERS = HAZ8[1:]
RULES = {k: FL.RULES[k] for k in OTHERS} | {"explosion": [1, 1]}
COL = {k: G.ALL9.index(k) for k in OTHERS} | {"explosion": len(G.ALL9)}  # the merged score is appended
IE, IF = G.ALL9.index("explosion"), G.ALL9.index("fireworks")
LEVELS = {"loud": FL.LOUD, "mid": FL.MID, "zero": FL.ZERO}
LIMITS = {"5s": 5.0, "10s": 10.0, "any": math.inf}
MAP = {"fireworks": "explosion"}


def logit(p: float) -> float:
    return math.log(p / (1 - p))


def merged(hw, off):
    z = hw.logits
    return replace(hw, logits=np.column_stack([z, np.maximum(z[:, IE] - off[0], z[:, IF] - off[1])]).astype(np.float32))


def system(cal):
    """Thresholds of the 8 classes and the offsets of the merged score, from one calibration background."""
    thr = {k: G.calibrate(cal, COL[k], RULES[k]) for k in OTHERS}
    off = [logit(G.calibrate(cal, i, [1, 1])[0]) for i in (IE, IF)]
    thr["explosion"] = G.calibrate(merged(cal, off), COL["explosion"], [1, 1])
    return thr, off


def delays(hw, thr) -> dict:
    """Per hazard: per-row delay of its detection (NaN = none), on an hw that already holds the merged column."""
    out = {}
    for k in HAZ8:
        d, dl = FL.detected_delay(hw, COL[k], RULES[k], *thr[k])
        out[k] = np.where(d, dl, np.nan)
    return out


def false_alarms(hw, thr) -> int:
    from rsed.context.alerts import episode_starts
    f = np.logical_or.reduce([G.decide(hw.probs([COL[k]]), hw.row, RULES[k], *thr[k]) for k in HAZ8])
    return int(episode_starts(f, hw.row).sum())


def collect(groups, thr) -> list[dict]:
    """groups: [(hw with merged column, own hazard per row or None to skip, level per row)] -> one record per event."""
    recs = []
    for hw, own, lev in groups:
        per = delays(hw, thr)
        anyd = np.fmin.reduce([per[k] for k in HAZ8])
        for i in np.flatnonzero(own != ""):
            recs.append({"hazard": own[i], "level": int(lev[i]), "aware": float(per[own[i]][i]), "any": float(anyd[i])})
    return recs


def summarise(recs: list[dict]) -> dict:
    lv = lambda r, b: r["level"] in b  # noqa: E731
    out = {"per_hazard_loud_mid_0db": {}, "events_loud_mid_0db": {}}
    for k in HAZ8:
        rs = [r for r in recs if r["hazard"] == k]
        out["per_hazard_loud_mid_0db"][k] = [float(np.mean([not math.isnan(r["aware"]) for r in rs if lv(r, b)])) if any(lv(r, b) for r in rs) else None
                                             for b in LEVELS.values()]
        out["events_loud_mid_0db"][k] = [sum(lv(r, b) for r in rs) for b in LEVELS.values()]
    for name, ks in (("pooled8", HAZ8), ("pooled7_without_adult_cry", OTHERS[:-1] + ["explosion"])):
        out[name] = {}
        for c in ("aware", "any"):
            out[name][c] = {}
            for ln, b in LEVELS.items():
                rs = [r for r in recs if r["hazard"] in ks and lv(r, b)]
                out[name][c][ln] = {lim: float(np.mean([r[c] <= x for r in rs])) for lim, x in LIMITS.items()}
                got = [r[c] for r in rs if not math.isnan(r[c])]
                out[name][c][ln]["median_delay_s"] = float(np.median(got)) if got else None
                out[name][c][ln]["max_delay_s"] = float(np.max(got)) if got else None
                out[name][c][ln]["events"] = len(rs)
    return out


def mean_dicts(ds):
    if isinstance(ds[0], dict):
        return {k: mean_dicts([d[k] for d in ds]) for k in ds[0]}
    if isinstance(ds[0], list):
        return [mean_dicts([d[i] for d in ds]) for i in range(len(ds[0]))]
    if ds[0] is None or isinstance(ds[0], int):
        return ds[0]
    return float(np.mean(ds))


def evaluate(D) -> dict:
    from rsed.hazard_eval import stream_hours
    res = {}
    # quiet hospital: SINS
    thr, off = system(D["home_cal"])
    mix, cry = merged(D["home_mix"], off), merged(D["home_cry"], off)
    own = np.array([MAP.get(r.hazard, r.hazard) if MAP.get(r.hazard, r.hazard) in HAZ8 else "" for r in mix.rows])  # other kinds (gunshot, …) are not classes
    home = summarise(collect([(mix, own, np.array([r.ebr for r in mix.rows])),
                              (cry, np.full(len(cry.rows), "adult_cry"), np.array([r.ebr for r in cry.rows]))], thr))
    fa = false_alarms(merged(D["home_bg"], off), thr)
    hours = float(stream_hours(D["home_bg"]).sum())
    res["home_sins_test"] = {**home, "false_alarms_8": fa, "hours": hours, "false_alarms_8_per_hour": fa / hours,
                             "thresholds": thr, "explosion_offsets": off}
    # crowded hospital: held-out mixtures (5 draws) and Val false alarms (final heads)
    parts = {}
    for k, (w, o, lev) in D["held_groups"].items():  # explosion and fireworks share one part
        key = id(w)
        if key not in parts:
            parts[key] = [w, np.full(len(w.rows), "", dtype=object), lev]
        parts[key][1][o] = MAP.get(k, k)
    draws = []
    for c in D["cal_held"]:
        t, o = system(c)
        draws.append(summarise(collect([(merged(w, o), own.astype(str), lev) for w, own, lev in parts.values()], t)))
    hosp = mean_dicts(draws)
    finals = [system(c) for c in D["cal_final"]]
    vf = [false_alarms(merged(D["val"], o), t) for t, o in finals]
    hours = float(stream_hours(D["val"]).sum())
    res["hospital_like"] = {**hosp, "note": "held-out recall: mean over the 5 calibration-user draws",
                            "cochlscene_val_false_alarms_8": float(np.median(vf)), "false_alarm_draws": vf,
                            "val_hours": hours, "cochlscene_val_false_alarms_8_per_hour": float(np.median(vf)) / hours,
                            "thresholds_draws": [t for t, _ in finals], "explosion_offsets_draws": [o for _, o in finals]}
    return res


def write_readme(r: dict) -> None:
    h, c = r["home_sins_test"], r["hospital_like"]
    p = lambda x: "-" if x is None else f"{x:.1%}"  # noqa: E731
    lines = ["# Strix 3.2: explosion and fireworks merged (8 classes)", "",
             "Produced by `scripts/freeze_strix32.py` (2026-12-03). Strix 3.1 with the two classes merged into one class "
             "\"explosion\" scored by the calibrated OR chosen in `../explosion_merge` (one score, one threshold, one budget "
             "share). The other 7 classes are unchanged. Events labelled fireworks count as explosion. CochlScene Test is not used.", "",
             "| | Quiet hospital (SINS test) | Crowded hospital (CochlScene held-out / Val) |", "|---|---|---|",
             f"| 8 classes, loud / mid / 0 dB | {' / '.join(p(h['pooled8']['aware'][l]['any']) for l in LEVELS)} | "
             f"{' / '.join(p(c['pooled8']['aware'][l]['any']) for l in LEVELS)} |",
             f"| False alarms (8 classes) | {h['false_alarms_8']} in {h['hours']:.1f} h ({h['false_alarms_8_per_hour']:.2f} / h) | "
             f"{c['cochlscene_val_false_alarms_8']:.0f} in {c['val_hours']:.1f} h ({c['cochlscene_val_false_alarms_8_per_hour']:.2f} / h; draws {c['false_alarm_draws']}) |",
             "", "Recall at the loud level with a delay limit (pooled over the 8 classes):", "",
             "| | class-aware @5s / @10s / @any (median, max delay) | class-agnostic @5s / @10s / @any (median, max delay) |", "|---|---|---|"]
    for name, x in (("Quiet (SINS)", h), ("Crowded (CochlScene)", c)):
        cell = lambda q: f"{p(q['5s'])} / {p(q['10s'])} / {p(q['any'])} ({q['median_delay_s']:.1f} s, {q['max_delay_s']:.1f} s)"  # noqa: E731
        lines.append(f"| {name} | {cell(x['pooled8']['aware']['loud'])} | {cell(x['pooled8']['any']['loud'])} |")
    lines += ["", "Per class, loud / mid / 0 dB (no delay limit):", "", "| Class | Quiet | Crowded |", "|---|---|---|"]
    for k in HAZ8:
        lines.append(f"| {k} | {' / '.join(p(v) for v in h['per_hazard_loud_mid_0db'][k])} | {' / '.join(p(v) for v in c['per_hazard_loud_mid_0db'][k])} |")
    (OUT / "README.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(7000)
    D, _ = FL.load_data()
    FL.use((3, "equal", "logit"))
    res = evaluate(D)
    s31 = json.loads((MODELS / "strix31_int8_site24h.json").read_text())
    m31 = s31["models"]["Strix 3.1"]
    th, hd = res["home_sins_test"]["thresholds"], res["hospital_like"]["thresholds_draws"][A.HOSPITAL_DRAW]
    for k in OTHERS:  # the 7 unchanged classes get exactly the Strix 3.1 thresholds
        assert abs(th[k][0] - m31["hazards"][k]["primary_threshold"]) < 1e-6 and abs(th[k][1] - m31["hazards"][k]["fallback_threshold"]) < 1e-4, k
        assert abs(hd[k][0] - m31["hospital_like_draw2_thresholds"][k][0]) < 1e-6, k
    ex = {"source": "calibrated_or", "column": ["direct:426", "direct:436", "direct:432", "direct:433"],
          "parts": {"explosion": ["direct:426", "direct:436"], "fireworks": ["direct:432", "direct:433"]},
          "score": "max(z_explosion - offsets[0], z_fireworks - offsets[1]); z_* = max of the part's AudioSet logits; the "
                   "offsets are the logits of the 1-of-1 thresholds of the two parts on the site's 24 h background (same budget)",
          "offsets": res["home_sins_test"]["explosion_offsets"], "rule": [1, 1],
          "primary_threshold": th["explosion"][0], "fallback_threshold": th["explosion"][1]}
    hazards = {"explosion": ex, **{k: {**m31["hazards"][k]} for k in OTHERS}}
    model = {**{k: v for k, v in m31.items() if k not in ("codename", "results", "hazards", "hospital_like_draw2_thresholds", "provenance")},
             "codename": "Strix 3.2", "frozen": "2026-12-03", "deployed": "PC only (not on the ESP32 yet)",
             "hazards": hazards,
             "hospital_like_draw2_thresholds": {k: list(hd[k]) for k in HAZ8},
             "hospital_like_draw2_offsets": {"explosion": res["hospital_like"]["explosion_offsets_draws"][A.HOSPITAL_DRAW]},
             "results": {"note": "scripts/freeze_strix32.py: Strix 3.1 data and protocol; fireworks events count as explosion",
                         "strix32": {k: {kk: vv for kk, vv in v.items() if kk not in ("thresholds", "thresholds_draws")}
                                     for k, v in res.items()}},
             "provenance": ["scripts/freeze_strix32.py", "scripts/explosion_merge_experiment.py", "scripts/freeze_strix31.py",
                            *m31["provenance"][1:]]}
    doc = {**{k: v for k, v in s31.items() if k != "models"},
           "name": "Strix 3.2: Strix 3.1 with explosion and fireworks merged into one class (calibrated OR)",
           "frozen": "2026-12-03", "budget": "0.5 false alarms per hour per branch: 0.0625 / h for each of the 8 classes",
           "models": {"Strix 3.2": model}}
    (MODELS / "strix32_int8_site24h.json").write_text(json.dumps(doc, indent=1) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    write_readme(res)
    print((OUT / "README.md").read_text())


if __name__ == "__main__":
    main()
