"""Adult crying add-on: mixtures, int8 features and a linear head on top of the frozen Strix 2 / Tyto 2.

The 8 hazards of Strix 2 / Tyto 2 stay as frozen (heads, rules, thresholds; user decision 2026-11-30). adult_cry
(src/rsed/hazards.py, events from the by-ear review metadata/fsd50k_crying_review.csv: 33 FSD50K dev clips for
training, 18 eval clips for testing) gets its own linear head on the same int8 features.

Stages:
  mix      manifests of adult_cry mixtures with the benchmark's own row builder (hazard_mix.build_mixtures; every
           random choice is hashed from the row, so the other hazards' mixtures are untouched):
             train      CochlScene Train (all 13 scenes, as the Generation 2 head training), REPEATS per event
             sins_test  SINS test days (stride 6, as sins_8k_test_mix), every event at every level, 8 kHz band limit
             cochl_test CochlScene Test hospital-like scenes, every event at every level (final reporting only)
           background-only rows are dropped: the background windows already exist.
  extract  per window (2 s, hop 1 s): Python mel -> the exact board feature models (TFLite Micro, int8) of Strix and
           Tyto, plus the FP32 MN04 AudioSet probabilities of the crying classes (reference only: the deployed
           feature models do not output class 22) -> results/adult_cry/<part>.npz
  train    one-output head per backbone on [blocks, direct AudioSet logits] (dequantised int8) with
           hazard_head.train_linear_head (Generation 2 recipe). Positives: windows overlapping a crying event by
           >= 0.2 s. Negatives: the Generation 2 training windows (150,000 CochlScene Train background windows and
           every other hazard's training mixture: screams, alarms...) and the background part of the crying
           mixtures. Hold-out: CochlScene users and event clips with crc32 % 5 == 0 (embedding_head_experiment.held).
           Reports the hold-out AP of the head next to the FP32 AudioSet crying classes, then refits on everything.

    PYTHONPATH=src .venv/bin/python scripts/adult_cry_head.py mix
    PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/adult_cry_head.py extract [--parts ...]
    PYTHONPATH=src .venv/bin/python scripts/adult_cry_head.py train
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
OUT = ROOT / "results/adult_cry"
HEADS = ROOT / "research/benchmark_results/labelled_hazards/adult_cry"
KEY = "adult_cry"
REPEATS = 20  # mixtures per training event (Generation 2 used 3 for hazards with 10x more clips)
COCHL_ROOT = "/mnt/e/datasets/cochlscene"
PARTS = {  # part -> (background source, split, CochlScene group, 8 kHz band limit)
    "train": ("cochl", "tune", "all", False),
    "sins_test": ("sins", "test", None, True),
    "cochl_test": ("cochl", "test", "hospital_approx", False),
}
CRY_CLASSES = [22, 24, 25, 23]  # Crying, sobbing; Whimper; Wail, moan; Baby cry (FP32 reference)
SR, WIN, HOP = 32000, 64000, 32000
_W = {}


# ------------------------------------------------------------------------------------------------ mix
def mix() -> None:
    from rsed.hazard_data import select_events
    from rsed.hazard_mix import build_mixtures, cochl_backgrounds, sins_backgrounds
    from rsed.hazards import by_key
    events, dropped = select_events(hazards=(by_key()[KEY],))
    print(f"{KEY} events: {sum(e.split == 'tune' for e in events)} tune, {sum(e.split == 'test' for e in events)} test; "
          f"dropped {dropped}")
    OUT.mkdir(parents=True, exist_ok=True)
    for part, (source, split, group, _) in PARTS.items():
        try:
            bgs = (sins_backgrounds("data/sins", split, 6) if source == "sins"
                   else cochl_backgrounds(COCHL_ROOT, split, group))
        except FileNotFoundError as e:
            print(f"{part}: skipped ({e})")
            continue
        if source == "sins":  # the same backgrounds as the cached SINS test mixtures
            with np.load(ROOT / "cache/v6/hazards_mn04_sins_8k_test_mix_w2_h1.npz") as z:
                used = {r["bg_key"] for r in json.loads(str(z["rows_json"]))}
            assert used <= {b.key for b in bgs}
        rows = [r for r in build_mixtures(events, bgs, split, source, repeats_tune=REPEATS) if r.hazard]
        (OUT / f"{part}_rows.json").write_text(json.dumps([asdict(r) for r in rows]) + "\n")
        print(f"{part}: {len(rows)} mixtures over {len({r.event_clip for r in rows})} clips, "
              f"{len(bgs)} backgrounds")


# -------------------------------------------------------------------------------------------- extract
def _init():
    import torch
    import hazard_heads_int8_experiment as E
    from rsed.memguard import start_memory_guard
    from rsed.models import EfficientATExtractor
    E._init()
    start_memory_guard(1500)
    torch.set_num_threads(1)
    _W.update(E._W)
    _W["fp32"] = EfficientATExtractor.from_pretrained("mn04", device="cpu").net.eval()


def _work(task):
    import torch

    from rsed.context.windows import tile_starts
    from rsed.hazard_mix import MixRow, band_limit, render
    row, eight_k = task
    try:
        y, on, off = render(MixRow(**row), _W["events"])
        if eight_k:
            y = band_limit(y)
    except Exception as e:  # noqa: BLE001
        return None, repr(e)
    starts = tile_starts(len(y), WIN, HOP)
    segs = np.stack([y[s:s + WIN] for s in starts]).astype(np.float32)
    with torch.inference_mode():
        mel = _W["fe"](torch.from_numpy(segs)).numpy()
        logits, _ = _W["fp32"](torch.from_numpy(mel)[:, None])
    out = {"start_s": np.array(starts, np.float32) / SR, "onset": on, "offset": off,
           "audioset_fp32": torch.sigmoid(logits[:, CRY_CLASSES]).numpy().astype(np.float32)}
    for name, (it, q, idx) in _W["models"].items():
        feats = []
        for x in mel:
            it.set_input((np.clip(np.round(x / np.float32(q["scale"])) + q["zero_point"], -128, 127)
                          .astype(np.int8))[None, ..., None], 0)
            it.invoke()
            feats.append(np.concatenate([it.get_output(k).ravel() for k in idx]))
        out[name] = np.stack(feats)
    return out, ""


def extract(parts: list[str], workers: int) -> None:
    import multiprocessing as mp
    for part in parts:
        path = OUT / f"{part}.npz"
        src = OUT / f"{part}_rows.json"
        if path.exists() or not src.exists():
            print(f"{part}: {'cached' if path.exists() else 'no manifest (run mix)'}", flush=True)
            continue
        rows = json.loads(src.read_text())
        eight_k = PARTS[part][3]
        acc, t0 = {k: [] for k in ("row", "start_s", "audioset_fp32", "tyto", "strix")}, time.time()
        onset, offset = np.full(len(rows), np.nan), np.full(len(rows), np.nan)
        with mp.get_context("spawn").Pool(workers, initializer=_init) as pool:
            for i, (o, err) in enumerate(pool.imap(_work, [(r, eight_k) for r in rows], chunksize=4)):
                assert not err, (rows[i]["mix_id"], err)
                n = len(o["start_s"])
                acc["row"].append(np.full(n, i, np.int64))
                for k in ("start_s", "audioset_fp32", "tyto", "strix"):
                    acc[k].append(o[k])
                onset[i], offset[i] = o["onset"], o["offset"]
                if (i + 1) % 100 == 0:
                    print(f"  {part}: {i + 1}/{len(rows)} mixtures, {(time.time() - t0) / 60:.1f} min", flush=True)
        np.savez(path, onset=onset, offset=offset, **{k: np.concatenate(v) for k, v in acc.items()})
        print(f"{part}: {len(rows)} mixtures, {sum(len(a) for a in acc['row'])} windows in "
              f"{(time.time() - t0) / 60:.1f} min -> {path.relative_to(ROOT)}", flush=True)


# ---------------------------------------------------------------------------------------------- train
def load_part(part: str):
    """(rows, windows dict) of a crying part; windows: row, start_s, onset/offset per row, features, FP32 crying probs."""
    rows = json.loads((OUT / f"{part}_rows.json").read_text())
    with np.load(OUT / f"{part}.npz") as z:
        return rows, {k: z[k] for k in z.files}


def crying_labels(w: dict) -> tuple[np.ndarray, np.ndarray]:
    """(y, use): y = window overlaps the event by >= 0.2 s; windows touching it by less are ambiguous."""
    on, off = w["onset"][w["row"]], w["offset"][w["row"]]
    ov = np.minimum(w["start_s"] + WIN / SR, off) - np.maximum(w["start_s"], on)
    return (ov >= 0.2).astype(np.uint8), ~((ov > 0) & (ov < 0.2))


def training_set(name: str) -> dict:
    import hazard_heads_int8_experiment as E
    from embedding_head_experiment import held, user_of
    from rsed.hazard_mix import MixRow
    m = E.meta(name)
    _, scale, zp = E.columns(m)
    deq = lambda raw: (raw.astype(np.float32) - zp) * scale  # noqa: E731
    # crying mixtures (train part): positives and their background windows
    rows, w = load_part("train")
    y_c, use_c = crying_labels(w)
    val_c = np.array([held(user_of(MixRow(**rows[i]))) or held(rows[i]["event_clip"]) for i in range(len(rows))])[w["row"]]
    ev_held = np.array([held(r["event_clip"]) for r in rows])[w["row"]]
    x_c = deq(w[name])
    # Generation 2 training windows as negatives: other hazards' mixtures and 150,000 background windows
    review = {f"dev/{r['fname']}" for r in _review() if r["label"] == KEY}
    xs, vals, srcs = [x_c[use_c]], [val_c[use_c]], ["crying mixtures"]
    unseen = [ev_held[use_c] | (y_c[use_c] == 0)]  # hold-out windows that are not a training clip's crying
    ys = [y_c[use_c]]
    fp32_ref = [w["audioset_fp32"][use_c]]
    for part in E.TRAIN:
        hw = E.manifest(part)
        win, blocks, direct = E.int8_features(name, part)
        r = [hw.rows[i] for i in hw.row[win]]
        # an FSD50K clip of another hazard that the review calls adult crying is left out (neither class)
        keep = np.array([not (row.hazard and row.event_clip in review) for row in r])
        v = np.array([held(user_of(row)) or (bool(row.hazard) and held(row.event_clip)) for row in r])
        with np.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz") as z:  # FP32 AudioSet logits (reference)
            lg = z["logits"][win][:, CRY_CLASSES].astype(np.float32)
        xs.append(np.column_stack([blocks, direct])[keep])
        ys.append(np.zeros(int(keep.sum()), np.uint8))
        vals.append(v[keep])
        unseen.append(np.ones(int(keep.sum()), bool))
        fp32_ref.append((1 / (1 + np.exp(-lg)))[keep])
        srcs.append(f"{part} ({int(keep.sum())} windows, {int((~keep).sum())} left out)")
    return {"x": np.concatenate(xs), "y": np.concatenate(ys)[:, None], "val": np.concatenate(vals),
            "fp32_ref": np.concatenate(fp32_ref), "sources": srcs, "unseen": np.concatenate(unseen), "positives": int(y_c[use_c].sum()),
            "train_events": len({r["event_clip"] for r in rows}),
            "val_events": len({r["event_clip"] for r in rows if held(r["event_clip"])})}


def _review() -> list[dict]:
    import csv
    return list(csv.DictReader(open(ROOT / "src/rsed/metadata/fsd50k_crying_review.csv")))


def train() -> None:
    from sklearn.metrics import average_precision_score as ap
    from rsed.hazard_head import train_linear_head
    HEADS.mkdir(parents=True, exist_ok=True)
    report = {}
    for name in ("strix", "tyto"):
        d = training_set(name)
        x, y, val = d["x"], d["y"], d["val"]
        t0 = time.time()
        head, rep = train_linear_head(x[~val], y[~val], [KEY], x[val], y[val], feature="blocks+selected_logits")
        # hold-out AP of a head fitted on the training part only (train_linear_head refits on train + val)
        held_head, _ = train_linear_head(x[~val], y[~val], [KEY], weight_decays=(rep["weight_decay"],),
                                         feature="blocks+selected_logits")
        yv = y[val, 0]
        ref = d["fp32_ref"][val]
        un = d["unseen"][val]  # only the crying of the 5 held-out clips counts as positive
        z_val = held_head.logits(x[val])[:, 0]
        r = {"windows": int(len(x)), "train_windows": int((~val).sum()), "val_windows": int(val.sum()),
             "positives": d["positives"], "val_positives": int(yv.sum()), "train_events": d["train_events"],
             "val_events": d["val_events"], "weight_decay": rep["weight_decay"],
             "ap_head_val": float(ap(yv, z_val)),
             "ap_head_val_unseen_clips": float(ap(yv[un], z_val[un])),
             "ap_audioset_fp32_val_unseen_clips": float(ap(yv[un], ref[un, :3].max(1))),
             "ap_audioset_fp32_val": {"crying_sobbing": float(ap(yv, ref[:, 0])),
                                      "max_crying_whimper_wail": float(ap(yv, ref[:, :3].max(1)))},
             "sources": d["sources"], "seconds": round(time.time() - t0)}
        head.meta.update({"audioset_columns": None, "trained_on": "int8", "hazard": KEY,
                          "events": "metadata/fsd50k_crying_review.csv (adult_cry, dev)"})
        head.save(HEADS / f"{name}_int8.npz")
        report[name] = r
        print(f"{name}: {x.shape}, {r['positives']} positive windows ({r['val_positives']} held out, "
              f"{r['val_events']}/{r['train_events']} events held out); weight decay {r['weight_decay']}; hold-out AP head "
              f"{r['ap_head_val']:.3f} vs FP32 AudioSet 'Crying, sobbing' {r['ap_audioset_fp32_val']['crying_sobbing']:.3f}"
              f" / max(crying, whimper, wail) {r['ap_audioset_fp32_val']['max_crying_whimper_wail']:.3f}; unseen clips only: head "
              f"{r['ap_head_val_unseen_clips']:.3f} vs AudioSet max {r['ap_audioset_fp32_val_unseen_clips']:.3f}", flush=True)
    (HEADS / "training_report.json").write_text(json.dumps(report, indent=2) + "\n")


# ------------------------------------------------------------------------------------------ calibrate
SCENES = ("Cafe", "CrowdedIndoor", "Elevator", "Restaurant")  # = gen2_hospital_report.SCENES
BUDGET = 0.5 / 8  # its own share, as each of the 8 frozen hazards (option a, 2026-11-30)
HOSPITAL_DRAW = 2  # the draw the hospital-like Strix 2 board build uses (report_2026_11_30_examples)


def background(name: str, head, part: str, scenes=None):
    """HazardWindows of a background part with logits = the head's crying logit (column 0)."""
    from dataclasses import replace

    import hazard_heads_int8_experiment as E
    from rsed.hazard_mix import HazardWindows
    hw = E.manifest(part)
    full = HazardWindows(None, hw.row, hw.start_s, np.full(len(hw.rows), np.nan), np.full(len(hw.rows), np.nan),
                         hw.rows, hw.meta)
    sub = "_hospital" if scenes else ""
    with np.load(E.FEAT / f"feat_{part}{sub}.npz") as z:
        win, raw = z["windows"], z[name]
    keep_rows = np.array([r.scene in scenes for r in hw.rows]) if scenes else np.ones(len(hw.rows), bool)
    assert np.array_equal(win, np.flatnonzero(keep_rows[hw.row]))
    m = E.meta(name)
    _, scale, zp = E.columns(m)
    z = head.logits((raw.astype(np.float32) - zp) * scale)
    out = replace(full, logits=np.zeros((len(hw.row), 1), np.float32)).select_rows(keep_rows)
    return replace(out, logits=z.astype(np.float32))


