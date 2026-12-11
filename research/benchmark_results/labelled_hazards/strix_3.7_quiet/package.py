"""Freeze and verify the calibration-selected Strix 3.7 Quiet +2 bundle."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "strix_adult_cry_logits"
sys.path.insert(0, str(STUDY))

import study
from extract_features import export, recipe
from rsed.detector import BUNDLES, Detector, bundle_path
from rsed.detector.spec import sha256
from rsed.recordings import RecordingStore
from rsed.reallife.run import int8_stream
from rsed.runtime import cdetector

NAME = "strix_3.7_quiet"
ARM = "speech_laughter"
POLICY = "calibration_12_1"
ADDED = study.IDS[:2]


def build():
    old = Detector.load(bundle_path("strix_3.6"))
    evidence = STUDY / "quiet_results.json"
    choice = json.loads(evidence.read_text())["policies"][POLICY]
    assert choice["cap"] == choice["matched"] == [12, 1]
    home = old.site("home")
    home = replace(home, thresholds={**home.thresholds, study.KEY: tuple(choice["thresholds"][ARM])})
    fitted = study.WORK / f"{ARM}.npz"
    head = study.LinearHead.load(fitted)
    trained = json.loads((STUDY / "results.json").read_text())["training"]["arms"][ARM]
    assert head.meta == trained and len(head.mean) == 2 * (old.layout.width + len(ADDED))

    path = BUNDLES / NAME
    model, metadata = path / old.spec.feature_model, path / old.spec.feature_metadata
    layout = json.loads((old.bundle / old.spec.feature_metadata).read_text())
    export(model, metadata, [*layout["additional_audioset_classes"], *ADDED])
    layout = json.loads(metadata.read_text())
    layout.update(name=NAME, derived_from=old.spec.files_sha256[old.spec.feature_model])
    study.save(metadata, layout)
    for key, h in old.heads.items():
        if key == study.KEY:
            head.save(path / old.spec.heads[key])
            continue
        h = replace(h, mean=np.pad(h.mean, (0, len(ADDED))),
                    std=np.pad(h.std, (0, len(ADDED)), constant_values=1),
                    weight=np.pad(h.weight, ((0, len(ADDED)), (0, 0))))
        h.save(path / old.spec.heads[key])

    spec = replace(old.spec, name="Strix 3.7 Quiet", sites={"home": home}, info={
        "description": "Quiet MN04 INT8 profile with Speech and Laughter in the adult-cry readout",
        "parent": "strix_3.6", "adult_cry_audioset_ids": list(ADDED), "adult_cry_policy": POLICY,
        "development_results_sha256": sha256(evidence), "adult_cry_fit_sha256": sha256(fitted),
    })
    spec.save(path)
    Detector.load(path)
    print(path, flush=True)


def verify():
    study.torch.set_num_threads(1)
    old = Detector.load(bundle_path("strix_3.6"))
    new = Detector.load(bundle_path(NAME))
    wide = study.FeatureLayout.load(recipe().feature_metadata)
    meta = json.loads(recipe().feature_metadata.read_text())
    cols = study.columns(old, meta)[:new.layout.width]
    assert new.layout.width == old.layout.width + len(ADDED) == 223
    assert list(new.spec.sites) == ["home"]
    previous = json.loads((STUDY / "quiet_results.json").read_text())
    expected = previous["results"][POLICY][ARM]
    site = new.site("home")
    assert list(site.thresholds[study.KEY]) == previous["policies"][POLICY]["thresholds"][ARM]
    assert sha256(STUDY / "quiet_results.json") == new.spec.info["development_results_sha256"]

    fits = {arm: study.LinearHead.load(study.WORK / f"{arm}.npz") for arm in study.ARMS}
    runner = study.Study(old, fits, study.columns(old, meta))
    lo = site.thresholds[study.KEY]
    labels = sorted(study.bench.LABELS.glob("*.json"))
    records = study.real(runner, wide)
    store = RecordingStore.named()
    main, extras, ids = [], [], []
    for i, (label, (raw, starts, _, _, _)) in enumerate(zip(labels, records, strict=True)):
        pcm = store.pcm(label.stem)
        a, b = int8_stream(new, pcm, [round(t * 32000) for t in starts])
        archive = study.bench.OUT / "real" / f"{label.stem}.npz"
        with np.load(archive) as z:
            wanted = np.column_stack((z["main"], z["extra"]))[:, cols]
        np.testing.assert_array_equal(np.column_stack((a, b)), wanted, err_msg=label.stem)
        decision = new.run(new.features(a, b), site)
        reference = runner.decide(raw, np.zeros(len(starts), int), site, ARM, lo)
        np.testing.assert_array_equal(decision.fired, reference.fired, err_msg=label.stem)
        np.testing.assert_array_equal(decision.onset, reference.onset, err_msg=label.stem)
        main.append(a)
        extras.append(b)
        ids.extend([i] * len(starts))
        if (i + 1) % 20 == 0 or i + 1 == len(labels):
            print(f"{i + 1}/{len(labels)} real recordings verified", flush=True)

    a, b, row = np.concatenate(main), np.concatenate(extras), np.array(ids)
    decision = new.run(new.features(a, b, row), site)
    c = cdetector.run(NAME, a, b, row)
    assert c.sites == ["home"]
    for field in ("primary", "fired", "onset"):
        np.testing.assert_array_equal(getattr(c, field)[0], getattr(decision, field))
    np.testing.assert_allclose(c.scores[0], decision.scores, atol=2e-6, rtol=0)

    # The archived replay is equal to the packaged decisions on every real recording.
    measured = runner.real_stats(records, site, ARM, lo)
    assert measured == expected["real"]
    cache = study.data.FeatureCache(recipe().features_key, wide, recipe().window_features)
    background = {}
    for key, part in (("calibration", study.HOME.calibration_part), ("sins_test", study.HOME.background_part)):
        g = cache.part(part)
        f = study.Features(new.layout, np.ascontiguousarray(g.features.x[:, cols]), g.features.row)
        d = new.run(f, site)
        bg = study.background_rates(dict(
            hours=study.stream_hours(g.hw), episodes=int(d.onset.sum()),
            classes={k: int(study.episode_starts(d.fired[:, i], g.hw.row).sum()) for i, k in enumerate(new.keys)}))
        assert bg == expected["background"][key]
        background[key] = bg

    report = dict(recordings=len(records), feature_parity_windows=len(row), c_parity_windows=len(row),
                  feature_bytes=(new.bundle / new.spec.feature_model).stat().st_size,
                  real=measured, background=background)
    study.save(HERE / "verification.json", report)
    print(f"Feature and C decision parity on {len(row)} real windows", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("build", "verify"))
    (build if parser.parse_args().phase == "build" else verify)()
