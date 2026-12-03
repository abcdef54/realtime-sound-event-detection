"""Alert verdicts inferred from the labels, checked against the user's own verdicts (user question 2026-12-03).

The real-life recordings are labelled exhaustively (every hazard event the user heard). So an alert episode can be
judged from the labels alone:
  ok           it overlaps (window span + 2 s) a labelled event of one of its hazards (fireworks counts as explosion;
               alarm/siren and scream/adult crying count for each other, as the class-aware recall)
  other class  it overlaps a labelled hazard event, but of another class only
  bad          it overlaps no labelled hazard event
Check: on the Strix 3.2 alerts the user judged (ok / bad), how often does this rule agree with the user?
Then a model's precision = the user's verdict where one matches the alert (real_life_event_eval.match_verdicts),
else the inferred one.

    PYTHONPATH=src .venv/bin/python scripts/auto_verdicts.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import real_life_event_eval as ev  # noqa: E402

RUNS = {"Strix 3.2": ROOT / "results/real_life", "Tyto 3.2": ROOT / "results/real_life_tyto32"}
OUT = ROOT / "research/benchmark_results/real_life_review/auto_verdicts.json"
PAIRS = {"alarm": {"siren"}, "siren": {"alarm"}, "scream": {"adult_cry"}, "adult_cry": {"scream"}}


def inferred(ep: dict, labels: list[dict]) -> str:
    near = [e for e in labels if e["start"] < ep["span"][1] + ev.LAG_S and ep["span"][0] < e["end"]]
    if not near:
        return "bad"
    kinds = {ev.MERGED.get(e["hazard"], e["hazard"]) for e in near}
    ok = any(h in kinds or PAIRS.get(h, set()) & kinds for h in ep["hz"])
    return "ok" if ok else "other_class"


def main() -> None:
    slugs = ev.evaluate()["recording_slugs"]
    res = {}
    for model, runs in RUNS.items():
        agree, tally = Counter(), {env: Counter() for env in ev.ENVS}
        for slug in slugs:
            m = json.loads((runs / slug / "model_pc.json").read_text())
            lab = json.loads((ev.LABELS / f"{slug}.json").read_text())
            labels = [e for e in lab["events"] if e["hazard"] != "other"]
            for env in ev.ENVS:
                eps = ev.episodes(m, m["decisions"][env])
                for e, v in zip(eps, ev.match_verdicts(env, eps, lab["verdicts"])):
                    auto = inferred(e, labels)
                    if v in ("ok", "bad"):
                        agree[(v, auto)] += 1
                    final = v if v in ("ok", "bad") else auto
                    tally[env][f"{'user' if v in ('ok', 'bad') else 'inferred'}_{final}"] += 1
                    tally[env][final] += 1
        res[model] = {"user_vs_inferred": {f"user {a} / inferred {b}": n for (a, b), n in sorted(agree.items())},
                      "precision": {env: {**dict(t), "ok_share": t["ok"] / max(1, t["ok"] + t["bad"] + t["other_class"]),
                                          "ok_or_other_share": (t["ok"] + t["other_class"]) / max(1, t["ok"] + t["bad"] + t["other_class"])}
                                    for env, t in tally.items()}}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
