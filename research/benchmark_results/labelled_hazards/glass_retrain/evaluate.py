"""Glass only. Compare shipped thresholds and calibration-only shifts at two alarm budgets."""
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from fit import KEY, OUT, view
from rsed.build import data
from rsed.build.splits import HOSPITAL_DRAW, HOSPITAL_SCENES
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import primary_threshold
from rsed.detector.head import LinearHead
from rsed.detector.sources import sigmoid
from rsed.reallife.evaluate import LAG_S, labelled_events
from rsed.recordings import RecordingStore

SITES = ("home", "hospital")


def fire(det, site, logits, row, setting):
    if "primary" in setting:
        return det.spec.rule(KEY).primary(sigmoid(logits) >= setting["primary"], row)
    shift = setting["shift"]
    z = logits + np.float32(shift)
    s = det.site(site)
    _, active = det.spec.rule(KEY).decide(sigmoid(z), row, *s.thresholds[KEY])
    return active | s.early_alerts[KEY].fires(z, row)


def background(cache, site, calibration):
    if site == "home":
        part = data.SINS_PARTS["home_cal" if calibration else "home_bg"]
        hw = data.manifest(part)
        keep = np.ones(len(hw.rows), bool)
        seconds = 60
    else:
        part = data.TRAIN_STREAM if calibration else data.VAL_STREAM
        hw = data.manifest(part)
        seconds = 10
        if calibration:
            draw = set(json.loads(Path("results/zero_shot_listener/hospital_draws.json").read_text())[HOSPITAL_DRAW])
            keep = np.array([r.bg_key in draw for r in hw.rows])
            assert keep.sum() == len(draw)
        else:
            blocked = data.background_hazard_clips()
            keep = np.array([r.scene in HOSPITAL_SCENES and r.bg_key not in blocked for r in hw.rows])
    idx = np.flatnonzero(keep[hw.row])
    assert len(idx) == keep.sum() * (seconds - 1)
    end = np.zeros(len(hw.rows))
    np.maximum.at(end, hw.row[idx], hw.start_s[idx] + 2)
    return cache.windows(part, idx), hw.row[idx], float(end.sum() / 3600)


def calibrate(det, site, z, row):
    def count(shift):
        return int(episode_starts(fire(det, site, z, row, dict(shift=shift)), row).sum())

    settings = {"fixed": dict(shift=0., calibration=count(0.))}
    for target in (1, 2):
        # Search the low-rate boundary. Episodes can merge, so verify the actual count.
        lo, hi = -16., 16.
        assert count(lo) == 0 and count(hi) > target
        for _ in range(23):
            mid = (lo + hi) / 2
            if count(mid) <= target:
                lo = mid
            else:
                hi = mid
        assert count(lo) == target
        settings[str(target)] = dict(shift=lo, calibration=count(lo))
        # Prior zero-shot study uses only the 2-of-3 primary rule.
        rule = det.spec.rule(KEY).primary
        threshold = primary_threshold(sigmoid(z), row, 24., target / 24., rule)
        episodes = int(episode_starts(rule(sigmoid(z) >= threshold, row), row).sum())
        assert episodes == target
        settings[f"primary_{target}"] = dict(primary=threshold, calibration=episodes)
    return settings


def recordings(det):
    store = RecordingStore.named()
    xs, rows, events = [], [], []
    expected = {s: [] for s in SITES}
    for slug in sorted(store.slugs()):
        labels = store.labels_of(slug)
        if labels is None:
            continue
        path = store.path(slug)
        with np.load(path / "features_strix_3.6.npz") as z:
            x = det.features(z["main"], z["extra"]).x
        starts = np.asarray(store.window_starts(slug, 2, 1))
        assert len(x) == len(starts)
        saved = json.loads((path / "model_strix_3.6.json").read_text())
        for site in SITES:
            expected[site].extend(np.asarray(saved["decisions"][site]["fired"])[:, saved["hazards"].index(KEY)])
        url = urlparse(store.meta(slug).get("youtube") or "")
        video = parse_qs(url.query).get("v", [url.path.rstrip("/").rsplit("/", 1)[-1]])[0]
        group = video if len(video) == 11 else slug
        offset = sum(map(len, xs))
        for e in labelled_events(labels, {"label_map": det.spec.label_map()}):
            if e["hazard"] != KEY:
                continue
            eligible = (starts+2 > e["start"]) & (starts+2 <= e["start"]+5)
            events.append((group, offset + np.flatnonzero(eligible & (starts < e["end"] + LAG_S)),
                           offset + np.flatnonzero(eligible & (starts < e["end"]))))
        rows.append(np.full(len(x), len(xs)))
        xs.append(x)
    return np.vstack(xs), np.concatenate(rows), events, expected


