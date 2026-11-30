"""Whole system: Strix 2.1 (8 hazards) + adult crying head with 3 s context + dog bark -> crying label arbitration.

Pieces (all already chosen elsewhere, nothing is tuned here):
  Strix 2.1   scripts/strix21_crying_negatives.py: head, rules, thresholds (home = SINS 24 h, hospital-like = 5 draws)
  crying 3 s  scripts/adult_cry_context.py k = 2: head, rule, thresholds (same calibration sets)
  arbitration a dog bark window is renamed crying when the 3 s crying score there is >= THETA
Reported per environment: 8-hazard recall (from Strix 2.1), crying recall, false alarms of the whole 9-hazard system,
how crying test events are labelled, real dog barks renamed, and the VTV clip alert by alert.

    PYTHONPATH=src .venv/bin/python scripts/strix21_cry3s_system.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import adult_cry_context as C  # noqa: E402
import strix21_crying_negatives as S  # noqa: E402

THETA = 0.9
K = 2


def main() -> None:
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import stream_hours
    from rsed.hazard_head import LinearHead
    from rsed.hazard_mix import HazardWindows, MixRow
    import hazard_heads_int8_experiment as E
    spec = json.loads(A.FROZEN.read_text())["models"]["Strix 2"]
    keys8 = list(spec["hazards"])
    head21 = LinearHead.load(S.OUT / "strix21_heads_int8.npz")
    res21 = json.loads((S.OUT / "results.json").read_text())["Strix 2.1 (crying negatives)"]
    rules, cols = S.setup(spec, E.trainable_keys())
    ctx = json.loads((A.HEADS / "context.json").read_text())[f"k{K}"]
    cry = C.PooledHead(LinearHead.load(A.HEADS / f"strix_int8_context{K + 1}s.npz"), K)
    crule = ctx["rule"]
    deq = A.E_meta("strix")
    envs = {"home (SINS test)": ("sins_8k_test_stream_w2_h1", None, "sins_test", "sins_8k_test_mix_w2_h1",
                                 [(res21["home"]["thresholds"], ctx["home"])]),
            "hospital-like (CochlScene Test)": ("cochl_full_test_stream_w2_h1", A.SCENES, "cochl_test",
                                                "cochl_full_test_mix_w2_h1",
                                                list(zip(res21["hospital"]["draw_thresholds"], ctx["hospital_draws"])))}
    out = {}
    for env, (bpart, scenes, cpart, opart, draws) in envs.items():
        bg = A.background("strix", C._Identity(), bpart, scenes)
        braw = A.bg_raw("strix", bpart, scenes)
        (bg8,) = S.scored(head21, E.trainable_keys(), [(bg, braw)])
        bcry = cry.scores(deq(braw), bg.row)
        rows, w = A.load_part(cpart)
        mix = HazardWindows(None, w["row"], w["start_s"], w["onset"], w["offset"], [MixRow(**q) for q in rows],
                            {"window_seconds": 2.0, "hop_seconds": 1.0})
        (mix8,) = S.scored(head21, E.trainable_keys(), [(mix, w["strix"])])
        mcry = cry.scores(deq(w["strix"]), w["row"])
        inev = (mix.start_s < mix.offset[mix.row] + 2) & (mix.start_s + 2 > mix.onset[mix.row])
        loud = np.isin(np.array([q["ebr"] for q in rows]), (20, 30))
        mid = np.isin(np.array([q["ebr"] for q in rows]), (6, 10))
        # real dog barks: Strix 2.1 detections renamed by the arbitration
        hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{opart}.npz")
        keep = np.array([q.scene in scenes for q in hw.rows]) if scenes else np.ones(len(hw.rows), bool)
        with np.load(E.FEAT / f"feat_{opart}{'_hospital' if scenes else ''}.npz") as z:
            oraw = z["strix"]
        from dataclasses import replace
        hw = replace(hw, logits=hw.logits[:, :1], extra={}).select_rows(keep)
        (o8,) = S.scored(head21, E.trainable_keys(), [(hw, oraw)])
        ocry = cry.scores(deq(oraw), hw.row)
        hours = float(stream_hours(bg).sum())
        runs = []
        for thr8, (t, u) in draws:
            f8 = S.fired_on(bg8, rules, cols, thr8)
            fc = A.cry_fired(1 / (1 + np.exp(-bcry)), bg.row, crule, t, u)
            any8 = np.any([f8[k] for k in keys8], 0)
            fa8, fa9 = (int(episode_starts(a, bg.row).sum()) for a in (any8, any8 | fc))
            # crying events
            m8 = S.fired_on(mix8, rules, cols, thr8)
            mc = A.cry_fired(1 / (1 + np.exp(-mcry)), mix.row, crule, t, u)
            dog = m8["dog_bark"] & inev
            renamed = dog & (1 / (1 + np.exp(-mcry)) >= THETA)
            per = {}
            for name, f in (("crying", mc & inev), ("dog_bark_renamed", renamed),
                            ("any_alert", (np.any([m8[k] for k in keys8], 0) | mc) & inev),
                            ("dog_bark_left", dog & ~renamed), ("scream", m8["scream"] & inev)):
                hit = np.zeros(len(rows), bool)
                np.logical_or.at(hit, mix.row, f)
                per[name] = (float(hit[loud].mean()), float(hit[mid].mean()))
            # real dog barks renamed
            od = S.fired_on(o8, rules, cols, thr8)["dog_bark"] & ((o8.start_s < o8.offset[o8.row] + 2) & (o8.start_s + 2 > o8.onset[o8.row]))
            det = np.zeros(len(o8.rows), bool)
            np.logical_or.at(det, o8.row, od)
            kept = np.zeros(len(o8.rows), bool)
            np.logical_or.at(kept, o8.row, od & (1 / (1 + np.exp(-ocry)) < THETA))
            isdog = np.array([q.hazard == "dog_bark" for q in o8.rows])
            runs.append({"fa8": fa8, "fa9": fa9, "crying_events": per,
                         "real_dog_detected": int((det & isdog).sum()), "real_dog_renamed": int((det & ~kept & isdog).sum())})
        med = lambda f: float(np.median([f(r) for r in runs]))  # noqa: E731
        o = {"hours": hours, "fa8": med(lambda r: r["fa8"]), "fa9": med(lambda r: r["fa9"]),
             "fa9_draws": [r["fa9"] for r in runs],
             "crying_events_loud_mid": {k: [med(lambda r, k=k: r["crying_events"][k][0]), med(lambda r, k=k: r["crying_events"][k][1])]
                                        for k in runs[0]["crying_events"]},
             "real_dog_renamed": f"{med(lambda r: r['real_dog_renamed']):.0f}/{med(lambda r: r['real_dog_detected']):.0f}",
             "eight_hazards_loud_mid": res21["home"]["recall"][:2] if env.startswith("home") else res21["hospital"]["recall"][:2]}
        out[env] = o
        ce = o["crying_events_loud_mid"]
        print(f"{env}: 8 hazards loud {o['eight_hazards_loud_mid'][0]:.1%} mid {o['eight_hazards_loud_mid'][1]:.1%} | crying loud "
              f"{ce['crying'][0]:.0%} mid {ce['crying'][1]:.0%} | any alert on crying loud {ce['any_alert'][0]:.0%} | FA 8 -> 9: "
              f"{o['fa8']:.0f} -> {o['fa9']:.0f} in {hours:.2f} h {o['fa9_draws']} | real dog barks renamed {o['real_dog_renamed']} | "
              f"on crying (loud): dog renamed {ce['dog_bark_renamed'][0]:.0%}, dog left {ce['dog_bark_left'][0]:.0%}, scream {ce['scream'][0]:.0%}",
              flush=True)
    # VTV, alert by alert
    m = json.loads((ROOT / f"results/real_life/{A.VTV}/model_pc.json").read_text())
    st = np.array(m["window_starts"])
    raw = np.load(ROOT / f"results/real_life/{A.VTV}/features_pc.npy")
    row = np.zeros(len(raw), np.int64)
    vhw = HazardWindows(None, row, st.astype(np.float32), np.array([np.nan]), np.array([np.nan]), [None],
                        {"window_seconds": 2.0, "hop_seconds": 1.0})
    (v8,) = S.scored(head21, E.trainable_keys(), [(vhw, raw)])
    vc = 1 / (1 + np.exp(-cry.scores(deq(raw), row)))
    labels = json.loads((ROOT / f"research/real_life_labels/{A.VTV}.json").read_text())["events"]
    crying = [e for e in labels if "khóc" in e["note"].lower()]
    for env, thr8, (t, u) in (("hospital", res21["hospital"]["draw_thresholds"][A.HOSPITAL_DRAW], ctx["hospital_draws"][A.HOSPITAL_DRAW]),
                              ("home", res21["home"]["thresholds"], ctx["home"])):
        f = S.fired_on(v8, rules, cols, thr8)
        f["adult_cry"] = A.cry_fired(vc.astype(np.float32), row, crule, t, u)
        ren = f["dog_bark"] & (vc >= THETA)
        f["dog_bark"] = f["dog_bark"] & ~ren
        f["adult_cry"] = f["adult_cry"] | ren
        allk = list(f)
        anyf = np.any([f[k] for k in allk], 0)
        on = np.flatnonzero(episode_starts(anyf, row))
        alerts = []
        for i in on:
            j = i
            while j + 1 < len(anyf) and anyf[j + 1]:
                j += 1
            alerts.append((int(st[i] + 2), sorted({k for k in allk if f[k][i:j + 1].any()})))
        seg = [bool(np.any(f["adult_cry"] & (st < e["end"] + 2) & (st + 2 > e["start"]))) for e in crying]
        wrong = [(a, k) for a, k in alerts if any(e["start"] - 2 <= a <= e["end"] + 4 for e in crying) and ("dog_bark" in k or "scream" in k)]
        out[f"vtv_{env}"] = {"alerts": alerts, "crying_segments_with_crying_label": sum(seg), "voice_labels_on_crying": wrong}
        print(f"VTV {env}: {len(alerts)} alerts; crying segments labelled crying {sum(seg)}/7; dog/scream labels on crying {wrong}", flush=True)
        print("    " + ", ".join(f"{a // 60}:{a % 60:02d} {'+'.join(k)}" for a, k in alerts), flush=True)
    (A.HEADS / "system_strix21_cry3s.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
