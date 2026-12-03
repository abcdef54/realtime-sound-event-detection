"""Event-level evaluation of a detector on the labelled real-life recordings (user decisions 2026-12-01).

- A labelled hazard event is detected if a window fires within D s of the label start (D = 5 s and 10 s). Delay =
  end of the firing window minus the label start. The window must overlap [start, end + 2 s].
  - class-aware recall@D: the window is decided as the labelled hazard. Pairs the model cannot separate yet
    (alarm / siren, scream / adult crying): a window of the other class of the pair also counts if, in that window,
    the labelled class scores >= BOTH_HIGH.
  - class-agnostic recall@D: the window is decided as any hazard (an alert was raised).
  "Detected at any time" drops the delay limit (class-aware).
- Alert precision comes from the user's verdicts (ok / bad / unsure) on the alert episodes. Verdicts are stored under
  the alert onset, and a model change can move an onset by 1-2 s, so a verdict without an exact key match is matched
  to an episode with a common hazard if its time is within 3 s of the onset or inside the episode (+2 s). Each
  verdict is used once.
- Window-level metrics are not reported: one alert per event is what the application needs.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from .store import RecordingStore

MAX_DELAY_S = 5.0
DELAYS = (5.0, 10.0)
LAG_S = 2.0
BOTH_HIGH = 0.9
SWAP = {"alarm": "siren", "siren": "alarm", "scream": "adult_cry", "adult_cry": "scream"}
ENVS = ("hospital", "home")
OUT = Path("research/benchmark_results/real_life_review")


def detection_delays(m: dict, site: str, hazard: str, start: float, end: float) -> dict:
    """Earliest delay (s) of a class-aware ("aware") and of a class-agnostic ("any") detection of the event
    [start, end], or None."""
    hz, w = m["hazards"], m["window_seconds"]
    fired_all, scores = m["decisions"][site]["fired"], m["scores_by_set"][site]
    out = {"aware": None, "any": None}
    for i, st in enumerate(m["window_starts"]):  # windows are in time order, so the first hit is the earliest
        if not (st < end + LAG_S and start < st + w):
            continue
        fired = fired_all[i]
        if any(fired) and out["any"] is None:
            out["any"] = st + w - start
        hit = hazard in hz and fired[hz.index(hazard)]
        if not hit and hazard in SWAP and SWAP[hazard] in hz:
            hit = fired[hz.index(SWAP[hazard])] and scores[i][hz.index(hazard)] >= BOTH_HIGH
        if hit and out["aware"] is None:
            out["aware"] = st + w - start
    return out


def match_verdicts(site: str, eps: list[dict], verdicts: dict, label_map: dict) -> list[str | None]:
    """The user's verdict of each episode, or None."""
    pool = {k: v for k, v in verdicts.items() if k.startswith(site + "@") and v.get("verdict")}
    used, out = set(), []
    for e in eps:
        key = f"{site}@{e['t_on']:.2f}"
        if key in pool:
            used.add(key)
            out.append(pool[key]["verdict"])
        else:
            out.append(None)
    for n, e in enumerate(eps):
        if out[n] is not None:
            continue
        hz = set(e["hazards"])
        cand = [(abs(v["time"] - e["t_on"]), k) for k, v in pool.items() if k not in used
                and {label_map.get(h, h) for h in v.get("hazards") or []} & hz
                and (abs(v["time"] - e["t_on"]) <= 3 or e["span"][0] <= v["time"] <= e["span"][1] + LAG_S)]
        if cand:
            k = min(cand)[1]
            used.add(k)
            out[n] = pool[k]["verdict"]
    return out


def labelled_events(labels: dict, m: dict) -> list[dict]:
    """Hazard events of a recording, with merged classes renamed to the model's hazard."""
    lm = m.get("label_map", {})
    return [{**e, "hazard": lm.get(e["hazard"], e["hazard"])} for e in labels["events"] if e["hazard"] != "other"]


