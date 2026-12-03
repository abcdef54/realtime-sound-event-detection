"""Data and listening examples of the 02/12/2026 report: Strix 3.1 on real-world recordings (user request 2026-12-02).

    PYTHONPATH=src .venv-export/bin/python scripts/report_2026_12_02_real_life.py data    # data.json, examples.json
    PYTHONPATH=src .venv-export/bin/python scripts/report_2026_12_02_real_life.py media   # mp3 / png / mp4 excerpts

data:  every number of the page (research/model_timeline/web-reports/2026-12-02/data.json):
       - the real-life recall: scripts/real_life_event_eval.py (class-aware and class-agnostic recall @5 s and @10 s,
         both threshold sets), recordings, minutes, windows, events per class, sources;
       - the dataset benchmark of the frozen model (src/rsed/metadata/hazard_models/strix31_int8_site24h.json,
         results["strix31"]; event counts from research/benchmark_results/labelled_hazards/fallback_length).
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
MODEL_FILE = ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json"
FALLBACK = ROOT / "research/benchmark_results/labelled_hazards/fallback_length/results.json"
LIMITS = ROOT / "research/benchmark_results/labelled_hazards/recall_delay_limits/results.json"  # scripts/recall_delay_limits.py
STRIX31_VARIANT = "3 windows, equal, logit"  # = Strix 3.1 (scripts/freeze_strix31.py)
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
def numbers() -> dict:
    res = ev_eval.evaluate()
    spec = json.loads(MODEL_FILE.read_text())
    model = spec["models"]["Strix 3.1"]
    r31 = model["results"]["strix31"]
    fb = json.loads(FALLBACK.read_text())
    var = fb["variants"][STRIX31_VARIANT]
    assert var["home"]["recall8"] == r31["home_sins_test"]["eight_hazards_loud_mid_0db"]
    assert var["hospital_held_out"]["pooled9"] == r31["hospital_like"]["held_out_pooled_9_loud_mid"]
    # the real-life recall the user saw in the chat on 2026-12-02 (full-stream run)
    h, o = res["env"]["hospital"]["event_recall"]["all"], res["env"]["home"]["event_recall"]["all"]
    assert [h[f"class_{c}_at_{d}s"] for c in ("aware", "agnostic") for d in (5, 10)] == [199, 218, 237, 251], h
    assert [o[f"class_{c}_at_{d}s"] for c in ("aware", "agnostic") for d in (5, 10)] == [261, 280, 299, 311], o

    sources, events_by_source = Counter(), Counter()
    minutes_by_source, video_ids = Counter(), {}
    for slug in res["recording_slugs"]:
        meta, _, lab = load(slug)
        s = source_of(meta)
        sources[s] += 1
        minutes_by_source[s] += meta["duration"] / 60
        events_by_source[s] += sum(e["hazard"] != "other" for e in lab["events"])
        if s == "excerpt":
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
                dl = ev_eval.detection_delays(m, d, e)
                if dl["any"] is None or dl["any"] > 5 or (dl["aware"] is not None and dl["aware"] <= 5):
                    continue
                fired = {hz[j] for i, st in enumerate(m["window_starts"])
                         if st < e["end"] + ev_eval.LAG_S and e["start"] < st + 2 and st + 2 - e["start"] <= 5
                         for j, f in enumerate(d["fired"][i]) if f}
                c = confusions[env].setdefault(e["hazard"], {"events": 0, "fired": Counter()})
                c["events"] += 1
                c["fired"].update(fired)
    confusions = {env: {k: {"events": v["events"], "fired": dict(v["fired"].most_common())} for k, v in c.items()}
                  for env, c in confusions.items()}
    thresholds = {env: {k: v[0] for k, v in json.loads((RUNS / res["recording_slugs"][0] / "model_pc.json").read_text())
                        ["thresholds"][env].items()} for env in ENVS}
    return {
        "model": {"name": "Strix 3.1", "backbone": model["backbone"], "frozen": model["frozen"],
                  "hazards": {k: {"source": h["source"], "rule": h["rule"]} for k, h in model["hazards"].items()},
                  "fallback_windows": model["fallback_rule"]["windows"],
                  "arbitration": [{"rename": a["rename"], "to": a["to"], "theta": a["theta"]} for a in model["arbitration"]]},
        "dataset": {
            "quiet": {"name": "SINS test", "hours": r31["home_sins_test"]["hours"],
                      "recall8_loud_mid_0db": r31["home_sins_test"]["eight_hazards_loud_mid_0db"],
                      "per_hazard_loud_mid_0db": r31["home_sins_test"]["per_hazard_loud_mid_0db"],
                      "false_alarms": r31["home_sins_test"]["false_alarms_9"],
                      "false_alarms_per_hour": r31["home_sins_test"]["false_alarms_9_per_hour"]},
            "crowded": {"name": "CochlScene Val, hospital-like scenes", "hours": r31["hospital_like"]["val_hours"],
                        "recall9_loud_mid": r31["hospital_like"]["held_out_pooled_9_loud_mid"],
                        "per_hazard_loud_mid_0db": var["hospital_held_out"]["per_hazard"],
                        "events_loud_mid_0db": fb["held_out_events_loud_mid_0db"],
                        "false_alarms": r31["hospital_like"]["cochlscene_val_false_alarms_9"],
                        "false_alarm_draws": var["hospital_val"]["fa9_draws"],
                        "false_alarms_per_hour": r31["hospital_like"]["cochlscene_val_false_alarms_9_per_hour"]},
        },
        "real_life": {"recordings": res["recordings"], "minutes": res["minutes"], "windows": res["windows"],
                      "events": res["env"]["hospital"]["event_recall"]["all"]["events"],
                      "sources": {s: {"recordings": sources[s], "minutes": round(minutes_by_source[s], 1),
                                      "events": events_by_source[s]} for s in sources},
                      "excerpt_source_videos": len(video_ids),
                      "recall": {env: res["env"][env]["event_recall"] for env in ENVS},
                      "other_class_only_at_5s": confusions,
                      "swap_pairs": [["alarm", "siren"], ["scream", "adult_cry"]], "both_high": ev_eval.BOTH_HIGH},
        "thresholds": thresholds,
        "delay_limits": delay_limits(),
    }


def delay_limits() -> dict:
    """Dataset recall (loud level) at 5 s / 10 s / no limit, class-aware and class-agnostic (scripts/recall_delay_limits.py)."""
    r = json.loads(LIMITS.read_text())
    q8, qc = r["quiet_sins"]["eight"]["pooled"], r["quiet_sins"]["adult_cry"]["pooled"]
    out = {"crowded9": {}, "quiet8": {}, "quiet9": {}}
    for c in ("aware", "agnostic"):
        out["crowded9"][c] = r["crowded_cochlscene_held_out"]["pooled_mean_over_draws"][c]["loud"]
        out["quiet8"][c] = {k: v[0] / v[1] for k, v in q8[c]["loud"].items()}
        out["quiet9"][c] = {k: (v[0] + qc[c]["loud"][k][0]) / (v[1] + qc[c]["loud"][k][1]) for k, v in q8[c]["loud"].items()}
        for part in out:  # delay of the detected loud events at no limit (crowded: pooled over the 5 draws)
            out[part][c]["delay_any"] = r["delay_any"][c]["loud"][part]
    return out


# ----------------------------------------------------------------------------------------------- examples
def excerpt_windows(m: dict, a: float, b: float) -> list[dict]:
    w = m["window_seconds"]
    out = []
    for i, st in enumerate(m["window_starts"]):
        if a < st + w <= b + 1e-6:
            out.append({"t": round(st - a, 3), "s": [round(float(x), 5) for x in m["scores"][i]],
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
        evs = [e for e in lab["events"] if e["hazard"] != "other"]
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
                "other_labels": [x["hazard"] for x in lab["events"] if x is not e and x["start"] < b and a < x["end"]
                                 and x["hazard"] not in ("other",)],
                "same_before": any(x is not e and x["hazard"] == k and a - 1 < x["end"] <= e["start"] + 0.5 for x in evs),
            })
    return out


def pick_examples() -> list[dict]:
    """The fixed selection rule (hospital thresholds, the ones of the target environment):
    representative, one per class (from different recordings where possible): a class-aware detection within 5 s; the user judged an alert in the excerpt
    "ok" and none "bad"; no other alert class in the excerpt; no earlier event of the same class right before it
    (compilations); event 2-15 s; with video; then the clearest score above the threshold.
    more: per class a second detection from another recording (same rule) and the longest class-aware miss
    (@5 s) with video; and alerts the user judged "bad" with no labelled event near them (false alerts)."""
    cand = [c for c in candidates() if c["video"]]
    picks, used = [], set()

    def good(c):
        return (c["delay"]["aware"] is not None and c["delay"]["aware"] <= 5 and "ok" in c["verdicts"]
                and "bad" not in c["verdicts"] and not c["others_fired"] and not c["same_before"] and 2 <= c["dur"] <= 15)

    order = ["explosion", "glass_break", "scream", "adult_cry", "alarm", "siren", "baby_cry", "fireworks", "dog_bark"]
    for k in order:
        pool = sorted((c for c in cand if c["hazard"] == k and good(c)),
                      key=lambda c: (c["slug"] in used, len(c["other_labels"]), -c["margin"]))  # one class per recording if possible
        if not pool:  # relax: allow other labelled sounds and other alert classes
            pool = sorted((c for c in cand if c["hazard"] == k and c["delay"]["aware"] is not None and c["delay"]["aware"] <= 5
                           and "bad" not in c["verdicts"]), key=lambda c: (len(c["others_fired"]), -c["margin"]))
        best = pool[0]
        picks.append({**best, "group": "main", "kind": "hit"})
        used.add(best["slug"])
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
    return {"model": "Strix 3.1 (int8)", "hazards": json.loads((RUNS / picks[0]["slug"] / "model_pc.json").read_text())["hazards"],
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
