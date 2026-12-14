"""Frozen 2 x 2 x 2 comparison for a single set of heads with two site profiles."""
import csv
import hashlib
import json
from collections import Counter
from types import SimpleNamespace

import numpy as np

from combined import GAIN, detector
from evaluate import background, isolated, paired
from fit import HERE, OUT, view
from normal_head import adjust
from quiet_levels import measure, summarize
from quiet_transfer import extra_background, real_inputs
from rsed.build import data
from rsed.build.splits import HOSPITAL_DRAW, HOSPITAL_SCENES, user_of
from rsed.detector import Detector, bundle_path
from rsed.detector.features import Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import sigmoid
from separate import counts, decide, real_metrics, shifts

# G and A substitute 3.7 heads. N applies the same gain-augmented N1 in both profiles.
ARMS = ("base", "G", "A", "N", "GA", "GN", "AN", "GAN")
REFERENCE = "quiet37"


def load_json(path):
    return json.loads(path.read_text())


def export_csv(result):
    with (OUT / "components.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["profile", "arm", "real_355", "exact_real_355", "inferred_bad",
                         "background_hours", "background_alerts", "ordinary_26", "glass_175",
                         "confusers_110", "loud_886", "mid_1017", "zero_372", "mixed_2275"])
        for site in ("home", "hospital"):
            data = result[site]
            hours = data["screened_hours"] if site == "hospital" else data["background_hours"] + data["extra_hours"]
            for arm, row in data["arms"].items():
                real, glass = row["real"], row["glass_trials"]
                levels = row["mixtures"]["levels"]
                writer.writerow([site, arm, real["hits"], real["exact"], real["inferred_episodes"]["bad"],
                                 round(hours, 5), row["episodes"], row["normal_clips"], glass["glass"],
                                 glass["negative"], *(levels[k][0] for k in ("loud", "mid", "zero", "all"))])


def mixtures(cache, keys, val):
    rows, xs, starts, ends = [], [], [], []
    for part in (data.SINS_PARTS["home_mix"], "sins_test"):
        hw = data._windows_of(part)
        keep = np.array([r.hazard in keys or r.hazard == "fireworks" for r in hw.rows])
        rows.extend(r for r, k in zip(hw.rows, keep) if k)
        xs.append(cache.windows(part)[keep[hw.row]])
        starts.extend(hw.onset[keep])
        ends.extend(hw.offset[keep])
        assert np.array_equal(hw.start_s, np.tile(np.arange(9), len(hw.rows)))
    assert len(rows) == 2275
    assert len({(r.event_source, r.event_clip) for r in rows}) == 460
    with np.load(OUT / "component_mix.npz") as z:
        assert z["ids"].tolist() == [r.mix_id for r in rows]
        idx = z["indices"]
        assert len(np.unique(idx)) == len(rows)
        assert z["background"].tolist() == [val[i].bg_key for i in idx]
        np.testing.assert_allclose(z["onset"], starts, atol=.001)
        np.testing.assert_allclose(z["offset"], ends, atol=.001)
        hospital = z["x"]
    home = np.vstack(xs)
    assert hospital.shape == home.shape == (9 * len(rows), 223)
    hw = SimpleNamespace(rows=rows, onset=np.array(starts), offset=np.array(ends),
                         row=np.repeat(np.arange(len(rows)), 9), start_s=np.tile(np.arange(9), len(rows)))
    return hw, {"hospital": hospital, "home": home}, idx


def scores(base, quiet, n1, site, x, row):
    small = np.ascontiguousarray(x[:, :221])
    raw = base.logits(Features(base.layout, small, row), site)
    alternate = quiet.logits(Features(quiet.layout, x, row), "home")
    g, a = [base.keys.index(k) for k in ("glass_break", "adult_cry")]
    result = {}
    for arm in ARMS:
        z = raw.copy()
        if "G" in arm:
            z[:, g] = alternate[:, g]
        if "A" in arm:
            z[:, a] = alternate[:, a]
        result[arm] = adjust(base, z, small, n1 if "N" in arm else None)
    if site == "home":
        result[REFERENCE] = alternate
    return result


