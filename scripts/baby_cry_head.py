"""A linear head for baby crying on top of Strix 2.1 (until now baby cry used its AudioSet output, class 23).

Training data: the Strix 2.1 head's training set (Generation 2 mixtures + 150,000 CochlScene Train background
windows + the adult crying mixtures as negatives, strix21_crying_negatives.training_set) plus the baby cry mixtures
of scripts/baby_cry_data.py (69 FSD50K dev clips found by ear, 20 mixtures each; windows overlapping the cry are
positives). One output, same recipe and weight decay as Strix 2.1. Selection as Generation 2: head vs AudioSet
average precision on the CochlScene user / event-clip hold-out (head refitted on the training part).
Then Strix 2.1 with baby cry scored by the head: only baby cry's thresholds are recalibrated (SINS 24 h, the five
hospital-like draws), everything else keeps the Strix 2.1 thresholds. Tests: the benchmark's own baby cry test
mixtures (ESC-50 crying_baby, SINS test and CochlScene Test hospital-like) and the false alarms of the 8 hazards.

    PYTHONPATH=src .venv/bin/python scripts/baby_cry_head.py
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
import hazard_heads_int8_experiment as E  # noqa: E402
import strix21_crying_negatives as S  # noqa: E402

OUT = A.HEADS / "baby_cry"


def main() -> None:
    from sklearn.metrics import average_precision_score as ap
    from embedding_head_experiment import held, user_of
    from rsed.context.alerts import episode_starts
    from rsed.hazard_head import LinearHead, train_linear_head
    from rsed.hazard_mix import MixRow
    from strix_int8_board_benchmark import evaluate
    OUT.mkdir(parents=True, exist_ok=True)
    d = S.training_set()
    x, val = d["x"], d["val"]
    y = np.zeros((len(x), 1), np.uint8)
    rows, w = A.load_part("baby_train")
    yb, use = A.crying_labels(w)
    vb = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    x = np.concatenate([x, A.E_meta("strix")(w["strix"])[use]])
    y = np.concatenate([y, yb[use][:, None]])
    val = np.concatenate([val, vb[use]])
    tags = E.meta("strix")["direct_audioset_classes"]
    wd = json.loads((E.HEADS / "training_report.json").read_text())["strix_int8"]["weight_decay"]
    head, _ = train_linear_head(x, y, ["baby_cry"], weight_decays=(wd,), feature="blocks+selected_logits")
    held_head, _ = train_linear_head(x[~val], y[~val], ["baby_cry"], weight_decays=(wd,), feature="blocks+selected_logits")
    head.meta.update({"trained_on": "int8", "note": "baby cry head on the Strix 2.1 training set + FSD50K baby cry mixtures"})
    head.save(OUT / "baby_cry_head_int8.npz")
    yv = y[val, 0]
    sel = {"val_positives": int(yv.sum()), "ap_head": float(ap(yv, held_head.logits(x[val])[:, 0])),
           "ap_audioset": float(ap(yv, x[val][:, -len(tags) + tags.index(23)]))}
    sel["source"] = "head" if sel["ap_head"] > sel["ap_audioset"] else "audioset"
    print(f"hold-out: {sel['val_positives']} positive windows; AP head {sel['ap_head']:.3f} vs AudioSet Baby cry "
          f"{sel['ap_audioset']:.3f} -> {sel['source']}", flush=True)
    spec = json.loads(A.FROZEN.read_text())["models"]["Strix 2"]
    keys = E.trainable_keys()
    rules, cols = S.setup(spec, keys)
    head21 = LinearHead.load(S.OUT / "strix21_heads_int8.npz")
    r21 = json.loads((S.OUT / "results.json").read_text())["Strix 2.1 (crying negatives)"]

    def windows(parts):
        out = []
        for hw, raw in parts:
            xx = A.E_meta("strix")(raw)
            out.append(replace(hw, logits=np.column_stack([xx[:, -len(tags):], head21.logits(xx), head.logits(xx)])
                               .astype(np.float32), extra={}))
        return out
    from unified_head import _load
    home = windows(_load(E.SINS))
    hosp = windows(_load(["cochl_full_tune_stream_w2_h1", "cochl_full_test_stream_w2_h1", "cochl_full_test_mix_w2_h1"], A.SCENES))
    res = {"selection": sel}
    for variant, bcol in (("Strix 2.1 (baby cry = AudioSet)", cols["baby_cry"]), ("Strix 2.1 + baby cry head", [len(tags) + len(keys)])):
        c = {**cols, "baby_cry": bcol}
        out = {}
        for env, (cal, bg, mx), thr in (("home", home, [r21["home"]["thresholds"]]),
                                        ("hospital", hosp, r21["hospital"]["draw_thresholds"])):
            cals = [cal] if env == "home" else A.hospital_draws(cal)
            runs = [evaluate([cc, bg, mx], rules, c, thresholds=t, recal={"baby_cry"}) for cc, t in zip(cals, thr)]
            levels = np.array([q.ebr for q in mx.rows])
            keysm = np.array([q.hazard for q in mx.rows])
            med = lambda f: float(np.median([f(q) for q in runs]))  # noqa: E731
            out[env] = {"loud8": med(lambda q: q["recall"][0]), "mid8": med(lambda q: q["recall"][1]),
                        "fa8": med(lambda q: q["false_alarms"]), "fa_draws": [q["false_alarms"] for q in runs],
                        "baby_cry_fa": med(lambda q: q["per_hazard_false_alarms"]["baby_cry"]),
                        "baby_cry_loud_mid_0db": [med(lambda q, i=i: q["per_hazard_recall"]["baby_cry"][i] or 0) for i in range(3)],
                        "baby_cry_test_events": int((keysm == "baby_cry").sum()),
                        "baby_cry_thresholds": [q["thresholds"]["baby_cry"] for q in runs]}
        res[variant] = out
        for env, o in out.items():
            b = o["baby_cry_loud_mid_0db"]
            print(f"{variant:32s} {env:8s}: baby cry loud {b[0]:.0%} mid {b[1]:.0%} 0 dB {b[2]:.0%} (FA {o['baby_cry_fa']:.0f}) | "
                  f"8 hazards loud {o['loud8']:.1%} mid {o['mid8']:.1%} FA {o['fa8']:.0f} {o['fa_draws']}", flush=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
