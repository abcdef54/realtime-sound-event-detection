"""Strix 3.1 at other false-alarm budgets and budget splits (2026-12-01, user request: "làm cả 3").

Until now every frozen model calibrates each hazard to 0.5 / 8 = 0.0625 false alarms per hour (adult crying gets the
same share: 0.5625 per hour in all). That level was chosen by Claude when baseline v2 was frozen (2026-11-27), not by
the user. Here the Strix 3.1 heads, rules and fallback are kept and only the thresholds change:
  C   current            0.0625 per hour for each of the 9 hazards (total 0.5625)
  A1  same total, crying the other 8 keep 0.05 per hour (1 false alarm per 24 h calibration day, as now), adult
                         crying gets the rest (0.1625: 3 per calibration day)
Note: the thresholds are calibrated on 24 h of background, so a budget b allows floor(24 b) false alarms there:
0.0625 and 0.047 both allow 1, 0.039 allows none.
  A2  same total, the split that maximises the mean per-hazard held-out recall (loud + mid events), greedy with
                         look-ahead in steps of 0.5625 / 36 per hour, every hazard at least one step (chosen on the
                         held-out mixtures only)
  B1, B2, B3            1, 2, 3 false alarms per hour in total, split evenly over the 9 hazards
Calibration as the frozen systems: home = SINS 24 h, hospital-like = the five calibration-user draws.
Reported (CochlScene Test not used), as scripts/fallback_length_experiment.py:
  home       SINS test: recall of the 8 hazards and adult crying (loud / mid), false alarms of the 9 hazards (13.6 h)
  hospital   held-out mixtures (heads refitted without them, draws recalibrated), pooled over the 9 hazards and per
             hazard; false alarms on CochlScene Val hospital-like (6.5 h, median of the draws)
  real life  the user's labelled recordings, hospital-like draw 2 and home thresholds: labelled hazard events detected
             within 5 s (scripts/real_life_event_eval.py rules: alarm / siren swap when both >= 0.9) and alerts that
             start on no hazard label. Decisions without the relabelling rules (they only rename labels).
No configuration is chosen here: all are reported and the user chooses.

    PYTHONPATH=src .venv/bin/python scripts/budget_allocation_experiment.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import fallback_length_experiment as X  # noqa: E402
import gen3_heads as G  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/budget_allocation"
CACHE = ROOT / "results/budget_allocation"
FALLBACK = (3, "equal", "logit")  # Strix 3.1
ALL9 = G.ALL9
TOTAL = 0.5625
STEP = TOTAL / 36
LABELS = ROOT / "research/real_life_labels"
SWAP = {"alarm": "siren", "siren": "alarm"}


def configs(greedy: dict) -> dict:
    even = lambda total: {k: total / 9 for k in ALL9}  # noqa: E731
    a1 = {k: 0.05 for k in ALL9}  # 1.2 per 24 h: the same 1 false alarm per calibration day as now
    a1["adult_cry"] = TOTAL - 8 * 0.05  # 0.1625: 3 per calibration day
    return {"C: current (0.0625 each)": even(TOTAL), "A1: same total, crying 0.16": a1,
            "A2: same total, split for held-out recall": greedy,
            "B1: 1 per hour, even": even(1.0), "B2: 2 per hour, even": even(2.0), "B3: 3 per hour, even": even(3.0)}


def calib(cal, k, budget):
    G.BUDGET = budget
    try:
        return G.calibrate(cal, ALL9.index(k), X.RULES[k])
    finally:
        G.BUDGET = 0.5 / 8


def held_table(D, cnt) -> dict:
    """Held-out detected events (loud + mid) per hazard for 1..36 budget steps (mean over the draws)."""
    f = CACHE / "held_table.json"
    if f.exists():
        return json.loads(f.read_text())
    tab = {}
    t0 = time.time()
    for k in ALL9:
        hw, own, lev = D["held_groups"][k]
        sel = own & np.isin(lev, X.LOUD + X.MID)
        tab[k] = []
        for n in range(1, 37):
            det = []
            for c in D["cal_held"]:
                d, _ = X.detected_delay(hw, ALL9.index(k), X.RULES[k], *calib(c, k, n * STEP))
                det.append(float(d[sel].sum()))
            tab[k].append(float(np.mean(det)))
        print(f"  held-out table {k}: {tab[k][0]:.1f} -> {tab[k][-1]:.1f} of {int(sel.sum())} events ({time.time() - t0:.0f} s)", flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(tab) + "\n")
    return tab


def greedy_split(tab, cnt) -> dict:
    """Greedy with look-ahead: recall is flat over small budget steps (a 24 h draw only admits whole false alarms),
    so each move adds the number of steps j with the best gain per step. Objective: the mean of the per-hazard
    held-out recalls (loud + mid), so hazards with many held-out events do not dominate."""
    n_ev = {k: max(1, cnt[k][0] + cnt[k][1]) for k in ALL9}
    rec = {k: [x / n_ev[k] for x in tab[k]] for k in ALL9}
    steps = {k: 1 for k in ALL9}
    left = 36 - len(ALL9)
    while left > 0:
        best = None
        for k in ALL9:
            for j in range(1, min(left, 36 - steps[k]) + 1):
                g = (rec[k][steps[k] + j - 1] - rec[k][steps[k] - 1]) / j
                if best is None or g > best[0] + 1e-12:
                    best = (g, k, j)
        if best is None or best[0] <= 0:
            break
        steps[best[1]] += best[2]
        left -= best[2]
    for k in ALL9:  # any steps left (no gain anywhere): spread evenly
        if left <= 0:
            break
        steps[k] += 1
        left -= 1
    return {k: n * STEP for k, n in steps.items()}


def real_life_block(real: dict, thr: dict) -> dict:
    from rsed.context.alerts import episode_starts
    per = {}
    tot = {"events": 0, "within_5s": 0, "alerts": 0, "alerts_off_label": 0}
    for s, w in real.items():
        lab = LABELS / f"{s}.json"
        if not lab.exists():
            continue
        evs = [e for e in json.loads(lab.read_text())["events"] if e["hazard"] != "other"]
        fired = np.stack([G.decide(w.probs([j]), w.row, X.RULES[k], *thr[k]) for j, k in enumerate(ALL9)])
        st = w.start_s
        for e in evs:
            k = e["hazard"]
            if k not in ALL9:
                continue
            ok = fired[ALL9.index(k)].copy()
            if k in SWAP:
                ok |= fired[ALL9.index(SWAP[k])] & (w.probs([ALL9.index(k)]) >= 0.9)
            hit = ok & (st < e["end"] + 2) & (st + 2 > e["start"]) & (st + 2 - e["start"] <= 5)
            p = per.setdefault(k, [0, 0])
            p[0] += bool(hit.any())
            p[1] += 1
            tot["events"] += 1
            tot["within_5s"] += bool(hit.any())
        on = np.flatnonzero(episode_starts(fired.any(0), w.row))
        tot["alerts"] += len(on)
        tot["alerts_off_label"] += sum(not any(st[i] < e["end"] + 2 and e["start"] < st[i] + 2 for e in evs) for i in on)
    return {**tot, "per_hazard": per}


def run(name, budgets, D, real, cnt) -> dict:
    X.thresholds = lambda cal: {k: calib(cal, k, budgets[k]) for k in ALL9}  # used by X.evaluate
    r = X.evaluate(name, FALLBACK, D, real)
    p = r["hospital_held_out"]["per_hazard"]
    r["hospital_held_out"]["pooled9"] = [sum(p[z][i] * cnt[z][i] for z in ALL9 if p[z][i] is not None) /
                                         sum(cnt[z][i] for z in ALL9 if p[z][i] is not None) for i in (0, 1)]
    t2 = r["hospital_val"]["thresholds_draws"][A.HOSPITAL_DRAW]
    r["real_life_labels"] = {"hospital": real_life_block(real, t2), "home": real_life_block(real, r["home"]["thresholds"])}
    r["budgets"] = budgets
    r["home"].pop("delays8", None)
    return r


def report(R: dict, cnt: dict) -> None:
    rows, per = [], []
    for n, r in R.items():
        h, q, v = r["home"], r["hospital_held_out"], r["hospital_val"]
        lh, lm = r["real_life_labels"]["hospital"], r["real_life_labels"]["home"]
        rows.append(f"| {n} | {sum(r['budgets'].values()):.2f} | {h['recall8'][0]:.1%} / {h['recall8'][1]:.1%} | "
                    f"{h['per_hazard']['adult_cry'][0]:.0%} / {h['per_hazard']['adult_cry'][1]:.0%} | {h['fa9']} ({h['fa9'] / h['hours']:.2f}) | "
                    f"{q['pooled9'][0]:.1%} / {q['pooled9'][1]:.1%} | {v['fa9']:.0f} ({v['fa9'] / v['hours']:.2f}) | "
                    f"{lh['within_5s']}/{lh['events']} ; {lh['alerts_off_label']} | {lm['within_5s']}/{lm['events']} ; {lm['alerts_off_label']} |")
        per.append(f"| {n} | " + " | ".join(f"{r['budgets'][k]:.3f}" for k in ALL9) + " |")
    hz = []
    for n, r in R.items():
        q = r["hospital_held_out"]["per_hazard"]
        lh = r["real_life_labels"]["hospital"]["per_hazard"]
        hz.append(f"| {n} | " + " | ".join(f"{q[k][0]:.0%}/{q[k][1]:.0%}" + (f" · {lh[k][0]}/{lh[k][1]}" if k in lh else "")
                                         for k in ALL9) + " |")
    first = next(iter(R.values()))
    text = f"""# Strix 3.1 at other false-alarm budgets and splits