def calibrate_one(hw, rule, budget=BUDGET) -> tuple[float, float]:
    """(primary, fallback) thresholds of a k-of-n rule + accumulation fallback under the budget (Generation 2)."""
    from rsed.hazard_eval import choose_threshold_rule, kofn, stream_hours
    from strix_fallback import calibrate, fallback_score
    s = hw.probs([0])
    hours = float(stream_hours(hw).sum())
    t = choose_threshold_rule(s, hw.row, hours, budget, tuple(rule))
    p = kofn(s >= t, hw.row, tuple(rule))
    return float(t), float(calibrate(np.zeros_like(p), fallback_score(s, hw.row, p), hw.row, hours, budget))


def hospital_draws(hw) -> list:
    """The 5 seeded 24 h draws of gen2_hospital_report (6 h of each hospital-like scene of CochlScene Train)."""
    scene = np.array([r.scene for r in hw.rows])
    draws = []
    for seed in range(5):
        rng = np.random.default_rng(seed)
        rows = np.concatenate([rng.permutation(np.flatnonzero(scene == s))[:24 * 90] for s in SCENES])
        keep = np.zeros(len(hw.rows), bool)
        keep[rows] = True
        draws.append(hw.select_rows(keep))
    return draws


def calibrate_stage() -> None:
    from dataclasses import replace

    from embedding_head_experiment import held, user_of
    from rsed.hazard_eval import event_hits, rules
    from rsed.hazard_head import LinearHead, train_linear_head
    from rsed.hazard_mix import HazardWindows, MixRow
    from rsed.hazards import by_key
    rep = json.loads((HEADS / "training_report.json").read_text())
    out = {}
    for name in ("strix", "tyto"):
        head = LinearHead.load(HEADS / f"{name}_int8.npz")
        hosp = hospital_draws(background(name, head, "cochl_full_tune_stream_w2_h1", SCENES))
        home = background(name, head, "sins_8k_tune_stream_w2_h1_first24h")
        # rule: best mean recall over the hospital draws on the held-out crying mixtures, with a head fitted on the
        # training part only (Generation 1 n-shots rule: a longer rule must beat the shorter one by > 0.005)
        d = training_set(name)
        held_head, _ = train_linear_head(d["x"][~d["val"]], d["y"][~d["val"]], [KEY],
                                         weight_decays=(rep[name]["weight_decay"],), feature="blocks+selected_logits")
        bg_h = background(name, held_head, "cochl_full_tune_stream_w2_h1", SCENES)
        hosp_h = hospital_draws(bg_h)
        rows, w = load_part("train")
        hold = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])
        m = E_meta(name)
        mix = HazardWindows(None, w["row"], w["start_s"], w["onset"], w["offset"], [MixRow(**r) for r in rows],
                            {"window_seconds": WIN / SR, "hop_seconds": HOP / SR})
        mix = replace(mix, logits=held_head.logits(m(w[name]))).select_rows(hold)
        cand = rules(by_key()[KEY].kind, HOP / SR)
        table, best = {}, None
        for r in cand:
            rec = []
            for h in hosp_h:
                t, _ = calibrate_one(h, r)
                det, _ = event_hits(mix.probs([0]), t, mix, r)
                rec.append(float(det.mean()))
            table[f"{r[0]}-of-{r[1]}"] = float(np.mean(rec))
            if best is None or np.mean(rec) > best[1] + 0.005:
                best = (r, float(np.mean(rec)))
        rule = list(best[0])
        res = {"rule": rule, "rule_selection_recall": table, "rule_selection_mixtures": int(len(mix.rows)),
               "budget_per_hour": BUDGET, "home_sins_24h": calibrate_one(home, rule),
               "hospital_draws": [calibrate_one(h, rule) for h in hosp]}
        res["hospital_board_draw"] = HOSPITAL_DRAW
        out[name] = res
        print(f"{name}: rule {rule[0]}-of-{rule[1]} (hold-out recall by rule: "
              + ", ".join(f"{k} {v:.1%}" for k, v in table.items()) + f"; {len(mix.rows)} mixtures)", flush=True)
        print(f"    home (SINS 24 h): primary {res['home_sins_24h'][0]:.4f}, fallback {res['home_sins_24h'][1]:.3f}", flush=True)
        print("    hospital draws: " + "; ".join(f"{t:.4f} / {u:.3f}" for t, u in res["hospital_draws"]), flush=True)
    (HEADS / "calibration.json").write_text(json.dumps(out, indent=2) + "\n")


def E_meta(name: str):
    """Dequantiser of the stored int8 features of `name`."""
    import hazard_heads_int8_experiment as E
    _, scale, zp = E.columns(E.meta(name))
    return lambda raw: (raw.astype(np.float32) - zp) * scale


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["mix", "extract", "train", "calibrate"])
    ap.add_argument("--parts", nargs="+", default=list(PARTS), choices=list(PARTS))
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    import os
    os.chdir(ROOT)
    {"mix": mix, "extract": lambda: extract(a.parts, a.workers), "train": train, "calibrate": calibrate_stage}[a.stage]()


if __name__ == "__main__":
    main()
