"""A separate normal score as soft evidence against seven learned hazards."""
import csv
import json
from collections import Counter

import numpy as np
from sklearn.linear_model import LogisticRegression

from evaluate import SITES, background, isolated, paired, recordings
from fit import HERE, KEY, OUT, view
from rsed.build import data
from rsed.build.splits import HOSPITAL_DRAW
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import sigmoid
from separate import counts, decide, real_files, real_metrics, shifts

WORK = OUT / "normal_head"
# Equal total normal and event mass. Each additional source replaces some normal weight.
POOLS = {"labels": (1, 0, 0), "sins": (0, 1, 0), "cochl": (0, 0, 1),
         "backgrounds": (0, .5, .5), "labels_sins": (.5, .5, 0),
         "labels_cochl": (.5, 0, .5), "combined": (.5, .25, .25)}
GLASS = "B_full_0"


def fit_heads(det):
    with (HERE / "segments.csv").open() as f:
        rows = list(csv.DictReader(f))
    with np.load(OUT / "extra.npz") as z:
        ids = z["ids"]
        mask = np.array([rows[i]["label"] == "normal" for i in ids])
        assert all(rows[i]["split"] == "train" for i in ids[mask])
        assert len(set(ids[mask])) == 109 and mask.sum() == 1502
        manual = z["x"][mask]
    with np.load(WORK / "pairs.npz") as z:
        assert len(set(z["sins"])) == len(set(z["cochl"])) == 751
        draw = json.loads((OUT.parent / "zero_shot_listener/hospital_draws.json").read_text())[HOSPITAL_DRAW]
        assert not set(z["cochl"]).intersection(draw)
        assert not data.background_hazard_clips().intersection(np.r_[z["sins"], z["cochl"]])
        sins, home_events, cochl, cochl_events = z["x"].transpose(1, 0, 2)
        assert (sins != home_events).any(1).all() and (cochl != cochl_events).any(1).all()
        report = dict(event_rows_per_domain=json.loads(str(z["counts"])),
                      cochl_scenes=dict(Counter(k.split("/")[-1].split("_")[0] for k in z["cochl"])),
                      distinct_event_clips=len({s.split("/")[-2] for s in z["events"]}))
    sources = (manual, sins, cochl)
    negative = np.vstack([home_events, cochl_events])
    heads = {"off": None}
    for name, fractions in POOLS.items():
        heads[name] = fit_one(det, sources, negative, fractions, WORK / f"{name}.npz", len(negative))
    return heads, report


def fit_one(det, sources, negative, fractions, path, mass):
    """Preserve class weight and regularization strength when adding gain variants."""
    parts = [(p, w) for p, w in zip(sources, fractions, strict=True) if w]
    pos = np.vstack([p for p, _ in parts])
    x = np.vstack([pos, negative]).astype(np.float64)
    y = np.r_[np.ones(len(pos)), np.zeros(len(negative))]
    weights = np.concatenate([np.full(len(p), w*mass/len(p)) for p, w in parts]
                             + [np.full(len(negative), mass/len(negative))])
    assert np.isclose(weights @ y, mass) and np.isclose(weights.sum(), 2*mass)
    mean = np.average(x, weights=weights, axis=0)
    std = np.sqrt(np.average((x-mean)**2, weights=weights, axis=0)) + .001
    model = LogisticRegression(C=.01, max_iter=1000, tol=1e-7)
    model.fit((x-mean)/std, y, sample_weight=weights)
    assert model.n_iter_[0] < model.max_iter
    params = [p.astype(np.float32) for p in (mean, std, model.coef_.T, model.intercept_)]
    head = LinearHead(["normal"], *params, det.heads["glass"].feature, dict(fractions=fractions))
    head.save(path)
    saved = LinearHead.load(path)
    np.testing.assert_allclose(saved.logits(x)[:, 0], model.decision_function((x-mean)/std),
                               atol=1e-4, rtol=1e-5)
    return saved


def adjust(det, logits, x, head):
    if head is None:
        return logits
    # Suppress by at most one logit. Leave the fixed explosion path unchanged.
    penalty = sigmoid(head.logits(x))
    return logits - penalty * np.array([k != "explosion" for k in det.keys], np.float32)


