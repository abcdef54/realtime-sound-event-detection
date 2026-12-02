"""Window length screen in FP32 on the GPU: 2 s vs 4 s vs 5 s windows (hop 1 s) (2026-12-01, user request).

The best length is chosen here, cheaply, before any int8 export (the int8 feature extraction runs on the CPU only).
Per window length, the same recipe:
  features  MN04 FP32: the pooled block outputs (192) + the 19 direct AudioSet logits of the Strix int8 model (the
            FP32 counterpart of the Strix features); caches of `rsed hazards extract --embeddings`
            (results/window_screen/extract.sh); the adult crying mixtures are rendered here with the same windows
  heads     one linear head for the 7 trainable hazards (glass break, scream, alarm, siren, dog bark used; explosion
            and fireworks from AudioSet as in Strix 2) on the CochlScene Train mixtures + 150,000 background windows;
            an adult crying head (+ the 4 AudioSet crying / whimper / wail / groan logits, as Strix 3) on the crying
            mixtures, laughter, the other hazards' mixtures and hospital-like background, as Strix 3 but on one window
            (no 3 s context: the window itself is now the context); calibration users left out of both; weight decay
            chosen on the user / event-clip hold-out; baby cry = AudioSet "Baby cry" (Strix 2)
  rules     k-of-n per hazard chosen per length on the held-out mixtures (held-out heads, calibration-user draws)
  fallback  Strix 3.1 (sum of the log-odds of the last 3 windows)
  budgets   1, 2, 4 and 8 false alarms per hazard per 24 h calibration day (the frozen systems: 1); never one level
Reported (CochlScene Test not used): SINS test recall (8 hazards, and adult crying on its own test mixtures), loud /
mid, and the false alarms of the 9 hazards; held-out recall (hospital-like draws); CochlScene Val false alarms; the
user's labelled real recordings, events detected within 5 s (right hazard, alarm / siren and scream / adult crying
swaps when both >= 0.9; or any hazard), hospital-like draw 2 and home thresholds. No length is chosen here.

    PYTHONPATH=src .venv/bin/python scripts/window_length_screen.py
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
import adult_cry_head as A  # noqa: E402
import fallback_length_experiment as X  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

OUT = ROOT / "research/benchmark_results/labelled_hazards/window_length_screen"
CACHE = ROOT / "results/window_screen"
WINDOWS = (2, 4, 5)
PER_DAY = (1, 2, 4, 8)
FALLBACK = (3, "equal", "logit")
K7 = E.trainable_keys()
ALL9 = G.ALL9
EIGHT = G.EIGHT
HEAD = {"glass_break", "scream", "alarm", "siren", "dog_bark"}
AUDIOSET = {"explosion": G.AUDIOSET["explosion"], "fireworks": G.AUDIOSET["fireworks"], "baby_cry": [23]}
CRY4 = [22, 24, 25, 38]  # Crying, sobbing; Whimper; Wail, moan; Groan
SWAP = {"alarm": "siren", "siren": "alarm", "scream": "adult_cry", "adult_cry": "scream"}
SR = 32000
LABELS: dict = {}  # the user's real-life labels, read ONCE at the start (they may be edited while this runs)


def snapshot_labels() -> None:
    for p in sorted((ROOT / "research/real_life_labels").glob("*.json")):
        if (ROOT / f"results/real_life/{p.stem}/pcm.npy").exists():
            LABELS[p.stem] = json.loads(p.read_text())
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "labels_snapshot.json").write_text(json.dumps(LABELS, ensure_ascii=False) + "\n")


def name(part: str, w: int) -> str:
    return {"mix": f"cochl_full_tune_mix_w{w}_h1_r3", "stream": f"cochl_full_tune_stream_w{w}_h1",
            "home_cal": f"sins_8k_tune_stream_w{w}_h1_first24h", "home_mix": f"sins_8k_test_mix_w{w}_h1",
            "home_bg": f"sins_8k_test_stream_w{w}_h1", "val": f"cochl_full_val_stream_w{w}_h1"}[part]


def load(part: str, w: int):
    from rsed.hazard_mix import HazardWindows
    if part.startswith("cry_"):
        return cry_part(part[4:], w)
    hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{name(part, w)}.npz")
    assert not hw.meta["errors"] and hw.meta["render_version"] == 4 and float(hw.meta["window_seconds"]) == w
    return hw


def cry_part(part: str, w: int):
    """The adult crying mixtures (results/adult_cry/<part>_rows.json) rendered with w s windows, FP32 (cached)."""
    from rsed.hazard_mix import HazardWindows, MixRow, extract
    f = CACHE / f"cry_{part}_w{w}.npz"
    if not f.exists():
        from rsed.taggers import load_tagger
        rows = [MixRow(**r) for r in json.loads((A.OUT / f"{part}_rows.json").read_text())]
        neg = rows[0].hazard == A.NEG
        if neg:  # laughter is rendered like the crying events (continuous, 8 s cap), as adult_cry_head does
            rows = [replace(r, hazard=A.KEY) for r in rows]
        bw = "8k" if A.PARTS[part][3] else "full"
        t = load_tagger("mn04", "cuda", str(ROOT / "checkpoints"), "fp32")
        hw = extract([t], rows, {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"},
                     bandwidths=(bw,), window_seconds=float(w), hop_seconds=1.0, batch_size=16, num_workers=8,
                     progress=False, embeddings=True)[("mn04", bw)]
        if neg:
            hw = replace(hw, rows=[replace(r, hazard="") for r in hw.rows])  # every laughter window is a negative
        CACHE.mkdir(parents=True, exist_ok=True)
        hw.save(f)
        print(f"  rendered {part} with {w} s windows: {len(hw.row)} windows", flush=True)
    hw = HazardWindows.load(f)
    assert not hw.meta["errors"], list(hw.meta["errors"].items())[:2]
    return hw


def feats(hw, idx=None, cry=False) -> np.ndarray:
    idx = np.arange(len(hw.row)) if idx is None else idx
    cols = [hw.extra["blocks"][idx].astype(np.float32), hw.logits[np.ix_(idx, G.TAGS)].astype(np.float32)]
    if cry:
        cols.append(hw.logits[np.ix_(idx, CRY4)].astype(np.float32))
    return np.column_stack(cols)


def not_cal(hw) -> np.ndarray:
    return np.array([not G.calibration_clip(r) for r in hw.rows])[hw.row]


# ------------------------------------------------------------------------------------------- heads
def train_pair(x, y, val, keys, tag):
    from rsed.hazard_head import LinearHead, train_linear_head
    f_fin, f_held = CACHE / f"{tag}_final.npz", CACHE / f"{tag}_held.npz"
    if not (f_fin.exists() and f_held.exists()):
        final, rep = train_linear_head(x[~val], y[~val], keys, x[val], y[val], feature="blocks+selected_logits")
        held_head, _ = train_linear_head(x[~val], y[~val], keys, weight_decays=(rep["weight_decay"],), feature="blocks+selected_logits")
        final.save(f_fin)
        held_head.save(f_held)
        print(f"  {tag}: {len(x)} windows, {int(y.sum())} positives, weight decay {rep['weight_decay']}", flush=True)
    return LinearHead.load(f_fin), LinearHead.load(f_held)


def heads(w: int):
    """(7-hazard head final, held) and (adult crying head final, held) for window length w (cached)."""
    from embedding_head_experiment import held
    from rsed.hazard_head import window_labels
    CACHE.mkdir(parents=True, exist_ok=True)
    have = all((CACHE / f"{t}_w{w}_{s}.npz").exists() for t in ("head", "cry") for s in ("final", "held"))
    if have:
        return train_pair(None, None, None, K7, f"head_w{w}"), train_pair(None, None, None, [A.KEY], f"cry_w{w}")
    t0 = time.time()
    review = {f"dev/{r['fname']}" for r in A._review() if r["label"] == A.KEY}
    mix = load("mix", w)
    y, use = window_labels(replace(mix, logits=np.zeros((len(mix.row), 1), np.float32), extra={}), K7)
    nc = not_cal(mix)
    idx = np.flatnonzero(use & nc)
    vm_all = np.array([held(G.user(r)) or (bool(r.hazard) and held(r.event_clip)) for r in mix.rows])[mix.row]
    xm, ym, vm = feats(mix, idx), y[idx], vm_all[idx]
    # crying head negatives from the other hazards' mixtures (without the reviewed crying clips)
    keep_c = np.array([not (r.hazard and r.event_clip in review) for r in mix.rows])[mix.row] & nc
    ic = np.flatnonzero(keep_c)
    xc_mix, vc_mix = feats(mix, ic, cry=True), vm_all[ic]
    del mix
    st = load("stream", w)
    ok = np.flatnonzero(not_cal(st))
    pick = np.sort(np.random.default_rng(0).choice(ok, 150000, replace=False))
    xs, vs = feats(st, pick), np.array([held(G.user(st.rows[i])) for i in st.row[pick]])
    hosp = np.flatnonzero(np.array([r.scene in G.HOSPITAL and not G.calibration_clip(r) for r in st.rows])[st.row])
    xc_bg, vc_bg = feats(st, hosp, cry=True), np.array([held(G.user(r)) for r in st.rows])[st.row[hosp]]
    del st
    h7 = train_pair(np.concatenate([xm, xs]), np.concatenate([ym, np.zeros((len(xs), len(K7)), np.uint8)]),
                    np.concatenate([vm, vs]), K7, f"head_w{w}")
    del xm, xs
    cr = load("cry_train", w)
    yc, usec = A.crying_labels({"onset": cr.onset, "offset": cr.offset, "row": cr.row, "start_s": cr.start_s})
    ci = np.flatnonzero(usec & not_cal(cr))
    vcr = np.array([held(G.user(r)) or held(r.event_clip) for r in cr.rows])[cr.row]
    la = load("cry_laughter_train", w)
    li = np.flatnonzero(not_cal(la))
    vla = np.array([held(G.user(r)) or held(r.event_clip) for r in la.rows])[la.row]
    xc = np.concatenate([feats(cr, ci, cry=True), feats(la, li, cry=True), xc_mix, xc_bg])
    ycr = np.concatenate([yc[ci], np.zeros(len(li) + len(xc_mix) + len(xc_bg), np.uint8)])[:, None]
    vc = np.concatenate([vcr[ci], vla[li], vc_mix, vc_bg])
    cy = train_pair(xc, ycr, vc, [A.KEY], f"cry_w{w}")
    print(f"  w{w}: heads ready ({time.time() - t0:.0f} s)", flush=True)
    return h7, cy


def scores(x: np.ndarray, logits_as: np.ndarray, head, cry) -> np.ndarray:
    """(W, 9) logits in ALL9 order."""
    z = head.logits(x)
    out = np.zeros((len(x), len(ALL9)), np.float32)
    for j, k in enumerate(ALL9):
        if k in HEAD:
            out[:, j] = z[:, K7.index(k)]
        elif k in AUDIOSET:
            out[:, j] = logits_as[:, AUDIOSET[k]].max(1)
        else:  # adult crying
            out[:, j] = cry.logits(np.hstack([x, logits_as[:, CRY4]]))[:, 0]
    return out


def scored(hw, head, cry, idx=None):
    idx = np.arange(len(hw.row)) if idx is None else idx
    s = scores(feats(hw, idx), hw.logits[idx].astype(np.float32), head, cry)
    if len(idx) == len(hw.row):
        return replace(hw, logits=s, extra={})
    keep = np.zeros(len(hw.rows), bool)
    keep[np.unique(hw.row[idx])] = True
    sub = hw.select_rows(keep)
    assert len(sub.row) == len(idx), "scored() needs whole rows"
    return replace(sub, logits=s, extra={})


# ------------------------------------------------------------------------------------------- real life
def real_life(w: int) -> dict:
    f = CACHE / f"real_life_w{w}.npz"
    labelled = sorted(LABELS)
    if not f.exists():
        import torch
        from rsed.context.windows import tile_starts
        from rsed.taggers import load_tagger
        t = load_tagger("mn04", "cuda", str(ROOT / "checkpoints"), "fp32")
        arrs = {}
        for s in labelled:
            pcm = np.load(ROOT / f"results/real_life/{s}/pcm.npy").astype(np.float32) / 32768.0
            win = w * SR
            if len(pcm) < win:
                pcm = np.pad(pcm, (0, win - len(pcm)))
            st = tile_starts(len(pcm), win, SR)
            segs = np.stack([pcm[a:a + win] for a in st])
            lg, bl = [], []
            with torch.inference_mode():
                for k in range(0, len(segs), 64):
                    o = t.features(torch.from_numpy(segs[k:k + 64]).to("cuda"))
                    lg.append(o["logits"].float().cpu().numpy())
                    bl.append(o["blocks"].float().cpu().numpy())
            arrs[f"{s}|logits"], arrs[f"{s}|blocks"], arrs[f"{s}|starts"] = np.concatenate(lg), np.concatenate(bl), np.array(st) / SR
        np.savez(f, **arrs)
    z = np.load(f)
    out = {}
    for s in labelled:
        if f"{s}|logits" not in z.files:
            continue
        lg, bl = z[f"{s}|logits"], z[f"{s}|blocks"]
        evs = [e for e in LABELS[s]["events"] if e["hazard"] != "other"]
        out[s] = (np.column_stack([bl, lg[:, G.TAGS]]).astype(np.float32), lg.astype(np.float32), z[f"{s}|starts"], evs)
    return out


def real_life_recall(rl: dict, head, cry, thr: dict, rules: dict, w: int) -> dict:
    per = {}
    for x, lg, st, evs in rl.values():
        p = 1 / (1 + np.exp(-scores(x, lg, head, cry).astype(np.float64)))
        row = np.zeros(len(st), np.int64)
        fired = np.stack([G.decide(p[:, j].astype(np.float32), row, rules[k], *thr[k]) for j, k in enumerate(ALL9)])
        for e in evs:
            k = e["hazard"]
            if k not in ALL9:
                continue
            near = (st < e["end"] + 2) & (e["start"] < st + w) & (st + w - e["start"] <= 5)
            ok = fired[ALL9.index(k)]
            if k in SWAP:
                ok = ok | (fired[ALL9.index(SWAP[k])] & (p[:, ALL9.index(k)] >= 0.9))
            c = per.setdefault(k, [0, 0, 0])
            c[0] += bool((ok & near).any())
            c[1] += bool((fired.any(0) & near).any())
            c[2] += 1
    tot = [sum(v[i] for v in per.values()) for i in range(3)]
    return {"right_hazard": tot[0], "any_hazard": tot[1], "events": tot[2], "per_hazard": per}


# ------------------------------------------------------------------------------------------- evaluation
def choose_rules(held_groups: dict, cal_held) -> dict:
    from rsed.hazard_eval import event_hits, rules as candidate_rules
    from rsed.hazards import by_key
    out = {}
    for k in ALL9:
        j = ALL9.index(k)
        hw, own = held_groups[k]
        best = None
        for r in candidate_rules(by_key()[k].kind, 1.0):
            rec = float(np.mean([event_hits(hw.probs([j]), G.calibrate(c, j, r)[0], hw, r)[0][own].mean() for c in cal_held]))
            if best is None or rec > best[1] + 0.005:
                best = (list(r), rec)
        out[k] = best[0]
    return out


def evaluate_w(w: int) -> dict:
    from embedding_head_experiment import held
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import stream_hours
    X.use(FALLBACK)
    (h7, h7h), (cy, cyh) = heads(w)
    st = load("stream", w)
    cal_idx = np.flatnonzero(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in st.rows])[st.row])
    cal_fin, cal_hld = scored(st, h7, cy, cal_idx), scored(st, h7h, cyh, cal_idx)
    del st
    mix = load("mix", w)
    hk = np.array([bool(r.hazard) and (held(G.user(r)) or held(r.event_clip)) for r in mix.rows])
    held_mix = scored(mix.select_rows(hk), h7h, cyh)
    del mix
    cr = load("cry_train", w)
    ck = np.array([held(G.user(r)) or held(r.event_clip) for r in cr.rows])
    held_cry = scored(cr.select_rows(ck), h7h, cyh)
    del cr
    hkeys = np.array([r.hazard for r in held_mix.rows])
    groups = {k: (held_mix, hkeys == k) for k in EIGHT}
    groups["adult_cry"] = (held_cry, np.ones(len(held_cry.rows), bool))
    S = {p: scored(load(p, w), h7, cy) for p in ("home_cal", "home_mix", "home_bg", "cry_sins_test")}
    va = load("val", w)  # the hospital-like scenes of CochlScene Val (6.5 h), as every earlier experiment
    S["val"] = scored(va.select_rows(np.array([r.scene in G.HOSPITAL for r in va.rows])), h7, cy)
    del va
    draws_fin, draws_hld = G.calibration_draws(cal_fin), G.calibration_draws(cal_hld)
    G.BUDGET = 1.5 / 24
    rules = choose_rules(groups, draws_hld)
    rl = real_life(w)
    res = {"window_s": w, "rules": rules, "budgets": {}}
    mk = np.array([r.hazard for r in S["home_mix"].rows])
    lev = np.array([r.ebr for r in S["home_mix"].rows])
    clev = np.array([r.ebr for r in S["cry_sins_test"].rows])
    for n in PER_DAY:
        G.BUDGET = (n + 0.5) / 24
        thr = {k: G.calibrate(S["home_cal"], ALL9.index(k), rules[k]) for k in ALL9}
        det = {k: X.detected_delay(S["home_mix"], ALL9.index(k), rules[k], *thr[k])[0] for k in EIGHT}
        home = {k: [float(det[k][(mk == k) & np.isin(lev, b)].mean()) if ((mk == k) & np.isin(lev, b)).any() else None
                    for b in (X.LOUD, X.MID)] for k in EIGHT}
        dc = X.detected_delay(S["cry_sins_test"], ALL9.index("adult_cry"), rules["adult_cry"], *thr["adult_cry"])[0]
        home["adult_cry"] = [float(dc[np.isin(clev, b)].mean()) for b in (X.LOUD, X.MID)]
        pooled8 = [float(np.concatenate([det[k][(mk == k) & np.isin(lev, b)] for k in EIGHT]).mean()) for b in (X.LOUD, X.MID)]
        fired = np.stack([G.decide(S["home_bg"].probs([ALL9.index(k)]), S["home_bg"].row, rules[k], *thr[k]) for k in ALL9])
        fa_home = int(episode_starts(fired.any(0), S["home_bg"].row).sum())
        hrec = {k: [] for k in ALL9}
        for c in draws_hld:
            for k in ALL9:
                j = ALL9.index(k)
                hw, own = groups[k]
                lv = np.array([r.ebr for r in hw.rows])
                d, _ = X.detected_delay(hw, j, rules[k], *G.calibrate(c, j, rules[k]))
                hrec[k].append([d[own & np.isin(lv, b)].mean() if (own & np.isin(lv, b)).any() else np.nan for b in (X.LOUD, X.MID)])
        held_r = {k: [float(np.nanmean([x[i] for x in v])) for i in range(2)] for k, v in hrec.items()}
        cnt = {k: [int((groups[k][1] & np.isin(np.array([r.ebr for r in groups[k][0].rows]), b)).sum()) for b in (X.LOUD, X.MID)] for k in ALL9}
        held_pooled = [sum(held_r[k][i] * cnt[k][i] for k in ALL9 if not np.isnan(held_r[k][i])) /
                       sum(cnt[k][i] for k in ALL9 if not np.isnan(held_r[k][i])) for i in range(2)]
        vfa, thr_h = [], []
        for c in draws_fin:
            t = {k: G.calibrate(c, ALL9.index(k), rules[k]) for k in ALL9}
            thr_h.append(t)
            f = np.stack([G.decide(S["val"].probs([ALL9.index(k)]), S["val"].row, rules[k], *t[k]) for k in ALL9])
            vfa.append(int(episode_starts(f.any(0), S["val"].row).sum()))
        res["budgets"][n] = {
            "home": {"pooled8_loud_mid": pooled8, "per_hazard": home, "false_alarms": fa_home, "hours": float(stream_hours(S["home_bg"]).sum())},
            "held_out": {"pooled9_loud_mid": held_pooled, "per_hazard": held_r, "events": cnt},
            "val": {"false_alarms": float(np.median(vfa)), "hours": float(stream_hours(S["val"]).sum())},
            "real_life": {"hospital": real_life_recall(rl, h7, cy, thr_h[A.HOSPITAL_DRAW], rules, w),
                          "home": real_life_recall(rl, h7, cy, thr, rules, w)}}
        b = res["budgets"][n]
        rh, rm = b["real_life"]["hospital"], b["real_life"]["home"]
        print(f"  w{w} {n}/day: SINS 8 {pooled8[0]:.1%}/{pooled8[1]:.1%} crying {home['adult_cry'][0]:.0%}/{home['adult_cry'][1]:.0%} FA {fa_home} | "
              f"held 9 {held_pooled[0]:.1%}/{held_pooled[1]:.1%} | Val FA {b['val']['false_alarms']:.0f} | real hosp {rh['right_hazard']}/{rh['any_hazard']}"
              f"/{rh['events']} home {rm['right_hazard']}/{rm['any_hazard']}", flush=True)
    G.BUDGET = 0.5 / 8
    return res


def report(R: dict) -> None:
    rows, per = [], []
    for w, r in R.items():
        for n, b in r["budgets"].items():
            h, q, v, rh, rm = b["home"], b["held_out"], b["val"], b["real_life"]["hospital"], b["real_life"]["home"]
            rows.append(f"| {w} s | {n} | {h['pooled8_loud_mid'][0]:.1%} / {h['pooled8_loud_mid'][1]:.1%} | "
                        f"{h['per_hazard']['adult_cry'][0]:.0%} / {h['per_hazard']['adult_cry'][1]:.0%} | {h['false_alarms']} | "
                        f"{q['pooled9_loud_mid'][0]:.1%} / {q['pooled9_loud_mid'][1]:.1%} | {v['false_alarms']:.0f} | "
                        f"{rh['right_hazard']} / {rh['any_hazard']} (of {rh['events']}) | {rm['right_hazard']} / {rm['any_hazard']} |")
        b = r["budgets"]["1"]
        per.append(f"| {w} s | " + " | ".join(
            (f"{b['home']['per_hazard'][k][0]:.0%}" if b['home']['per_hazard'][k][0] is not None else "-") +
            f" · {b['held_out']['per_hazard'][k][0]:.0%}" +
            (f" · {b['real_life']['hospital']['per_hazard'][k][0]}/{b['real_life']['hospital']['per_hazard'][k][2]}" if k in b['real_life']['hospital']['per_hazard'] else "")
            for k in ALL9) + " |")
    text = f"""# Window length screen (FP32, GPU): 2 s vs 4 s vs 5 s

