"""Compare glass confusers and ordinary audio separately, including full-system outcomes."""
import json
from collections import Counter
from dataclasses import replace
from urllib.parse import parse_qs, urlparse

import numpy as np

from evaluate import SITES, background, distinct_hits, isolated, paired, recordings
from fit import HERE, KEY, OUT, view
from fit_separate import WORK
from rsed.build import data
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.features import Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import sigmoid
from rsed.reallife.evaluate import LAG_S, detection_delays, labelled_events
from rsed.reallife.verdicts import inferred
from rsed.recordings import RecordingStore
from rsed.recordings.document import episodes

MODES = ("fixed", "1", "2")
# Glass training, then whether the other trainable heads also get normal audio.
ARMS = {"A": ("A", False), "C": ("C", False), "H": ("H", False), "N": ("N", False),
        "D": ("D", False), "A_all": ("A_normal", True), "N_all": ("N", True), "D_all": ("D", True)}
CONTRASTS = [("C", "H"), ("C", "N"), ("H", "D"), ("N", "D"),
             ("A", "A_all"), ("C", "N_all"), ("H", "D_all"), ("N", "N_all")]


def model(glass, normal):
    d = Detector.load(bundle_path("strix_3.6"))
    if glass != "A":
        folder = HERE / "heads" if glass in ("C", "D") else WORK
        d.heads["glass"] = LinearHead.load(folder / f"{glass}.npz")
    if normal:
        for name in ("main", "baby_cry", "adult_cry"):
            d.heads[name] = LinearHead.load(WORK / f"normal_{name}.npz")
    return d


def shifts(det, site, key, z, row):
    """Match each trainable class before cross-class relabelling. Leave explosion unchanged."""
    profile = det.site(site)

    def count(delta):
        values = z + np.float32(delta)
        _, on = det.spec.rule(key).decide(sigmoid(values), row, *profile.thresholds[key])
        if key in profile.early_alerts:
            on |= profile.early_alerts[key].fires(values, row)
        return int(episode_starts(on, row).sum())

    offsets = {"fixed": 0.}
    for target in (1, 2):
        if key == "explosion":
            offsets[str(target)] = 0.
            continue
        lo, hi = -16., 16.
        assert count(lo) == 0 and count(hi) > target
        for _ in range(23):
            mid = (lo + hi) / 2
            if count(mid) <= target:
                lo = mid
            else:
                hi = mid
        assert count(lo) == target, (site, key, target, count(lo))
        offsets[str(target)] = lo
    return offsets


def decide(d, z, row, site, delta):
    adjusted = z + np.asarray(delta, dtype=np.float32)
    return d.decide(sigmoid(adjusted), row, site, logits=adjusted)


def counts(decision, row):
    per_class = {k: int(episode_starts(decision.fired[:, i], row).sum()) for i, k in enumerate(decision.keys)}
    assert np.array_equal(decision.onset, episode_starts(decision.fired.any(1), row))
    return dict(episodes=int(decision.onset.sum()), by_class=per_class)


def real_files(det, row):
    store = RecordingStore.named()
    files = []
    for slug in store.slugs():
        lab = store.labels_of(slug)
        if lab is None:
            continue
        url = urlparse(store.meta(slug).get("youtube") or "")
        video = parse_qs(url.query).get("v", [url.path.rstrip("/").rsplit("/", 1)[-1]])[0]
        group = video if len(video) == 11 else slug
        starts = store.window_starts(slug, 2, 1)
        events = labelled_events(lab, {"label_map": det.spec.label_map()})
        expected = json.loads(store.model_file(slug, "strix_3.6").read_text())
        idx = np.flatnonzero(row == len(files))
        assert len(idx) == len(starts) and expected["hazards"] == det.keys
        files.append((idx, starts, events, group, expected["decisions"]))
    return files


