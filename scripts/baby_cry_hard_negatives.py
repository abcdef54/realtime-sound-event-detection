"""Strix 3.1 baby cry head with adult crying and scream as up-weighted hard negatives (2026-12-01, user request).

Problem: in real recordings the baby cry head fires on adults screaming or crying (e.g. "Cả gia đình này phải trả
giá…" 0:41-1:13, home thresholds). The head already has these sounds as negatives: its training set is the Strix 2.1
set, which includes the 660 adult crying mixtures and the scream mixtures with label 0 for baby cry. But they are a few
thousand windows among about 300,000, mostly background. On the head's own training data, 29% of the adult crying
windows still score above the home threshold.

Separability check (held-out, before this experiment): a linear classifier baby-vs-adult crying on the same 211
int8 features reaches AUC 0.888, and 0.891 with the 4 extra AudioSet crying outputs. So the features can separate the
two; the extra outputs do not help.

Variants: the frozen recipe (Strix 2.1 training set + the baby cry mixtures, train_linear_head, same weight decay,
feature "blocks+selected_logits") with the hard-negative windows repeated r times in the training matrix:
  - adult crying: windows overlapping the crying event of the adult crying training mixtures;
  - scream: windows labelled scream in the Generation 2 training mixtures.
r = 1 is the frozen head (checked); r = 5, 20, 50. The other 8 hazards, rules, the Strix 3.1 fallback and every other
threshold are unchanged. Only the baby cry thresholds are recalibrated (SINS 24 h; the five hospital-like
calibration-user draws).

Reported per variant (CochlScene Test is not used):
  home      SINS test: baby cry recall (loud / mid / 0 dB), baby cry false alarms; confusion: share of the adult
            crying test events (SINS test background) and of the scream test events on which baby cry alerts
  hospital  held-out mixtures (CochlScene user / event-clip hold-out, head refitted without them, draws recalibrated):
            baby cry recall; confusion on the held-out adult crying and scream events; the share of scream
            events whose label the scream -> baby cry relabelling (baby >= 0.99) would take; baby cry false alarms
            on CochlScene Val hospital-like (final head, median of draws)
  real life windows labelled adult crying / scream / other by the user where baby cry fires (home and hospital
            draw-2 thresholds); illustration only, not used for choosing
No variant is chosen here: all are reported and the user chooses. If one is adopted, the scream -> baby cry relabelling
threshold (0.99, chosen for the frozen head) must be chosen again on held-out data for the new head before freezing.

    PYTHONPATH=src .venv/bin/python scripts/baby_cry_hard_negatives.py [--repeats 1 5 20 50]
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
import fallback_length_experiment as X  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/baby_cry_hard_negatives"
CACHE = ROOT / "results/baby_cry_hard_negatives"
MODEL = ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json"
FALLBACK = (3, "equal", "logit")  # Strix 3.1
JB = G.ALL9.index("baby_cry")
RULE = G.FROZEN_RULES["baby_cry"]
RELABEL_THETA = 0.99
LEVELS = (X.LOUD, X.MID, X.ZERO)


# ------------------------------------------------------------------------------------------- training
def training_data() -> dict:
    """The frozen baby head's training matrix (baby_cry_head.py) and which rows are hard negatives."""
    import strix21_crying_negatives as S
    from embedding_head_experiment import held, user_of
    from rsed.hazard_mix import MixRow
    d = S.training_set()
    x, val, keys = d["x"], d["val"], d["keys"]
    hard = np.zeros(len(x), bool)
    hard[:len(x) - d["n_crying"]] = d["labels"][:len(x) - d["n_crying"], keys.index("scream")] == 1
    _, wc = A.load_part("train")
    yc, _ = A.crying_labels(wc)
    hard[len(x) - d["n_crying"]:] = yc == 1
    kind = np.zeros(len(x), np.int8)  # 0 other, 1 scream, 2 adult crying (for the report)
    kind[:len(x) - d["n_crying"]][hard[:len(x) - d["n_crying"]]] = 1
    kind[len(x) - d["n_crying"]:][yc == 1] = 2
    rows, w = A.load_part("baby_train")
    yb, use = A.crying_labels(w)
    vb = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    x = np.concatenate([x, A.E_meta("strix")(w["strix"])[use]])
    y = np.concatenate([np.zeros(len(hard), np.uint8), yb[use]])[:, None]
    return {"x": x, "y": y, "val": np.concatenate([val, vb[use]]), "hard": np.concatenate([hard, np.zeros(int(use.sum()), bool)]),
            "kind": np.concatenate([kind, np.zeros(int(use.sum()), np.int8)])}


