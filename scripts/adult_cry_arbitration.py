"""Label arbitration between the crying add-on and the frozen Strix 2 voice-like hazards (dog bark, scream).

On the VTV clip a woman crying (6:07-6:36) raised a frozen Strix 2 "dog bark" alert. Rule tested: a window where
dog bark or scream fires is relabelled "adult crying" when the crying head's score in that window is >= theta.
Thresholds and alerts of Strix 2 are unchanged, only the label. Measured, for each theta:
  gain  crying test events (SINS test with home thresholds, CochlScene Test hospital-like with draw 2) on which
        dog bark / scream fired and that would now be called crying
  cost  real dog bark / scream test events (same backgrounds and thresholds) whose detection would be relabelled
        crying (all of their firing windows over theta)
  VTV   the dog bark / scream alerts of the real clip that would be relabelled

    PYTHONPATH=src .venv/bin/python scripts/adult_cry_arbitration.py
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

THETAS = (0.5, 0.8, 0.9, 0.95)
VOICE = ("dog_bark", "scream")


def in_event(start_s, row, onset, offset):
    return (start_s < offset[row] + 2.0) & (start_s + 2.0 > onset[row])


def main() -> None:
    from rsed.hazard_head import LinearHead
    from rsed.hazard_mix import HazardWindows
    import hazard_heads_int8_experiment as E
    spec = json.loads(A.FROZEN.read_text())["models"]["Strix 2"]
    keys = list(spec["hazards"])
    hosp = json.loads(A.HOSP_JSON.read_text())["Strix 2 int8"][A.HOSPITAL_DRAW]["thresholds"]
    head = LinearHead.load(A.HEADS / "strix_int8.npz")
    cry_of = lambda raw: 1 / (1 + np.exp(-head.logits(A.E_meta("strix")(raw))[:, 0]))  # noqa: E731
    out = {}
    for env, cry_part, other_part, scenes, thr in (
            ("quiet (SINS test, home thresholds)", "sins_test", "sins_8k_test_mix_w2_h1", None, None),
            ("crowded (CochlScene Test, hospital draw 2)", "cochl_test", "cochl_full_test_mix_w2_h1", A.SCENES, hosp)):
        res = {}
        # gain: crying events
        rows, w = A.load_part(cry_part)
        f8 = A.frozen_fired("strix", w["strix"], w["row"], thr)
        c = cry_of(w["strix"])
        inev = in_event(w["start_s"], w["row"], w["onset"], w["offset"])
        vi = [keys.index(k) for k in VOICE]
        voice = f8[:, vi].any(1) & inev
        got = np.zeros(len(rows), bool)
        np.logical_or.at(got, w["row"], voice)
        # other events: the frozen detector's own firing windows on its event
        hw = HazardWindows.load(ROOT / f"cache/v6/hazards_mn04_{other_part}.npz")
        keep = np.array([r.scene in scenes for r in hw.rows]) if scenes else np.ones(len(hw.rows), bool)
        sub = "_hospital" if scenes else ""
        with np.load(E.FEAT / f"feat_{other_part}{sub}.npz") as z:
            raw_o = z["strix"]
        hw = hw.select_rows(keep)
        fo = A.frozen_fired("strix", raw_o, hw.row, thr)
        co = cry_of(raw_o)
        ino = in_event(hw.start_s, hw.row, hw.onset, hw.offset)
        okeys = np.array([r.hazard for r in hw.rows])
        for theta in THETAS:
            relab = np.zeros(len(rows), bool)
            np.logical_or.at(relab, w["row"], voice & (c >= theta))
            r = {"crying_events_with_voice_alert": int(got.sum()), "of_them_relabelled_crying": int((relab & got).sum())}
            for k in VOICE:
                j = keys.index(k)
                own = fo[:, j] & ino
                det = np.zeros(len(hw.rows), bool)
                np.logical_or.at(det, hw.row, own)
                keepl = np.zeros(len(hw.rows), bool)  # some firing window stays below theta -> label kept
                np.logical_or.at(keepl, hw.row, own & (co < theta))
                m = okeys == k
                r[f"{k}_events_detected"] = int((det & m).sum())
                r[f"{k}_detections_relabelled"] = int((det & ~keepl & m).sum())
            res[f"{theta}"] = r
            print(f"{env} theta {theta}: crying events relabelled {r['of_them_relabelled_crying']}/{r['crying_events_with_voice_alert']}"
                  f" | real dog barks lost {r['dog_bark_detections_relabelled']}/{r['dog_bark_events_detected']}, "
                  f"screams lost {r['scream_detections_relabelled']}/{r['scream_events_detected']}", flush=True)
        out[env] = res
    # VTV
    m = json.loads((ROOT / f"results/real_life/{A.VTV}/model_pc.json").read_text())
    st = np.array(m["window_starts"])
    c = np.array([s[m["hazards"].index("adult_cry")] for s in m["scores"]])
    vtv = {}
    for sname in ("hospital", "home"):
        fired = np.array(m["decisions"][sname]["fired"])
        for theta in THETAS:
            hits = [(int(st[i] + 2), k) for k in VOICE for i in np.flatnonzero(fired[:, m["hazards"].index(k)])]
            rel = [(t, k) for (t, k) in hits if c[np.searchsorted(st + 2, t)] >= theta]
            vtv[f"{sname} {theta}"] = {"voice_windows": hits, "relabelled": rel}
        print(f"VTV {sname}: dog bark / scream windows {vtv[f'{sname} 0.9']['voice_windows']}; relabelled at theta 0.9: "
              f"{vtv[f'{sname} 0.9']['relabelled']}", flush=True)
    out["vtv"] = vtv
    (A.HEADS / "arbitration.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
