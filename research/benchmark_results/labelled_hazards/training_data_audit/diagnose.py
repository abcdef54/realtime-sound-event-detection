"""Why Strix 3.6 misses events of the real recordings: every labelled event, hospital thresholds, each miss sorted
into one group, so the training-data change is chosen by the misses instead of by guess.

Per event (Strix 3.6 with its own rules; thresholds of the hospital device draw):
  caught_at    the smallest budget of BUDGET_LADDER (alarms/day/hazard) that catches it within 5 s
  ebr_db       estimated on the renderer's scale (rsed.hazards.mixtures): the event's loudest 0.4 s (BS.1770 momentary,
               K-weighted power of the labelled interval minus the background's mean power) against the gated loudness
               of the background = the 5 s before the event outside every labelled interval (else the 5 s after it)
  other_fired  hazards whose alert fired in the event's timely windows when its own did not
  similarity   highest cosine similarity between the event's timely dymn20 windows and its class's positive training
               windows (CochlScene Train hazard mixtures, adult and baby crying mixtures); the same for the CochlScene
               Test mixtures is the reference of an event the training data covers
Groups of a miss at budget 1 and 2, the first that applies (fixed before the table was read), and the data change each
one points to:
  low_ebr     ebr below the class's lowest training EBR      -> render the class below its floor
  confused    another hazard fired                           -> class boundaries and labels (e.g. adult crying against
                                                                scream, laughter, speech)
  near        caught at <= NEAR_BUDGET alarms/day            -> the background side: hard negatives
  silent      the rest                                       -> coverage: more or different event clips of the class
A change is worth running only if its group can give back >= 18 events (5 points of 355).

Run: .venv/bin/python research/benchmark_results/labelled_hazards/training_data_audit/diagnose.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "listener_context"))
import teacher as T  # noqa: E402  (puts zero_shot_listener on the path)
import context_analyse as C  # noqa: E402
import analyse as zsa  # noqa: E402
from rsed.build.splits import HOSPITAL_DRAW  # noqa: E402
from rsed.hazards.classes import by_key  # noqa: E402
from rsed.hazards.mixtures import SR, _k_weighted, background_loudness  # noqa: E402
from rsed.reallife.evaluate import LAG_S  # noqa: E402
from rsed.recordings import RecordingStore  # noqa: E402

KEYS = T.KEYS
BUDGET_LADDER = (1, 2, 4, 8, 16, 32)
NEAR_BUDGET = 8
GROUPS = ("low_ebr", "confused", "near", "silent")
CONTEXT_S, GAP_S, MIN_BG_S = 5.0, 0.2, 1.0
EBR_FLOOR_DB = -30.0
POSITIVE_PARTS = {"train_mix": None, "dev_baby": "baby_cry", "dev_cry": "adult_cry"}


def timely(starts: np.ndarray, start: float, end: float) -> np.ndarray:
    """Windows that can detect the event within 5 s (rsed.reallife.evaluate.detection_delays)."""
    return (starts < end + LAG_S) & (start < starts + 2.0) & (starts + 2.0 - start <= 5.0)


def estimate_ebr(y: np.ndarray, z: np.ndarray, start: float, end: float, busy: np.ndarray) -> tuple[float, str]:
    """(EBR dB, where the background came from) of the labelled interval; `busy` marks labelled samples."""
    a, b = int(start * SR), max(int(end * SR), int(start * SR) + int(0.4 * SR))
    seg = z[a:b]
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    c = np.concatenate([[0.0], np.cumsum(seg.astype(np.float64) ** 2)])
    peak = float(((c[blk::hop] - c[:-blk:hop][:len(c[blk::hop])]) / blk).max())
    for lo, hi, where in ((start - CONTEXT_S, start - GAP_S, "before"), (end + GAP_S, end + CONTEXT_S, "after")):
        lo_i, hi_i = max(0, int(lo * SR)), min(len(y), int(hi * SR))
        if hi_i <= lo_i:
            continue
        free = ~busy[lo_i:hi_i]
        if free.sum() >= MIN_BG_S * SR:
            bg_raw, bg_k = y[lo_i:hi_i][free], z[lo_i:hi_i][free]
            power = float(np.mean(bg_k.astype(np.float64) ** 2))
            event = peak - power
            if event <= 0:
                return EBR_FLOOR_DB, where
            loud = -0.691 + 10 * np.log10(event + 1e-20)
            return max(EBR_FLOOR_DB, float(loud - background_loudness(bg_raw))), where
    return float("nan"), "none"


def positives(tagger: str = "dymn20") -> dict[str, np.ndarray]:
    """Unit-norm dymn20 embeddings of the positive training windows of each hazard."""
    out: dict[str, list] = {k: [] for k in KEYS}
    for name, only in POSITIVE_PARTS.items():
        hw, x = T.part_inputs(tagger, name)
        y, m, _ = T.labels(name, hw)
        for j, k in enumerate(KEYS):
            if only is not None and k != only:
                continue
            sel = (y[:, j] == 1) & m[:, j]
            if sel.any():
                out[k].append(x[sel].astype(np.float32))
        del x
    return {k: _unit(np.concatenate(v)) for k, v in out.items() if v}


def _unit(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)


def best_similarity(windows: np.ndarray, pos: np.ndarray) -> float:
    return float((_unit(windows.astype(np.float32)) @ pos.T).max()) if len(windows) else float("nan")


def test_mixture_similarity(pos: dict[str, np.ndarray]) -> dict[str, float]:
    """Median over CochlScene Test mixture events of the best similarity of their positive windows (reference)."""
    hw, x = T.part_inputs("dymn20", "test_mix")
    y, m, _ = T.labels("test_mix", hw)
    out = {}
    for j, k in enumerate(KEYS):
        rows = np.unique(hw.row[(y[:, j] == 1) & m[:, j]])
        if k not in pos or not len(rows):
            continue
        sims = [best_similarity(x[(hw.row == r) & (y[:, j] == 1)], pos[k]) for r in rows]
        out[k] = float(np.median(sims))
    return out


def main() -> None:
    store = RecordingStore.named()
    rules = C.strix_rules()
    draws = C.draws_of(T.STRIX)
    device = draws[HOSPITAL_DRAW]
    recs = C.real_recordings(T.STRIX, store)
    floors = {k: min(by_key()[k].ebrs) for k in KEYS}

    delays, fired_other = {}, {}
    for budget in BUDGET_LADDER:
        cal = zsa.calibrate(device, rules, budget)
        delays[budget] = zsa.real(recs, cal, rules)["delays"]
        if budget in zsa.BUDGETS:
            other = []
            for r in recs:
                _, fired = zsa.decide(r.part, cal, rules)
                st = np.asarray(r.starts)
                for e in r.events:
                    w = timely(st, e["start"], e["end"])
                    j = KEYS.index(e["hazard"])
                    other.append(sorted({KEYS[i] for i in np.flatnonzero(fired[w].any(0)) if i != j}))
            fired_other[budget] = other

    pos = positives()
    with np.load(T.tagger_file("dymn20", "real")) as z:
        emb, index = z["embedding"], json.loads(str(z["index"]))

    events = []
    for r in recs:
        y = store.pcm(r.slug).astype(np.float32) / 32768.0
        zk = _k_weighted(y)
        busy = np.zeros(len(y), bool)
        for e in store.labels_of(r.slug)["events"]:
            busy[max(0, int((e["start"] - GAP_S) * SR)):int((e["end"] + GAP_S) * SR)] = True
        a, _ = index[r.slug]
        st = np.asarray(r.starts)
        for e in r.events:
            ebr, where = estimate_ebr(y, zk, e["start"], e["end"], busy)
            w = np.flatnonzero(timely(st, e["start"], e["end"]))
            events.append(dict(recording=r.slug, hazard=e["hazard"], start=e["start"], end=e["end"],
                               seconds=round(e["end"] - e["start"], 2), ebr_db=round(ebr, 1), background=where,
                               similarity=round(best_similarity(emb[a + w], pos[e["hazard"]]), 4)))
    n = len(events)
    assert all(len(d) == n for d in delays.values())
    for i, ev in enumerate(events):
        caught = [b for b in BUDGET_LADDER if delays[b][i] <= 5]
        ev["caught_at"] = caught[0] if caught else None
        for b in zsa.BUDGETS:
            ev[f"other_fired_{b}"] = fired_other[b][i]
            if delays[b][i] <= 5:
                ev[f"group_{b}"] = "hit"
            elif np.isfinite(ev["ebr_db"]) and ev["ebr_db"] < floors[ev["hazard"]]:
                ev[f"group_{b}"] = "low_ebr"
            elif fired_other[b][i]:
                ev[f"group_{b}"] = "confused"
            elif ev["caught_at"] is not None and ev["caught_at"] <= NEAR_BUDGET:
                ev[f"group_{b}"] = "near"
            else:
                ev[f"group_{b}"] = "silent"

    table = {}
    for b in zsa.BUDGETS:
        rows = {}
        for k in KEYS:
            mine = [e for e in events if e["hazard"] == k]
            g = Counter(e[f"group_{b}"] for e in mine)
            misses = [e for e in mine if e[f"group_{b}"] != "hit"]
            rows[k] = dict(events=len(mine), hits=g["hit"], **{x: g[x] for x in GROUPS},
                           confused_with=dict(Counter(o for e in misses for o in e[f"other_fired_{b}"]).most_common()),
                           median_ebr_hits=_median([e["ebr_db"] for e in mine if e[f"group_{b}"] == "hit"]),
                           median_ebr_misses=_median([e["ebr_db"] for e in misses]),
                           median_similarity_hits=_median([e["similarity"] for e in mine if e[f"group_{b}"] == "hit"]),
                           median_similarity_misses=_median([e["similarity"] for e in misses]))
        total = Counter(e[f"group_{b}"] for e in events)
        rows["all"] = dict(events=n, hits=total["hit"], **{x: total[x] for x in GROUPS})
        table[f"budget_{b}"] = rows

    prior = json.loads((HERE.parent / "listener_context" / "results.json").read_text())["results"][T.STRIX]
    out = dict(
        model=T.STRIX, thresholds="hospital device draw", budget_ladder=list(BUDGET_LADDER), near_budget=NEAR_BUDGET,
        training_ebr_floor_db=floors, groups=list(GROUPS), table=table,
        caught_at_ladder={str(b): int(sum(d <= 5 for d in delays[b])) for b in BUDGET_LADDER},
        similarity_reference_cochlscene_test_mixtures=test_mixture_similarity(pos),
        strix_cochlscene_test_mixtures_by_ebr={f"budget_{b}": prior[f"budget_{b}"]["hospital"]["test_mixtures"]["ebr"]
                                               for b in zsa.BUDGETS},
        events=events)
    (HERE / "results.json").write_text(json.dumps(zsa.finite(out), indent=1) + "\n")
    for b in zsa.BUDGETS:
        print(f"budget {b}")
        for k, v in table[f"budget_{b}"].items():
            print(f"  {k:12s}", {x: v[x] for x in ("events", "hits", *GROUPS)},
                  {x: v.get(x) for x in ("confused_with", "median_ebr_hits", "median_ebr_misses",
                                         "median_similarity_hits", "median_similarity_misses")})
    print("caught at ladder", out["caught_at_ladder"])
    print("similarity reference (CochlScene Test mixtures)", out["similarity_reference_cochlscene_test_mixtures"])


def _median(v):
    v = [x for x in v if x is not None and np.isfinite(x)]
    return round(float(np.median(v)), 3) if v else None


if __name__ == "__main__":
    main()
