"""Verify the released compact graph and the Python and C decision paths."""
from collections import defaultdict
import json

import numpy as np
import torch

from package import ADDED, HERE, NAME, selected
from extract_features import COCHL_TEST_MIX, COCHL_TEST_STREAM, OUT, recipe
from rsed.build.data import _windows_of
from rsed.build.sites import HOME, HOSPITAL
from rsed.build.system import stream_hours
from rsed.detector import Detector, bundle_path
from rsed.recordings import RecordingStore
from rsed.reallife.evaluate import detection_delays, labelled_events
from rsed.runtime import cdetector
from rsed.runtime.tflm import TFLiteRefFeatureModel, TFLMFeatureModel

bench = selected.bench


def data(part, columns):
    hw = _windows_of(part)
    with np.load(recipe().window_features / f"feat_{part}.npz") as z:
        windows = z["windows"]
        if str(z["manifest_sha256"]):
            assert str(z["manifest_sha256"]) == hw.meta["manifest_sha256"]
        counts = np.bincount(hw.row, minlength=len(hw.rows))
        keep = (counts > 0) & (counts == np.bincount(hw.row[windows], minlength=len(hw.rows)))
        use = keep[hw.row[windows]]
        return hw.select_rows(keep), z["strix"][use], z["cry4"][use][:, columns]


def scored(det, main, extra, row, sites):
    col = extra[:, :det.layout.width - det.layout.n_main]
    return {site: det.run(det.features(main, col, row), site) for site in sites}


def main():
    torch.set_num_threads(1)
    old, new = (Detector.load(bundle_path(n)) for n in ("strix_3.5", NAME))
    meta = json.loads(recipe().feature_metadata.read_text())
    columns = [0, 1, 2, 3, *(4 + meta["additional_audioset_classes"].index(c) for c in ADDED)]
    assert new.layout.width == old.layout.width + len(ADDED)
    store = RecordingStore.named()
    tflm = TFLMFeatureModel(new.bundle / new.spec.feature_model, new.layout)
    ref = TFLiteRefFeatureModel(new.bundle / new.spec.feature_model, new.layout)
    result = {"feature_bytes": (new.bundle / new.spec.feature_model).stat().st_size,
              "variants": {n: {} for n in ("3.5", "3.6")}}
    recorded = []
    count = 0
    for slug in store.slugs():
        label = bench.LABELS / f"{slug}.json"
        if not label.exists():
            continue
        with np.load(OUT / "real" / f"{slug}.npz") as z:
            main, extra = z["main"], z["extra"][:, columns]
        starts = store.window_starts(slug, 2, 1)
        pcm = store.pcm(slug)
        if len(pcm) < 64000:
            pcm = np.pad(pcm, (0, 64000 - len(pcm)))
        sample = np.unique(np.linspace(0, len(starts) - 1, min(3, len(starts)), dtype=int))
        for model in (tflm, ref):
            m, e = model.stream(pcm, [round(starts[i] * 32000) for i in sample], 64000)
            np.testing.assert_array_equal(m, main[sample], err_msg=slug)
            np.testing.assert_array_equal(e, extra[sample], err_msg=slug)
        count += len(sample)
        events = labelled_events(json.loads(label.read_text()), {"label_map": new.spec.label_map()})
        recorded.append((main, extra, starts, events))

    result["compact_graph_parity_windows"] = count
    assert len(recorded) == 98 and sum(len(r[3]) for r in recorded) == 353
    m = np.vstack([r[0] for r in recorded])
    e = np.vstack([r[1] for r in recorded])
    rows = np.repeat(np.arange(len(recorded)), [len(r[2]) for r in recorded])
    c = cdetector.run(NAME, m, e, rows)
    for i, (k, a) in enumerate(scored(new, m, e, rows, c.sites).items()):
        np.testing.assert_array_equal(c.fired[i], a.fired, err_msg=k)
        np.testing.assert_array_equal(c.primary[i], a.primary, err_msg=k)
        np.testing.assert_array_equal(c.onset[i], a.onset, err_msg=k)
        np.testing.assert_allclose(c.scores[i], a.scores, atol=2e-6, rtol=0)
    result["c_real_life_parity_windows"] = len(rows)
    print(f"Compact graph output parity on {count}; C decisions match Python on {len(rows)} windows", flush=True)

    for profile in (HOME, HOSPITAL):
        name = profile.name
        mixtures = [(profile.mixture_part, set(new.keys)), ("sins_test", {"adult_cry"})] if profile is HOME else [
            (COCHL_TEST_MIX, set(new.keys))]
        bg = [("reviewed", profile.background_part)]
        if profile is HOSPITAL:
            bg.append(("test", COCHL_TEST_STREAM))
        for version, detector in (("3.5", old), ("3.6", new)):
            reports = result["variants"][version][name] = {}
            mix = defaultdict(list)
            real = defaultdict(list)
            for part, keys in mixtures:
                hw, main, extra = data(part, columns)
                decisions = scored(detector, main, extra, hw.row, (name,))[name]
                hazards = np.array([detector.spec.label_map().get(r.hazard, r.hazard) for r in hw.rows])
                for i, key in enumerate(detector.keys):
                    if key in keys:
                        mix[key].extend(bench.event_delays(hw, decisions.fired[:, i])[hazards == key])
            reports["background"] = {}
            for label, part in bg:
                hw, main, extra = data(part, columns)
                if label == "reviewed" and profile is HOSPITAL:
                    bad = bench.data.background_hazard_clips(profile.background_review)
                    keep = np.array([r.bg_key not in bad for r in hw.rows])
                    main, extra = main[keep[hw.row]], extra[keep[hw.row]]
                    hw = hw.select_rows(keep)
                decision = scored(detector, main, extra, hw.row, (name,))[name]
                reports["background"][label] = dict(hours=stream_hours(hw), episodes=int(decision.onset.sum()),
                    classes={k: int(bench.episode_starts(decision.fired[:, i], hw.row).sum())
                             for i, k in enumerate(detector.keys)})
            for main, extra, starts, events in recorded:
                decision = scored(detector, main, extra, None, (name,))[name]
                doc = dict(hazards=detector.keys, window_seconds=2, decisions={"x": {"fired": decision.fired}},
                           window_starts=starts, scores_by_set={"x": decision.scores})
                for event in events:
                    key = event["hazard"]
                    delay = detection_delays(doc, "x", key, event["start"], event["end"])["aware"]
                    real[key].append(delay)
            for kind, outcomes in (("mixtures", mix), ("real", real)):
                reports[kind] = dict(overall=bench.metrics([t for v in outcomes.values() for t in v]),
                                     classes={k: bench.metrics(outcomes[k]) for k in detector.keys})
            print(name, version, reports["real"]["overall"]["hits_5s"],
                  reports["mixtures"]["overall"]["hits_5s"], reports["background"], flush=True)
    (HERE / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
