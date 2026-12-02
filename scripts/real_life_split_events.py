"""Run the model on each labelled event of a long compilation recording as its own stream (user request 2026-12-02).

A compilation (e.g. 2fwJKCXApJU, many dog-bark videos back to back) is one stream in scripts/real_life_run.py, so the
model's history (k-of-n, the 3-window fallback) and the 2 s windows that straddle a cut carry sound of the previous
video into the next one. Here every labelled event [start, end] is cut from the recording's pcm.npy (the int16 audio
the model heard) and run alone: the model starts fresh at the event start and hears nothing outside the label.
An event shorter than one window (2 s) is padded with digital silence at the end to 2 s.

Same evaluation rules as the main review: an event is detected if a window of its hazard (or of the swap partner
while the labelled hazard scores >= 0.9: alarm<->siren, scream<->adult_cry) fires, delay = window end - event start,
within 5 s and 10 s; "any hazard" counts an alert of any hazard. The same events are scored on the full-stream run.

Output: results/real_life_split/<slug>/<slug>__eNN/{pcm.npy, model_pc.json, features_pc.npy}, summary.json.
Not shown in the review app and not part of scripts/real_life_event_eval.py.

    PYTHONPATH=src .venv-export/bin/python scripts/real_life_split_events.py 2fwJKCXApJU
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import real_life_run as rr  # noqa: E402

LABELS = ROOT / "research/real_life_labels"
SWAP = {"alarm": "siren", "siren": "alarm", "scream": "adult_cry", "adult_cry": "scream"}
BOTH_HIGH, LAG_S, LIMITS = 0.9, 2.0, (5.0, 10.0)


def detected(m: dict, env: str, k: str, start: float, end: float) -> dict:
    """First delay (s) of a right-hazard and of an any-hazard alert for event [start, end], or None."""
    hz, w, fired = m["hazards"], m["window_seconds"], m["decisions"][env]["fired"]
    out = {"right": None, "any": None}
    for i, st in enumerate(m["window_starts"]):
        if not (st < end + LAG_S and start < st + w):
            continue
        f, delay = fired[i], st + w - start
        if any(f) and out["any"] is None:
            out["any"] = delay
        hit = k in hz and f[hz.index(k)]
        if not hit and k in SWAP and SWAP[k] in hz:
            hit = f[hz.index(SWAP[k])] and m["scores"][i][hz.index(k)] >= BOTH_HIGH
        if hit and out["right"] is None:
            out["right"] = delay
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug")
    a = ap.parse_args()
    full_dir = rr.OUT / a.slug
    pcm = np.load(full_dir / "pcm.npy")
    full = json.loads((full_dir / "model_pc.json").read_text())
    events = sorted((e for e in json.loads((LABELS / f"{a.slug}.json").read_text())["events"] if e["hazard"] != "other"),
                    key=lambda e: e["start"])
    base = ROOT / "results/real_life_split" / a.slug
    rr.OUT = base  # real_life_run reads and writes <OUT>/<slug>/
    rows = []
    for n, e in enumerate(events, 1):
        sub = f"{a.slug}__e{n:02d}"
        d = base / sub
        d.mkdir(parents=True, exist_ok=True)
        seg = pcm[int(round(e["start"] * rr.SR)):int(round(e["end"] * rr.SR))]
        if len(seg) < rr.WIN:
            seg = np.concatenate([seg, np.zeros(rr.WIN - len(seg), np.int16)])
        np.save(d / "pcm.npy", seg)
        if not (d / "model_pc.json").exists():
            with contextlib.redirect_stdout(io.StringIO()):
                rr.pc(sub, None)
        m = json.loads((d / "model_pc.json").read_text())
        dur = e["end"] - e["start"]
        row = {"event": n, "hazard": e["hazard"], "start": e["start"], "end": e["end"], "split": {}, "full": {}}
        for env in ("hospital", "home"):
            row["split"][env] = detected(m, env, e["hazard"], 0.0, dur)
            row["full"][env] = detected(full, env, e["hazard"], e["start"], e["end"])
        rows.append(row)
        print(f"e{n:02d} {e['start']:7.1f}-{e['end']:7.1f} ({dur:4.1f} s)  hospital right delay: "
              f"split {row['split']['hospital']['right']}, full {row['full']['hospital']['right']}", flush=True)
    summary = {"slug": a.slug, "events": len(rows), "recall": {}}
    for run in ("split", "full"):
        for env in ("hospital", "home"):
            for case in ("right", "any"):
                for lim in LIMITS:
                    hits = sum(r[run][env][case] is not None and r[run][env][case] <= lim for r in rows)
                    summary["recall"][f"{run}/{env}/{case}@{lim:.0f}s"] = hits
    summary["rows"] = rows
    (base / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for k, v in summary["recall"].items():
        print(f"{k:28s} {v}/{len(rows)}")


if __name__ == "__main__":
    main()
