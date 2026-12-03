"""Data and listening examples of the 02/12/2026 report: Strix 3.2 on real-world recordings (user request 2026-12-02).

    PYTHONPATH=src .venv-export/bin/python scripts/report_2026_12_02_real_life.py data    # data.json, examples.json
    PYTHONPATH=src .venv-export/bin/python scripts/report_2026_12_02_real_life.py media   # mp3 / png / mp4 excerpts

data:  every number of the page (research/model_timeline/web-reports/2026-12-02/data.json):
       - the real-life recall: scripts/real_life_event_eval.py (class-aware and class-agnostic recall @5 s and @10 s,
         both threshold sets), recordings, minutes, windows, events per class, sources;
       - the dataset benchmark of the frozen model (src/rsed/metadata/hazard_models/strix32_int8_site24h.json,
         results["strix32"], scripts/freeze_strix32.py).
       examples.json: the listening examples, chosen by a fixed rule (pick_examples), with the model's scores and
       decisions sliced from the full-stream run (results/real_life/<slug>/model_pc.json): the decisions shown are
       the ones of the whole recording, not of a re-run on the excerpt.
media: per example an mp3 (peak-normalised for listening; the model heard the original level), the log-mel image the
       model sees (same frontend and colours as the review app) and the silent video, all cut at the excerpt.
       Written to web-reports/2026-12-02/media/, which is NOT committed: the audio and video come from YouTube.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import real_life_event_eval as ev_eval  # noqa: E402

OUT = ROOT / "research/model_timeline/web-reports/2026-12-02"
MEDIA = OUT / "media"
RUNS = ROOT / "results/real_life"
MODEL_FILE = ROOT / "src/rsed/metadata/hazard_models/strix32_int8_site24h.json"  # scripts/freeze_strix32.py
MODEL = "Strix 3.2"
ENVS = ("hospital", "home")
PRE_S, POST_S, MAX_EXCERPT_S = 3.0, 4.0, 22.0


def logit(p: float) -> float:
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))


def source_of(meta: dict) -> str:
    """Where a recording comes from (by its link and file name)."""
    title, url, slug = meta["title"], meta.get("youtube") or "", meta["slug"]
    if "tiengdong" in slug:
        return "sfx"
    if "VTV" in title:
        return "tv"
    if slug.startswith("yt_"):
        return "excerpt"
    if "/shorts/" in url:
        return "film" if "Galaxy" in title or "Gala" in title else "shorts"
    return "video"


def watch_url(meta: dict, t: float) -> str | None:
    """The YouTube link at the excerpt start (a clip's own offset in its source video included)."""
    url = meta.get("youtube")
    if not url:
        return None
    vid = re.search(r"(?:v=|shorts/)([A-Za-z0-9_-]{11})", url)[1]
    base = (meta.get("clip") or {}).get("start", 0)
    return f"https://www.youtube.com/watch?v={vid}&t={int(base + t)}s"


def load(slug: str) -> tuple[dict, dict, dict]:
    d = RUNS / slug
    return (json.loads((d / "meta.json").read_text()), json.loads((d / "model_pc.json").read_text()),
            json.loads((ev_eval.LABELS / f"{slug}.json").read_text()))


# ------------------------------------------------------------------------------------------------ numbers
def as_model(m: dict, k: str) -> str:
    """A label's class in the model (Strix 3.2 merged fireworks into explosion)."""
    return k if k in m["hazards"] else ev_eval.MERGED.get(k, k)


def numbers() -> dict:
    res = ev_eval.evaluate()
    model = json.loads(MODEL_FILE.read_text())["models"][MODEL]
    r = model["results"]["strix32"]
    q, c = r["home_sins_test"], r["hospital_like"]
    # the real-life recall checked in the chat on 2026-12-03 (Strix 3.2, full-stream runs, 353 events after the user's last label)
    h, o = res["env"]["hospital"]["event_recall"]["all"], res["env"]["home"]["event_recall"]["all"]
    assert [h[f"class_{x}_at_{d}s"] for x in ("aware", "agnostic") for d in (5, 10)] == [206, 223, 241, 254], h
    assert [o[f"class_{x}_at_{d}s"] for x in ("aware", "agnostic") for d in (5, 10)] == [265, 284, 300, 313], o

    sources, events_by_source = Counter(), Counter()
    minutes_by_source, video_ids = Counter(), {}
    for slug in res["recording_slugs"]:
        meta, _, lab = load(slug)
        src = source_of(meta)
        sources[src] += 1
        minutes_by_source[src] += meta["duration"] / 60
        events_by_source[src] += sum(e["hazard"] != "other" for e in lab["events"])
        if src == "excerpt":
            video_ids[re.search(r"yt_(.{11})__", slug)[1]] = True
    # events with an alert of another class only (class-agnostic but not class-aware @5 s): which classes fired
    confusions = {env: {} for env in ENVS}
    for slug in res["recording_slugs"]:
        _, m, lab = load(slug)
        hz = m["hazards"]
        for env in ENVS:
            d = m["decisions"][env]
            for e in lab["events"]:
                if e["hazard"] == "other":
                    continue
                e = {**e, "hazard": as_model(m, e["hazard"])}
                dl = ev_eval.detection_delays(m, d, e, env)
                if dl["any"] is None or dl["any"] > 5 or (dl["aware"] is not None and dl["aware"] <= 5):
                    continue
                fired = {hz[j] for i, st in enumerate(m["window_starts"])
                         if st < e["end"] + ev_eval.LAG_S and e["start"] < st + 2 and st + 2 - e["start"] <= 5
                         for j, f in enumerate(d["fired"][i]) if f}
                cc = confusions[env].setdefault(e["hazard"], {"events": 0, "fired": Counter()})
                cc["events"] += 1
                cc["fired"].update(fired)
    confusions = {env: {k: {"events": v["events"], "fired": dict(v["fired"].most_common())} for k, v in cc.items()}
                  for env, cc in confusions.items()}
    thresholds = {env: {k: v[0] for k, v in json.loads((RUNS / res["recording_slugs"][0] / "model_pc.json").read_text())
                        ["thresholds"][env].items()} for env in ENVS}
    pooled = lambda x: [x["pooled8"]["aware"][lv]["any"] for lv in ("loud", "mid", "zero")]  # noqa: E731
    return {
        "model": {"name": MODEL, "backbone": model["backbone"], "frozen": model["frozen"],
                  "hazards": {k: {"source": hh["source"], "rule": hh["rule"]} for k, hh in model["hazards"].items()},
                  "fallback_windows": model["fallback_rule"]["windows"],
                  "arbitration": [{"rename": x["rename"], "to": x["to"], "theta": x["theta"]} for x in model["arbitration"]]},
        "dataset": {
            "quiet": {"name": "SINS test", "hours": q["hours"], "recall8_loud_mid_0db": pooled(q),
                      "per_hazard_loud_mid_0db": q["per_hazard_loud_mid_0db"], "events_loud_mid_0db": q["events_loud_mid_0db"],
                      "false_alarms": q["false_alarms_8"], "false_alarms_per_hour": q["false_alarms_8_per_hour"]},
            "crowded": {"name": "CochlScene Val, hospital-like scenes", "hours": c["val_hours"], "recall8_loud_mid_0db": pooled(c),
                        "per_hazard_loud_mid_0db": c["per_hazard_loud_mid_0db"], "events_loud_mid_0db": c["events_loud_mid_0db"],
                        "false_alarms": c["cochlscene_val_false_alarms_8"], "false_alarm_draws": c["false_alarm_draws"],
                        "false_alarms_per_hour": c["cochlscene_val_false_alarms_8_per_hour"]},
        },
        "real_life": {"recordings": res["recordings"], "minutes": res["minutes"], "windows": res["windows"],
                      "events": res["env"]["hospital"]["event_recall"]["all"]["events"],
                      "sources": {x: {"recordings": sources[x], "minutes": round(minutes_by_source[x], 1),
                                      "events": events_by_source[x]} for x in sources},
                      "excerpt_source_videos": len(video_ids),
                      "recall": {env: res["env"][env]["event_recall"] for env in ENVS},
                      "other_class_only_at_5s": confusions,
                      "swap_pairs": [["alarm", "siren"], ["scream", "adult_cry"]], "both_high": ev_eval.BOTH_HIGH},
        "thresholds": thresholds,
        "delay_limits": {"crowded": {x: c["pooled8"][y]["loud"] for x, y in (("aware", "aware"), ("agnostic", "any"))},
                         "quiet": {x: q["pooled8"][y]["loud"] for x, y in (("aware", "aware"), ("agnostic", "any"))}},
        "precision": precision(),
        "tyto": tyto(),
        "false_alarm_review": false_alarm_review(),
        "threshold_transfer": json.loads((ROOT / "research/benchmark_results/labelled_hazards/strix32/threshold_transfer.json").read_text()),
        "sizes": {n: json.loads((ROOT / f"rsed_c/deployed/{n}_cry4_features.json").read_text())["int8_bytes"] for n in ("strix", "tyto")},
    }


# the user's note on cochl_val_01 says "glass cups hitting together slightly, not breaking" but no button was pressed
REVIEW_FROM_NOTE = {"cochl_val_01_glass_break": "bad"}


def false_alarm_review() -> dict:
    """The user's listening of the 12 Strix 3.2 background false alarms (scripts/false_alarm_review.py,
    research/false_alarm_review_labels): per set, how many are real false alarms, real hazards, or unsure."""
    clips = json.loads((ROOT / "results/false_alarm_review/summary.json").read_text())
    out = {}
    for c in clips:
        lab = json.loads((ROOT / f"research/false_alarm_review_labels/{c['slug']}.json").read_text())
        vs = [v["verdict"] for k, v in lab["verdicts"].items() if k.startswith(c["set"] + "@") and v.get("verdict")]
        v = vs[0] if vs else REVIEW_FROM_NOTE[c["slug"]]
        note = next((x["note"] for x in lab["parts"].values() if x.get("note")), "")
        o = out.setdefault(c["set"], {"counted": 0, "bad": 0, "ok": 0, "unsure": 0, "clips": []})
        o["counted"] += 1
        o[v] += 1
        o["clips"].append({"slug": c["slug"], "scene": c["scene"], "hazards": c["hazards"], "verdict": v, "note": note})
    return out


def precision() -> dict:
    """Alert precision of both models: the user's verdict where one matches the alert, else the one inferred from the
    exhaustive labels (scripts/auto_verdicts.py; it agrees with the user on 95.7 % of the Strix 3.2 alerts the user judged)."""
    a = json.loads((ROOT / "research/benchmark_results/real_life_review/auto_verdicts.json").read_text())
    out = {"agreement": a["Strix 3.2"]["user_vs_inferred"]}
    for m in ("Strix 3.2", "Tyto 3.2"):
        out[m] = {env: {k: v[k] for k in ("ok", "bad", "other_class", "user_ok", "user_bad", "inferred_ok", "inferred_bad",
                                          "inferred_other_class") if k in v} for env, v in a[m]["precision"].items()}
    return out


def tyto() -> dict:
    """Tyto 3.2 (scripts/tyto32.py): dataset results, the real-life recall and its relabelling choice."""
    model = json.loads((ROOT / "src/rsed/metadata/hazard_models/tyto32_int8_site24h.json").read_text())["models"]["Tyto 3.2"]
    r = model["results"]["tyto32"]
    q, c = r["home_sins_test"], r["hospital_like"]
    pooled = lambda x: [x["pooled8"]["aware"][lv]["any"] for lv in ("loud", "mid")]  # noqa: E731
    real = json.loads((ROOT / "research/benchmark_results/real_life_review/tyto32/results.json").read_text())
    assert real["env"]["hospital"]["event_recall"]["all"]["class_aware_at_5s"] == 117, "the Tyto run reported on 2026-12-03"
    return {"dataset": {"quiet": {"recall_loud_mid": pooled(q), "false_alarms": q["false_alarms_8"], "hours": q["hours"],
                                  "false_alarms_per_hour": q["false_alarms_8_per_hour"],
                                  "per_hazard_loud": {k: v[0] for k, v in q["per_hazard_loud_mid_0db"].items()}},
                        "crowded": {"recall_loud_mid": pooled(c), "false_alarms": c["cochlscene_val_false_alarms_8"],
                                    "hours": c["val_hours"], "false_alarms_per_hour": c["cochlscene_val_false_alarms_8_per_hour"],
                                    "per_hazard_loud": {k: v[0] for k, v in c["per_hazard_loud_mid_0db"].items()}}},
            "real_life": {env: real["env"][env]["event_recall"] for env in ENVS},
            "arbitration": model["arbitration"], "arbitration_not_applied": model["arbitration_not_applied"],
            "crying_head_hold_out_ap": model["results"]["heads"]["crying"]["hold_out_ap"]}


# ----------------------------------------------------------------------------------------------- examples
def excerpt_windows(m: dict, a: float, b: float) -> list[dict]:
    w = m["window_seconds"]
    out = []
    for i, st in enumerate(m["window_starts"]):
        if a < st + w <= b + 1e-6:
            sc = m.get("scores_by_set") or {env: m["scores"] for env in ENVS}  # Strix 3.2: per threshold set
            out.append({"t": round(st - a, 3), "s": {env: [round(float(x), 5) for x in sc[env][i]] for env in ENVS},
                        "f": {env: "".join(str(x) for x in m["decisions"][env]["fired"][i]) for env in ENVS},
                        "o": {env: m["decisions"][env]["onset"][i] for env in ENVS}})
    return out


def candidates() -> list[dict]:
    """Every labelled event with what the pick rules need (hospital thresholds)."""
    res = ev_eval.evaluate()
    out = []
    for slug in res["recording_slugs"]:
        meta, m, lab = load(slug)
        hz = m["hazards"]
        d = m["decisions"]["hospital"]
        eps = ev_eval.episodes(m, d)
        verdicts = ev_eval.match_verdicts("hospital", eps, lab["verdicts"])
        thr = {k: v[0] for k, v in m["thresholds"]["hospital"].items()}
        evs = [{**e, "hazard": as_model(m, e["hazard"])} for e in lab["events"] if e["hazard"] != "other"]
        for e in evs:
            k = e["hazard"]
            dl = ev_eval.detection_delays(m, d, e)
            a = max(0.0, e["start"] - PRE_S)
            b = min(meta["duration"], e["end"] + POST_S, a + MAX_EXCERPT_S)
            b = min(max(b, min(meta["duration"], e["start"] + (dl["aware"] or 0) + 2)), a + MAX_EXCERPT_S)
            span = [ep for ep, v in zip(eps, verdicts) if a <= ep["tOn"] <= b]
            vs = [v for ep, v in zip(eps, verdicts) if a <= ep["tOn"] <= b]
            win = [i for i, st in enumerate(m["window_starts"]) if st < e["end"] + 2 and e["start"] < st + 2]
            margin = max((logit(m["scores"][i][hz.index(k)]) - logit(thr[k]) for i in win), default=-99)
            mates = {k} | ({ev_eval.SWAP[k]} if k in ev_eval.SWAP else set())
            others = {hz[j] for i, st in enumerate(m["window_starts"]) if a < st + 2 <= b
                      for j, f in enumerate(d["fired"][i]) if f and hz[j] not in mates}
            out.append({
                "slug": slug, "meta": meta, "event": e, "hazard": k, "a": a, "b": b, "delay": dl,
                "dur": e["end"] - e["start"], "video": bool(meta.get("video")), "margin": margin,
                "verdicts": vs, "alert_hazards": [sorted(ep["hz"]) for ep in span],
                "others_fired": sorted(others),
                "other_labels": [x["hazard"] for x in evs if x is not e and x["start"] < b and a < x["end"]],
                "same_before": any(x is not e and x["hazard"] == k and a - 1 < x["end"] <= e["start"] + 0.5 for x in evs),
            })
    return out


MAIN_COUNT = {"adult_cry": 3, "scream": 3}
FORCED = [("Cc_anh_LNH_CU_HA_xng_pha_cu_ngi_bt_chp_HIM_NGUY_phc_v_nhn_dn_HT_MNH_La_m_VTV", "adult_cry", 333, 363),  # 5:33-6:03
          ("Ch_em_Lan_Ngc_-_Kaity_Nguyn_t_nh_ng_ch_ri_b_trn", "adult_cry", 28.8, 52.8),
          ("Hn_chi_my_ng_hay_nhu_chc_l_xua_t_Xem_Nh_Ma_X_trn_Galaxy_Play", "adult_cry", 1.0, 24.0),
          ("C_gia_nh_ny_phi_tr_gi_t_cho_ti_c_tn_c_ca_mnh_Xem_Qu_Cu_trn_Galaxy_Play", "scream", 41.0, 73.0)]  # the user's choices
FORCED_LAST = {"scream"}  # the user's scream example is the last of its class (adult crying: first)
EXCLUDED = {"Luyn_ging_pht_m_m_thanh_ca_ting_la_ht"}  # replaced at the user's request (2026-12-03)


def pick_examples() -> list[dict]:
    """The fixed selection rule (hospital thresholds, the ones of the target environment):
    representative, one per class (from different recordings where possible): a class-aware detection within 5 s; the user judged an alert in the excerpt
    "ok" and none "bad"; no other alert class in the excerpt; no earlier event of the same class right before it
    (compilations); event 2-15 s; with video; then the clearest score above the threshold.
    more: per class a second detection from another recording (same rule) and the longest class-aware miss
    (@5 s) with video; and alerts the user judged "bad" with no labelled event near them (false alerts)."""
    cand = [c for c in candidates() if c["video"] and c["slug"] not in EXCLUDED]
    picks, used = [], set()

    def good(c):
        return (c["delay"]["aware"] is not None and c["delay"]["aware"] <= 5 and "ok" in c["verdicts"]
                and "bad" not in c["verdicts"] and not c["others_fired"] and not c["same_before"] and 2 <= c["dur"] <= 15)

    # the user's choices (2026-12-03): adult crying / moaning and scream first, three examples each, the first adult
    # crying one chosen by the user; the other classes one example each
    order = ["adult_cry", "scream", "explosion", "glass_break", "alarm", "siren", "baby_cry", "dog_bark"]
    for slug, k, a, b in FORCED:
        meta, m, lab = load(slug)
        ev = next(c for c in cand if c["slug"] == slug and c["hazard"] == k and c["event"]["end"] > a and c["event"]["start"] < b)
        picks.append({**ev, "a": float(a), "b": float(b), "group": "main", "kind": "hit"})
        used.add(slug)
    for k in order:
        have = sum(p["hazard"] == k for p in picks)
        for _ in range(MAIN_COUNT.get(k, 1) - have):
            pool = sorted((c for c in cand if c["hazard"] == k and good(c) and c["slug"] not in used),
                          key=lambda c: (len(c["other_labels"]), -c["margin"]))
            if not pool:  # relax: allow other labelled sounds and other alert classes
                pool = sorted((c for c in cand if c["hazard"] == k and c["slug"] not in used and c["delay"]["aware"] is not None
                               and c["delay"]["aware"] <= 5 and "bad" not in c["verdicts"]), key=lambda c: (len(c["others_fired"]), -c["margin"]))
            if not pool:
                break
            picks.append({**pool[0], "group": "main", "kind": "hit"})
            used.add(pool[0]["slug"])
    forced = {(f[0], f[1]) for f in FORCED}
    def rank(p):  # the user's examples first in their class, except in the classes of FORCED_LAST
        f = (p["slug"], p["hazard"]) in forced
        return f if p["hazard"] in FORCED_LAST else not f
    picks = [p for k in order for p in sorted((q for q in picks if q["hazard"] == k), key=rank)]
    for k in order:
        pool = sorted((c for c in cand if c["hazard"] == k and good(c) and c["slug"] not in used),
                      key=lambda c: (len(c["other_labels"]), -c["margin"]))
        if pool:
            picks.append({**pool[0], "group": "more", "kind": "hit"})
            used.add(pool[0]["slug"])
        miss = sorted((c for c in cand if c["hazard"] == k and (c["delay"]["aware"] is None or c["delay"]["aware"] > 5)
                       and c["dur"] >= 1.5), key=lambda c: (c["slug"] in used, -min(c["dur"], 12)))
        if miss:
            picks.append({**miss[0], "group": "more", "kind": "miss"})
            used.add(miss[0]["slug"])
    picks += false_alerts(used)
    return picks


def false_alerts(used: set, n: int = 3) -> list[dict]:
    res = ev_eval.evaluate()
    out, seen_hz = [], set()
    for slug in res["recording_slugs"]:
        meta, m, lab = load(slug)
        if not meta.get("video"):
            continue
        d = m["decisions"]["hospital"]
        eps = ev_eval.episodes(m, d)
        for ep, v in zip(eps, ev_eval.match_verdicts("hospital", eps, lab["verdicts"])):
            near = [x for x in lab["events"] if x["hazard"] != "other" and x["start"] < ep["span"][1] + 3 and ep["span"][0] - 3 < x["end"]]
            if v != "bad" or near:
                continue
            a = max(0.0, ep["tOn"] - 8)
            b = min(meta["duration"], ep["span"][1] + 4, a + MAX_EXCERPT_S)
            out.append({"slug": slug, "meta": meta, "event": None, "hazard": sorted(ep["hz"])[0], "a": a, "b": b,
                        "group": "more", "kind": "false_alarm", "alert_hazards": [sorted(ep["hz"])], "len": ep["span"][1] - ep["span"][0]})
    out.sort(key=lambda c: (c["slug"] in used, -c["len"]))
    pick = []
    for c in out:
        if c["hazard"] in seen_hz or c["slug"] in used:
            continue
        pick.append(c)
        seen_hz.add(c["hazard"])
        used.add(c["slug"])
        if len(pick) == n:
            break
    return pick


SOURCE_VI = {"film": "trích đoạn phim (Galaxy Play) trên YouTube Shorts", "shorts": "YouTube Shorts",
             "video": "video YouTube", "excerpt": "đoạn cắt từ một video YouTube dài", "tv": "phóng sự truyền hình VTV",
             "sfx": "hiệu ứng âm thanh (tiengdong.com)"}


def examples_doc(picks: list[dict]) -> dict:
    out = []
    for n, p in enumerate(picks, 1):
        meta, m, lab = load(p["slug"])
        a, b = round(p["a"], 2), round(p["b"], 2)
        eid = f"{n:02d}-{p['group']}-{p['kind']}-{p['hazard']}"
        labels = [{"start": round(max(0, x["start"] - a), 2), "end": round(min(b, x["end"]) - a, 2), "hazard": x["hazard"],
                   "note": x.get("note", "")} for x in lab["events"] if x["start"] < b and a < x["end"]]
        out.append({
            "id": eid, "group": p["group"], "kind": p["kind"], "hazard": p["hazard"], "slug": p["slug"],
            "source": source_of(meta), "source_vi": SOURCE_VI[source_of(meta)], "youtube": watch_url(meta, a),
            "start_in_recording": a, "duration": round(b - a, 2), "recording_duration": round(meta["duration"], 1),
            "event": None if p["event"] is None else {"start": round(p["event"]["start"] - a, 2),
                                                       "end": round(min(b, p["event"]["end"]) - a, 2)},
            "labels": labels, "windows": excerpt_windows(m, a, b), "video": bool(meta.get("video")),
        })
    return {"model": f"{MODEL} (int8)", "hazards": json.loads((RUNS / picks[0]["slug"] / "model_pc.json").read_text())["hazards"],
            "examples": out}


# ------------------------------------------------------------------------------------------------- media
def media(doc: dict) -> None:
    import soundfile as sf
    import torch

    from real_life_video import ff, host
    from report_2026_11_30_examples import spectrogram_png
    from rsed.models.frontend import LogMelFrontend
    fe = LogMelFrontend().eval()
    MEDIA.mkdir(parents=True, exist_ok=True)
    for ex in doc["examples"]:
        d = RUNS / ex["slug"]
        pcm = np.load(d / "pcm.npy")
        sr = 32000
        seg = pcm[int(round(ex["start_in_recording"] * sr)):int(round((ex["start_in_recording"] + ex["duration"]) * sr))]
        y = seg.astype(np.float32) / 32768.0
        sf.write(MEDIA / f"{ex['id']}.mp3", y * (0.89 / max(float(np.abs(y).max()), 1e-6)), sr, format="MP3")
        with torch.inference_mode():
            mel = fe(torch.from_numpy(y)[None]).numpy()[0]
        spectrogram_png(MEDIA / f"{ex['id']}.png", mel)
        if ex["video"]:
            ff("-ss", f"{ex['start_in_recording']:.3f}", "-i", host(d / "video.mp4"), "-t", f"{ex['duration']:.3f}", "-an",
               "-vf", "scale='if(gte(iw,ih),-2,360)':'if(gte(iw,ih),360,-2)'", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", host(MEDIA / f"{ex['id']}.mp4"))
        print(f"{ex['id']}: {ex['duration']:.1f} s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["data", "media"])
    a = ap.parse_args()
    if a.stage == "data":
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "data.json").write_text(json.dumps(numbers(), indent=1, ensure_ascii=False) + "\n")
        doc = examples_doc(pick_examples())
        (OUT / "examples.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n")
        for ex in doc["examples"]:
            print(f"{ex['id']:40s} {ex['slug'][:40]:40s} {ex['start_in_recording']:7.1f} +{ex['duration']:4.1f} s  {ex['source']}")
    else:
        media(json.loads((OUT / "examples.json").read_text()))


if __name__ == "__main__":
    main()