def recall(delays: list[dict]) -> dict:
    found = [x["aware"] for x in delays if x["aware"] is not None]
    out = {"events": len(delays)}
    for lim in DELAYS:
        out[f"class_aware_at_{lim:.0f}s"] = sum(x["aware"] is not None and x["aware"] <= lim for x in delays)
        out[f"class_agnostic_at_{lim:.0f}s"] = sum(x["any"] is not None and x["any"] <= lim for x in delays)
    out["class_aware_any"] = len(found)  # no delay limit: a window overlapping the event or the 2 s after it
    out["class_agnostic_any"] = sum(x["any"] is not None for x in delays)
    for c, name in (("aware", "aware"), ("any", "agnostic")):
        got = [x[c] for x in delays if x[c] is not None]
        out[f"class_{name}_any_median_delay_s"] = round(statistics.median(got), 2) if got else None
        out[f"class_{name}_any_max_delay_s"] = round(max(got), 2) if got else None
    out.update(detected_within_max_delay=out[f"class_aware_at_{MAX_DELAY_S:.0f}s"], detected_any_time=len(found),
               median_delay_s=round(statistics.median(found), 2) if found else None)
    return out


def evaluate(store: RecordingStore, model: str, background_fa: dict | None = None) -> dict:
    """Recall and verdict counts of `model` (its model_<model>.json) over every labelled recording."""
    recs, seconds, windows, unlabelled, name = [], 0.0, 0, [], None
    det = {env: defaultdict(list) for env in ENVS}
    prec = {env: defaultdict(Counter) for env in ENVS}
    totals = {env: Counter() for env in ENVS}
    for slug in store.slugs():
        mf = store.model_file(slug, model)
        if not mf.exists():
            continue
        m = json.loads(mf.read_text())
        name = name or m["model"].removesuffix(" (int8)")
        lab = store.labels_of(slug)
        if lab is None:  # not labelled yet: neither its events nor its alerts can be scored
            unlabelled.append(slug)
            continue
        recs.append(slug)
        seconds += store.meta(slug)["duration"]
        windows += len(m["window_starts"])
        for env in ENVS:
            for ev in labelled_events(lab, m):
                det[env][ev["hazard"]].append(detection_delays(m, env, ev["hazard"], ev["start"], ev["end"]))
            eps = m["episodes"][env]
            for e, v in zip(eps, match_verdicts(env, eps, lab["verdicts"], m.get("label_map", {}))):
                v = v or "unjudged"
                totals[env][v] += 1
                for k in e["hazards"]:
                    prec[env][k][v] += 1
    res = {"model": name, "recordings": len(recs), "minutes": round(seconds / 60, 1), "windows": windows,
           "max_delay_s": MAX_DELAY_S, "delays_s": list(DELAYS), "swap_pairs_both_high": BOTH_HIGH, "env": {}}
    for env in ENVS:
        per = {k: recall(v) for k, v in sorted(det[env].items(), key=lambda kv: (-len(kv[1]), kv[0]))}
        res["env"][env] = {
            "event_recall": {"all": recall([x for v in det[env].values() for x in v]), "per_hazard": per},
            "alert_verdicts": {"all": dict(sorted(totals[env].items())),
                               "per_hazard": {k: dict(sorted(c.items())) for k, c in sorted(prec[env].items())}}}
    res["background_false_alarms_per_hour"] = background_fa
    res["recording_slugs"] = recs
    res["unlabelled_recordings"] = unlabelled
    return res


def pct(a: int, b: int) -> str:
    return f"{a}/{b} ({100 * a / b:.0f}%)" if b else "-"


def precision(c: dict) -> str:
    return pct(c.get("ok", 0), c.get("ok", 0) + c.get("bad", 0))


