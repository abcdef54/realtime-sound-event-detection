"""rsed.detector: decision rules, score sources and spec bundles on small hand-made inputs."""
from __future__ import annotations

import json
import shutil

import numpy as np
import pytest

from rsed.detector import (Detector, DetectorSpec, EvidenceFallback, HazardSpec, KofN, Relabel, Site, bundle_names, bundle_path,
                           episode_starts)
from rsed.detector.sources import SOURCES, CalibratedOr, ScoreSource, ScoringContext, with_context

ROW0 = np.zeros(6, np.int64)


def test_kofn_counts_within_the_row_only():
    above = np.array([1, 0, 1, 1, 0, 0], bool)
    assert KofN(2, 3)(above, ROW0).tolist() == [False, False, True, True, True, False]
    row = np.array([0, 0, 0, 1, 1, 1])
    assert KofN(2, 3)(above, row).tolist() == [False, False, True, False, False, False]
    assert KofN(1, 1)(above, ROW0) is above
    with pytest.raises(ValueError):
        KofN(3, 2)


def test_episode_starts_restart_at_a_new_row():
    alert = np.array([1, 1, 0, 1, 1, 1], bool)
    assert episode_starts(alert, np.array([0, 0, 0, 0, 1, 1])).tolist() == [True, False, False, True, True, False]


def test_fallback_decay_on_probabilities():
    """The original Strix fallback: s_t + 0.7 s_(t-1) + 0.49 s_(t-2), eligible after two primary misses."""
    s = np.full(4, 0.5, np.float32)
    z = EvidenceFallback(3, "decay0.7", "prob").score(s, np.zeros(4, np.int64), np.zeros(4, bool))
    np.testing.assert_allclose(z, [-np.inf, 0.85, 1.095, 1.095], rtol=1e-6)


def test_fallback_logit_resets_at_a_primary_hit_and_a_new_row():
    s = np.array([0.9, 0.9, 0.9, 0.9, 0.9, 0.9], np.float32)
    primary = np.array([0, 0, 1, 0, 0, 0], bool)
    row = np.array([0, 0, 0, 0, 0, 1])
    z = EvidenceFallback(3, "equal", "logit").score(s, row, primary)
    lo = float(np.log(np.float32(0.9) / (1 - np.float32(0.9))))
    assert np.isneginf(z[[0, 2, 3, 5]]).all()  # first window, the hit, the window after it, a new row
    np.testing.assert_allclose(z[[1, 4]], [2 * lo, 2 * lo], rtol=1e-6)


def test_fallback_rejects_unknown_variants():
    with pytest.raises(ValueError):
        EvidenceFallback(3, "linear", "logit")


def test_relabel_moves_only_windows_where_the_other_score_is_high():
    fired = np.array([[1, 0], [1, 0], [0, 0]], bool)
    scores = np.array([[0.9, 0.95], [0.9, 0.5], [0.1, 0.99]], np.float32)
    moved = Relabel("dog_bark", "adult_cry", 0.9).apply(fired, scores, ["dog_bark", "adult_cry"])
    assert moved.tolist() == [True, False, False]
    assert fired.tolist() == [[False, True], [True, False], [False, False]]


def test_with_context_averages_the_last_k_windows_of_the_row():
    x = np.array([[1.0], [3.0], [5.0], [7.0]], np.float32)
    out = with_context(x, np.array([0, 0, 0, 1]), 2)
    assert out[:, 1].tolist() == [1.0, 2.0, 4.0, 7.0]


def test_calibrated_or_measures_each_part_from_its_offset():
    from rsed.detector.features import Features
    main = np.array([[0.0, 5.0, 1.0], [4.0, 0.0, 0.0]], np.float32)
    layout = type("L", (), {"direct_column": lambda self, c: [1, 2, 3].index(c)})()
    f = Features(layout, main, np.zeros(2, np.int64))
    src = CalibratedOr(("a", "b"), ((1,), (2, 3)))
    z = src.logits(ScoringContext(f, {}), {"offsets": [1.0, 3.0]})
    assert z.tolist() == [2.0, 3.0]  # max(0 - 1, max(5, 1) - 3), max(4 - 1, 0 - 3)


def test_sources_are_registered_and_round_trip():
    assert {"head", "context_head", "calibrated_or"} <= set(SOURCES.names())
    src = CalibratedOr(("a", "b"), ((1,), (2, 3)))
    assert ScoreSource.from_json(json.loads(json.dumps(src.to_json()))) == src
    with pytest.raises(ValueError):
        ScoreSource.from_json({"type": "head", "head": "main", "output": "x", "bogus": 1})


@pytest.mark.parametrize("name", bundle_names())
def test_bundled_spec_round_trips_and_loads(name):
    spec = DetectorSpec.load(bundle_path(name))
    assert DetectorSpec.from_json(json.loads(json.dumps(spec.to_json()))) == spec
    det = Detector.load(bundle_path(name))
    sites = {"home"} if name == "strix_3.7_quiet" else {"home", "hospital"}
    assert det.keys == spec.keys and set(spec.sites) == sites


def test_strix381_only_changes_hospital_scream_and_baby_early_alerts():
    from dataclasses import replace
    from rsed.detector.decision import EarlyAlert

    old = DetectorSpec.load(bundle_path("strix_3.8"))
    new = DetectorSpec.load(bundle_path("strix_3.8.1"))
    hospital = old.sites["hospital"]
    early = dict(hospital.early_alerts)
    early["scream"] = replace(early["scream"], threshold=5.6)
    early["baby_cry"] = EarlyAlert(5.6)
    sites = {**old.sites, "hospital": replace(hospital, early_alerts=early)}
    for filename in (old.feature_model, *old.heads.values()):
        assert old.files_sha256[filename] == new.files_sha256[filename]
    assert new == replace(old, name="Strix 3.8.1", sites=sites, info=new.info, files_sha256=new.files_sha256)