def real_metrics(files, outcome, site, check):
    hits, any_hits, exact, verdicts = [], [], [], Counter()
    for idx, starts, events, _, expected in files:
        local = replace(outcome, scores=outcome.scores[idx], fired=outcome.fired[idx],
                        primary=outcome.primary[idx], onset=outcome.onset[idx])
        if check:
            assert np.array_equal(local.fired, expected[site]["fired"])
        doc = dict(window_starts=starts, window_seconds=2, hazards=local.keys,
                   decisions={site: {"fired": local.fired}}, scores_by_set={site: local.scores})
        for e in events:
            delay = detection_delays(doc, site, e["hazard"], e["start"], e["end"])
            hits.append(delay["aware"] is not None and delay["aware"] <= 5)
            any_hits.append(delay["any"] is not None and delay["any"] <= 5)
            j = local.keys.index(e["hazard"])
            exact.append(any(local.fired[i, j] and e["start"] < t+2 <= e["start"]+5 and t < e["end"]+LAG_S
                             for i, t in enumerate(starts)))
        verdicts.update(inferred(ep, events) for ep in episodes(local, starts, 2))
    assert sum(verdicts.values()) == outcome.onset.sum()
    keys = np.array([e["hazard"] for _, _, events, _, _ in files for e in events])
    return (dict(hits=sum(hits), any_hits=sum(any_hits), exact=sum(exact), inferred_episodes=dict(verdicts),
                 by_class={k: int(np.sum(np.asarray(hits)[keys == k])) for k in outcome.keys}),
            np.asarray(hits))


def home_mixtures(cache, det, arms):
    """SINS Test with FSD50K Eval, AOB and ESC-50. Also report the FSD50K subset."""
    groups = []
    totals, clips = Counter(), set()
    fsd_totals, fsd_clips = Counter(), set()
    mapping = det.spec.label_map()
    for part in (data.SINS_PARTS["home_mix"], "sins_test"):
        hw = data._windows_of(part)
        own = np.array([mapping.get(r.hazard, r.hazard) for r in hw.rows])
        fsd = np.array([r.event_source == "fsd50k" for r in hw.rows])
        for k, r, is_fsd in zip(own, hw.rows, fsd):
            if k in det.keys:
                totals[str(k)] += 1
                clips.add((r.event_source, r.event_clip))
                if is_fsd:
                    assert r.event_clip.startswith("eval/")
                    fsd_totals[str(k)] += 1
                    fsd_clips.add(r.event_clip)
        delay = hw.start_s + 2 - hw.onset[hw.row]
        timely = (delay > 0) & (delay <= 5) & (hw.start_s < hw.offset[hw.row] + LAG_S)
        groups.append((Features(det.layout, cache.windows(part), hw.row), own, timely, fsd))
    for arm, config in ARMS.items():
        d = model(*config)
        scores = [d.logits(f, "home") for f, _, _, _ in groups]
        for mode, measures in arms[arm].items():
            delta = [measures["shifts"][k] for k in d.keys]
            correct, fsd_correct = Counter(), Counter()
            for (f, own, timely, fsd), z in zip(groups, scores):
                outcome = decide(d, z, f.row, "home", delta)
                for j, k in enumerate(d.keys):
                    rows = np.unique(f.row[timely & outcome.fired[:, j]])
                    correct[k] += int((own[rows] == k).sum())
                    if k in fsd_totals:
                        fsd_correct[k] += int(((own[rows] == k) & fsd[rows]).sum())
            measures["mixtures"] = dict(hits=sum(correct.values()), by_class=dict(correct),
                                        fsd_hits=sum(fsd_correct.values()), fsd_by_class=dict(fsd_correct))
    return dict(events=dict(totals), clips=len(clips), fsd_events=dict(fsd_totals), fsd_clips=len(fsd_clips))


