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

from ..recordings import RecordingStore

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
        if key in pool and key not in used:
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


def review_key(site, episode):
    """Bind a review to the exact onset, span and sounds rather than nearby alerts."""
    return json.dumps([site, episode["t_on"], episode["span"], sorted(episode["hazards"])],
                      separators=(",", ":"))


def recording_votes(labels, model, site, document):
    episodes = document["episodes"][site]
    votes = match_verdicts(site, episodes, labels.get("verdicts", {}), document.get("label_map", {}))
    saved = labels.get("run_verdicts", {}).get(model, {})
    return [saved.get(review_key(site, episode), v) for episode, v in zip(episodes, votes)]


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


def recorded_sites(model: dict) -> tuple[str, ...]:
    """Available sites, with the usual evaluation order for home and hospital."""
    decisions = model["decisions"]
    return tuple(site for site in dict.fromkeys((*ENVS, *decisions)) if site in decisions)


def evaluate(store: RecordingStore, model: str, background_fa: dict | None = None) -> dict:
    """Recall and verdict counts of `model` (its model_<model>.json) over every labelled recording."""
    recs, seconds, windows, unlabelled, name = [], 0.0, 0, [], None
    det = defaultdict(lambda: defaultdict(list))
    prec = defaultdict(lambda: defaultdict(Counter))
    totals = defaultdict(Counter)
    for slug in store.slugs():
        mf = store.model_file(slug, model)
        if not mf.exists():
            continue
        m = json.loads(mf.read_text(encoding="utf-8"))
        name = name or m["model"].removesuffix(" (int8)")
        lab = store.labels_of(slug)
        if lab is None:  # not labelled yet: neither its events nor its alerts can be scored
            unlabelled.append(slug)
            continue
        recs.append(slug)
        seconds += store.meta(slug)["duration"]
        windows += len(m["window_starts"])
        for env in recorded_sites(m):
            delays = det[env]
            for ev in labelled_events(lab, m):
                delays[ev["hazard"]].append(detection_delays(m, env, ev["hazard"], ev["start"], ev["end"]))
            eps = m["episodes"][env]
            for e, v in zip(eps, recording_votes(lab, model, env, m)):
                v = v or "unjudged"
                totals[env][v] += 1
                for k in e["hazards"]:
                    prec[env][k][v] += 1
    res = {"model": name, "recordings": len(recs), "minutes": round(seconds / 60, 1), "windows": windows,
           "max_delay_s": MAX_DELAY_S, "delays_s": list(DELAYS), "swap_pairs_both_high": BOTH_HIGH, "env": {}}
    for env in tuple(det) or ENVS:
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


def summary(res: dict) -> str:
    """A few lines for the terminal: event recall (class-aware / any hazard, 5 s and 10 s) and the share of the
    alerts the user judged that were right."""
    lines = [f"{res['model']}: {res['recordings']} recordings, {res['minutes']} min"]
    for env, result in res["env"].items():
        e, v = result["event_recall"]["all"], result["alert_verdicts"]["all"]
        rec = ", ".join(f"{c} @{d}s {pct(e[f'class_{c}_at_{d}s'], e['events'])}" for c in ("aware", "agnostic") for d in (5, 10))
        lines.append(f"  {env} thresholds: recall {rec}; alerts the user judged ok {precision(v)} "
                     "(precision with inferred verdicts: rsed real-life verdicts)")
    return "\n".join(lines)


def write(res: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