def test_strix38_shares_heads_and_applies_each_sites_shift_before_decisions():
    from dataclasses import replace
    from rsed.detector.sources import sigmoid

    det = Detector.load(bundle_path("strix_3.8"))
    values = np.random.default_rng(38).integers(-128, 128, size=(32, det.layout.width), dtype=np.int8)
    f = det.features(values[:, :det.layout.n_main], values[:, det.layout.n_main:])
    shifts = []
    for site in det.spec.sites.values():
        unshifted = replace(site, params={"explosion": site.params["explosion"]})
        delta = np.array([site.params[k].get("logit_shift", 0.) for k in det.keys], dtype=np.float32)
        shifts.append(delta)
        expected = det.logits(f, unshifted) + delta
        np.testing.assert_array_equal(det.logits(f, site), expected)
        wanted = det.decide(sigmoid(expected), f.row, site, logits=expected)
        np.testing.assert_array_equal(det.run(f, site).fired, wanted.fired)
    assert not np.array_equal(*shifts)


def test_head_shift_requires_schema_four_and_a_valid_head():
    spec = DetectorSpec.load(bundle_path("strix_3.8"))
    doc = spec.to_json()
    assert doc["schema_version"] == 4
    with pytest.raises(ValueError, match="schema 4"):
        DetectorSpec.from_json({**doc, "schema_version": 3})
    for key, value in (("explosion", 1.), ("oops", 1.), ("scream", float("nan")), ("glass_break", "1")):
        doc = spec.to_json()
        doc["sites"]["home"]["params"][key] = {"logit_shift": value}
        with pytest.raises(ValueError, match="invalid head logit shift"):
            DetectorSpec.from_json(doc)


def test_spec_rejects_a_changed_file_and_an_incomplete_site(tmp_path):
    shutil.copytree(bundle_path("tyto_3.5"), tmp_path / "b")
    spec = DetectorSpec.load(tmp_path / "b")
    with open(tmp_path / "b" / spec.heads["main"], "ab") as f:
        f.write(b"x")
    with pytest.raises(ValueError, match="sha256"):
        DetectorSpec.load(tmp_path / "b")
    site = spec.sites["home"]
    broken = Site(site.name, site.description, {k: v for k, v in site.thresholds.items() if k != "siren"}, site.params)
    with pytest.raises(ValueError, match="thresholds"):
        DetectorSpec(**{**spec.__dict__, "sites": {"home": broken}}).validate()
    with pytest.raises(ValueError, match="unknown heads"):
        bad = HazardSpec("fire", ScoreSource.from_json({"type": "head", "head": "nope", "output": "fire"}), KofN(1, 1))
        DetectorSpec(**{**spec.__dict__, "hazards": spec.hazards + (bad,)}).validate()


def test_detector_refuses_old_specs_and_heads_of_another_width():
    from dataclasses import replace
    det = Detector.load(bundle_path("tyto_3.5"))
    with pytest.raises(ValueError, match="schema"):  # schema 1: heads read part of the feature vector
        DetectorSpec.from_json({**det.spec.to_json(), "schema_version": 1})
    h = det.heads["main"]
    short = replace(h, mean=h.mean[:-4], std=h.std[:-4], weight=h.weight[:-4])
    with pytest.raises(ValueError, match="inputs"):
        Detector(det.spec, det.layout, {**det.heads, "main": short})
    adult = det.heads["adult_cry"]
    assert len(h.mean) == det.layout.width and len(adult.mean) == 2 * det.layout.width  # context: [x_t, mean]


def test_empty_stream_shapes_and_saturated_calibrated_or():
    from rsed.detector.decision import row_starts
    assert row_starts(np.empty(0, np.int64)).shape == (0,)
    assert episode_starts(np.empty(0, bool), np.empty(0, np.int64)).shape == (0,)
    z = EvidenceFallback().score(np.empty(0, np.float32), np.empty(0, np.int64), np.empty(0, bool))
    assert z.shape == (0,)
    src = CalibratedOr(("a",), ((0,),))
    for raw in (-100.0, 100.0):  # sigmoid saturates to exactly 0 / 1 in float32
        offsets = src.site_params(np.full((10, 1), raw, np.float32), np.zeros(10, np.int64), 1.0, 0.5)["offsets"]
        assert np.isfinite(offsets).all()
    # threshold exactly 1.0: two saturated windows (separate rows) fit a budget of 2 per hour, so they still fire
    raw = np.r_[np.zeros(20), [100.0, 100.0]].astype(np.float32)[:, None]
    params = src.site_params(raw, np.arange(22), 1.0, 2.0)
    z = src.combine(raw, params)
    assert (z[20:] >= 0).all() and (z[:20] < 0).all()
    with pytest.raises(FileNotFoundError):
        bundle_path("../tyto_3.5")


def test_early_history_resets_at_recording_boundary():
    from rsed.detector.decision import EarlyAlert

    z = np.array([0, 2, 0, 2, 2], dtype=np.float32)
    row = np.array([0, 0, 0, 1, 1])
    rule = EarlyAlert(3.0, 8, (1.0, 0.0, 0.0))
    np.testing.assert_array_equal(rule.fires(z, row), [False, True, False, False, False])
    np.testing.assert_array_equal(rule.fires(z[:2], row[:2]), rule.fires(z, row)[:2])
