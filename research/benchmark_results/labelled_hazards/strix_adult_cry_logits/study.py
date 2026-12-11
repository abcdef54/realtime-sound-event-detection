"""Compare compact adult-cry readouts against Strix 3.6 with matched alert budgets."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "strix_full_audioset"))

import compare as bench
from extract_features import COCHL_TEST_MIX, COCHL_TEST_STREAM, recipe
from selected import TrainingView
from rsed.audio import tile_starts
from rsed.build import data, extract
from rsed.build.sites import HOME, HOSPITAL
from rsed.build.system import Scored, stream_hours
from rsed.build.training import train_linear_head
from rsed.detector import Detector, bundle_path, episode_starts
from rsed.detector.calibration import calibrate
from rsed.detector.features import FeatureLayout, Features
from rsed.detector.head import LinearHead
from rsed.detector.sources import ScoringContext, sigmoid, with_context
from rsed.hazards.mixtures import EVENT_ROOTS, EventAudio, HazardWindows, MixRow
from rsed.reallife.evaluate import detection_delays, labelled_events, match_verdicts
from rsed.reallife.verdicts import inferred
from rsed.recordings import RecordingStore
from rsed.recordings.document import episodes
from rsed.runtime.tflm import TFLMFeatureModel

KEY = "adult_cry"
STOCK = "released"
IDS = (0, 16, 59, 14)
ARMS = {"refit29": 0, "speech_laughter": 2, "speech_laughter_hiccup_screaming": 4}
WORK = Path("results/strix_adult_cry_logits")
COCHL_CRY = "cochl_test"


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def columns(det, wide_meta):
    release = json.loads((det.bundle / det.spec.feature_metadata).read_text())
    selected = release["additional_audioset_classes"] + list(IDS)
    ids = wide_meta["additional_audioset_classes"]
    return np.r_[np.arange(215), [215 + ids.index(k) for k in selected]]


def extract_speech(layout, cols):
    fsd = Path(EVENT_ROOTS["fsd50k"])
    ratings = json.loads((fsd / "FSD50K.metadata/pp_pnp_ratings_FSD50K.json").read_text())
    speech = {"Human_voice", "Speech", "Male_speech_and_man_speaking",
              "Female_speech_and_woman_speaking"}
    with data.CRYING_REVIEW.open() as f:
        reviewed = {r["fname"] for r in csv.DictReader(f)}
    with (fsd / "FSD50K.ground_truth/dev.csv").open() as f:
        candidates = []
        for r in csv.DictReader(f):
            votes = ratings.get(r["fname"], {}).get("/m/09x0r", [])
            if (r["split"] == "train" and r["fname"] not in reviewed and votes and all(v == 1 for v in votes)
                    and set(r["labels"].split(",")) <= speech and "Speech" in r["labels"].split(",")):
                candidates.append(r["fname"])
    clips = np.random.default_rng(0).permutation(sorted(candidates))[:128].tolist()
    assert len(clips) == 128
    audio = EventAudio(EVENT_ROOTS)
    model = TFLMFeatureModel(recipe().feature_model, layout)
    batches = []
    for clip in clips:
        y = audio.load("fsd50k", f"FSD50K.dev_audio/{clip}.wav")[:256000]
        y = np.pad(y, (0, max(0, 64000 - len(y))))
        starts = tile_starts(len(y), 64000, 32000)
        main, extra = model.segments(np.stack([y[s:s + 64000] for s in starts]))
        q = np.column_stack([main, extra])[:, cols].astype(np.float32)
        x = (q - layout.zero_point[cols]) * layout.scale[cols]
        batches.append(with_context(x, np.zeros(len(x), int), 2))
    return np.concatenate(batches), clips


def fit(cache, det, cols):
    head = bench.STRIX_35.head(KEY)
    training = head.training.build(TrainingView(cache, cols), head, None)
    speech, clips = extract_speech(cache.layout, cols)
    x = np.vstack([training.x[~training.val], speech])
    y = np.vstack([training.y[~training.val], np.zeros((len(speech), 1), np.uint8)])
    out, reports = {}, {}
    for name, n in ARMS.items():
        width = det.layout.width + n
        x_cols = np.r_[np.arange(width), len(cols) + np.arange(width)]
        fit, report = train_linear_head(x[:, x_cols], y, [KEY], weight_decays=(0.01,),
                                        device="cpu", feature=f"Strix 3.6 + {n} logits")
        report["additional_ids"] = list(IDS[:n])
        fit.save(WORK / f"{name}.npz")
        out[name], reports[name] = fit, report
        print(f"{name}: fit {len(x)} windows ({int(y.sum())} positives)", flush=True)
    return out, dict(arms=reports, speech_clips=clips, speech_windows=len(speech),
                     held_out_windows=int(training.val.sum()))


def supplemental(cache):
    """Replay the fixed FSD50K Eval crying supplement mixed over CochlScene Test."""
    rows = json.loads((data.CRYING / f"{COCHL_CRY}_rows.json").read_text())
    model = TFLMFeatureModel(recipe().feature_model, cache.layout)
    extract._WORKER.update(model=model, events=EventAudio(EVENT_ROOTS), win=64000, hop=32000)
    with np.load(data.CRYING / f"{COCHL_CRY}.npz") as z:
        row, start, onset, offset = (z[k] for k in ("row", "start_s", "onset", "offset"))
    raw = []
    for i, r in enumerate(rows):
        begins = np.rint(start[row == i] * 32000).astype(int).tolist()
        result, error = extract._work((r, begins, False))
        if error:
            raise RuntimeError(error)
        main, extra, _, on, off = result
        np.testing.assert_allclose([on, off], [onset[i], offset[i]], atol=2e-5)
        raw.append((main, extra))
    main, extra = (np.concatenate(a) for a in zip(*raw, strict=True))
    hw = HazardWindows(np.zeros((len(row), 1), np.float32), row, start, onset, offset,
                       [MixRow(**r) for r in rows], {"window_seconds": 2., "hop_seconds": 1.})
    return data.Part(hw, cache.layout.dequantise(main, extra, row))


class Study:
    def __init__(self, det, fits, cols):
        self.det = det
        self.fits = fits
        self.cols = cols
        self.target = det.keys.index(KEY)
        self.dog = det.keys.index("dog_bark")
        self.rule = det.spec.rule(KEY)
        self.relabel = next(r for r in det.spec.relabelling if r.to == KEY)
        assert self.relabel.rename == "dog_bark"
        assert all(KEY not in s.early_alerts for s in det.spec.sites.values())

    def raw(self, wide):
        sel = wide.x[:, self.cols]
        common = Features(self.det.layout, np.ascontiguousarray(sel[:, :self.det.layout.width]), wide.row)
        orig = ScoringContext(common, self.det.heads)
        raw = {h.key: h.source.raw(orig) for h in self.det.spec.hazards}
        for name, n in ARMS.items():
            x = np.ascontiguousarray(sel[:, :self.det.layout.width + n])
            raw[name] = self.fits[name].logits(with_context(x, wide.row, 2))
        return raw

    def part(self, part):
        return Scored(part.hw, self.raw(part.features))

    def logits(self, raw, site):
        return np.column_stack([h.source.combine(raw[h.key], site.params.get(h.key, {}))
                                for h in self.det.spec.hazards]).astype(np.float32, copy=False)

    def target_scores(self, raw, arm):
        return sigmoid(raw[arm if arm != STOCK else KEY][:, 0].astype(np.float32))

    def decide(self, raw, row, site, arm, limits):
        z = self.logits(raw, site)
        if arm != STOCK:
            z[:, self.target] = raw[arm][:, 0]
        changed = replace(site, thresholds={**site.thresholds, KEY: limits})
        return self.det.decide(sigmoid(z), row, changed, logits=z)

    def background(self, g, site, arm, limits):
        d = self.decide(g.raw, g.row, site, arm, limits)
        counts = {k: int(episode_starts(d.fired[:, i], g.row).sum()) for i, k in enumerate(self.det.keys)}
        return background_rates(dict(hours=stream_hours(g.hw), episodes=int(d.onset.sum()), classes=counts))

    def policies(self, bg, dev, site, centres, cap=None):
        """Use the largest episode pair attainable by every arm within the supplied or release counts."""
        limits = site.thresholds[KEY]
        if cap is None:
            baseline = self.background(bg, site, STOCK, limits)
            cap = (baseline["episodes"], baseline["classes"][KEY])
        z = self.logits(bg.raw, site)
        # Disable adult crying and undo its postprocessing when measuring the fixed other-class decisions.
        fixed = replace(site, thresholds={**site.thresholds, KEY: (np.inf, np.inf)})
        probs = sigmoid(z)
        probs[:, self.target] = 0
        unchanged = self.det.decide(probs, bg.row, fixed, logits=z).fired
        any_other = unchanged.any(1)
        dogs = unchanged[:, self.dog]
        options = {}
        for arm in (STOCK, *ARMS):
            p = self.target_scores(bg.raw, arm)
            relabelled = dogs & (p >= self.relabel.theta)
            t0, u0 = centres[arm]
            bg_center = calibrate(p, bg.row, stream_hours(bg.hw), self.det.spec.budget_per_hour, self.rule)
            choices = {(np.inf, np.inf), (t0, u0), bg_center}
            if arm == STOCK:
                choices.add(limits)
            for t, u in ((t0, u0), bg_center):
                logit = np.log(t / (1 - t)) if 0 < t < 1 else (np.inf if t else -np.inf)
                for delta in np.linspace(-3, 3, 121):
                    pt = float(sigmoid(np.float32(logit + delta)))
                    ft = float(u + self.rule.fallback.windows * delta)
                    choices.update(((pt, u), (t, ft), (pt, ft)))
            feasible = defaultdict(list)
            for t, u in sorted(choices):
                active = self.rule.decide(p, bg.row, t, u)[1]
                n = int(episode_starts(any_other | active, bg.row).sum())
                a = int(episode_starts(relabelled | active, bg.row).sum())
                if n <= cap[0] and a <= cap[1]:
                    feasible[n, a].append((t, u))
            options[arm] = feasible
        common = set.intersection(*(set(f) for f in options.values()))
        if not common:
            raise ValueError(f"No common episode pair below {cap}: {list(options)}")
        pair = max(common)
        selected = {}
        z = self.logits(dev.raw, site)
        no_cry = sigmoid(z)
        no_cry[:, self.target] = 0
        dog = self.det.decide(no_cry, dev.row, site, logits=z).fired[:, self.dog]
        for arm, options_for_arm in options.items():
            p = self.target_scores(dev.raw, arm)
            moved = dog & (p >= self.relabel.theta)

            def rank(limits):
                active = self.rule.decide(p, dev.row, *limits)[1] | moved
                d = bench.event_delays(dev.hw, active)
                timely = d[d <= 5]
                centre = centres[arm]
                distance = sum(abs(a - b) for a, b in zip(limits, centre) if a != b)
                return len(timely), -float(timely.sum()), -distance

            selected[arm] = max(options_for_arm[pair], key=rank)
            measured = self.background(bg, site, arm, selected[arm])
            assert (measured["episodes"], measured["classes"][KEY]) == pair
        return dict(cap=cap, matched=pair, thresholds=selected)

    def dataset_stats(self, groups, site, arm, limits):
        classes, levels = defaultdict(list), defaultdict(list)
        for g, allowed in groups:
            decision = self.decide(g.raw, g.row, site, arm, limits)
            label_map = self.det.spec.label_map()
            keys = np.array([label_map.get(r.hazard, r.hazard) for r in g.hw.rows])
            for i, k in enumerate(self.det.keys):
                if k in allowed:
                    d = bench.event_delays(g.hw, decision.fired[:, i])
                    classes[k].extend(d[keys == k].tolist())
                    if k == KEY:
                        for row, delay in zip(g.hw.rows, d, strict=True):
                            if row.hazard == KEY:
                                levels[str(row.ebr)].append(float(delay))
        return dict(overall=bench.metrics([t for a in classes.values() for t in a]),
                    classes={k: bench.metrics(classes[k]) for k in self.det.keys},
                    adult_cry_ebr={k: bench.metrics(a) for k, a in sorted(levels.items())})

    def real_stats(self, recs, site, arm, limits):
        delays = defaultdict(list)
        automatic, listening = Counter(), Counter()
        total_seconds = 0.0
        label_map = self.det.spec.label_map()
        for raw, starts, events, verdicts, seconds in recs:
            d = self.decide(raw, np.zeros(len(starts), int), site, arm, limits)
            total_seconds += seconds
            alerts = episodes(d, starts, self.det.spec.window_seconds)
            automatic.update(inferred(alert, events) for alert in alerts)
            listening.update(v or "unmatched" for v in match_verdicts(site.name, alerts, verdicts, label_map))
            doc = dict(hazards=self.det.keys, window_seconds=2, window_starts=starts,
                       decisions={"x": {"fired": d.fired}}, scores_by_set={"x": d.scores})
            for e in events:
                k = e["hazard"]
                delays[k].append(detection_delays(doc, "x", k, e["start"], e["end"])["aware"])
        hours = total_seconds / 3600
        assert sum(automatic.values()) == sum(listening.values())
        return dict(overall=bench.metrics([t for a in delays.values() for t in a]),
                    classes={k: bench.metrics(delays[k]) for k in self.det.keys},
                    alerts=dict(hours=hours, episodes=sum(automatic.values()),
                                inferred_false=automatic["bad"],
                                inferred_false_per_hour=automatic["bad"] / hours,
                                inferred_wrong_class=automatic["other_class"],
                                matched_listening_verdicts=dict(listening),
                                matched_listened_false_per_hour=listening["bad"] / hours))


def background_rates(background):
    hours = background["hours"]
    return {**background, "episodes_per_hour": background["episodes"] / hours,
            "class_episodes_per_hour": {k: n / hours for k, n in background["classes"].items()}}


def real(study, wide):
    store = RecordingStore.named()
    recs = []
    for label in sorted(bench.LABELS.glob("*.json")):
        slug = label.stem
        with np.load(bench.OUT / "real" / f"{slug}.npz") as z:
            f = wide.dequantise(z["main"], z["extra"])
        starts = store.window_starts(slug, 2, 1)
        assert len(starts) == len(f)
        labels = json.loads(label.read_text())
        events = labelled_events(labels, {"label_map": study.det.spec.label_map()})
        recs.append((study.raw(f), starts, events, labels.get("verdicts", {}), store.meta(slug)["duration"]))
    assert (len(recs), sum(len(r[2]) for r in recs)) == (98, 353)
    return recs


def finite(value):
    if isinstance(value, dict):
        return {k: finite(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [finite(v) for v in value]
    if isinstance(value, float) and np.isinf(value):
        return "inf" if value > 0 else "-inf"
    return value


def main():
    torch.set_num_threads(2)
    WORK.mkdir(parents=True, exist_ok=True)
    det = Detector.load(bundle_path("strix_3.6"))
    wide = FeatureLayout.load(recipe().feature_metadata)
    meta = json.loads(recipe().feature_metadata.read_text())
    cols = columns(det, meta)
    graph_hash = hashlib.sha256(recipe().feature_model.read_bytes()).hexdigest()
    assert graph_hash == json.loads((HERE.parent / "strix_full_audioset/results.json").read_text())["graph_sha256"]
    cache = data.FeatureCache(recipe().features_key, wide, recipe().window_features)
    fits, training = fit(cache, det, cols)
    study = Study(det, fits, cols)

    def part(name):
        return study.part(cache.part(name))

    dev = part("train")
    dev = dev.select_rows(np.array([bench.held(r.event_clip) for r in dev.hw.rows]))
    policies, backgrounds = {}, {}
    output = dict(graph_sha256=graph_hash, training=training,
                  development_clips=sorted({r.event_clip for r in dev.hw.rows}), profiles={})
    for profile in (HOME, HOSPITAL):
        site = det.site(profile.name)
        cal = part(profile.calibration_part)
        bg = {"reviewed": profile.without_hazards(part(profile.background_part))}
        if profile is HOSPITAL:
            cal = profile._draws(cal)[profile.device_index]
            bg["test"] = part(COCHL_TEST_STREAM)
        backgrounds[profile.name] = {"calibration": cal, **bg}
        centres = {STOCK: site.thresholds[KEY], **{
            arm: calibrate(study.target_scores(cal.raw, arm), cal.row,
                           stream_hours(cal.hw), det.spec.budget_per_hour, study.rule)
            for arm in ARMS}}
        policies[profile.name] = {name: study.policies(g, dev, site, centres)
                                  for name, g in backgrounds[profile.name].items()}
        print(profile.name, {k: p["matched"] for k, p in policies[profile.name].items()}, flush=True)

    # The policy file precedes all reads of real recordings and test mixture labels.
    save(WORK / "policies.json", finite(policies))
    recs = real(study, wide)
    cochl_cry = study.part(supplemental(cache))
    released = json.loads((HERE.parent / "strix_3.6/results.json").read_text())["variants"]["3.6"]
    for profile in (HOME, HOSPITAL):
        site = det.site(profile.name)
        home = profile is HOME
        mixes = [(part(profile.mixture_part if home else COCHL_TEST_MIX), set(det.keys))]
        cry = part("sins_test") if home else cochl_cry
        stages = {name: row["thresholds"] for name, row in policies[profile.name].items()}
        stages[STOCK] = {STOCK: site.thresholds[KEY]}
        results = {}
        for phase, arms in stages.items():
            results[phase] = {}
            for arm, limits in arms.items():
                bg = {k: study.background(g, site, arm, limits) for k, g in backgrounds[profile.name].items()}
                real_stats = study.real_stats(recs, site, arm, limits)
                mixtures = study.dataset_stats(mixes + ([(cry, {KEY})] if home else []), site, arm, limits)
                supplement = study.dataset_stats([(cry, {KEY})], site, arm, limits)
                results[phase][arm] = dict(background=bg, real=real_stats, mixtures=mixtures, crying=supplement)
                if phase == STOCK:
                    expected = released[site.name]
                    for field, got in (("real", real_stats), ("mixtures", mixtures)):
                        for k, metrics in got["classes"].items():
                            assert metrics["hits_5s"] == expected[field]["classes"][k]["hits_5s"], (site.name, field, k)
                    for key, record in expected["background"].items():
                        assert bg[key]["episodes"] == record["episodes"] and bg[key]["classes"] == record["classes"]
        output["profiles"][site.name] = results
    output["policies"] = finite(policies)
    save(HERE / "results.json", output)


if __name__ == "__main__":
    main()
