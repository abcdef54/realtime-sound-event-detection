"""Alert verdicts inferred from the labels, checked against the user's own verdicts (user question 2026-12-03).

The real-life recordings are labelled exhaustively (every hazard event the user heard), so an alert episode can be
judged from the labels alone:
  ok           it overlaps (episode span + 2 s) a labelled event of one of its hazards (merged classes count as their
               hazard; alarm/siren and scream/adult crying count for each other, as in the class-aware recall)
  other_class  it overlaps a labelled hazard event, but of another class only
  bad          it overlaps no labelled hazard event
A model's precision then uses the user's verdict where one matches the alert, else the inferred one.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

from .evaluate import ENVS, LAG_S, labelled_events, recording_votes, recorded_sites
from ..recordings import RecordingStore

PAIRS = {"alarm": {"siren"}, "siren": {"alarm"}, "scream": {"adult_cry"}, "adult_cry": {"scream"}}


def inferred(ep: dict, events: list[dict]) -> str:
    near = [e for e in events if e["start"] < ep["span"][1] + LAG_S and ep["span"][0] < e["end"]]
    if not near:
        return "bad"
    kinds = {e["hazard"] for e in near}
    return "ok" if any(h in kinds or PAIRS.get(h, set()) & kinds for h in ep["hazards"]) else "other_class"


def sound_verdicts(episode: dict, verdict: str | None, events: list[dict]):
    """Count one prediction per sound. A positive review of a multi-sound alert
    cannot tell us which sound was right, so check each against the labels.
    """
    for hazard in episode["hazards"]:
        if verdict in ("bad", "other_class") or (verdict == "ok" and len(episode["hazards"]) == 1):
            yield hazard, verdict
        else:
            yield hazard, inferred({**episode, "hazards": [hazard]}, events)


def compare(store: RecordingStore, models: list[str], *, by_sound: bool = False) -> dict:
    """Per model: agreement of the inferred verdict with the user's, and the precision with inferred verdicts filling
    the gaps. Only recordings that every model ran on and the user labelled."""
    slugs = [s for s in store.slugs() if store.labels_of(s) and all(store.model_file(s, m).exists() for m in models)]
    res = {}
    for model in models:
        agree, tally, name = Counter(), defaultdict(Counter), None
        sounds = defaultdict(lambda: defaultdict(Counter))
        for slug in slugs:
            m = json.loads(store.model_file(slug, model).read_text(encoding="utf-8"))
            name = name or m["model"].removesuffix(" (int8)")
            lab = store.labels_of(slug)
            events = labelled_events(lab, m)
            for env in recorded_sites(m):
                counts = tally[env]
                eps = m["episodes"][env]
                for e, v in zip(eps, recording_votes(lab, model, env, m)):
                    auto = inferred(e, events)
                    if v in ("ok", "bad", "other_class"):
                        agree[(v, auto)] += 1
                    final = v if v in ("ok", "bad", "other_class") else auto
                    counts[f"{'user' if v in ('ok', 'bad', 'other_class') else 'inferred'}_{final}"] += 1
                    counts[final] += 1
                    if by_sound:
                        for key, outcome in sound_verdicts(e, v, events):
                            sounds[env][key][outcome] += 1

        def judged(t):
            return max(1, t["ok"] + t["bad"] + t["other_class"])

        if not tally:
            tally.update({env: Counter() for env in ENVS})
        res[name] = {"user_vs_inferred": {f"user {a} / inferred {b}": n for (a, b), n in sorted(agree.items())},
                     "precision": {env: {**dict(sorted(t.items())), "ok_share": t["ok"] / judged(t),
                                         "ok_or_other_share": (t["ok"] + t["other_class"]) / judged(t)}
                                   for env, t in tally.items()}}
        if by_sound:
            res[name]["sounds"] = sounds
    return res