Produced by `scripts/budget_allocation_experiment.py` (2026-12-01, user request). The Strix 3.1 heads, rules and fallback
are unchanged; only the per-hazard false-alarm budgets (and so the thresholds) change. The frozen systems use 0.0625
per hour for each hazard, a level chosen by Claude when baseline v2 was frozen (2026-11-27), not by the user. No
configuration is chosen here. CochlScene Test is not used.

- Home: SINS test ({first['home']['hours']:.1f} h), thresholds from SINS 24 h; recall of the 8 hazards and of adult crying (loud / mid);
  false alarms of the 9 hazards (count, per hour).
- Held-out: mixtures of the CochlScene user / event-clip hold-out, heads refitted without them, thresholds of the five
  calibration-user draws (mean), pooled over the events of the 9 hazards. A2's split was chosen on these numbers, so
  A2's held-out figure is optimistic; judge A2 on SINS test, Val and real life.
- Val: false alarms of the 9 hazards on CochlScene Val hospital-like ({first['hospital_val']['hours']:.1f} h), final heads, median of the draws.
- Real life: the user's labelled recordings ({len(json.loads(json.dumps(first['real_life_labels']['hospital']['per_hazard'])))} hazards labelled), labelled
  hazard events detected within 5 s ; alerts that start on no hazard label (film / TV audio full of emotional speech and music).

