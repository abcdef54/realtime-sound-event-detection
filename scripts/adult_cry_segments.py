"""Adult crying: train on the whole crying clips, not only their loudest 8 s (2026-12-01, user request).

Until now every training event was cut to its loudest 8 s (hazard_mix.prepare_event), the Generation 2 design (one
event per 10 s mixture). For adult crying, with only 33 FSD50K training clips, that threw away 149 of 355 s: 15 clips
are longer than 8 s, and the user's review (tools/training_audio_review) marked the unused parts as usable.

New part "train_seg" (results/adult_cry/train_seg_rows.json): the 660 rows of "train" unchanged and first (the old
part is an exact prefix), plus new events from the audio before and after each clip's 8 s crop, inside the reviewed
range: each leftover piece is split into equal chunks of at most 8 s, and a chunk is kept if, after prepare_event
(silence trimmed), it lasts >= MIN_SECONDS and is no more than QUIET_DB below the clip's crop. Each chunk gets
REPEATS mixtures like a clip. Its mixtures are built with a unique clip id (clip#k, so the backgrounds, onsets and
levels differ from the crop's), then event_clip is set back to the clip, so every chunk stays on its clip's side of
the user / event-clip hold-out (checked).

Clips excluded after the user's review: 277562 ("too short"); 180315 (the user could not decide between scream and
crying; it is also a scream training clip).

Variants (Strix 3.1 otherwise: other heads, rules, fallback; only the adult crying thresholds are recalibrated):
  frozen                 the Strix 3.1 crying head (the cry4 context recipe on "train"; reproduced and checked)
  exclusions only        the same recipe on "train" without the 2 clips
  segments + exclusions  the same recipe on "train_seg" without the 2 clips
Recipe: adult_cry_audioset_inputs.compare_int8 / strix3_dog_bark_relabel.held_crying (x211 + cry4, 3 s context,
the frozen weight decay; final head refitted on train + hold-out, held-out head on the training rows only).
Reported (CochlScene Test not used): SINS test crying recall (FSD50K eval clips, crops unchanged; the steadier test)
and home false alarms; held-out crying recall on the SAME held-out events for every variant (the "train_seg" rows of
the held-out clips, every background: only 5 clips; rows held out only for their background user are not used) with the calibration-user draws; CochlScene Val false alarms; real life (labelled
adult crying events detected within 5 s, and adult crying alerts on windows the user labelled "other"), illustration.
No variant is chosen here. If one is adopted, the dog bark -> adult crying relabelling threshold is chosen again.

    PYTHONPATH=src .venv/bin/python scripts/adult_cry_segments.py rows        # needs CochlScene (/mnt/e)
    PYTHONPATH=src .venv-export/bin/python scripts/adult_cry_head.py extract --parts train_seg
    PYTHONPATH=src .venv-export/bin/python scripts/gen3_features.py extract
    PYTHONPATH=src .venv/bin/python scripts/adult_cry_segments.py evaluate
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
import adult_cry_head as A  # noqa: E402
import fallback_length_experiment as X  # noqa: E402
import gen3_heads as G  # noqa: E402
import hazard_heads_int8_experiment as E  # noqa: E402

PART = "train_seg"
CAP = 8.0
MIN_SECONDS = 1.0
QUIET_DB = 30.0
EXCLUDE = {"dev/277562": "too short (user review 2026-12-01)",
           "dev/180315": "scream or crying: the user could not decide; also a scream training clip"}
OUT = ROOT / "research/benchmark_results/labelled_hazards/adult_cry_segments"
CACHE = ROOT / "results/adult_cry_segments"
FALLBACK = (3, "equal", "logit")  # Strix 3.1
JC = G.ALL9.index("adult_cry")
RULE = G.FROZEN_RULES["adult_cry"]
SR = 32000


# ------------------------------------------------------------------------------------------- segments
def tune_events() -> list:
    from rsed.hazard_data import select_events
    from rsed.hazards import by_key
    events, _ = select_events(hazards=(by_key()[A.KEY],))
    return [e for e in events if e.split == "tune"]


def active(y: np.ndarray) -> tuple[int, int]:
    """[a, b) of y without its leading / trailing silence (hazard_mix.prepare_event's rule)."""
    from rsed.hazard_mix import TRIM_DB
    frame, hop = int(0.02 * SR), int(0.01 * SR)
    if len(y) <= frame:
        return 0, len(y)
    n = 1 + (len(y) - frame) // hop
    e = np.array([np.mean(y[i * hop:i * hop + frame] ** 2) for i in range(n)]) + 1e-12
    act = np.flatnonzero(10 * np.log10(e / e.max()) > -TRIM_DB)
    return max(act[0] * hop - hop, 0), min(act[-1] * hop + frame + hop, len(y))


def plan() -> tuple[list, list[dict]]:
    """(new HazardEvents, a report row per clip)."""
    import training_audio_review as T
    from rsed.hazard_data import HazardEvent
    from rsed.hazard_mix import EventAudio, prepare_event
    ev = EventAudio({"fsd50k": str(ROOT / "data/fsd50k")})
    rms = lambda z: float(np.sqrt(np.mean(z.astype(np.float64) ** 2)) + 1e-12)  # noqa: E731
    new, report = [], []
    for e in tune_events():
        y = ev.load(e.source, e.ref)
        a, b = T.segment(y, e.start, e.end, CAP)
        r0 = int((e.start or 0) * SR)
        r1 = len(y) if e.end is None else min(len(y), int(e.end * SR))
        t0, t1 = active(y[r0:r1])
        t0, t1 = r0 + t0, r0 + t1
        ref_db = 20 * np.log10(rms(y[a:b]))
        kept, k = [], 0
        for p0, p1 in ((t0, a), (b, t1)):
            if p1 - p0 < MIN_SECONDS * SR:
                continue
            n = int(np.ceil((p1 - p0) / (CAP * SR)))
            edges = np.linspace(p0, p1, n + 1).round().astype(int)
            for c0, c1 in zip(edges[:-1], edges[1:]):
                z = prepare_event(y, c0 / SR, c1 / SR, CAP)
                if len(z) < MIN_SECONDS * SR or 20 * np.log10(rms(z)) < ref_db - QUIET_DB:
                    continue
                k += 1
                new.append(HazardEvent(e.hazard, e.source, e.split, f"{e.clip_id}#{k}", e.ref, c0 / SR, c1 / SR,
                                       e.freesound_id, e.origin + "+segment"))
                kept.append([round(c0 / SR, 2), round(c1 / SR, 2), round(len(z) / SR, 2)])
        report.append({"clip": e.clip_id, "seconds": len(y) / SR, "crop": [a / SR, b / SR], "segments": kept,
                       "excluded": EXCLUDE.get(e.clip_id)})
    return new, report


def rows() -> None:
    from embedding_head_experiment import held, user_of
    from rsed.hazard_mix import MixRow, build_mixtures, cochl_backgrounds
    old = json.loads((A.OUT / "train_rows.json").read_text())
    bgs = cochl_backgrounds(A.COCHL_ROOT, "tune", "all")
    again = [asdict(r) for r in build_mixtures(tune_events(), bgs, "tune", "cochl", repeats_tune=A.REPEATS) if r.hazard]
    assert again == old, "the old crying rows are not reproduced"
    new, report = plan()
    rows_new = [replace(r, event_clip=r.event_clip.split("#")[0])
                for r in build_mixtures(new, bgs, "tune", "cochl", repeats_tune=A.REPEATS) if r.hazard]
    side = {}
    for r in [MixRow(**o) for o in old] + rows_new:
        side.setdefault(r.event_clip, set()).add(held(r.event_clip))
    assert all(len(v) == 1 for v in side.values()), "a clip's segments are on both sides of the hold-out"
    out = old + [asdict(r) for r in rows_new]
    (A.OUT / f"{PART}_rows.json").write_text(json.dumps(out) + "\n")
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "segments.json").write_text(json.dumps(report, indent=1) + "\n")
    used = sum(r["crop"][1] - r["crop"][0] for r in report)
    added = sum(s[2] for r in report for s in r["segments"])
    print(f"{PART}: {len(old)} old rows + {len(rows_new)} new rows ({len(new)} segments of "
          f"{sum(bool(r['segments']) for r in report)} clips): {used:.0f} s of crying used before, +{added:.0f} s", flush=True)
    _ = user_of