def main():
    models = {a: model(*config) for a, config in ARMS.items()}
    base = models["A"]
    cache = view(base)
    original = json.loads((HERE / "results.json").read_text())
    rx, rr, glass_events, _ = recordings(base)
    control = model("A", False)
    for name in ("main", "baby_cry", "adult_cry"):
        control.heads[name] = LinearHead.load(WORK / f"base_{name}.npz")
    for site in SITES:
        features = Features(base.layout, rx, rr)
        assert np.array_equal(base.run(features, site).fired, control.run(features, site).fired)
    files = real_files(base, rr)
    events = [(group, e["hazard"]) for _, _, labels, group, _ in files for e in labels]
    glass_mask = np.array([k == KEY for _, k in events])
    counts_by_class = Counter(k for _, k in events)
    assert set(counts_by_class) == set(base.keys)
    result = dict(files=len(files), events=dict(counts_by_class), sources=len(set(g for g, _ in events)))
    with np.load(OUT / "normal.npz") as z:
        nx, nr = z["x"], z["row"]
    with np.load(OUT / "validation.npz") as z:
        vx, trials = z["x"], json.loads(str(z["trials"]))
    for site in SITES:
        cx, cr, ch = background(cache, site, True)
        bx, br, bh = background(cache, site, False)
        keep = [i for i, t in enumerate(trials) if t["site"] == site]
        selected = [trials[i] for i in keep]
        x = vx[keep].reshape(-1, vx.shape[-1])
        row = np.repeat(np.arange(2 * len(keep)), 29)
        result[site] = dict(calibration_hours=ch, background_hours=bh, arms={}, paired={})
        trained, hits, unchanged = {}, {}, {}
        for arm, d in models.items():
            glass, normal = ARMS[arm]
            site_data = result[site]["arms"][arm] = {}
            cz, bz, rz, nz = [d.logits(Features(d.layout, values, ids), site)
                              for values, ids in ((cx, cr), (bx, br), (rx, rr), (nx, nr))]
            vz = d.heads["glass"].logits(x)[:, 0]
            offsets = {}
            for i, k in enumerate(d.keys):
                tag = (k, glass if k == KEY else normal)
                if tag not in trained:
                    trained[tag] = shifts(d, site, k, cz[:, i], cr)
                offsets[k] = trained[tag]
            j = d.keys.index(KEY)
            for mode in MODES:
                delta = [offsets[k][mode] for k in d.keys]
                cal, bg, real, ordinary = [decide(d, z, r, site, delta)
                                           for z, r in ((cz, cr), (bz, br), (rz, rr), (nz, nr))]
                measures, hit = real_metrics(files, real, site, arm == "A" and mode == "fixed")
                hits[arm, mode] = hit
                if arm == "A":
                    unchanged[mode] = real.fired.copy()
                check = [i for i, k in enumerate(d.keys) if k == "explosion" or (not normal and k != KEY)]
                assert np.array_equal(real.fired[:, check], unchanged[mode][:, check])
                fresh = distinct_hits(episode_starts(real.fired[:, j], rr), glass_events)
                measures["fresh_glass"] = int(fresh.sum())
                challenge = isolated(d, site, vz, row, selected, dict(shift=delta[j]))
                clips = {k: len(np.unique(nr[ordinary.fired[:, i]])) for i, k in enumerate(d.keys)}
                out = dict(shifts=dict(zip(d.keys, delta)), calibration=counts(cal, cr), bg=counts(bg, br),
                           real=measures, normal_clips=len(np.unique(nr[ordinary.onset])),
                           normal_by_class=clips, challenge=challenge)
                if glass in ("A", "C", "D"):
                    ref = original[site]["arms"][glass][mode]
                    assert (ref["real"]["hits"], ref["fresh"]["hits"], ref["normal"], ref["bg_count"], ref["isolated"]) == (
                        measures["by_class"][KEY], measures["fresh_glass"], clips[KEY], out["bg"]["by_class"][KEY], challenge)
                site_data[mode] = out
                print(site, arm, mode, measures["hits"], measures["by_class"][KEY], out["bg"]["episodes"],
                      out["normal_clips"], challenge["negative"], flush=True)
        for a, b in CONTRASTS:
            result[site]["paired"][f"{b}-{a}"] = {
                mode: dict(all_events=paired(events, hits[b, mode], hits[a, mode]),
                           glass=paired(glass_events, hits[b, mode][glass_mask], hits[a, mode][glass_mask]))
                for mode in MODES}
        del cx, bx
    result["home"]["mixtures"] = home_mixtures(cache, base, result["home"]["arms"])
    (WORK / "report.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
