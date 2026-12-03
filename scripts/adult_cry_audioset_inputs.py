"""Should the merged "adult distress" head also see the AudioSet crying / moaning outputs?

The deployed int8 feature model keeps 19 AudioSet outputs; Crying, sobbing (22), Whimper (24), Wail, moan (25) and
Groan (38) are not among them. Before re-exporting the feature model with a separate output for those 4 classes,
this measures on the PC whether they help: the Strix 2.1 crying head (3 s context, scripts/adult_cry_context.py
k = 2, same data) trained with and without the 4 extra inputs, using the FP32 MN04 logits of those classes as a
stand-in for the future int8 output. Each variant gets its own rule and thresholds; tests: SINS test, CochlScene
Test hospital-like, the VTV clip.

    PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/adult_cry_audioset_inputs.py fp32
    PYTHONPATH=src .venv/bin/python scripts/adult_cry_audioset_inputs.py compare
    PYTHONPATH=src .venv/bin/python scripts/adult_cry_audioset_inputs.py compare_int8

compare_int8 repeats the comparison with the real int8 outputs of the re-exported feature model
(exports/features/strix_w2s_int8_cry4.tflite, extracted by scripts/gen3_features.py into results/gen3) instead of
the FP32 stand-in. Adoption rule (fixed before running): the int8 variant replaces the Strix 2.1 crying head only if
its hold-out AP and its held-out recall (rule choice on the held-out crying mixtures) are both higher; test numbers
are reported, not used to choose.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import adult_cry_context as C  # noqa: E402

CLASSES = [22, 24, 25, 38]  # Crying, sobbing; Whimper; Wail, moan; Groan
K = 2
OUT = A.OUT
_W = {}


# ---------------------------------------------------------------------------------------------- fp32
def _init():
    import torch
    from rsed.hazard_mix import EventAudio
    from rsed.models import EfficientATExtractor
    from rsed.models.frontend import LogMelFrontend
    torch.set_num_threads(1)
    _W["events"] = EventAudio({k: str(ROOT / v) for k, v in A.ROOTS.items()}) if hasattr(A, "ROOTS") else None
    if _W["events"] is None:
        import hazard_heads_int8_experiment as E
        _W["events"] = EventAudio({k: str(ROOT / v) for k, v in E.ROOTS.items()})
    _W["fe"] = LogMelFrontend().eval()
    _W["net"] = EfficientATExtractor.from_pretrained("mn04", device="cpu").net.eval()


def _work(task):
    import torch
    from rsed.context.windows import tile_starts
    from rsed.hazard_mix import MixRow, band_limit, render
    row, eight_k = task
    r = MixRow(**row)
    if r.hazard == A.NEG:
        r = replace(r, hazard=A.KEY)
    y, _, _ = render(r, _W["events"])
    if eight_k:
        y = band_limit(y)
    segs = np.stack([y[s:s + A.WIN] for s in tile_starts(len(y), A.WIN, A.HOP)]).astype(np.float32)
    with torch.inference_mode():
        logits, _ = _W["net"](_W["fe"](torch.from_numpy(segs))[:, None])
    return logits[:, CLASSES].numpy().astype(np.float32)


def fp32(workers: int) -> None:
    import multiprocessing as mp
    for part in ("train", "laughter_train", "sins_test", "cochl_test"):
        path = OUT / f"fp32cry_{part}.npy"
        if path.exists():
            continue
        rows, w = A.load_part(part)
        with mp.get_context("spawn").Pool(workers, initializer=_init) as pool:
            res = list(pool.imap(_work, [(r, A.PARTS[part][3]) for r in rows], chunksize=4))
        z = np.concatenate(res)
        assert len(z) == len(w["row"]), (part, len(z), len(w["row"]))
        np.save(path, z)
        print(f"{part}: {len(z)} windows", flush=True)


# ------------------------------------------------------------------------------------------ compare
def cache_logits(part: str, windows: np.ndarray | None = None) -> np.ndarray:
    with np.load(ROOT / f"cache/v6/hazards_mn04_{part}.npz") as z:
        lg = z["logits"]
        lg = lg if windows is None else lg[windows]
        return lg[:, CLASSES].astype(np.float32)


def int8_cry4(part: str, windows: np.ndarray | None = None) -> np.ndarray:
    """Dequantised int8 crying / whimper / wail / groan outputs (cry4 export) of `part`, for the given manifest windows."""
    import gen3_heads as G
    with np.load(G.FEAT / f"feat_{part.replace('/', '__')}.npz") as z:
        c, w3 = z["cry4"], z["windows"]
    x = G.D4(c)
    if windows is None:
        assert np.array_equal(w3, np.arange(len(w3))), part
        return x
    pos = np.searchsorted(w3, windows)
    assert np.array_equal(w3[np.minimum(pos, len(w3) - 1)], windows), part
    return x[pos]


def compare(source: str = "fp32") -> None:
    import hazard_heads_int8_experiment as E
    from sklearn.metrics import average_precision_score as ap
    from embedding_head_experiment import held, user_of
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import event_hits, rules as candidate_rules, stream_hours
    from rsed.hazard_head import train_linear_head
    from rsed.hazard_mix import MixRow
    from rsed.hazards import by_key
    parts = C.data("strix")  # crying, laughter, other hazards, hospital-like background
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        bwin = z["windows"]
    if source == "int8":
        cache_logits_ = int8_cry4
        extras = [int8_cry4("train"), int8_cry4("laughter_train"),
                  int8_cry4(E.TRAIN[0], E.int8_features("strix", E.TRAIN[0])[0]), int8_cry4(E.TRAIN[1], bwin)]
    else:
        cache_logits_ = cache_logits
        extras = [np.load(OUT / "fp32cry_train.npy"), np.load(OUT / "fp32cry_laughter_train.npy"),
                  cache_logits(E.TRAIN[0], E.int8_features("strix", E.TRAIN[0])[0]), cache_logits(E.TRAIN[1], bwin)]
    deq = A.E_meta("strix")
    hospital_part, home_part = "cochl_full_tune_stream_w2_h1", "sins_8k_tune_stream_w2_h1_first24h"

    def bg(ph, part, scenes, extra_fn):
        hw = A.background("strix", C._Identity(), part, scenes)
        x = deq(A.bg_raw("strix", part, scenes))
        if extra_fn is not None:
            x = np.hstack([x, extra_fn])
        return replace(hw, logits=ph.scores(x, hw.row)[:, None].astype(np.float32))

    def mixw(ph, part, extra):
        rows, w = A.load_part(part)
        mix = A.mixtures("strix", C._Identity(), part)
        x = deq(w["strix"])
        if extra is not None:
            x = np.hstack([x, extra])
        return replace(mix, logits=ph.scores(x, w["row"])[:, None].astype(np.float32))

    hm = E.manifest(hospital_part)
    keep_h = np.array([r.scene in A.SCENES for r in hm.rows])
    ext_bg = {hospital_part: cache_logits_(hospital_part, np.flatnonzero(keep_h[hm.row])),
              home_part: cache_logits_(home_part),
              "sins_8k_test_stream_w2_h1": cache_logits_("sins_8k_test_stream_w2_h1")}
    tm = E.manifest("cochl_full_test_stream_w2_h1")
    keep_t = np.array([r.scene in A.SCENES for r in tm.rows])
    ext_bg["cochl_full_test_stream_w2_h1"] = cache_logits_("cochl_full_test_stream_w2_h1", np.flatnonzero(keep_t[tm.row]))
    if source == "int8":
        vtv_ext = int8_cry4(f"real_life/{A.VTV}")
        test_extra = {m: int8_cry4(m) for m in ("sins_test", "cochl_test")}
        second = "+ int8 outputs of crying, whimper, wail, groan (cry4 export)"
    else:
        vtv_p = np.load(ROOT / f"results/real_life/{A.VTV}/audioset_fp32_mn04.npy")[:, CLASSES].astype(np.float64)
        vtv_ext = np.log(np.clip(vtv_p, 1e-7, 1 - 1e-7) / np.clip(1 - vtv_p, 1e-7, 1)).astype(np.float32)
        test_extra = {m: np.load(OUT / f"fp32cry_{m}.npy") for m in ("sins_test", "cochl_test")}
        second = "+ FP32 logits of crying, whimper, wail, groan"
    out = {}
    for variant in ("int8 features (Strix 2.1 crying head)", second):
        use_extra = variant.startswith("+")
        xs, ys, vs = [], [], []
        for (name, x, y, val, row, use), ex in zip(parts, extras):
            xx = np.hstack([x, ex]) if use_extra else x
            xs.append(C.with_context(xx, row, K)[use])
            ys.append(y[use])
            vs.append(val[use])
        x, y, val = np.concatenate(xs), np.concatenate(ys)[:, None], np.concatenate(vs)
        head, rep = train_linear_head(x[~val], y[~val], [A.KEY], x[val], y[val], feature="blocks+selected_logits")
        held_head, _ = train_linear_head(x[~val], y[~val], [A.KEY], weight_decays=(rep["weight_decay"],),
                                         feature="blocks+selected_logits")
        res = {"ap_val": float(ap(y[val, 0], held_head.logits(x[val])[:, 0])), "weight_decay": rep["weight_decay"]}
        # rule (held-out crying mixtures, held-out head, hospital-like draws), then thresholds of the final head
        hh, ph = C.PooledHead(held_head, K), C.PooledHead(head, K)
        ex = lambda p: ext_bg[p] if use_extra else None  # noqa: E731
        hosp_h = A.hospital_draws(bg(hh, hospital_part, A.SCENES, ex(hospital_part)))
        rows, w = A.load_part("train")
        hold = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])
        mix = mixw(hh, "train", extras[0] if use_extra else None).select_rows(hold)
        best = None
        for r in candidate_rules(by_key()[A.KEY].kind, 1.0):
            rec = float(np.mean([event_hits(mix.probs([0]), A.calibrate_one(h, r)[0], mix, r)[0].mean() for h in hosp_h]))
            if best is None or rec > best[1] + 0.005:
                best = (r, rec)
        rule = list(best[0])
        res["held_recall"] = best[1]
        home_t = A.calibrate_one(bg(ph, home_part, None, ex(home_part)), rule)
        draws = [A.calibrate_one(h, rule) for h in A.hospital_draws(bg(ph, hospital_part, A.SCENES, ex(hospital_part)))]
        res.update({"rule": rule, "home": home_t, "hospital_draws": draws})
        for env, mpart, bpart, scenes, thr in (("quiet", "sins_test", "sins_8k_test_stream_w2_h1", None, [home_t]),
                                               ("crowded", "cochl_test", "cochl_full_test_stream_w2_h1", A.SCENES, draws)):
            m = mixw(ph, mpart, test_extra[mpart] if use_extra else None)
            b = bg(ph, bpart, scenes, ex(bpart))
            ebr = np.array([q.ebr for q in m.rows])
            runs = []
            for t, u in thr:
                det = A.cry_detected(m, rule, t, u)
                fa = int(episode_starts(A.cry_fired(b.probs([0]), b.row, rule, t, u), b.row).sum())
                runs.append((det[np.isin(ebr, (20, 30))].mean(), det[np.isin(ebr, (6, 10))].mean(), fa))
            res[env] = {"loud": float(np.median([q[0] for q in runs])), "mid": float(np.median([q[1] for q in runs])),
                        "false_alarms": float(np.median([q[2] for q in runs])), "hours": float(stream_hours(b).sum())}
        raw = deq(np.load(ROOT / f"results/real_life/{A.VTV}/features_pc.npy"))
        xv = np.hstack([raw, vtv_ext]) if use_extra else raw
        r0 = np.zeros(len(xv), np.int64)
        s = (1 / (1 + np.exp(-ph.scores(xv, r0)))).astype(np.float32)
        st = np.array(json.loads((ROOT / f"results/real_life/{A.VTV}/model_pc.json").read_text())["window_starts"])
        cry = [e for e in json.loads((ROOT / f"research/real_life_labels/{A.VTV}.json").read_text())["events"]
               if "khóc" in e["note"].lower()]
        for env, (t, u) in (("vtv_hospital", draws[A.HOSPITAL_DRAW]), ("vtv_home", home_t)):
            f = A.cry_fired(s, r0, rule, t, u)
            on = st[episode_starts(f, r0)] + 2
            res[env] = {"segments": sum(bool(np.any(f & (st < e["end"] + 2) & (st + 2 > e["start"]))) for e in cry),
                        "alerts_elsewhere": [int(a) for a in on if not any(e["start"] - 2 <= a <= e["end"] + 4 for e in cry)]}
        out[variant] = res
        print(f"{variant}: AP {res['ap_val']:.3f} rule {rule} | quiet loud {res['quiet']['loud']:.0%} mid {res['quiet']['mid']:.0%} "
              f"FA {res['quiet']['false_alarms']:.0f} | crowded loud {res['crowded']['loud']:.0%} mid {res['crowded']['mid']:.0%} "
              f"FA {res['crowded']['false_alarms']:.0f} | VTV hospital {res['vtv_hospital']['segments']}/7 "
              f"+{len(res['vtv_hospital']['alerts_elsewhere'])}, home {res['vtv_home']['segments']}/7 "
              f"+{len(res['vtv_home']['alerts_elsewhere'])}", flush=True)
        if source == "int8":
            head.save(A.HEADS / ("crying_head_cry4_int8.npz" if use_extra else "crying_head_check_int8.npz"))
    (A.HEADS / ("audioset_inputs_int8.json" if source == "int8" else "audioset_inputs.json")).write_text(json.dumps(out, indent=1) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["fp32", "compare", "compare_int8"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    import os
    os.chdir(ROOT)
    fp32(a.workers) if a.stage == "fp32" else compare("int8" if a.stage == "compare_int8" else "fp32")


if __name__ == "__main__":
    main()