# ------------------------------------------------------------------------------------------- training
def training_matrix(part: str, exclude: set[str]):
    """The compare_int8 crying data with the crying part `part`, rows of excluded clips dropped."""
    import adult_cry_audioset_inputs as AI
    import adult_cry_context as C
    from embedding_head_experiment import held, user_of
    from rsed.hazard_mix import MixRow
    parts = C.data("strix")
    rows, w = A.load_part(part)
    y, use = A.crying_labels(w)
    val = np.array([held(user_of(MixRow(**r))) or held(r["event_clip"]) for r in rows])[w["row"]]
    keep = np.array([r["event_clip"] not in exclude for r in rows])[w["row"]]
    parts[0] = ("crying", A.E_meta("strix")(w["strix"]), y, val, w["row"], use & keep)
    with np.load(E.FEAT / "feat_cochl_full_tune_stream_w2_h1_hospital.npz") as z:
        bwin = z["windows"]
    extras = [AI.int8_cry4(part), AI.int8_cry4("laughter_train"),
              AI.int8_cry4(E.TRAIN[0], E.int8_features("strix", E.TRAIN[0])[0]), AI.int8_cry4(E.TRAIN[1], bwin)]
    xs, ys, vs = [], [], []
    for (_, x, yy, vv, row, u), ex in zip(parts, extras):
        xs.append(C.with_context(np.hstack([x, ex]), row, AI.K)[u])
        ys.append(yy[u])
        vs.append(vv[u])
    return np.concatenate(xs), np.concatenate(ys)[:, None], np.concatenate(vs)