def train(T: dict, r: int, held_out: bool):
    from rsed.hazard_head import train_linear_head
    wd = json.loads((E.HEADS / "training_report.json").read_text())["strix_int8"]["weight_decay"]
    base = np.flatnonzero(~T["val"]) if held_out else np.arange(len(T["x"]))
    idx = np.concatenate([base] + [base[T["hard"][base]]] * (r - 1))
    head, _ = train_linear_head(T["x"][idx], T["y"][idx], ["baby_cry"], weight_decays=(wd,), feature="blocks+selected_logits")
    head.meta.update({"hard_negative_repeats": r, "held_out": held_out})
    return head


def heads(r: int, T: dict | None):
    from rsed.hazard_head import LinearHead
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for held_out in (False, True):
        f = CACHE / f"baby_r{r}_{'held' if held_out else 'final'}.npz"
        if not f.exists():
            t0 = time.time()
            train(T, r, held_out).save(f)
            print(f"  r={r} {'held-out' if held_out else 'final'} head trained in {time.time() - t0:.0f} s", flush=True)
        out.append(LinearHead.load(f))
    return out


def check_frozen(final, held_head, T) -> None:
    """r = 1 must give the frozen baby head and the held-out baby head of the fallback experiment."""
    from rsed.hazard_head import LinearHead
    frozen = LinearHead.load(A.HEADS / "baby_cry/baby_cry_head_int8.npz")
    held_ref = LinearHead.load(X.CACHE / "held_baby.npz")
    sample = T["x"][::97]
    d1 = float(np.abs(final.logits(sample) - frozen.logits(sample)).max())
    d2 = float(np.abs(held_head.logits(sample) - held_ref.logits(sample)).max())
    print(f"  r=1 vs frozen head: max |logit diff| final {d1:.2e}, held-out {d2:.2e}", flush=True)
    assert d1 < 1e-3 and d2 < 1e-3, (d1, d2)


# ------------------------------------------------------------------------------------------- data
def load_parts() -> dict:
    """Raw parts and their Strix 3 scores with the frozen heads (final, or fitted without the hold-out)."""
    from embedding_head_experiment import held
    fin, hld = X.final_heads(), X.held_out_heads()
    P = {}

    def put(name, part, extra):
        P[name] = (part, G.score_windows(None, part, extra))
    put("home_cal", G.load("sins_8k_tune_stream_w2_h1_first24h"), fin)
    put("home_bg", G.load("sins_8k_test_stream_w2_h1"), fin)
    put("home_mix", G.load("sins_8k_test_mix_w2_h1"), fin)
    put("home_cry", G.load("sins_test"), fin)
    put("val", G.load("cochl_full_val_stream_w2_h1"), fin)
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    put("cal_final", cal, fin)
    P["cal_held"] = (cal, G.score_windows(None, cal, hld))
    for pn, k in ((E.TRAIN[0], "scream"), ("baby_train", "baby_cry"), ("train", "adult_cry")):
        p = G.load(pn)
        p = p.select_rows(np.array([r.hazard == k and (held(G.user(r)) or held(r.event_clip)) for r in p.hw.rows]))
        put(f"held_{k}", p, hld)
    return P


def with_baby(entry, head) -> object:
    part, hw = entry
    lg = hw.logits.copy()
    lg[:, JB] = head.logits(part.x211)[:, 0]
    return replace(hw, logits=lg)


def real_life_windows() -> dict:
    """Raw int8 features of the labelled recordings and, per window, the label it overlaps by >= 1 s."""
    out = {}
    for mf in sorted((ROOT / "results/real_life").glob("*/model_pc.json")):
        slug = mf.parent.name
        lab = ROOT / f"research/real_life_labels/{slug}.json"
        if not lab.exists():
            continue
        ev = json.loads(lab.read_text())["events"]
        m = json.loads(mf.read_text())
        raw = np.load(mf.parent / "features_pc.npy")
        st = np.array(m["window_starts"])
        raw = raw[:len(st)]
        tag = np.array(["" for _ in st], dtype=object)
        for k in ("adult_cry", "scream", "baby_cry", "other"):
            for e in ev:
                if e["hazard"] == k:
                    tag[(np.minimum(st + 2, e["end"]) - np.maximum(st, e["start"])) >= 1] = k
        out[slug] = (raw, tag)
    return out


