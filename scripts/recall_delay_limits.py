"""Strix 3.1 recall on the datasets at a delay limit of 5 s, 10 s and none (user request 2026-12-02), to compare with the
real-life recall@5s / @10s (scripts/real_life_event_eval.py).

Same data, heads and thresholds as the frozen Strix 3.1 numbers (scripts/fallback_length_experiment.py, variant
"3 windows, equal, logit"):
  quiet hospital   SINS test mixtures (8 hazards; adult crying separately), thresholds from SINS 24 h
  crowded hospital held-out CochlScene mixtures (9 hazards, user / event-clip hold-out, heads refitted without it),
                   thresholds of the 5 calibration-user draws, pooled over events and averaged over draws
Matching (rsed.hazard_eval.event_hits, as the frozen numbers): an alert episode that starts in a window overlapping
the event, up to n-1 s after its end (k-of-n confirmation; the fallback the same); delay = end of that window minus
the event onset. "@any" = this rule without a limit (the frozen numbers); @5s / @10s add delay <= 5 / 10 s.
  class-aware     the event's own hazard (no alarm/siren or scream/adult-crying swap, unlike the real-life metric)
  class-agnostic  any of the 9 hazards
Levels: loud (+20/+30 dB), mid (+6/+10/+12 dB).

    PYTHONPATH=src .venv/bin/python scripts/recall_delay_limits.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import fallback_length_experiment as FL  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/recall_delay_limits"
VARIANT = (3, "equal", "logit")  # Strix 3.1
LIMITS = {"5s": 5.0, "10s": 10.0, "any": np.inf}
LEVELS = {"loud": FL.LOUD, "mid": FL.MID}


def delays(hw, thr, own_key: str) -> tuple[np.ndarray, np.ndarray]:
    """Per row: delay of the own hazard (class-aware) and of the earliest hazard (class-agnostic); NaN = never."""
    per = {}
    for k in FL.ALL9:
        d, dl = FL.detected_delay(hw, FL.ALL9.index(k), FL.RULES[k], *thr[k])
        per[k] = np.where(d, dl, np.nan)
    return per[own_key], np.nanmin(np.stack(list(per.values())), axis=0)


def rates(groups: dict, thr: dict) -> dict:
    """groups {hazard: (hw, own, level)} -> {aware|agnostic: {level: {limit: (hits, events)}}} pooled over hazards."""
    out = {c: {lv: {lim: [0, 0] for lim in LIMITS} for lv in LEVELS} for c in ("aware", "agnostic")}
    found = {c: {lv: [] for lv in LEVELS} for c in ("aware", "agnostic")}  # delays (s) of the detected events, no limit
    per = {}
    for k, (hw, own, lev) in groups.items():
        aw, ag = delays(hw, thr, k)
        per[k] = {}
        for c, dl in (("aware", aw), ("agnostic", ag)):
            per[k][c] = {}
            for lv, b in LEVELS.items():
                m = own & np.isin(lev, b)
                found[c][lv] += [float(x) for x in dl[m] if not np.isnan(x)]
                per[k][c][lv] = {}
                for lim, x in LIMITS.items():
                    hit = int((dl[m] <= x).sum())  # NaN compares False
                    out[c][lv][lim][0] += hit
                    out[c][lv][lim][1] += int(m.sum())
                    per[k][c][lv][lim] = [hit, int(m.sum())]
    return {"pooled": out, "per_hazard": per, "delays": found}


def main() -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(7000)
    D, _ = FL.load_data()
    FL.use(VARIANT)
    res = {"model": "Strix 3.1", "limits_s": {k: (None if v == np.inf else v) for k, v in LIMITS.items()}}
    # quiet hospital: SINS test, 8 hazards pooled + adult crying
    thr = FL.thresholds(D["home_cal"])
    mix, cry = D["home_mix"], D["home_cry"]
    keys = np.array([r.hazard for r in mix.rows])
    lev = np.array([r.ebr for r in mix.rows])
    g8 = {k: (mix, keys == k, lev) for k in FL.G.EIGHT}
    res["quiet_sins"] = {"eight": rates(g8, thr),
                         "adult_cry": rates({"adult_cry": (cry, np.ones(len(cry.rows), bool), np.array([r.ebr for r in cry.rows]))}, thr)}
    # crowded hospital: held-out mixtures, 5 draws
    draws = [rates(D["held_groups"], FL.thresholds(c)) for c in D["cal_held"]]
    res["crowded_cochlscene_held_out"] = {"draws": draws}
    pooled = {c: {lv: {lim: float(np.mean([d["pooled"][c][lv][lim][0] / d["pooled"][c][lv][lim][1] for d in draws]))
                       for lim in LIMITS} for lv in LEVELS} for c in ("aware", "agnostic")}
    res["crowded_cochlscene_held_out"]["pooled_mean_over_draws"] = pooled
    # delay of the detected events at no limit: median and max (crowded: pooled over the 5 draws)
    stat = lambda x: {"median_s": float(np.median(x)), "max_s": float(np.max(x)), "n": len(x)}  # noqa: E731
    q8, qc = res["quiet_sins"]["eight"]["delays"], res["quiet_sins"]["adult_cry"]["delays"]
    res["delay_any"] = {c: {lv: {"crowded9": stat([x for d in draws for x in d["delays"][c][lv]]), "quiet8": stat(q8[c][lv]),
                                 "quiet9": stat(q8[c][lv] + qc[c][lv])} for lv in LEVELS} for c in ("aware", "agnostic")}
    for part in [res["quiet_sins"]["eight"], res["quiet_sins"]["adult_cry"]] + draws:
        part.pop("delays")
    # the frozen numbers are the "@any" class-aware ones
    q = res["quiet_sins"]["eight"]["pooled"]["aware"]
    frozen = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json").read_text())["models"]["Strix 3.1"]["results"]["strix31"]
    for i, lv in enumerate(LEVELS):
        assert abs(q[lv]["any"][0] / q[lv]["any"][1] - frozen["home_sins_test"]["eight_hazards_loud_mid_0db"][i]) < 1e-9, (lv, q[lv]["any"])
        assert abs(pooled["aware"][lv]["any"] - frozen["hospital_like"]["held_out_pooled_9_loud_mid"][i]) < 2e-3, (lv, pooled["aware"][lv]["any"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    for c in ("aware", "agnostic"):
        for lv in LEVELS:
            s = " | ".join(f"{lim} {q2[0] / q2[1]:.1%}" for lim, q2 in res["quiet_sins"]["eight"]["pooled"][c][lv].items())
            h = " | ".join(f"{lim} {v:.1%}" for lim, v in pooled[c][lv].items())
            print(f"{c:8s} {lv:4s}  SINS 8: {s}   ||  CochlScene held-out 9: {h}   || delay@any {res['delay_any'][c][lv]}")


if __name__ == "__main__":
    main()