def heads(name: str, part: str, exclude: set[str]):
    """(final, held-out) PooledHead of a variant (cached)."""
    import adult_cry_audioset_inputs as AI
    import adult_cry_context as C
    import strix3_dog_bark_relabel as D
    from rsed.hazard_head import LinearHead, train_linear_head
    CACHE.mkdir(parents=True, exist_ok=True)
    f_fin, f_held = CACHE / f"{name}_final.npz", CACHE / f"{name}_held.npz"
    if not (f_fin.exists() and f_held.exists()):
        ref = json.loads((A.HEADS / "audioset_inputs_int8.json").read_text())[D.CRY4]
        wd = ref["weight_decay"]
        t0 = time.time()
        x, y, val = training_matrix(part, exclude)
        held_head, _ = train_linear_head(x[~val], y[~val], [A.KEY], weight_decays=(wd,), feature="blocks+selected_logits")
        final, _ = train_linear_head(x[~val], y[~val], [A.KEY], x[val], y[val], weight_decays=(wd,), feature="blocks+selected_logits")
        held_head.save(f_held)
        final.save(f_fin)
        print(f"  {name}: {len(y)} windows ({int(y.sum())} crying), trained in {time.time() - t0:.0f} s", flush=True)
        del x
    return C.PooledHead(LinearHead.load(f_fin), AI.K), C.PooledHead(LinearHead.load(f_held), AI.K)


def check_frozen(final, held_head) -> None:
    """The frozen variant must be the Strix 3.1 crying head and its held-out twin (fallback_length cache)."""
    import adult_cry_audioset_inputs as AI
    from rsed.hazard_head import LinearHead
    p = G.load("sins_test")
    x = np.hstack([p.x211, p.x4])
    for mine, ref in ((final, LinearHead.load(A.HEADS / "crying_head_cry4_int8.npz")),
                      (held_head, LinearHead.load(X.CACHE / "held_cry4.npz"))):
        import adult_cry_context as C
        d = float(np.abs(mine.scores(x, p.hw.row) - C.PooledHead(ref, AI.K).scores(x, p.hw.row)).max())
        assert d < 1e-3, f"frozen crying head not reproduced: {d}"
    print("  frozen variant reproduces the Strix 3.1 crying head", flush=True)


