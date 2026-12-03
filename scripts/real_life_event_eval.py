"""Event-level evaluation of the current model on the reviewed real-life recordings (user decisions 2026-12-01).

Inputs:
- the model outputs of scripts/real_life_run.py (results/real_life/<slug>/model_pc.json; 2 s windows, 1 s hop);
- the user's labels and alert verdicts from tools/real_life_review (research/real_life_labels/<slug>.json).

Rules:
- A labelled hazard event is detected if a window fires within D s of the label start (D = 5 s and 10 s,
  user decisions 2026-12-01). Delay = end of the firing window minus the label start. The window must overlap
  [start, end + 2 s].
  - class-aware recall@D: the window is decided as the labelled hazard. Pairs the model cannot separate yet
    (alarm/siren, scream/adult crying): a window of the other class of the pair also counts if, in that window,
    the labelled class scores >= BOTH_HIGH.
  - class-agnostic recall@D: the window is decided as any hazard (an alert was raised).
  "Detected at any time" drops the delay limit (class-aware).
- Alert precision comes from the user's verdicts (ok / bad / unsure) on alert episodes, with the episodes as the app
  builds them. Verdicts are stored under the alert onset, and a model change can move an onset by 1-2 s. So a
  verdict without an exact key match is matched to an episode with a common hazard if its time is within 3 s of the
  onset or inside the episode (+2 s). Each verdict is used once.
- Window-level metrics are not reported: one alert per event is what the application needs.

    PYTHONPATH=src .venv/bin/python scripts/real_life_event_eval.py
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import os  # noqa: E402
RUNS = Path(os.environ.get("RSED_REAL_RUNS", ROOT / "results/real_life"))  # Tyto 3.2: results/real_life_tyto32
LABELS = ROOT / "research/real_life_labels"
MODEL_FILE = Path(os.environ.get("RSED_REAL_MODEL", ROOT / "src/rsed/metadata/hazard_models/strix32_int8_site24h.json"))
OUT = Path(os.environ.get("RSED_REAL_OUT", ROOT / "research/benchmark_results/real_life_review"))
MAX_DELAY_S = 5.0
DELAYS = (5.0, 10.0)
LAG_S = 2.0
BOTH_HIGH = 0.9
SWAP = {"alarm": "siren", "siren": "alarm", "scream": "adult_cry", "adult_cry": "scream"}
MERGED = {"fireworks": "explosion"}  # labels of a class the model merged into another (Strix 3.2)
ENVS = ("hospital", "home")


def episodes(m: dict, d: dict) -> list[dict]:
    """Alert episodes exactly as tools/real_life_review/app.js builds them."""
    out, cur = [], None
    for i, _ in enumerate(m["window_starts"]):
        fired = d["fired"][i]
        if d["onset"][i]:
            cur = {"i0": i, "i1": i, "hz": set()}
            out.append(cur)
        if cur and any(fired):
            cur["i1"] = i
            cur["hz"] |= {m["hazards"][j] for j, f in enumerate(fired) if f}
        if not any(fired):
            cur = None
    w, st = m["window_seconds"], m["window_starts"]
    return [{"tOn": st[e["i0"]] + w, "span": (st[e["i0"]], st[e["i1"]] + w), "hz": e["hz"]} for e in out]


def detection_delays(m: dict, d: dict, ev: dict, env: str = "hospital") -> dict:
    """Earliest delay (s) of a class-aware ("aware") and of a class-agnostic ("any") detection, or None."""
    hz, w = m["hazards"], m["window_seconds"]
    k = ev["hazard"]
    out = {"aware": None, "any": None}
    for i, st in enumerate(m["window_starts"]):  # windows are in time order, so the first hit is the earliest
        if not (st < ev["end"] + LAG_S and ev["start"] < st + w):
            continue
        fired = d["fired"][i]
        if any(fired) and out["any"] is None:
            out["any"] = st + w - ev["start"]
        hit = fired[hz.index(k)]
        if not hit and k in SWAP:
            sc = (m.get("scores_by_set") or {}).get(env, m["scores"])  # Strix 3.2: per threshold set
            hit = fired[hz.index(SWAP[k])] and sc[i][hz.index(k)] >= BOTH_HIGH
        if hit and out["aware"] is None:
            out["aware"] = st + w - ev["start"]
    return out


def match_verdicts(env: str, eps: list[dict], verdicts: dict) -> list[str | None]:
    pool = {k: v for k, v in verdicts.items() if k.startswith(env + "@") and v.get("verdict")}
    used, out = set(), []
    for e in eps:
        key = f"{env}@{e['tOn']:.2f}"
        if key in pool:
            used.add(key)
            out.append(pool[key]["verdict"])
            continue
        out.append(None)
    for n, e in enumerate(eps):
        if out[n] is not None:
            continue
        cand = [(abs(v["time"] - e["tOn"]), k) for k, v in pool.items() if k not in used
                and {MERGED.get(h, h) for h in v.get("hazards") or []} & e["hz"]
                and (abs(v["time"] - e["tOn"]) <= 3 or e["span"][0] <= v["time"] <= e["span"][1] + LAG_S)]
        if cand:
            k = min(cand)[1]
            used.add(k)
            out[n] = pool[k]["verdict"]
    return out


def evaluate() -> dict:
    spec = json.loads(MODEL_FILE.read_text())
    name = next(iter(spec["models"]))
    model = spec["models"][name]
    recs, seconds, windows, unlabelled = [], 0.0, 0, []
    det = {env: defaultdict(list) for env in ENVS}
    prec = {env: defaultdict(Counter) for env in ENVS}
    totals = {env: Counter() for env in ENVS}
    for mf in sorted(RUNS.glob("*/model_pc.json")):
        slug = mf.parent.name
        m = json.loads(mf.read_text())
        assert m["model"].startswith(name), (slug, m["model"])
        lab_file = LABELS / f"{slug}.json"
        if not lab_file.exists():  # not labelled yet: neither its events nor its alerts can be scored
            unlabelled.append(slug)
            continue
        lab = json.loads(lab_file.read_text())
        recs.append(slug)
        seconds += json.loads((mf.parent / "meta.json").read_text())["duration"]
        windows += len(m["window_starts"])
        for env in ENVS:
            d = m["decisions"][env]
            for ev in lab["events"]:
                if ev["hazard"] != "other":
                    if ev["hazard"] not in m["hazards"]:
                        ev = {**ev, "hazard": MERGED[ev["hazard"]]}
                    det[env][ev["hazard"]].append(detection_delays(m, d, ev, env))
            eps = episodes(m, d)
            for e, v in zip(eps, match_verdicts(env, eps, lab["verdicts"])):
                v = v or "unjudged"
                totals[env][v] += 1
                for k in e["hz"]:
                    prec[env][k][v] += 1

    def recall(delays):
        found = [x["aware"] for x in delays if x["aware"] is not None]
        out = {"events": len(delays)}
        for lim in DELAYS:
            out[f"class_aware_at_{lim:.0f}s"] = sum(x["aware"] is not None and x["aware"] <= lim for x in delays)
            out[f"class_agnostic_at_{lim:.0f}s"] = sum(x["any"] is not None and x["any"] <= lim for x in delays)
        out["class_aware_any"] = len(found)  # no delay limit: a window overlapping the event or the 2 s after it
        out["class_agnostic_any"] = sum(x["any"] is not None for x in delays)
        for c in ("aware", "any"):
            got = [x[c] for x in delays if x[c] is not None]
            name = "aware" if c == "aware" else "agnostic"
            out[f"class_{name}_any_median_delay_s"] = round(statistics.median(got), 2) if got else None
            out[f"class_{name}_any_max_delay_s"] = round(max(got), 2) if got else None
        out.update(detected_within_max_delay=out[f"class_aware_at_{MAX_DELAY_S:.0f}s"], detected_any_time=len(found),
                   median_delay_s=round(statistics.median(found), 2) if found else None)
        return out

    res = {"model": name, "recordings": len(recs), "minutes": round(seconds / 60, 1), "windows": windows,
           "max_delay_s": MAX_DELAY_S, "delays_s": list(DELAYS), "swap_pairs_both_high": BOTH_HIGH, "env": {}}
    for env in ENVS:
        per = {k: recall(v) for k, v in sorted(det[env].items(), key=lambda kv: -len(kv[1]))}
        res["env"][env] = {
            "event_recall": {"all": recall([x for v in det[env].values() for x in v]), "per_hazard": per},
            "alert_verdicts": {"all": dict(totals[env]), "per_hazard": {k: dict(c) for k, c in prec[env].items()}}}
    r = next(v for k, v in model["results"].items() if k.replace(".", "") == name.lower().replace(" ", "").replace(".", ""))
    pick = lambda d, stem: next(v for k, v in d.items() if k.startswith(stem) and k.endswith("_per_hour"))  # noqa: E731
    res["background_false_alarms_per_hour"] = {
        "hospital_cochlscene_val": pick(r["hospital_like"], "cochlscene_val_false_alarms_"),
        "home_sins_test": pick(r["home_sins_test"], "false_alarms_")}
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
        f"Produced by `scripts/real_life_event_eval.py`. Data: {res['recordings']} YouTube recordings "
        f"({res['minutes']} min, {res['windows']} windows of 2 s, hop 1 s), labelled and judged by the user in "
        "`tools/real_life_review`. Recordings the user removed are not included, nor the "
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
    for k, a, b in rows:
        def cells(x):
            md = "-" if x["median_delay_s"] is None else f"{x['median_delay_s']:.1f} s"
            return " | ".join(pct(x[f"class_{c}_at_{d}s"], x["events"]) for c in ("aware", "agnostic") for d in (5, 10)) + f" | {md}"
        lines.append(f"| {k} | {a['events']} | {cells(a)} | {cells(b)} |")
    lines += ["", "## Alert precision (user verdicts)", "",
              "| Hazard | Hospital: ok / bad / unsure / unjudged | precision | Home: ok / bad / unsure / unjudged | precision |",
              "|---|---|---|---|---|"]
    hz = ["**all**"] + sorted(set(h["alert_verdicts"]["per_hazard"]) | set(o["alert_verdicts"]["per_hazard"]),
                              key=lambda k: -sum(h["alert_verdicts"]["per_hazard"].get(k, {}).values()))
    for k in hz:
        a = h["alert_verdicts"]["all"] if k == "**all**" else h["alert_verdicts"]["per_hazard"].get(k, {})
        b = o["alert_verdicts"]["all"] if k == "**all**" else o["alert_verdicts"]["per_hazard"].get(k, {})
        f = lambda c: " / ".join(str(c.get(v, 0)) for v in ("ok", "bad", "unsure", "unjudged"))
        lines.append(f"| {k} | {f(a)} | {precision(a)} | {f(b)} | {precision(b)} |")
    fa = res["background_false_alarms_per_hour"]
    lines += ["", "An alert can carry several hazards, so the per-hazard rows add up to more than the totals.", "",
              "## How to read these numbers", "",
              "- The recordings are film, TV and game clips chosen because they contain hazards, with background "
              "music and acted voices. Precision here says how often an alert on this kind of audio is right. It is "
              "not a false-alarm rate on ordinary background. For that, use the frozen numbers: "
              f"{fa['hospital_cochlscene_val']:.2f} false alarms per hour on CochlScene Val hospital-like "
              f"(hospital thresholds), {fa['home_sins_test']:.2f} per hour on SINS test (home thresholds).",
              f"- There are few events per hazard (1 to {max(x['events'] for x in h['event_recall']['per_hazard'].values())}), "
              "so per-hazard percentages move a lot with one event.",
              "- Some clips (the VTV ones) were also used while developing the model, so they are not a clean test set.",
              ""]
    return "\n".join(lines)


def main() -> None:
    res = evaluate()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
    (OUT / "README.md").write_text(report(res))
    print(report(res))


if __name__ == "__main__":
    main()