def evaluate_site(site, heads, *, references=None, detectors=None, comparisons=()):
    det = Detector.load(bundle_path("strix_3.6"))
    if site == "hospital":
        det.heads["glass"] = LinearHead.load(HERE / "hospital_heads" / f"{GLASS}.npz")
    cache = view(det)
    rx, rr, _, _ = recordings(det)
    files = real_files(det, rr)
    events = [(group, e["hazard"]) for _, _, labels, group, _ in files for e in labels]
    cx, cr, ch = background(cache, site, True)
    bx, br, bh = background(cache, site, False)
    with np.load(OUT / "normal.npz") as z:
        nx, nr = z["x"], z["row"]
        assert len(np.unique(nr)) == 26
    with np.load(OUT / "validation.npz") as z:
        trials = json.loads(str(z["trials"]))
        keep = [i for i, t in enumerate(trials) if t["site"] == site]
        selected = [trials[i] for i in keep]
        vx = z["x"][keep].reshape(-1, 221)
        vr = np.repeat(np.arange(len(keep)*2), 29)
    inputs = [(cx, cr), (bx, br), (rx, rr), (nx, nr), (vx, vr)]
    result = dict(cal_hours=ch, bg_hours=bh, events=dict(Counter(k for _, k in events)),
                  normal_clips=len(np.unique(nr)), arms={})
    previous = json.loads((HERE / "separate.json").read_text())
    assert result["events"] == previous["events"]
    previous = previous[site]["arms"]["A"]
    glass = json.loads((HERE / "hospital.json").read_text())[site]["arms"][GLASS if site == "hospital" else "A"]
    hits = {}
    fixed = det.keys.index("explosion")
    explosion = det.run(Features(det.layout, rx, rr), site).fired[:, fixed]
    part = data.SINS_PARTS["home_bg"] if site == "home" else data.VAL_STREAM
    with data.BACKGROUND_REVIEW.open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    keep_bg = np.array([r.bg_key not in blocked for r in data.manifest(part).rows])[br]
    result["excluded_background_rows"] = len(np.unique(br[~keep_bg]))
    j = det.keys.index(KEY)
    default = det
    last = None
    for name, head in heads.items():
        det = (detectors or {}).get(name, default)
        if det is not last:
            assert det.keys == default.keys
            raw = [det.logits(Features(det.layout, x, r), site) for x, r in inputs]
            last = det
        scores = [adjust(det, z, x, head) for z, (x, _) in zip(raw, inputs)]
        offsets = [shifts(det, site, k, scores[0][:, i], cr) for i, k in enumerate(det.keys)]
        arms = result["arms"][name] = {}
        for mode in ("1", "2"):
            delta = [o[mode] for o in offsets]
            cal, bg, real, normal = [decide(det, z, r, site, delta) for z, (_, r) in zip(scores[:4], inputs)]
            measures, hit = real_metrics(files, real, site, False)
            assert np.array_equal(real.fired[:, fixed], explosion)
            challenge = isolated(det, site, scores[-1][:, j], vr, selected, dict(shift=delta[j]))
            clips = len(np.unique(nr[normal.onset]))
            hits[name, mode] = hit
            ref = (references or {}).get(name, "off")
            if name == "off":
                original = previous[mode]["real"]["by_class"].copy()
                original[KEY] = glass[mode]["real"]["hits"]
                assert measures["by_class"] == original and challenge == glass[mode]["isolated"]
                assert delta[j] == glass[mode]["shift"]
            # shifts() verifies each learned class separately before relabelling.
            # Simultaneous alerts can merge into fewer system episodes.
            if references is None or name == "off":
                assert cal.onset.sum() == previous[mode]["calibration"]["episodes"]
            arms[mode] = dict(shifts=dict(zip(det.keys, delta)), calibration=counts(cal, cr),
                              background=counts(bg, br), normal_clips=clips, real=measures,
                              screened_background_episodes=int(bg.onset[keep_bg].sum()),
                              paired=paired(events, hit, hits[ref, mode]), glass_trials=challenge)
            print(site, name, mode, measures["hits"], measures["by_class"][KEY], clips,
                  bg.onset.sum(), challenge["glass"], challenge["negative"], flush=True)
    if comparisons:
        result["contrasts"] = {
            f"{a} vs {b}": {mode: paired(events, hits[a, mode], hits[b, mode]) for mode in ("1", "2")}
            for a, b in comparisons
        }
    return result


def main():
    heads, training = fit_heads(Detector.load(bundle_path("strix_3.6")))
    report = dict(training=training, hospital_glass=GLASS, normal_weights=POOLS)
    for site in SITES:
        report[site] = evaluate_site(site, heads)
    (WORK / "normal.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