# ------------------------------------------------------------------------------------------- evaluation
def load_parts() -> dict:
    from embedding_head_experiment import held
    fin, hld = X.final_heads(), X.held_out_heads()
    P = {}

    def put(name, part, extra):
        P[name] = (part, G.score_windows(None, part, extra))
    put("home_cal", G.load("sins_8k_tune_stream_w2_h1_first24h"), fin)
    put("home_bg", G.load("sins_8k_test_stream_w2_h1"), fin)
    put("home_cry", G.load("sins_test"), fin)
    put("val", G.load("cochl_full_val_stream_w2_h1"), fin)
    cal = G.load(E.TRAIN[1])
    cal = cal.select_rows(np.array([r.scene in G.HOSPITAL and G.is_cal_user(G.user(r)) for r in cal.hw.rows]))
    put("cal_final", cal, fin)
    P["cal_held"] = (cal, G.score_windows(None, cal, hld))
    p = G.load(PART)
    # held-out CLIPS only: a row held out only for its background user holds crying audio the "train_seg" heads
    # trained on (the same segment on another background), which would favour them
    p = p.select_rows(np.array([r.hazard == A.KEY and r.event_clip not in EXCLUDE and held(r.event_clip) for r in p.hw.rows]))
    put("held_cry", p, hld)
    return P


def with_cry(entry, head):
    part, hw = entry
    lg = hw.logits.copy()
    lg[:, JC] = head.scores(np.hstack([part.x211, part.x4]), part.hw.row)
    return replace(hw, logits=lg)


def real_life() -> dict:
    out = {}
    for mf in sorted((ROOT / "results/real_life").glob("*/model_pc.json")):
        lab = ROOT / f"research/real_life_labels/{mf.parent.name}.json"
        if not lab.exists():
            continue
        m = json.loads(mf.read_text())
        n = len(m["window_starts"])
        x = np.hstack([G.D211(np.load(mf.parent / "features_pc.npy")[:n]), G.D4(np.load(mf.parent / "features_cry4_pc.npy")[:n])])
        out[mf.parent.name] = (x, np.array(m["window_starts"]), json.loads(lab.read_text())["events"])
    return out


def evaluate(name: str, final, held_head, P: dict, real: dict) -> dict:
    from rsed.context.alerts import episode_starts
    from rsed.hazard_eval import stream_hours
    X.use(FALLBACK)
    S = {k: with_cry(v, held_head if k in ("held_cry", "cal_held") else final) for k, v in P.items()}
    res = {"variant": name}

    def fa(bg, t, u):
        return int(episode_starts(G.decide(bg.probs([JC]), bg.row, RULE, t, u), bg.row).sum())
    t, u = G.calibrate(S["home_cal"], JC, RULE)
    if name == "frozen":
        hz = json.loads(X.MODEL.read_text() if hasattr(X, "MODEL") else (ROOT / "src/rsed/metadata/hazard_models/strix31_int8_site24h.json").read_text())
        hz = hz["models"]["Strix 3.1"]["hazards"]["adult_cry"]
        assert abs(t - hz["primary_threshold"]) < 1e-6 and abs(u - hz["fallback_threshold"]) < 1e-4, (t, u)
    cry = S["home_cry"]
    lev = np.array([q.ebr for q in cry.rows])
    d, _ = X.detected_delay(cry, JC, RULE, t, u)
    res["home"] = {"threshold": [t, u], "recall_loud_mid_0db": [float(d[np.isin(lev, b)].mean()) for b in (X.LOUD, X.MID, X.ZERO)],
                   "false_alarms": fa(S["home_bg"], t, u), "hours": float(stream_hours(S["home_bg"]).sum()), "events": len(cry.rows)}
    rec = []
    hc = S["held_cry"]
    lv = np.array([q.ebr for q in hc.rows])
    for c in G.calibration_draws(S["cal_held"]):
        d, _ = X.detected_delay(hc, JC, RULE, *G.calibrate(c, JC, RULE))
        rec.append([float(d[np.isin(lv, b)].mean()) if np.isin(lv, b).any() else None for b in (X.LOUD, X.MID, X.ZERO)])
    res["held_out"] = {"recall_loud_mid_0db": [float(np.mean([r[i] for r in rec])) if rec[0][i] is not None else None for i in range(3)],
                       "events": len(hc.rows), "clips": len({q.event_clip for q in hc.rows})}
    thr = [G.calibrate(c, JC, RULE) for c in G.calibration_draws(S["cal_final"])]
    vf = [fa(S["val"], *x) for x in thr]
    res["val"] = {"false_alarms": float(np.median(vf)), "draws": vf, "hours": float(stream_hours(S["val"]).sum())}
    # real life: the adult crying column alone (no dog bark -> crying relabelling), home and hospital draw 2
    rl = {}
    for env, (tt, uu) in (("home", (t, u)), ("hospital", thr[A.HOSPITAL_DRAW])):
        c = {"events": 0, "within_5s": 0, "any": 0, "alerts": 0, "alerts_on_other_or_unlabelled": 0}
        for x, st, evs in real.values():
            row = np.zeros(len(st), np.int64)
            p = 1 / (1 + np.exp(-final.scores(x, row)))
            f = G.decide(p, row, RULE, tt, uu)
            for e in (e for e in evs if e["hazard"] == A.KEY):
                hit = f & (st < e["end"] + 2) & (st + 2 > e["start"])
                c["events"] += 1
                c["any"] += bool(hit.any())
                c["within_5s"] += bool((hit & (st + 2 - e["start"] <= 5)).any())
            on = np.flatnonzero(episode_starts(f, row))
            c["alerts"] += len(on)
            hz = [e for e in evs if e["hazard"] not in ("other",)]
            c["alerts_on_other_or_unlabelled"] += sum(not any(st[i] < e["end"] + 2 and e["start"] < st[i] + 2 for e in hz) for i in on)
        rl[env] = c
    res["real_life"] = rl
    return res