# ------------------------------------------------------------------------------------------- evaluation
def evaluate(r: int, final, held_head, P: dict, real: dict) -> dict:
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import kofn
    from rsed.hazard_eval import stream_hours
    import freeze_strix22 as F
    X.use(FALLBACK)
    res = {"repeats": r}
    S = {k: with_baby(v, held_head if k.startswith("held_") or k == "cal_held" else final) for k, v in P.items()}
    hours = lambda hw: float(stream_hours(hw).sum())  # noqa: E731

    def fa(bg, t, u):
        return int(episode_starts(G.decide(bg.probs([JB]), bg.row, RULE, t, u), bg.row).sum())

    def det(hw, t, u, own=None):
        d, dl = X.detected_delay(hw, JB, RULE, t, u)
        return d if own is None else d[own]
    # home
    t, u = G.calibrate(S["home_cal"], JB, RULE)
    if r == 1 and G.BUDGET == 0.5 / 8:  # the frozen head under the Strix 3.1 fallback gives the frozen thresholds
        spec = json.loads(MODEL.read_text())["models"]["Strix 3.1"]
        hz = spec["hazards"]["baby_cry"]
        assert abs(t - hz["primary_threshold"]) < 1e-6 and abs(u - hz["fallback_threshold"]) < 1e-4, (t, u)
    mix = S["home_mix"]
    keys = np.array([q.hazard for q in mix.rows])
    lev = np.array([q.ebr for q in mix.rows])
    d = det(mix, t, u)
    res["home"] = {"threshold": [t, u],
                   "baby_recall": [float(d[(keys == "baby_cry") & np.isin(lev, b)].mean()) for b in LEVELS],
                   "baby_false_alarms": fa(S["home_bg"], t, u), "hours": hours(S["home_bg"]),
                   "fires_on_adult_crying": float(det(S["home_cry"], t, u).mean()),
                   "fires_on_scream": float(d[keys == "scream"].mean()),
                   "adult_crying_events": len(S["home_cry"].rows), "scream_events": int((keys == "scream").sum())}
    # hospital-like: held-out mixtures with the held-out head, thresholds from the calibration draws (mean over draws)
    h = {"baby_recall": [], "fires_on_adult_crying": [], "fires_on_scream": [], "scream_label_taken": []}
    sp_scream = S["held_scream"]
    for c in G.calibration_draws(S["cal_held"]):
        t, u = G.calibrate(c, JB, RULE)
        bh = S["held_baby_cry"]
        lv = np.array([q.ebr for q in bh.rows])
        db = det(bh, t, u)
        h["baby_recall"].append([float(db[np.isin(lv, b)].mean()) if np.isin(lv, b).any() else None for b in LEVELS])
        h["fires_on_adult_crying"].append(float(det(S["held_adult_cry"], t, u).mean()))
        h["fires_on_scream"].append(float(det(sp_scream, t, u).mean()))
        js = G.ALL9.index("scream")
        ts, us = G.calibrate(c, js, G.FROZEN_RULES["scream"])
        fired, kept = F.label_kept(sp_scream, sp_scream.probs([js]), sp_scream.probs([JB]), G.FROZEN_RULES["scream"], ts, us, RELABEL_THETA)
        h["scream_label_taken"].append(float((fired & ~kept).sum() / max(1, fired.sum())))
    res["hospital_held_out"] = {
        "baby_recall": [float(np.mean([x[i] for x in h["baby_recall"]])) if h["baby_recall"][0][i] is not None else None for i in range(3)],
        **{k: float(np.mean(v)) for k, v in h.items() if k != "baby_recall"},
        "events": {"baby_cry": len(S["held_baby_cry"].rows), "adult_cry": len(S["held_adult_cry"].rows), "scream": len(sp_scream.rows)}}
    thr = [G.calibrate(c, JB, RULE) for c in G.calibration_draws(S["cal_final"])]
    vf = [fa(S["val"], *tu) for tu in thr]
    res["hospital_val"] = {"baby_false_alarms": float(np.median(vf)), "draws": vf, "hours": hours(S["val"]),
                           "thresholds_draws": [list(x) for x in thr]}
    # real life: the frozen Strix 3.1 decisions, baby cry column replaced (rule, fallback, recalibrated thresholds)
    sets = {"home": res["home"]["threshold"], "hospital": thr[A.HOSPITAL_DRAW]}
    _, scale, zp = E.columns(E.meta("strix"))
    rl = {s: {k: [0, 0] for k in ("adult_cry", "scream", "baby_cry", "other", "")} for s in sets}
    alerts = {s: 0 for s in sets}
    for raw, tag in real.values():
        p = 1 / (1 + np.exp(-final.logits((raw.astype(np.float32) - zp) * scale)[:, 0]))
        row = np.zeros(len(p), np.int64)
        for s, (t, u) in sets.items():
            f = G.decide(p, row, RULE, t, u)
            alerts[s] += int(episode_starts(f, row).sum())
            for k in rl[s]:
                rl[s][k][0] += int((f & (tag == k)).sum())
                rl[s][k][1] += int((tag == k).sum())
    res["real_life"] = {"baby_fired_windows_by_label": rl, "baby_alerts": alerts, "recordings": len(real),
                        "note": "baby cry head alone, without the scream -> baby cry relabelling"}
    return res