def calibrate(base, site, logits, row, target):
    # Equal column scores always receive identical offsets. Fit on background alone.
    saved, deltas = {}, {}
    for arm in ARMS:
        delta = []
        for i, key in enumerate(base.keys):
            z = logits[arm][:, i]
            ident = (key, hashlib.sha256(z.tobytes()).digest())
            if ident not in saved:
                saved[ident] = shifts(base, site, key, z, row)
            delta.append(saved[ident][str(target[key])])
        deltas[arm] = delta
    if site == "home":
        deltas[REFERENCE] = [0.] * len(base.keys)
    return deltas


def glass_trials(site, base, quiet, n1, offsets):
    with np.load(OUT / "validation.npz") as z:
        trials = json.loads(str(z["trials"]))
        select = [i for i, t in enumerate(trials) if t["site"] == site]
        x = z["x"][select].reshape(-1, 221)
    trials = [trials[i] for i in select]
    row = np.repeat(np.arange(2 * len(trials)), 29)
    # The final two 3.7 inputs have exactly zero weight for glass.
    head = quiet.heads["glass"]
    assert not head.weight[221:].any()
    donor = head.logits(np.pad(x, ((0, 0), (0, 2))))[:, 0]
    stock = base.heads["glass"].logits(x)[:, 0]
    j = base.keys.index("glass_break")
    result = {}
    for arm, delta in offsets.items():
        det = quiet if arm == REFERENCE else base
        z = donor if "G" in arm or arm == REFERENCE else stock
        if "N" in arm:
            z = z - sigmoid(n1.logits(x)[:, 0])
        result[arm] = isolated(det, site, z, row, trials, dict(shift=delta[j]))
    return result


def mix_stats(hw, fired, keys):
    part = measure(hw, dict(zip(keys, fired.T)))
    _, labels, keep, hit = part
    assert keep.all()
    levels = summarize(part)
    assert [v[1] for v in levels.values()] == [886, 1017, 372, 2275]
    return dict(levels=levels, by_class={k: int(hit[labels == k].sum()) for k in keys}), hit


def contrasts(real, mixed, events, clips, ref):
    return {arm: dict(real=paired(events, real[arm], real[ref]), mixtures=paired(clips, mixed[arm], mixed[ref]))
            for arm in real if arm != ref}


def held_out_users(base, bg, row, clean, users, mix, hw, mix_ids, real, rr, files):
    """Sensitivity check. Fit learned shifts on four folds and score the remaining users."""
    groups = np.unique(users[row[clean]])
    folds = np.array_split(np.random.default_rng(3802).permutation(groups), 5)
    target = {k: 1 for k in base.keys}
    results = {arm: dict(real_hits=[], episodes=0, shifts=[]) for arm in ARMS}
    predictions = {arm: np.zeros_like(mix[arm], dtype=bool) for arm in ARMS}
    cover = np.zeros(len(row), int)
    covered_events = np.zeros(len(mix_ids), int)
    sizes = []
    for fold in folds:
        held = np.isin(users, fold)
        fit = clean & ~held[row]
        test = clean & held[row]
        windows = held[mix_ids][hw.row]
        assert not set(users[row[fit]]) & set(users[row[test]])
        cover += test
        covered_events += held[mix_ids]
        sizes.append(dict(users=len(fold), calibration_hours=round(fit.sum() / 3240, 5),
                          background_hours=round(test.sum() / 3240, 5)))
        offsets = calibrate(base, "hospital", {a: z[fit] for a, z in bg.items()}, row[fit], target)
        for arm, delta in offsets.items():
            alert = decide(base, bg[arm][test], row[test], "hospital", delta)
            trial = decide(base, mix[arm][windows], hw.row[windows], "hospital", delta)
            outcome = decide(base, real[arm], rr, "hospital", delta)
            predictions[arm][windows] = trial.fired
            results[arm]["episodes"] += int(alert.onset.sum())
            results[arm]["real_hits"].append(real_metrics(files, outcome, "hospital", False)[0]["hits"])
            results[arm]["shifts"].append(dict(zip(base.keys, delta)))
    assert np.array_equal(cover, clean) and np.all(covered_events == 1)
    for arm in ARMS:
        results[arm]["mixtures"] = mix_stats(hw, predictions[arm], base.keys)[0]
    return dict(folds=sizes, arms=results)