def report(R: dict) -> None:
    import json as _j
    seg = _j.loads((CACHE / "segments.json").read_text())
    lines = ["| Variant | Home threshold | Home (SINS test) crying recall loud / mid / 0 dB | Home crying FA (13.6 h) | Held-out crying recall loud / mid | "
             "Val crying FA (6.5 h) | Real life: crying events within 5 s / any (hospital; home) | Real-life crying alerts not on a hazard label (hospital; home) |",
             "|" + "---|" * 8]
    for name, r in R.items():
        h, q, v, rl = r["home"], r["held_out"], r["val"], r["real_life"]
        lines.append(f"| {name} | {h['threshold'][0]:.4f} | {h['recall_loud_mid_0db'][0]:.0%} / {h['recall_loud_mid_0db'][1]:.0%} / {h['recall_loud_mid_0db'][2]:.0%} | "
                     f"{h['false_alarms']} | {q['recall_loud_mid_0db'][0]:.0%} / {q['recall_loud_mid_0db'][1]:.0%} | {v['false_alarms']:.0f} | "
                     f"{rl['hospital']['within_5s']}/{rl['hospital']['events']} / {rl['hospital']['any']}; "
                     f"{rl['home']['within_5s']}/{rl['home']['events']} / {rl['home']['any']} | "
                     f"{rl['hospital']['alerts_on_other_or_unlabelled']}; {rl['home']['alerts_on_other_or_unlabelled']} |")
    used = sum(s["crop"][1] - s["crop"][0] for s in seg)
    added = sum(x[2] for s in seg for x in s["segments"])
    first = next(iter(R.values()))
    text = f"""# Adult crying: the whole training clips instead of their loudest 8 s

Produced by `scripts/adult_cry_segments.py` (2026-12-01, user request). Each crying training clip was cut to its
loudest 8 s; the new part adds the rest of the clips as extra events of at most 8 s ({used:.0f} s of crying used
before, +{added:.0f} s, {sum(len(s['segments']) for s in seg)} segments of {sum(bool(s['segments']) for s in seg)} clips). Clips excluded after the user's
review: {', '.join(f'{k} ({v})' for k, v in EXCLUDE.items())}. Only the adult crying head and its thresholds change;
the rest is Strix 3.1. No variant is chosen here. CochlScene Test is not used.

- Home: SINS test crying mixtures ({first['home']['events']} events of the FSD50K eval clips, crops unchanged), thresholds from SINS 24 h.
- Held-out: the same {first['held_out']['events']} crying events of the {first['held_out']['clips']} held-out clips (segments included) for every variant,
  heads refitted without them, thresholds of the five calibration-user draws (mean). Few clips: a coarse number.
- Home threshold (SINS 24 h, budget 0.0625 false alarms per hour): shows how the head scores ordinary home background.
- Val: CochlScene Val hospital-like, final heads, median of the draws.
- Real life: the adult crying column alone (no relabelling), on the recordings the user labelled; illustration only.

{chr(10).join(lines)}
"""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "README.md").write_text(text)
    (OUT / "results.json").write_text(json.dumps({"segments": seg, "variants": R}, indent=1, default=float) + "\n")
    print(text, flush=True)


BUDGETS = (0.0625, 0.125, 0.25, 0.5, 1.0, 2.0)