Produced by `scripts/window_length_screen.py` (2026-12-01, user request). MN04 FP32 features (pooled blocks + the
19 direct AudioSet logits: the FP32 counterpart of the Strix int8 features), per window length the same recipe: a
7-hazard head, an adult crying head (+ the 4 AudioSet crying logits, one window, no extra context), k-of-n rules chosen
per length on the held-out mixtures, Strix 3.1 fallback, hop 1 s. Several false-alarm budgets; no length is chosen
here. CochlScene Test not used. Real life: the user's labelled recordings, events detected within 5 s, right hazard
(alarm / siren and scream / adult crying swaps when both >= 0.9) or any hazard. These are FP32 numbers: the chosen
length is then exported to int8 and checked again.

| Window | FA per hazard per day | SINS test 8 hazards loud / mid | SINS test adult crying loud / mid | SINS FA, 9 hazards (13.6 h) | Held-out 9 hazards loud / mid | Val FA, 9 hazards (6.5 h) | Real life hospital: right / any | Real life home: right / any |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

Rules chosen per length: {'; '.join(f"{w} s: " + ', '.join(f"{k} {r['rules'][k][0]}/{r['rules'][k][1]}" for k in ALL9) for w, r in R.items())}.

Per hazard at 1 false alarm per hazard per day, loud: SINS test · held-out · real life within 5 s, right hazard (hospital)

| Window | {' | '.join(ALL9)} |
|---|{'---|' * len(ALL9)}
{chr(10).join(per)}
"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(text)
    (OUT / "results.json").write_text(json.dumps({str(k): v for k, v in R.items()}, indent=1, default=float) + "\n")
    print(text, flush=True)


def main() -> None:
    from rsed.memguard import start_memory_guard
    start_memory_guard(9000)
    snapshot_labels()
    print(f"labels: {len(LABELS)} recordings, {sum(len([e for e in d['events'] if e['hazard'] != 'other']) for d in LABELS.values())} hazard events", flush=True)
    R = {}
    for w in WINDOWS:
        f = CACHE / f"result_w{w}.json"
        if not f.exists():
            t0 = time.time()
            print(f"== {w} s windows", flush=True)
            f.write_text(json.dumps(evaluate_w(w), default=float) + "\n")
            print(f"== {w} s done ({time.time() - t0:.0f} s)", flush=True)
        R[w] = json.loads(f.read_text())
    report(R)


if __name__ == "__main__":
    main()