def draw_check(base, cache, train, draws, sample, score, target, validation, evaluation):
    """Repeat the Hospital offset fit for all five existing Train draws, holding rules fixed."""
    bg, br, clean = validation
    real, rr, files, mix, hw = evaluation
    results = []
    for i, draw in enumerate(draws):
        keys = set(draw)
        keep = np.array([r.bg_key in keys for r in train.rows])
        ids = np.flatnonzero(keep[train.row])
        cr = train.row[ids]
        assert len(ids) == 9 * len(keys)
        cal = score(cache.windows(data.TRAIN_STREAM, ids), cr)
        offsets = calibrate(base, "hospital", cal, cr, target)
        arms = {}
        for arm, delta in offsets.items():
            outcome = decide(base, real[arm], rr, "hospital", delta)
            alert = decide(base, bg[arm], br, "hospital", delta)
            trial = decide(base, mix[arm], hw.row, "hospital", delta)
            arms[arm] = dict(real=real_metrics(files, outcome, "hospital", False)[0]["hits"],
                             episodes=int(alert.onset[clean].sum()),
                             mixed=mix_stats(hw, trial.fired, base.keys)[0]["levels"]["all"][0],
                             shifts=dict(zip(base.keys, delta)))
        results.append(dict(draw=i, hours=len(keys) / 360, overlap=int(keep[sample].sum()), arms=arms))
        print("Hospital draw", i, [arms[a]["real"] for a in ARMS], flush=True)
    return results