def report(R: dict) -> None:
    lines = [f"| Variant | Home baby recall loud / mid | Home baby FA | Home: baby on adult crying / scream events | "
             f"Held-out baby recall loud / mid | Held-out: baby on adult crying / scream events | Scream label taken (θ 0.99) | "
             f"Val baby FA | Real life baby windows on adult crying / scream / other (home; hospital) |", "|" + "---|" * 10]
    for r, x in R.items():
        h, q, v, rl = x["home"], x["hospital_held_out"], x["hospital_val"], x["real_life"]["baby_fired_windows_by_label"]
        name = "r = 1 (Strix 3.1 now)" if r == 1 else f"hard negatives x{r}"
        cell = lambda s: " / ".join(f"{rl[s][k][0]}" for k in ("adult_cry", "scream", "other"))  # noqa: E731
        lines.append(f"| {name} | {h['baby_recall'][0]:.0%} / {h['baby_recall'][1]:.0%} | {h['baby_false_alarms']} | "
                     f"{h['fires_on_adult_crying']:.0%} / {h['fires_on_scream']:.0%} | {q['baby_recall'][0]:.0%} / {q['baby_recall'][1]:.0%} | "
                     f"{q['fires_on_adult_crying']:.0%} / {q['fires_on_scream']:.0%} | {q['scream_label_taken']:.0%} | "
                     f"{v['baby_false_alarms']:.0f} | {cell('home')}; {cell('hospital')} |")
    first = next(iter(R.values()))
    ev, hv = first["hospital_held_out"]["events"], first["home"]
    rlw = first["real_life"]["baby_fired_windows_by_label"]["home"]
    text = f"""# Baby cry head with adult crying and scream as up-weighted hard negatives

Produced by `scripts/baby_cry_hard_negatives.py` (2026-12-01, user request). The Strix 3.1 baby cry head retrained with
the frozen recipe, the adult crying and scream windows of its training set repeated r times (r = 1 is the frozen head,
checked). Only the baby cry thresholds are recalibrated; the Strix 3.1 fallback and every other hazard are unchanged.
No variant is chosen here. CochlScene Test is not used.

- Home: SINS test, thresholds from SINS 24 h. Baby cry recall; baby cry false alarms ({hv['hours']:.1f} h); share of the
  {hv['adult_crying_events']} adult crying test events and {hv['scream_events']} scream test events on which baby cry alerts.
- Held-out: CochlScene user / event-clip hold-out, head refitted without it, thresholds of the five calibration-user
  draws (mean): {ev['baby_cry']} baby cry, {ev['adult_cry']} adult crying and {ev['scream']} scream events. "Scream label
  taken": share of the detected scream events whose label the scream -> baby cry relabelling (baby >= 0.99) would take.
- Val: baby cry false alarms on CochlScene Val hospital-like (6.5 h, median of the draws).
- Real life: windows the user labelled adult crying ({rlw['adult_cry'][1]}), scream ({rlw['scream'][1]}) and other
  ({rlw['other'][1]}) on which the baby cry head alone fires (no relabelling), home and hospital draw-2 thresholds;
  illustration only.

{chr(10).join(lines)}

Loud = 20-30 dB, mid = 6-12 dB event-to-background ratio. Counts are small: the false alarms are a few per run, and
the held-out baby cry recall rests on {ev['baby_cry']} events.
"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(text)
    (OUT / "results.json").write_text(json.dumps({str(k): v for k, v in R.items()}, indent=1, default=float) + "\n")
    print(text, flush=True)


PER_DAY = (1, 2, 4, 8, 16, 32)  # false alarms of baby cry per 24 h calibration day (the frozen systems: 1)


def curve(H: dict, P: dict, real: dict) -> None:
    """Every variant at several budgets for baby cry (the other hazards untouched): a variant is only worse if it is
    below at nearly every level (user decision 2026-12-01: compare across budgets, never at one)."""
    rows, out = [], {}
    for n in PER_DAY:
        G.BUDGET = (n + 0.5) / 24  # n false alarms per 24 h (the calibration allows floor(24 * budget))
        for r, (final, held_head) in H.items():
            x = evaluate(r, final, held_head, P, real)
            out[f"{n}|{r}"] = x
            h, q, v, rl = x["home"], x["hospital_held_out"], x["hospital_val"], x["real_life"]["baby_fired_windows_by_label"]
            cell = lambda s: " / ".join(f"{rl[s][k][0]}" for k in ("adult_cry", "scream", "other"))  # noqa: E731
            rows.append(f"| {n} | {'r = 1 (now)' if r == 1 else f'x{r}'} | {h['baby_recall'][0]:.0%} / {h['baby_recall'][1]:.0%} | "
                        f"{h['baby_false_alarms']} | {h['fires_on_adult_crying']:.0%} / {h['fires_on_scream']:.0%} | "
                        f"{q['baby_recall'][0]:.0%} / {q['baby_recall'][1]:.0%} | {q['fires_on_adult_crying']:.0%} / {q['fires_on_scream']:.0%} | "
                        f"{v['baby_false_alarms']:.0f} | {cell('home')}; {cell('hospital')} |")
    G.BUDGET = 0.5 / 8
    text = ("\n## Every variant at other false-alarm budgets\n\nBaby cry thresholds calibrated for n false alarms per 24 h "
            "calibration day (the frozen systems: 1); measured false alarms of baby cry alone. Columns as above.\n\n"
            "| Baby cry FA per day | Variant | Home baby recall loud / mid | Home baby FA (13.6 h) | Home: baby on adult crying / scream | "
            "Held-out baby recall loud / mid | Held-out: baby on adult crying / scream | Val baby FA (6.5 h) | Real life adult crying / scream / other (home; hospital) |\n"
            "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    readme = OUT / "README.md"
    base = readme.read_text().split("\n## Every variant at other false-alarm budgets")[0]
    readme.write_text(base.rstrip("\n") + "\n" + text)
    (CACHE / "budget_curve.json").write_text(json.dumps(out, default=float) + "\n")
    print(text, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeats", nargs="+", type=int, default=[1, 5, 20, 50])
    ap.add_argument("--max-rss-mb", type=float, default=9000)
    ap.add_argument("--curve", action="store_true", help="also every variant at 1..32 false alarms per day")
    a = ap.parse_args()
    from rsed.memguard import start_memory_guard
    start_memory_guard(a.max_rss_mb)
    t0 = time.time()
    need = [r for r in a.repeats if not all((CACHE / f"baby_r{r}_{s}.npz").exists() for s in ("final", "held"))]
    T = training_data() if need else None
    if T is not None:
        print(f"training matrix {T['x'].shape}, hard negatives {int(T['hard'].sum())} (scream {int((T['kind'] == 1).sum())}, "
              f"adult crying {int((T['kind'] == 2).sum())}), baby positives {int(T['y'].sum())} ({time.time() - t0:.0f} s)", flush=True)
    H = {r: heads(r, T) for r in a.repeats}
    if 1 in H and T is not None:
        check_frozen(*H[1], T)
    del T
    P = load_parts()
    real = real_life_windows()
    print(f"evaluation data ready ({time.time() - t0:.0f} s)", flush=True)
    R = {}
    (CACHE / "variants").mkdir(parents=True, exist_ok=True)
    for r in a.repeats:
        f = CACHE / "variants" / f"r{r}.json"
        if not f.exists():
            f.write_text(json.dumps(evaluate(r, *H[r], P, real), default=float) + "\n")
        R[r] = json.loads(f.read_text())
        print(f"r={r} done ({time.time() - t0:.0f} s)", flush=True)
    report(R)
    if a.curve:
        curve(H, P, real)


if __name__ == "__main__":
    main()