def report(res: dict) -> str:
    h, o = res["env"]["hospital"], res["env"]["home"]
    lines = [
        f"# Real-life review: event-level results ({res['model']})", "",
        f"Produced by `rsed real-life eval`. Data: {res['recordings']} YouTube recordings "
        f"({res['minutes']} min, {res['windows']} windows of 2 s, hop 1 s), labelled and judged by the user in "
        "the review app (`rsed review real-life`). Recordings the user removed are not included, nor the "
        f"{len(res['unlabelled_recordings'])} prepared but not yet labelled. Labels: `research/real_life_labels/`.", "",
        "Rules (user decisions, 2026-12-01):",
        "- A labelled hazard event counts as detected within D s (D = 5 s and 10 s) if a 2 s window that overlaps the "
        "event (or the 2 s after it) fires within D s of the label start. Delay = end of the first firing window minus "
        "the label start.",
        "- **Class-aware recall@D**: the firing window is decided as the labelled hazard. Two pairs are not yet separable "
        "with the training data (alarm / siren, scream / adult crying): a window of the other class of the pair also "
        f"counts if the labelled class scores >= {res['swap_pairs_both_high']} in that window (both high together).",
        "- **Class-agnostic recall@D**: the firing window is decided as any hazard, i.e. an alert was raised.",
        "- Precision = the user's verdicts on the alerts: ok / (ok + bad). Unsure and unjudged alerts are left out. "
        "Each verdict is stored under its alert onset. If a model change moved the onset by 1-2 s, the verdict is "
        "matched to the alert within 3 s with a common hazard.",
        "- Window-level metrics are not reported. The application needs one timely alert per event, not an alert in "
        "every 2 s window.", "",
        "## Event recall", "",
        "| Hazard | Events | Hospital: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay | "
        "Home: class-aware @5s | @10s | class-agnostic @5s | @10s | median delay |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = [("**all**", h["event_recall"]["all"], o["event_recall"]["all"])] + [
        (k, v, o["event_recall"]["per_hazard"][k]) for k, v in h["event_recall"]["per_hazard"].items()]

    def cells(x):
        md = "-" if x["median_delay_s"] is None else f"{x['median_delay_s']:.1f} s"
        return " | ".join(pct(x[f"class_{c}_at_{d}s"], x["events"]) for c in ("aware", "agnostic") for d in (5, 10)) + f" | {md}"
    for k, a, b in rows:
        lines.append(f"| {k} | {a['events']} | {cells(a)} | {cells(b)} |")
    lines += ["", "## Alert precision (user verdicts)", "",
              "| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |",
              "|---|---|---|---|---|"]
    hz = ["**all**"] + sorted(set(h["alert_verdicts"]["per_hazard"]) | set(o["alert_verdicts"]["per_hazard"]),
                              key=lambda k: (-sum(h["alert_verdicts"]["per_hazard"].get(k, {}).values()), k))
    counts = lambda c: " / ".join(str(c.get(v, 0)) for v in ("ok", "bad", "unsure", "unjudged"))  # noqa: E731
    for k in hz:
        a = h["alert_verdicts"]["all"] if k == "**all**" else h["alert_verdicts"]["per_hazard"].get(k, {})
        b = o["alert_verdicts"]["all"] if k == "**all**" else o["alert_verdicts"]["per_hazard"].get(k, {})
        lines.append(f"| {k} | {counts(a)} | {precision(a)} | {counts(b)} | {precision(b)} |")
    lines += ["", "An alert can carry several hazards, so the per-hazard rows add up to more than the totals.", "",
              "## How to read these numbers", "",
              "- The recordings are film, TV and game clips chosen because they contain hazards, with background "
              "music and acted voices. Precision here says how often an alert on this kind of audio is right. It is "
              "not a false-alarm rate on ordinary background."]
    fa = res.get("background_false_alarms_per_hour")
    if fa:
        lines[-1] += (f" For that, use the dataset numbers of the frozen model: {fa['hospital']:.2f} false alarms per "
                      f"hour on CochlScene Val hospital-like (hospital thresholds), {fa['home']:.2f} per hour on SINS "
                      "test (home thresholds).")
    lines += [f"- There are few events per hazard (1 to {max(x['events'] for x in h['event_recall']['per_hazard'].values())}), "
              "so per-hazard percentages move a lot with one event.",
              "- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.",
              ""]
    return "\n".join(lines)


def write(res: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    (out_dir / "README.md").write_text(report(res))