def main():
    base = detector("legacy", "N")
    quiet = Detector.load(bundle_path("strix_3.7_quiet"))
    n1 = LinearHead.load(GAIN / "N1_0_gain.npz")
    assert n1.meta["fractions"] == [.05, .85, .10]
    assert base.keys == quiet.keys
    cache = view(quiet)
    np.testing.assert_array_equal(cache.columns[:221], view(base).columns)
    for key in ("glass_break", "adult_cry"):
        i = base.keys.index(key)
        assert base.spec.hazards[i].source == quiet.spec.hazards[i].source
        assert not any(d.site(s).params.get(key) for d, s in
                       ((base, "hospital"), (base, "home"), (quiet, "home")))
    rx, rr, files = real_inputs(base, cache)
    events = [(g, e["hazard"]) for _, _, labels, g, _ in files for e in labels]
    assert (len(files), len(rr), len(events)) == (98, 5909, 355)
    with np.load(OUT / "component_normal.npz") as z:
        nx, nr = z["x"], z["row"]
    assert len(np.unique(nr)) == 26
    with np.load(OUT / "normal.npz") as z:
        np.testing.assert_array_equal(nx[:, :221], z["x"])
        np.testing.assert_array_equal(nr, z["row"])
    val = data.manifest(data.VAL_STREAM).rows
    users = np.array([user_of(r) for r in val])
    train = data.manifest(data.TRAIN_STREAM)
    sample = train.row[data.background_sample(len(train.row))]
    train_users = {user_of(train.rows[i]) for i in sample}
    assert not train_users.intersection(users)
    hw, mx, mix_ids = mixtures(cache, base.keys, val)
    with data.BACKGROUND_REVIEW.open() as f:
        blocked = {r["bg_key"] for r in csv.DictReader(f) if r["result"] != "none"}
    clean = np.array([r.scene in HOSPITAL_SCENES and r.bg_key not in blocked for r in val])
    assert clean[mix_ids].all()
    clips = [(r.event_source + "/" + r.event_clip, r.hazard) for r in hw.rows]
    ref = load_json(HERE / "quiet_combined.json")["previous_N_all"]
    prior = load_json(HERE / "combined.json")["arms"]["previous_N_all"]
    draws = load_json(OUT.parent / "zero_shot_listener/hospital_draws.json")
    keys = set(draws[HOSPITAL_DRAW])
    overlap = sum(train.rows[i].bg_key in keys for i in sample)
    assert overlap == 21283
    result = dict(recordings=len(files), real_events=dict(Counter(k for _, k in events)),
                  real_sources=len(set(g for g, _ in events)), normal_clips=len(np.unique(nr)),
                  mix_events=dict(Counter("explosion" if k == "fireworks" else k for _, k in clips)),
                  mix_clips=len(set(c for c, _ in clips)), mix_scenes=dict(Counter(val[i].scene for i in mix_ids)),
                  train_users=len(train_users), val_users=len(set(users)), original_overlap=overlap)
    for site in ("home", "hospital"):
        print(site, "scoring", flush=True)
        def score(x, row):
            return scores(base, quiet, n1, site, x, row)

        cx, cr, ch = background(cache, site, True)
        cal = score(cx, cr)
        del cx
        target = (ref["calibration"]["arms"]["quiet37"]["by_class"] if site == "home"
                  else prior["2"]["calibration"]["by_class"])
        offsets = calibrate(base, site, cal, cr, target)
        checks = glass_trials(site, base, quiet, n1, offsets)
        real, normal, mix = score(rx, rr), score(nx, nr), score(mx[site], hw.row)
        bx, br, bh = background(cache, site, False)
        bg = score(bx, br)
        del bx
        if site == "home":
            ex, er, eh = extra_background(quiet)
            extra = score(ex, er)
        arms, hits, mhits = {}, {}, {}
        for arm, delta in offsets.items():
            d = quiet if arm == REFERENCE else base

            def apply(z, row):
                return decide(d, z[arm], row, site, delta)

            cal_counts = counts(apply(cal, cr), cr)
            assert cal_counts["by_class"] == target and cal_counts["episodes"] == (12 if site == "home" else 15)
            stats, hits[arm] = real_metrics(files, apply(real, rr), site, False)
            measures, mhits[arm] = mix_stats(hw, apply(mix, hw.row).fired, d.keys)
            alert = apply(bg, br)
            background_counts = counts(alert, br)
            if site == "home":
                extra_counts = counts(apply(extra, er), er)
                episodes = background_counts["episodes"] + extra_counts["episodes"]
            else:
                episodes = int(alert.onset[clean[br]].sum())
            ordinary = apply(normal, nr)
            arms[arm] = dict(shifts=dict(zip(d.keys, delta)), calibration=cal_counts, real=stats,
                             mixtures=measures, background=background_counts, episodes=episodes,
                             normal_clips=len(np.unique(nr[ordinary.onset])), glass_trials=checks[arm])
            if site == "home":
                arms[arm]["extra"] = extra_counts
            print(arm, stats["hits"], measures["levels"]["all"][0], episodes, arms[arm]["normal_clips"],
                  checks[arm]["glass"], checks[arm]["negative"], flush=True)
        out = result[site] = dict(calibration_hours=ch, background_hours=bh, arms=arms,
                                  vs_base=contrasts(hits, mhits, events, clips, "base"))
        if site == "home":
            out.update(extra_hours=eh, vs_quiet37=contrasts(hits, mhits, events, clips, REFERENCE))
            levels = load_json(HERE / "quiet_levels.json")["current_5s"]
            for name, previous in (("base", "recalibrated"), (REFERENCE, REFERENCE)):
                saved = ref["current"]["arms"][previous]
                assert all(v == saved[k] for k, v in arms[name]["real"].items())
                assert arms[name]["mixtures"]["levels"] == levels["previous_N_all" if name == "base" else name]
                assert arms[name]["background"] == ref["sins_test"]["arms"][previous]
                assert arms[name]["extra"] == ref["extra"]["arms"][previous]
        else:
            out["screened_hours"] = float(clean[br].sum() / 3240)
            for key in ("shifts", "calibration", "real", "background", "normal_clips", "glass_trials"):
                assert arms["base"][key] == prior["2"][key], key
            assert arms["base"]["episodes"] == prior["2"]["screened_background_episodes"]
            print("Checking held-out recording users", flush=True)
            out["val_sensitivity"] = held_out_users(base, bg, br, clean[br], users, mix, hw, mix_ids, real, rr, files)
            out["draws"] = draw_check(base, cache, train, draws, sample, score, target, (bg, br, clean[br]),
                                      (real, rr, files, mix, hw))
            for name, row in out["draws"][HOSPITAL_DRAW]["arms"].items():
                assert row["shifts"] == arms[name]["shifts"]
                assert row["real"] == arms[name]["real"]["hits"]
                assert row["episodes"] == arms[name]["episodes"]
                assert row["mixed"] == arms[name]["mixtures"]["levels"]["all"][0]
    (OUT / "components.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    export_csv(result)


if __name__ == "__main__":
    main()