| Configuration | Total budget (per h) | Home 8 hazards loud / mid | Home adult crying loud / mid | Home FA, 9 hazards (per h) | Held-out 9 hazards loud / mid | Val FA, 9 hazards (per h) | Real life hospital: within 5 s ; off-label alerts | Real life home |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

Budget per hazard (false alarms per hour):

| Configuration | {' | '.join(ALL9)} |
|---|{'---|' * 9}
{chr(10).join(per)}

Per hazard: held-out recall loud/mid · real-life events detected within 5 s (hospital-like thresholds):

| Configuration | {' | '.join(ALL9)} |
|---|{'---|' * 9}
{chr(10).join(hz)}

Held-out events per hazard (loud, mid, 0 dB): {', '.join(f'{k} {cnt[k][0]}/{cnt[k][1]}/{cnt[k][2]}' for k in ALL9)}.
Noise: false-alarm counts are small; differences of 2 to 3 are within chance.
"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(text)
    (OUT / "results.json").write_text(json.dumps(R, indent=1, default=float) + "\n")
    print(text, flush=True)


def main() -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(9000)
    t0 = time.time()
    X.use(FALLBACK)
    D, real = X.load_data()
    cnt = X.held_counts()
    print(f"data ready ({time.time() - t0:.0f} s)", flush=True)
    tab = held_table(D, cnt)
    greedy = greedy_split(tab, cnt)
    print("A2 split: " + ", ".join(f"{k} {v:.3f}" for k, v in greedy.items()), flush=True)
    R = {}
    (CACHE / "configs").mkdir(parents=True, exist_ok=True)
    for n, b in configs(greedy).items():
        f = CACHE / "configs" / (n.split(":")[0] + ".json")
        if not f.exists():
            f.write_text(json.dumps(run(n, b, D, real, cnt), default=float) + "\n")
        R[n] = json.loads(f.read_text())
        print(f"{n} done ({time.time() - t0:.0f} s)", flush=True)
    c = R["C: current (0.0625 each)"]
    spec = json.loads((ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json").read_text())["models"]["Strix 3.1"]
    for k, h in spec["hazards"].items():  # C must reproduce the frozen Strix 3.1 home thresholds
        assert abs(c["home"]["thresholds"][k][0] - h["primary_threshold"]) < 1e-6, k
    report(R, cnt)


if __name__ == "__main__":
    main()
