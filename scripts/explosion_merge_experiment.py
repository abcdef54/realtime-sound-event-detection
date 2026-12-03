"""Strix 3.2 candidates: explosion and fireworks merged into one class "explosion" (user decision 2026-12-03).

The merged class has one score, one threshold and one share of the false-alarm budget, like every other class.
Candidate scores (no backbone change):
  as4      max of the 4 AudioSet logits of the two old classes (Explosion 426, 436; Fireworks 432, Firecracker 433)
  headmax  max of the Strix 2.1 head outputs "explosion" and "fireworks" (trained, never used: AudioSet was chosen)
  head1    a new one-output linear head on the int8 features, positives = explosion or fireworks windows (same
           data, recipe and weight decay as the Strix 2.1 heads: strix21_crying_negatives.training_set)
  cor      calibrated OR: max(z_explosion - c_e, z_fireworks - c_f), c = the logit thresholds of the two old AudioSet
           scores calibrated on the same site background at the same budget (puts both on one scale, no events needed)
Reference (not a candidate): "or31" = the two Strix 3.1 detectors with their own thresholds, OR-ed; it spends two
budget shares, so at the same per-class budget it is not comparable, it is shown for orientation only.

Rule 1 of 1 (as both old classes) + the Strix 3.1 fallback (3 windows, equal weights, log-odds).
Every candidate is calibrated at per-class budgets of 1, 2, 4, 8, 16, 32 false alarms per 24 h of calibration
background (primary and fallback each, as Strix 3.1; 1 per day = the frozen 0.0625 / h) and reported at all of them:
  quiet hospital   SINS: thresholds on the first 24 h, recall on the SINS test mixtures (explosion + fireworks
                   events, loud / mid), false alarms of this class on the SINS test background (13.6 h)
  crowded hospital CochlScene: thresholds on the 5 calibration-user draws, recall on the held-out mixtures (heads
                   refitted without the hold-out; mean over draws), false alarms on Val hospital-like (6.5 h,
                   final heads, median of the draws). CochlScene Test is not used.

    PYTHONPATH=src .venv/bin/python scripts/explosion_merge_experiment.py [real]   # real: the real-life illustration
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import fallback_length_experiment as FL  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/explosion_merge"
CACHE = ROOT / "results/explosion_merge"
MERGED = ("explosion", "fireworks")
COLS = ["as4", "headmax", "head1", "e31", "f31"]  # e31 / f31: the two Strix 3.1 columns (for or31)
CANDIDATES = ["as4", "headmax", "head1", "cor"]
BUDGETS_PER_DAY = [1, 2, 4, 8, 16, 32]
RULE = [1, 1]
LOUD, MID = FL.LOUD, FL.MID


def merged_head(held: bool):
    """One-output head, explosion or fireworks (cached)."""
    from rsed.hazard_head import LinearHead, train_linear_head
    import strix21_crying_negatives as S
    f = CACHE / f"head1_{'held' if held else 'final'}.npz"
    if f.exists():
        return LinearHead.load(f)
    CACHE.mkdir(parents=True, exist_ok=True)
    wd = json.loads((E.HEADS / "training_report.json").read_text())["strix_int8"]["weight_decay"]
    d = S.training_set()
    keys = list(d["keys"])
    y = d["labels"][:, [keys.index(k) for k in MERGED]].max(1)[:, None]
    for h in (True, False):
        keep = ~d["val"] if h else np.ones(len(y), bool)
        head, rep = train_linear_head(d["x"][keep], y[keep], ["explosion"], weight_decays=(wd,), feature="blocks+selected_logits")
        head.save(CACHE / f"head1_{'held' if h else 'final'}.npz")
        print(f"head1 ({'held-out' if h else 'final'}): {int(keep.sum())} windows, {int(y[keep].sum())} positive, wd {wd}", flush=True)
    del d
    return LinearHead.load(f)


def columns(part, held: bool) -> np.ndarray:
    from rsed.hazard_head import LinearHead
    direct = part.x211[:, -len(G.TAGS):]
    tag = lambda cs: direct[:, [G.TAGS.index(c) for c in cs]].max(1)  # noqa: E731
    h7 = LinearHead.load(FL.CACHE / "held_h7.npz") if held else LinearHead.load(ROOT / "src/rsed/metadata/hazard_models/strix21_heads_int8.npz")
    z7 = h7.logits(part.x211)
    k7 = list(h7.keys)
    hm = np.maximum(z7[:, k7.index("explosion")], z7[:, k7.index("fireworks")])
    h1 = merged_head(held).logits(part.x211)[:, 0]
    return np.column_stack([tag(G.AUDIOSET["explosion"] + G.AUDIOSET["fireworks"]), hm, h1,
                            tag(G.AUDIOSET["explosion"]), tag(G.AUDIOSET["fireworks"])]).astype(np.float32)


def scored(part, held=False):
    return replace(part.hw, logits=columns(part, held))


def load() -> dict:
    from embedding_head_experiment import held
    merged_head(True)
    D = {}
    D["home_cal"] = scored(G.load("sins_8k_tune_stream_w2_h1_first24h"))
    D["home_bg"] = scored(G.load("sins_8k_test_stream_w2_h1"))
    mix = G.load("sins_8k_test_mix_w2_h1")
    D["home_mix"] = scored(mix.select_rows(np.array([r.hazard in MERGED for r in mix.hw.rows])))
    del mix
    D["val"] = scored(G.load("cochl_full_val_stream_w2_h1"))
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    D["cal_final"] = G.calibration_draws(scored(cal))
    D["cal_held"] = G.calibration_draws(scored(cal, held=True))
    del cal
    p = G.load(E.TRAIN[0])
    p = p.select_rows(np.array([r.hazard in MERGED and (held(G.user(r)) or held(r.event_clip)) for r in p.hw.rows]))
    D["held_mix"] = scored(p, held=True)
    return D


def calibrate(hw, j, per_day):
    # k false alarms allowed per 24 h of calibration: budget (k + 0.5) / 24 h (the calibration days are about 24 h, and
    # count / hours <= budget; k = 1 is the frozen 0.0625 / h = 0.5 / 8)
    G.BUDGET = (per_day + 0.5) / 24.0
    return G.calibrate(hw, j, RULE)


def fired(hw, j, thr):
    return G.decide(hw.probs([j]), hw.row, RULE, *thr)


def episodes(hw, f) -> int:
    from rsed.context.alerts import episode_starts
    return int(episode_starts(f, hw.row).sum())


def recall(hw, det) -> dict:
    lev = np.array([r.ebr for r in hw.rows])
    kind = np.array([r.hazard for r in hw.rows])
    out = {lv: float(det[np.isin(lev, b)].mean()) for lv, b in (("loud", LOUD), ("mid", MID))}
    out["by_old_class_loud"] = {k: float(det[np.isin(lev, LOUD) & (kind == k)].mean()) for k in MERGED}
    return out


def evaluate(D, name, per_day) -> dict:
    from rsed.hazard_eval import stream_hours
    def cor(hw, off):  # calibrated OR: each old score as its margin over its own site threshold, then the max
        z = hw.logits
        return replace(hw, logits=np.column_stack([z, np.maximum(z[:, COLS.index("e31")] - off[0], z[:, COLS.index("f31")] - off[1])]))

    def thr_of(cal):
        if name == "cor":
            lg = lambda t: float(np.log(t / (1 - t)))  # noqa: E731
            off = [lg(calibrate(cal, COLS.index(c), per_day)[0]) for c in ("e31", "f31")]
            return [off, calibrate(cor(cal, off), len(COLS), per_day)]
        if name == "or31":
            return [calibrate(cal, COLS.index("e31"), per_day), calibrate(cal, COLS.index("f31"), per_day)]
        return [calibrate(cal, COLS.index(name), per_day)]

    def det_fire(hw, thr, kind):
        if name == "cor":
            hw2 = cor(hw, thr[0])
            return G.detected(hw2, len(COLS), RULE, *thr[1]) if kind == "det" else fired(hw2, len(COLS), thr[1])
        js = [COLS.index("e31"), COLS.index("f31")] if name == "or31" else [COLS.index(name)]
        if kind == "det":
            return np.logical_or.reduce([G.detected(hw, j, RULE, *t) for j, t in zip(js, thr)])
        return np.logical_or.reduce([fired(hw, j, t) for j, t in zip(js, thr)])

    t_home = thr_of(D["home_cal"])
    home = recall(D["home_mix"], det_fire(D["home_mix"], t_home, "det"))
    t_home = t_home if name != "cor" else [t_home[0], list(t_home[1])]
    home["false_alarms"] = episodes(D["home_bg"], det_fire(D["home_bg"], t_home, "fire"))
    home["hours"] = float(stream_hours(D["home_bg"]).sum())
    held = [recall(D["held_mix"], det_fire(D["held_mix"], thr_of(c), "det")) for c in D["cal_held"]]
    crowd = {lv: float(np.mean([h[lv] for h in held])) for lv in ("loud", "mid")}
    crowd["by_old_class_loud"] = {k: float(np.mean([h["by_old_class_loud"][k] for h in held])) for k in MERGED}
    vf = [episodes(D["val"], det_fire(D["val"], thr_of(c), "fire")) for c in D["cal_final"]]
    crowd["false_alarms"], crowd["false_alarm_draws"] = float(np.median(vf)), vf
    crowd["hours"] = float(stream_hours(D["val"]).sum())
    return {"home": home, "crowded": crowd, "thresholds_home": t_home}


def main() -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(7000)
    t0 = time.time()
    FL.use((3, "equal", "logit"))  # the Strix 3.1 fallback
    D = load()
    print(f"data ready in {time.time() - t0:.0f} s; events: SINS test {len(D['home_mix'].rows)}, held-out {len(D['held_mix'].rows)}", flush=True)
    res = {"budgets_per_day": BUDGETS_PER_DAY, "rule": RULE, "results": {}}
    # check: at 1 per day, the two Strix 3.1 columns get the frozen home thresholds
    spec = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json").read_text())["models"]["Strix 3.1"]["hazards"]
    for k in MERGED:
        t = calibrate(D["home_cal"], COLS.index(k[0] + "31"), 1)
        assert abs(t[0] - spec[k]["primary_threshold"]) < 1e-6 and abs(t[1] - spec[k]["fallback_threshold"]) < 1e-4, (k, t)
    for name in CANDIDATES + ["or31"]:
        res["results"][name] = {}
        for b in BUDGETS_PER_DAY:
            r = evaluate(D, name, b)
            res["results"][name][str(b)] = r
            h, c = r["home"], r["crowded"]
            print(f"{name:8s} {b:2d}/day | quiet loud {h['loud']:.1%} mid {h['mid']:.1%} FA {h['false_alarms']} "
                  f"| crowded loud {c['loud']:.1%} mid {c['mid']:.1%} FA {c['false_alarms']:.0f}", flush=True)
    G.BUDGET = 0.5 / 8
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    print(f"done in {time.time() - t0:.0f} s")




# ------------------------------------------------------------------------------------- real life (illustration)
def real_life() -> dict:
    """Every candidate at 1 per day on the reviewed real-life recordings (full-stream runs; home = SINS 24 h, hospital =
    calibration draw 2 with the final heads, as the frozen hospital thresholds). Not used to choose: the real-life set
    is the final test. Events: the user's explosion and fireworks labels; detected = the merged class fires in a window
    overlapping the event or the 2 s after it (as scripts/real_life_event_eval.py); delay = end of that window minus the
    label start. Alerts away from these labels = alert episodes of the merged class that overlap no explosion /
    fireworks label (+2 s)."""
    import real_life_event_eval as ev
    from rsed.context.alerts import episode_starts
    import adult_cry_head as A
    FL.use((3, "equal", "logit"))
    D = load()
    cals = {"home": D["home_cal"], "hospital": D["cal_final"][A.HOSPITAL_DRAW]}
    names = CANDIDATES + ["or31"]
    sig = lambda z: (1 / (1 + np.exp(-z))).astype(np.float32)  # noqa: E731
    lg = lambda t: float(np.log(t / (1 - t)))  # noqa: E731
    thr = {}
    for env, cal in cals.items():
        for n in names:
            if n == "or31":
                thr[env, n] = [calibrate(cal, COLS.index(c), 1) for c in ("e31", "f31")]
            elif n == "cor":
                off = [lg(calibrate(cal, COLS.index(c), 1)[0]) for c in ("e31", "f31")]
                z = cal.logits
                c2 = replace(cal, logits=np.column_stack([z, np.maximum(z[:, 3] - off[0], z[:, 4] - off[1])]))
                thr[env, n] = [off, calibrate(c2, len(COLS), 1)]
            else:
                thr[env, n] = [calibrate(cal, COLS.index(n), 1)]
    res = {n: {env: {"events": 0, "delays": [], "alerts": 0, "alerts_off_label": 0} for env in cals} for n in names}
    slugs = ev.evaluate()["recording_slugs"]
    for slug in slugs:
        d = ev.RUNS / slug
        m = json.loads((d / "model_pc.json").read_text())
        lab = json.loads((ev.LABELS / f"{slug}.json").read_text())
        evs = [e for e in lab["events"] if e["hazard"] in MERGED]

        class P:  # columns() only needs x211
            x211 = G.D211(np.load(d / "features_pc.npy"))
        z = columns(P, held=False)
        row = np.zeros(len(z), np.int64)
        st = np.asarray(m["window_starts"])
        assert len(st) == len(z), slug
        for n in names:
            for env in cals:
                t = thr[env, n]
                if n == "or31":
                    f = G.decide(sig(z[:, 3]), row, RULE, *t[0]) | G.decide(sig(z[:, 4]), row, RULE, *t[1])
                elif n == "cor":
                    f = G.decide(sig(np.maximum(z[:, 3] - t[0][0], z[:, 4] - t[0][1])), row, RULE, *t[1])
                else:
                    f = G.decide(sig(z[:, COLS.index(n)]), row, RULE, *t[0])
                r = res[n][env]
                for e in evs:
                    hit = [s + 2 - e["start"] for s, ff in zip(st, f) if ff and s < e["end"] + 2 and e["start"] < s + 2]
                    r["events"] += 1
                    r["delays"].append(float(min(hit)) if hit else None)
                on = np.flatnonzero(episode_starts(f, row))
                r["alerts"] += len(on)
                for i in on:  # the episode: from its onset while windows keep firing
                    j = i
                    while j + 1 < len(f) and f[j + 1]:
                        j += 1
                    if not any(st[i] < e["end"] + 2 and e["start"] < st[j] + 2 for e in evs):
                        r["alerts_off_label"] += 1
    for n in names:
        for env in cals:
            r = res[n][env]
            dl = r.pop("delays")
            for lim in (5, 10):
                r[f"at_{lim}s"] = sum(x is not None and x <= lim for x in dl)
            r["any"] = sum(x is not None for x in dl)
            got = [x for x in dl if x is not None]
            r["median_delay_s"] = round(float(np.median(got)), 2) if got else None
            print(f"{n:8s} {env:8s} events {r['events']}: @5s {r['at_5s']} @10s {r['at_10s']} @any {r['any']} "
                  f"(median {r['median_delay_s']} s) | alerts {r['alerts']}, away from explosion/fireworks labels {r['alerts_off_label']}", flush=True)
    (OUT / "real_life.json").write_text(json.dumps(res, indent=1) + "\n")
    return res


if __name__ == "__main__":
    real_life() if sys.argv[1:] == ["real"] else main()
