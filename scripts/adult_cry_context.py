"""Does the crying head need more than 2 s of audio? Longer context from the existing 2 s windows.

The deployed feature models take 2 s windows (hop 1 s). Instead of exporting new 3-5 s models, the crying head
gets [x_t, mean(x_{t-k+1..t})]: the current window's int8 features plus their mean over the last k windows of
the same clip, i.e. k + 1 seconds of audio (k = 2, 3, 4 -> 3, 4, 5 s). On the ESP32 that is a ring buffer of the
last k feature vectors, no extra backbone run. k = 1 is the same head on the same data without context.

All variants use the same data (v2 recipe, except that the background negatives are every window of the
hospital-like CochlScene Train streams, which are contiguous, instead of 150,000 random single windows):
crying and laughter mixtures, the other hazards' training mixtures, hold-out by CochlScene user / event clip.
Then each variant gets its own rule and thresholds (adult_cry_head protocol) and is tested on SINS test,
CochlScene Test hospital-like and the VTV clip.

    PYTHONPATH=src .venv/bin/python scripts/adult_cry_context.py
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

KS = (1, 2, 3, 4)


def with_context(x: np.ndarray, row: np.ndarray, k: int) -> np.ndarray:
    """[x_t, mean of x over the last k windows of the same row] (rows contiguous and in time order)."""
    if k == 1:
        return x
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1]), np.float64), x.astype(np.float64)]), 0)
    idx = np.arange(len(x))
    first = np.r_[0, np.flatnonzero(row[1:] != row[:-1]) + 1]
    start_of = np.repeat(first, np.diff(np.r_[first, len(x)]))
    lo = np.maximum(idx - k + 1, start_of)
    mean = (c[idx + 1] - c[lo]) / (idx + 1 - lo)[:, None]
    return np.hstack([x, mean.astype(np.float32)])


def data(name: str):
    """Training parts as (x, y, val, row) blocks, rows renumbered per part so pooling stays inside a clip."""
    import hazard_heads_int8_experiment as E
    from embedding_head_experiment import held, user_of
    from rsed.hazard_mix import MixRow
    deq = A.E_meta(name)
    parts = []
    rows, w = A.load_part("train")
    y, use = A.crying_labels(w)
    val = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    parts.append(("crying", deq(w[name]), y, val, w["row"], use))
    rows, w = A.load_part("laughter_train")
    val = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    parts.append(("laughter", deq(w[name]), np.zeros(len(w["row"]), np.uint8), val, w["row"], np.ones(len(w["row"]), bool)))
    review = {f"dev/{r['fname']}" for r in A._review() if r["label"] == A.KEY}
    hw = E.manifest(E.TRAIN[0])
    win, b, d = E.int8_features(name, E.TRAIN[0])
    r = [hw.rows[i] for i in hw.row[win]]
    keep = np.array([not (x.hazard and x.event_clip in review) for x in r])
    val = np.array([held(user_of(x)) or (bool(x.hazard) and held(x.event_clip)) for x in r])
    parts.append(("other hazards", np.column_stack([b, d]), np.zeros(len(win), np.uint8), val, hw.row[win], keep))
    hw = E.manifest(E.TRAIN[1])
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        win, raw = z["windows"], z[name]
    val = np.array([held(user_of(hw.rows[i])) for i in hw.row[win]])
    parts.append(("hospital-like background", deq(raw), np.zeros(len(win), np.uint8), val, hw.row[win],
                  np.ones(len(win), bool)))
    return parts


class PooledHead:
    def __init__(self, head, k):
        self.head, self.k = head, k

    def scores(self, x, row):
        return self.head.logits(with_context(x, row, self.k))[:, 0]


def windows_bg(name, ph, part, scenes=None):
    hw = A.background(name, _Identity(), part, scenes)
    raw = A.bg_raw(name, part, scenes)
    return replace(hw, logits=ph.scores(A.E_meta(name)(raw), hw.row)[:, None].astype(np.float32))


class _Identity:  # lets A.background build the windows; the logits are replaced afterwards
    def logits(self, x):
        return np.zeros((len(x), 1), np.float32)


def windows_mix(name, ph, part):
    rows, w = A.load_part(part)
    mix = A.mixtures(name, _Identity(), part)
    return replace(mix, logits=ph.scores(A.E_meta(name)(w[name]), w["row"])[:, None].astype(np.float32))


def main() -> None:
    from sklearn.metrics import average_precision_score as ap
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import event_hits, rules as candidate_rules, stream_hours
    from rsed.hazard_head import train_linear_head
    from rsed.hazards import by_key
    from embedding_head_experiment import held
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--ks", nargs="+", type=int, default=list(KS))
    ks = parser.parse_args().ks
    path = A.HEADS / "context.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    name = "strix"
    parts = data(name)
    for k in ks:
        xs = [with_context(x, row, k)[use] for _, x, _, _, row, use in parts]
        x = np.concatenate(xs)
        y = np.concatenate([p[2][p[5]] for p in parts])[:, None]
        val = np.concatenate([p[3][p[5]] for p in parts])
        head, rep = train_linear_head(x[~val], y[~val], [A.KEY], x[val], y[val], feature="blocks+selected_logits")
        held_head, _ = train_linear_head(x[~val], y[~val], [A.KEY], weight_decays=(rep["weight_decay"],),
                                         feature="blocks+selected_logits")
        ap_val = float(ap(y[val, 0], held_head.logits(x[val])[:, 0]))
        # rule on the held-out crying mixtures with the held-out head, thresholds from the hospital-like draws
        hh = PooledHead(held_head, k)
        hosp_h = A.hospital_draws(windows_bg(name, hh, "cochl_full_tune_stream_w2_h1", A.SCENES))
        rows, w = A.load_part("train")
        from rsed.hazard_mix import MixRow
        from embedding_head_experiment import user_of
        hold = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])
        mix = windows_mix(name, hh, "train").select_rows(hold)
        best = None
        for r in candidate_rules(by_key()[A.KEY].kind, 1.0):
            rec = float(np.mean([event_hits(mix.probs([0]), A.calibrate_one(h, r)[0], mix, r)[0].mean() for h in hosp_h]))
            if best is None or rec > best[1] + 0.005:
                best = (r, rec)
        rule = list(best[0])
        ph = PooledHead(head, k)
        home_t = A.calibrate_one(windows_bg(name, ph, "sins_8k_tune_stream_w2_h1_first24h"), rule)
        draws = [A.calibrate_one(h, rule) for h in A.hospital_draws(windows_bg(name, ph, "cochl_full_tune_stream_w2_h1", A.SCENES))]
        res = {"context_seconds": k + 1, "ap_val": ap_val, "weight_decay": rep["weight_decay"], "rule": rule,
               "home": home_t, "hospital_draws": draws}
        for env, mpart, bpart, scenes, thr in (("quiet", "sins_test", "sins_8k_test_stream_w2_h1", None, [home_t]),
                                               ("crowded", "cochl_test", "cochl_full_test_stream_w2_h1", A.SCENES, draws)):
            m = windows_mix(name, ph, mpart)
            bg = windows_bg(name, ph, bpart, scenes)
            ebr = np.array([r.ebr for r in m.rows])
            hours = float(stream_hours(bg).sum())
            runs = []
            for t, u in thr:
                det = A.cry_detected(m, rule, t, u)
                fa = int(episode_starts(A.cry_fired(bg.probs([0]), bg.row, rule, t, u), bg.row).sum())
                runs.append((det[np.isin(ebr, (20, 30))].mean(), det[np.isin(ebr, (6, 10))].mean(), fa))
            res[env] = {"loud": float(np.median([r[0] for r in runs])), "mid": float(np.median([r[1] for r in runs])),
                        "false_alarms": float(np.median([r[2] for r in runs])), "hours": hours}
        # VTV with the hospital draw 2 and home thresholds
        raw = np.load(ROOT / f"results/real_life/{A.VTV}/features_pc.npy")
        mdl = json.loads((ROOT / f"results/real_life/{A.VTV}/model_pc.json").read_text())
        st = np.array(mdl["window_starts"])
        s = 1 / (1 + np.exp(-ph.scores(A.E_meta(name)(raw), np.zeros(len(raw), np.int64))))
        cry = [e for e in json.loads((ROOT / f"research/real_life_labels/{A.VTV}.json").read_text())["events"]
               if "khóc" in e["note"].lower()]
        for env, (t, u) in (("vtv_hospital", draws[A.HOSPITAL_DRAW]), ("vtv_home", home_t)):
            f = A.cry_fired(s.astype(np.float32), np.zeros(len(s), np.int64), rule, t, u)
            on = st[episode_starts(f, np.zeros(len(s), np.int64))] + 2
            hit = sum(bool(np.any(f & (st < e["end"] + 2) & (st + 2 > e["start"]))) for e in cry)
            res[env] = {"segments": hit, "alerts_elsewhere": [int(a) for a in on
                                                              if not any(e["start"] - 2 <= a <= e["end"] + 4 for e in cry)]}
        out[f"k{k}"] = res
        head.meta.update({"context_windows": k, "rule": rule})
        head.save(A.HEADS / f"strix_int8_context{k + 1}s.npz")
        print(f"context {k + 1} s: AP {ap_val:.3f} rule {rule} | quiet loud {res['quiet']['loud']:.0%} mid {res['quiet']['mid']:.0%} "
              f"FA {res['quiet']['false_alarms']:.0f} | crowded loud {res['crowded']['loud']:.0%} mid {res['crowded']['mid']:.0%} "
              f"FA {res['crowded']['false_alarms']:.0f} | VTV hospital {res['vtv_hospital']['segments']}/7 "
              f"+{len(res['vtv_hospital']['alerts_elsewhere'])}, home {res['vtv_home']['segments']}/7 "
              f"+{len(res['vtv_home']['alerts_elsewhere'])}", flush=True)
    (A.HEADS / "context.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
