"""A "quiet gate" for the adult crying add-on: crying alerts only while the surroundings are quiet.

User decision 2026-11-30: adults who cry and need help are mostly alone somewhere quiet, so the crying head keeps
its quiet-environment thresholds (SINS 24 h, frozen, never re-tuned on site) and is switched off while the
surroundings are crowded. Two gates, both causal and cheap on the ESP32, both tuned on the quiet side only
(open on 95 % of the windows of 24 h of SINS, the calibration set of the crying thresholds):
  a  noise floor: 20th percentile of the 0.5 s frame levels (dBFS) over the last 10 s
  b  crowd head: a linear head on the same int8 features (blocks + direct), quiet = TUT ASC 2016 dev home /
     office / library, crowded = CochlScene Train hospital-like scenes + TUT ASC dev cafe/restaurant (two
     recording setups on the crowded side, so the head cannot just learn the device); statistic = its mean
     probability over the last 10 windows
Then, with the frozen quiet thresholds: crying false alarms on the crowded test background (CochlScene Test
hospital-like), crying recall on the quiet (SINS test) and crowded (CochlScene Test) crying mixtures, gated vs not.
History is limited to the clip (CochlScene clips and the mixtures are 10 s long).

    PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/adult_cry_gate.py extract
    PYTHONPATH=src .venv/bin/python scripts/adult_cry_gate.py levels
    PYTHONPATH=src .venv/bin/python scripts/adult_cry_gate.py evaluate
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402

OUT = ROOT / "results/adult_cry"
RES = ROOT / "research/benchmark_results/labelled_hazards/adult_cry"
QUIET_ASC = ("home", "office", "library")
CROWD_ASC = ("cafe/restaurant",)
HISTORY = 10.0  # seconds of history of both gates
OPEN_QUIET = 0.95  # gate open on this share of the quiet calibration windows
SR = 32000


# ------------------------------------------------------------------------------------------- extract
def extract(workers: int) -> None:
    """int8 features of the TUT ASC 2016 streams of the gate head (A._work, whole 30 s clips)."""
    import multiprocessing as mp
    from rsed.hazard_mix import asc_backgrounds, build_streams
    for split in ("tune", "test"):
        path = OUT / f"gate_asc_{split}.npz"
        if path.exists():
            print(f"asc {split}: cached")
            continue
        bgs = [b for b in asc_backgrounds("data/tut_asc2016", split) if b.scene in QUIET_ASC + CROWD_ASC]
        rows = [asdict(r) for r in build_streams(bgs, split, "asc")]
        acc, t0 = {k: [] for k in ("row", "start_s", "tyto", "strix")}, time.time()
        with mp.get_context("spawn").Pool(workers, initializer=A._init) as pool:
            for i, (o, err) in enumerate(pool.imap(A._work, [(r, False) for r in rows], chunksize=4)):
                assert not err, err
                acc["row"].append(np.full(len(o["start_s"]), i))
                for k in ("start_s", "tyto", "strix"):
                    acc[k].append(o[k])
        np.savez(path, rows_json=json.dumps(rows), **{k: np.concatenate(v) for k, v in acc.items()})
        print(f"asc {split}: {len(rows)} clips, {sum(map(len, acc['row']))} windows in {(time.time() - t0) / 60:.1f} min")


# -------------------------------------------------------------------------------------------- levels
def _floors(task):
    """Gate a per window: 20th percentile of the 0.5 s frame levels (dBFS) over the last HISTORY s of the clip."""
    from rsed.hazard_mix import MixRow, band_limit, render
    from dataclasses import replace
    row, starts, eight_k = task
    r = MixRow(**row)
    if r.hazard == A.NEG:
        r = replace(r, hazard=A.KEY)
    y, _, _ = render(r, _EV["events"])
    if eight_k:
        y = band_limit(y)
    f = int(0.5 * SR)
    frames = y[:len(y) // f * f].reshape(-1, f)
    db = 10 * np.log10(np.mean(frames.astype(np.float64) ** 2, 1) + 1e-12)
    out = []
    for s in starts:
        end = int(round((s + 2.0) * 2))  # frame index of the window end
        a = max(0, end - int(HISTORY * 2))
        out.append(float(np.percentile(db[a:max(end, a + 1)], 20)))
    return out


_EV = {}


def _init_levels():
    from rsed.hazard_mix import EventAudio
    _EV["events"] = EventAudio({k: str(ROOT / v) for k, v in {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master",
                                                               "aob": "data/aob"}.items()})


def levels(workers: int) -> None:
    import multiprocessing as mp

    import hazard_heads_int8_experiment as E
    jobs = {"sins_cal": ("manifest", "sins_8k_tune_stream_w2_h1_first24h", None, True),
            "cochl_bg": ("manifest", "cochl_full_test_stream_w2_h1", A.SCENES, False),
            "sins_test_cry": ("part", "sins_test", None, True),
            "cochl_test_cry": ("part", "cochl_test", None, False)}
    for name, (kind, part, scenes, eight_k) in jobs.items():
        path = OUT / f"gate_level_{name}.npy"
        if path.exists():
            print(f"{name}: cached")
            continue
        if kind == "manifest":
            hw = E.manifest(part)
            keep = np.array([r.scene in scenes for r in hw.rows]) if scenes else np.ones(len(hw.rows), bool)
            rows = [asdict(r) for r, k in zip(hw.rows, keep) if k]
            idx = np.flatnonzero(keep)
            starts = [hw.start_s[hw.row == i].tolist() for i in idx]
        else:
            rows, w = A.load_part(part)
            starts = [w["start_s"][w["row"] == i].tolist() for i in range(len(rows))]
        t0 = time.time()
        with mp.get_context("spawn").Pool(workers, initializer=_init_levels) as pool:
            res = list(pool.imap(_floors, [(r, s, eight_k) for r, s in zip(rows, starts)], chunksize=8))
        np.save(path, np.concatenate([np.asarray(x, np.float32) for x in res]))
        print(f"{name}: {len(rows)} clips, {sum(map(len, res))} windows in {(time.time() - t0) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------------------------------ evaluate
def history_mean(p: np.ndarray, row: np.ndarray, n: int = int(HISTORY)) -> np.ndarray:
    """Mean of p over the last n windows of the same clip (current included)."""
    out = np.empty_like(p, dtype=np.float64)
    start = 0
    for i in range(len(p)):
        if i and row[i] != row[i - 1]:
            start = i
        out[i] = p[max(start, i - n + 1):i + 1].mean()
    return out


def crowd_head(name: str):
    """Train the gate head b (int8 features, crowded = 1), hold-out by clip, report its accuracy."""
    import hazard_heads_int8_experiment as E
    from embedding_head_experiment import held
    from rsed.hazard_head import train_linear_head
    deq = A.E_meta(name)
    with np.load(OUT / "gate_asc_tune.npz") as z:
        rows = json.loads(str(z["rows_json"]))
        x_asc, r_asc = deq(z[name]), z["row"]
    y_asc = np.array([r["scene"] in CROWD_ASC for r in rows])[r_asc]
    v_asc = np.array([held(r["bg_key"]) for r in rows])[r_asc]
    hw = E.manifest("cochl_full_tune_stream_w2_h1")
    keep = np.array([r.scene in A.SCENES for r in hw.rows])
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        win, raw = z["windows"], z[name]
    pick = np.sort(np.random.default_rng(0).choice(len(win), 30000, replace=False))  # balance with ~9k ASC windows
    x_c = deq(raw[pick])
    from embedding_head_experiment import user_of
    v_c = np.array([held(user_of(hw.rows[hw.row[w]])) for w in win[pick]])
    x = np.concatenate([x_asc, x_c])
    y = np.concatenate([y_asc, np.ones(len(x_c), bool)]).astype(np.uint8)[:, None]
    val = np.concatenate([v_asc, v_c])
    head, rep = train_linear_head(x[~val], y[~val], ["crowded"], x[val], y[val], feature="blocks+selected_logits")
    p = 1 / (1 + np.exp(-head.logits(x[val])[:, 0]))
    acc = {"quiet_asc_val_called_quiet": float((p[y[val, 0] == 0] < 0.5).mean()),
           "crowded_val_called_crowded": float((p[y[val, 0] == 1] >= 0.5).mean()), "weight_decay": rep["weight_decay"]}
    head.save(RES / f"gate_crowd_{name}_int8.npz")
    return head, acc


def gated_detect(mix, fired, open_):
    """Per mixture row: an alert of the gated crying stream (fired & open) starts on the event (with the
    fallback's confirmation span, as cry_detected)."""
    from rsed.context.alerts import episode_starts
    f = fired & open_
    st = episode_starts(f, mix.row)
    on, off = mix.onset[mix.row], mix.offset[mix.row]
    hit = st & (mix.start_s < off + 2 * 1.0) & (mix.start_s + 2.0 > on)
    det = np.zeros(len(mix.rows), bool)
    det[mix.row[hit]] = True
    return det


def evaluate() -> None:
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import stream_hours
    from rsed.hazard_head import LinearHead
    cal = json.loads((A.HEADS / "calibration.json").read_text())
    out = {}
    lv = {k: np.load(OUT / f"gate_level_{k}.npy") for k in ("sins_cal", "cochl_bg", "sins_test_cry", "cochl_test_cry")}
    for name in ("strix", "tyto"):
        head = LinearHead.load(A.HEADS / f"{name}_int8.npz")
        c = cal[name]
        rule, (t, u) = c["rule"], c["home_sins_24h"]
        gate, acc = crowd_head(name)
        sins_cal = A.background(name, head, "sins_8k_tune_stream_w2_h1_first24h")
        bg = A.background(name, head, "cochl_full_test_stream_w2_h1", A.SCENES)
        mq, mc = A.mixtures(name, head, "sins_test"), A.mixtures(name, head, "cochl_test")
        assert len(lv["sins_cal"]) == len(sins_cal.row) and len(lv["cochl_bg"]) == len(bg.row)
        assert len(lv["sins_test_cry"]) == len(mq.row) and len(lv["cochl_test_cry"]) == len(mc.row)
        deq = A.E_meta(name)

        def crowd_stat(hw, raw):
            return history_mean(1 / (1 + np.exp(-gate.logits(deq(raw))[:, 0])), hw.row)
        raws = {"sins_cal": A.bg_raw(name, "sins_8k_tune_stream_w2_h1_first24h"),
                "cochl_bg": A.bg_raw(name, "cochl_full_test_stream_w2_h1", A.SCENES),
                "sins_test_cry": A.load_part("sins_test")[1][name], "cochl_test_cry": A.load_part("cochl_test")[1][name]}
        hws = {"sins_cal": sins_cal, "cochl_bg": bg, "sins_test_cry": mq, "cochl_test_cry": mc}
        stat = {"a": lv, "b": {k: crowd_stat(hws[k], raws[k]) for k in hws}}
        tau = {g: float(np.quantile(stat[g]["sins_cal"], OPEN_QUIET)) for g in stat}
        hours = float(stream_hours(bg).sum())
        f_bg = A.cry_fired(bg.probs([0]), bg.row, rule, t, u)
        res = {"crowd_head": acc, "tau": tau, "crowded_test_hours": hours}
        eq, ec = (np.array([r.ebr for r in m.rows]) for m in (mq, mc))
        for g in ("none", "a", "b"):
            open_ = {k: (np.ones(len(hws[k].row), bool) if g == "none" else stat[g][k] <= tau[g]) for k in hws}
            fa = int(episode_starts(f_bg & open_["cochl_bg"], bg.row).sum())
            dq = gated_detect(mq, A.cry_fired(mq.probs([0]), mq.row, rule, t, u), open_["sins_test_cry"])
            dc = gated_detect(mc, A.cry_fired(mc.probs([0]), mc.row, rule, t, u), open_["cochl_test_cry"])
            res[g] = {"crowded_open_share": float(open_["cochl_bg"].mean()), "crowded_false_alarms": fa,
                      "crowded_fa_per_hour": fa / hours,
                      "quiet_recall_loud": float(dq[np.isin(eq, (20, 30))].mean()), "quiet_recall_mid": float(dq[np.isin(eq, (6, 10))].mean()),
                      "crowded_recall_loud": float(dc[np.isin(ec, (20, 30))].mean()), "crowded_recall_mid": float(dc[np.isin(ec, (6, 10))].mean()),
                      "quiet_crying_windows_open": float(open_["sins_test_cry"][mq.probs([0]) >= 0].mean())}
            r = res[g]
            print(f"{name} gate {g:4s}: crowded open {r['crowded_open_share']:.0%}, crowded crying FA {fa} ({fa / hours:.2f}/h) | "
                  f"quiet recall loud {r['quiet_recall_loud']:.0%} mid {r['quiet_recall_mid']:.0%} | crowded recall loud "
                  f"{r['crowded_recall_loud']:.0%} mid {r['crowded_recall_mid']:.0%}", flush=True)
        print(f"    crowd head hold-out: quiet ASC called quiet {acc['quiet_asc_val_called_quiet']:.0%}, crowded called crowded "
              f"{acc['crowded_val_called_crowded']:.0%}; tau a {tau['a']:.1f} dBFS, b {tau['b']:.3f}", flush=True)
        out[name] = res
    (RES / "gate.json").write_text(json.dumps(out, indent=1) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["extract", "levels", "evaluate"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    import os
    os.chdir(ROOT)
    {"extract": lambda: extract(a.workers), "levels": lambda: levels(a.workers), "evaluate": evaluate}[a.stage]()


if __name__ == "__main__":
    main()