def curve() -> None:
    """The three variants at several false-alarm budgets for adult crying (per hour; the frozen systems use 0.5 / 8 =
    0.0625): does the budget hide a better head? Only the crying thresholds move."""
    H = {n: heads(n.replace(" ", "_").replace("+", "plus"), None, set()) for n in ("frozen", "exclusions only", "segments + exclusions")}
    P = load_parts()
    real = real_life()
    rows_, out = [], {}
    for b in BUDGETS:
        G.BUDGET = b
        for n, (fin, hh) in H.items():
            r = evaluate(f"{n} @ {b}", fin, hh, P, real)
            out[f"{b}|{n}"] = r
            h, q, v, rl = r["home"], r["held_out"], r["val"], r["real_life"]
            rows_.append(f"| {b:g} | {n} | {h['threshold'][0]:.4f} | {h['recall_loud_mid_0db'][0]:.0%} / {h['recall_loud_mid_0db'][1]:.0%} | "
                         f"{h['false_alarms']} | {q['recall_loud_mid_0db'][0]:.0%} / {q['recall_loud_mid_0db'][1]:.0%} | {v['false_alarms']:.0f} | "
                         f"{rl['hospital']['within_5s']}/{rl['hospital']['events']} ; {rl['hospital']['alerts_on_other_or_unlabelled']} | "
                         f"{rl['home']['within_5s']}/{rl['home']['events']} ; {rl['home']['alerts_on_other_or_unlabelled']} |")
    G.BUDGET = 0.5 / 8
    text = ("\n## Adult crying at other false-alarm budgets\n\n`adult_cry_segments.py curve`: the crying thresholds calibrated "
            "for budgets other than 0.0625 per hour (the frozen systems' share, 0.5 / 8); measured false alarms of the crying "
            "alerts alone. Real life: labelled crying events detected within 5 s ; crying alerts on no hazard label "
            "(48 min of film / TV audio).\n\n| Budget (crying, per h) | Variant | Home threshold | SINS test recall loud / mid | "
            "SINS test FA (13.6 h) | Held-out (5 clips) loud / mid | Val FA (6.5 h) | Real life hospital | Real life home |\n"
            "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(rows_) + "\n")
    readme = OUT / "README.md"
    base = readme.read_text().split("\n## Adult crying at other false-alarm budgets")[0]
    readme.write_text(base.rstrip("\n") + "\n" + text)
    (CACHE / "budget_curve.json").write_text(json.dumps(out, default=float) + "\n")
    print(text, flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["plan", "rows", "evaluate", "curve"])
    ap.add_argument("--max-rss-mb", type=float, default=9000)
    a = ap.parse_args()
    if a.stage == "plan":
        _, rep = plan()
        for r in rep:
            print(f"{r['clip']:12s} {r['seconds']:5.1f} s crop {r['crop'][0]:.1f}-{r['crop'][1]:.1f} + {r['segments']}"
                  f"{'  EXCLUDED' if r['excluded'] else ''}")
        print(f"+{sum(s[2] for r in rep for s in r['segments']):.0f} s in {sum(len(r['segments']) for r in rep)} segments")
        return
    if a.stage == "rows":
        return rows()
    if a.stage == "curve":
        return curve()
    from rsed.memguard import start_memory_guard
    start_memory_guard(a.max_rss_mb)
    t0 = time.time()
    variants = {"frozen": ("train", set()), "exclusions only": ("train", set(EXCLUDE)), "segments + exclusions": (PART, set(EXCLUDE))}
    H = {n: heads(n.replace(" ", "_").replace("+", "plus"), p, ex) for n, (p, ex) in variants.items()}
    check_frozen(*H["frozen"])
    P = load_parts()
    real = real_life()
    print(f"data ready ({time.time() - t0:.0f} s)", flush=True)
    R = {}
    (CACHE / "variants").mkdir(parents=True, exist_ok=True)
    for n in variants:
        f = CACHE / "variants" / f"{n.replace(' ', '_').replace('+', 'plus')}.json"
        if not f.exists():
            f.write_text(json.dumps(evaluate(n, *H[n], P, real), default=float) + "\n")
        R[n] = json.loads(f.read_text())
        print(f"{n} done ({time.time() - t0:.0f} s)", flush=True)
    report(R)


if __name__ == "__main__":
    main()