def isolated(det, site, z, row, trials, setting):
    active = fire(det, site, z, row, setting)
    fresh = episode_starts(active, row).reshape(-1, 2, 29)
    active = active.reshape(-1, 2, 29)
    ends = np.arange(2, 31)
    start = np.array([t["start"] for t in trials])[:, None]
    stop = np.array([t["end"] for t in trials])[:, None]
    touching = (ends > start) & (ends - 2 < stop)
    eligible = touching & (ends <= start + 5)
    before = ends <= start
    assert np.array_equal(active[:, 0][before], active[:, 1][before])
    pre = (active[:, 0] & before).any(1)
    control = (active[:, 1] & eligible).any(1)
    hits = (fresh[:, 0] & eligible).any(1) & ~pre & ~control
    pos = np.array([t["label"] == KEY for t in trials])
    db = np.array([t["level"] for t in trials])
    assert pos.sum() == 175 and (~pos).sum() == 110
    full = ((fresh[:, 0] & touching).any(1) & ~pre & ~(active[:, 1] & touching).any(1))
    sources = np.array([t["recording"] for t in trials])

    def source_average(mask):
        per_source = [hits[mask & (sources == source)].mean() for source in np.unique(sources[mask])]
        return round(100 * np.mean(per_source), 2)

    return dict(glass=int(hits[pos].sum()), negative=int(hits[~pos].sum()),
                negative_full=int(full[~pos].sum()), glass_source_pct=source_average(pos),
                negative_source_pct=source_average(~pos),
                by_db={str(l): [int((hits & pos & (db == l)).sum()), int((hits & ~pos & (db == l)).sum())]
                       for l in np.unique(db)}, prior=int(pre.sum()), control=int(control.sum()))


def distinct_hits(fresh, events):
    """One onset can credit only one overlapping event. Match earliest deadlines first."""
    remaining = fresh.copy()
    found = np.zeros(len(events), bool)
    for i in sorted(range(len(events)), key=lambda k: events[k][2][-1] if len(events[k][2]) else -1):
        idx = events[i][2]
        matches = idx[remaining[idx]]
        if len(matches):
            remaining[matches[0]] = False
            found[i] = True
    return found


def paired(events, hit, ref):
    groups, idx = np.unique([e[0] for e in events], return_inverse=True)
    rng = np.random.default_rng(3612)
    draws = rng.integers(len(groups), size=(10000, len(groups)))
    d = hit.astype(int) - ref.astype(int)
    diffs = np.bincount(idx, weights=d)[draws].sum(1) / np.bincount(idx)[draws].sum(1)
    return dict(hits=int(hit.sum()), gained=int((d > 0).sum()), lost=int((d < 0).sum()),
                largest_source_hits=int(hit[idx == np.bincount(idx).argmax()].sum()),
                pp=round(100*d.mean(), 2), ci95=np.round(np.percentile(100*diffs, [2.5, 97.5]), 2).tolist())


def evaluate(det, heads, training, comparisons=()):
    """Replay named heads against shipped A and optionally pair other arms on the same events."""
    for field in ("mean", "std", "weight", "bias"):
        assert np.array_equal(getattr(heads["A"], field), getattr(det.heads["glass"], field))
    cache = view(det)
    results = {"training": training}
    for site in SITES:
        cx, cr, hours = background(cache, site, True)
        rates = {a: calibrate(det, site, h.logits(cx)[:, 0], cr) for a, h in heads.items()}
        del cx
        print(site, hours, rates)
        results[site] = dict(cal_hours=hours, arms=rates)

    rx, rr, events, expected = recordings(det)
    results.update(recordings=len(np.unique(rr)), real_windows=len(rr), glass_events=len(events),
                   glass_groups=len(set(t[0] for t in events)))
    results["events_per_source"] = sorted(np.unique([e[0] for e in events], return_counts=True)[1].tolist())
    with np.load(OUT/"normal.npz") as z:
        nx, nr = z["x"], z["row"]
    results["normal_segments"] = len(np.unique(nr))
    with np.load(OUT/"validation.npz") as z:
        vx, trials = z["x"], json.loads(str(z["trials"]))
    for site in SITES:
        bx, br, hours = background(cache, site, False)
        results[site]["bg_hours"] = hours
        keep = [i for i, t in enumerate(trials) if t["site"] == site]
        selected = [trials[i] for i in keep]
        x = vx[keep].reshape(-1, vx.shape[-1])
        row = np.repeat(np.arange(2 * len(keep)), 29)
        hits = {}
        for a, h in heads.items():
            bz, rz, nz, vz = [h.logits(m)[:, 0] for m in (bx, rx, nx, x)]
            for setting, measures in results[site]["arms"][a].items():
                alerts = fire(det, site, rz, rr, measures)
                if a == "A" and setting == "fixed":
                    assert np.array_equal(alerts, expected[site])
                fresh = episode_starts(alerts, rr)
                hit = np.array([alerts[i].any() for _, i, _ in events])
                strict = distinct_hits(fresh, events)
                hits[a, setting] = hit, strict
                baseline = hits["A", setting]
                count = int(episode_starts(fire(det, site, bz, br, measures), br).sum())
                measures.update(real=paired(events, hit, baseline[0]),
                                fresh=paired(events, strict, baseline[1]),
                                bg_count=count, bg_daily=round(count * 24 / hours, 2),
                                normal=len(np.unique(nr[fire(det, site, nz, nr, measures)])),
                                isolated=isolated(det, site, vz, row, selected, measures))
                print(site, a, setting, hit.sum(), strict.sum(), count, measures["normal"], measures["isolated"])
        if comparisons:
            results[site]["paired_real"] = {
                f"{a} vs {b}": {s: paired(events, hits[a, s][0], hits[b, s][0]) for s in ("1", "2")}
                for a, b in comparisons
            }
        del bx
    return results


def main():
    det = Detector.load(bundle_path("strix_3.6"))
    heads = {a: LinearHead.load(OUT/f"{a}.npz") for a in "ABCD"}
    results = evaluate(det, heads, json.loads((OUT/"training.json").read_text()))
    (OUT/"results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
