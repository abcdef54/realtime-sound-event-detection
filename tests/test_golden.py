"""Golden snapshot of Strix 3.5, Tyto 3.5 and Bubo 3.5 (2026-12-09).

tests/golden/real_life_fixture.npz
    int8 inputs and float32 scores, fired and onset arrays (home and hospital threshold sets) of two real-life
    recordings. Together they exercise every decision path: both relabelling rules, fallback-only fires, the
    calibrated-OR explosion score and the adult crying context head. Only model features are stored, no audio.
tests/golden/real_life_digest.json
    sha256 of the same arrays for all 98 reviewed recordings (the full-corpus check needs results/real_life).
tests/golden/freeze.json
    frozen decision parameters (thresholds, offsets, rules, relabelling thetas) and the dataset results.

History: the Strix 3.2 / Tyto 3.2 snapshot (2026-12-03) was taken from the pre-refactor code. The 3.3 snapshot
(2026-12-04) was taken from the budget-1 bundles of the shared-feature study, the 3.4 snapshot from the budget-1 bundles
of the weight decay study (research/benchmark_results/head_weight_decay, arm "both_wd0.1"), built and run by that
study's code, so the 3.4 recipes are checked against an independent run. 3.5 (same heads, hospital-like background without the
clips in which a listener heard a hazard; Bubo added): freeze.json was taken from the listening study's own run, the
real-life arrays from the 3.5 bundles. A refactor must reproduce the decisions exactly and the scores within
float32 summation-order tolerance (BLAS/libm differ by platform); a deliberate behaviour change updates them in
its own commit.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

GOLD = Path(__file__).parent / "golden"


def _sha(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


@pytest.fixture(scope="module")
def fixture():
    with np.load(GOLD / "real_life_fixture.npz") as z:
        meta = json.loads(str(z["meta_json"]))
        return meta, {k: z[k] for k in z.files if k != "meta_json"}


def test_fixture_matches_the_corpus_digest(fixture):
    meta, arrays = fixture
    digest = json.loads((GOLD / "real_life_digest.json").read_text())
    for i, slug in enumerate(meta["recordings"]):
        for model, tag in (("Strix 3.5", "strix"), ("Tyto 3.5", "tyto"), ("Bubo 3.5", "bubo")):
            want = digest[model][slug]
            assert len(arrays[f"{i}/{tag}/raw"]) == want["windows"]
            for env in meta["envs"]:
                for part in ("scores", "fired", "onset"):
                    assert _sha(arrays[f"{i}/{tag}/{env}/{part}"]) == want[env][part], (slug, model, env, part)


def test_fixture_exercises_every_decision_path(fixture):
    meta, arrays = fixture
    keys = meta["keys"]
    fired = {(t, e): np.concatenate([arrays[f"{i}/{t}/{e}/fired"] for i in range(len(meta["recordings"]))])
             for t in MODELS for e in meta["envs"]}
    for tag in MODELS:
        assert any(fired[tag, e][:, keys.index("explosion")].any() for e in meta["envs"])
        assert any(fired[tag, e][:, keys.index("adult_cry")].any() for e in meta["envs"])


# ------------------------------------------------------------------------------------------- the detector runtime
MODELS = {"strix": ("Strix 3.5", "strix_3.5"), "tyto": ("Tyto 3.5", "tyto_3.5"),
          "bubo": ("Bubo 3.5", "bubo_3.5")}


def _check(det, d, want, keys):
    perm = [det.keys.index(k) for k in keys]
    np.testing.assert_allclose(d.scores[:, perm], want["scores"], atol=2e-6, rtol=0)
    assert np.array_equal(d.fired[:, perm], want["fired"])
    assert np.array_equal(d.onset, want["onset"])


@pytest.mark.parametrize("tag", sorted(MODELS))
def test_detector_reproduces_the_fixture(fixture, tag):
    from rsed.detector import Detector, bundle_path
    meta, arrays = fixture
    det = Detector.load(bundle_path(MODELS[tag][1]))
    for i in range(len(meta["recordings"])):
        f = det.features(arrays[f"{i}/{tag}/raw"], arrays[f"{i}/{tag}/cry4"])
        for env in meta["envs"]:
            want = {p: arrays[f"{i}/{tag}/{env}/{p}"] for p in ("scores", "fired", "onset")}
            _check(det, det.run(f, env), want, meta["keys"])


REAL = Path(__file__).resolve().parents[1] / "results"


def _corpus_inputs(tag: str, slug: str):
    with np.load(REAL / "real_life" / slug / f"features_{MODELS[tag][1]}.npz") as z:
        return z["main"], z["extra"]


@pytest.mark.skipif(not list((REAL / "real_life").glob("*/features_*.npz")), reason="needs results/real_life")
@pytest.mark.parametrize("tag", sorted(MODELS))
def test_detector_reproduces_the_whole_corpus(tag):
    from rsed.detector import Detector, bundle_path
    name, bundle = MODELS[tag]
    digest = json.loads((GOLD / "real_life_digest.json").read_text())[name]
    keys = json.loads(str(np.load(GOLD / "real_life_fixture.npz")["meta_json"]))["keys"]
    det = Detector.load(bundle_path(bundle))
    perm = [det.keys.index(k) for k in keys]
    for slug, want in digest.items():
        f = det.features(*_corpus_inputs(tag, slug))
        assert len(f) == want["windows"], slug
        for env in ("home", "hospital"):
            d = det.run(f, env)
            parts = {"scores": d.scores[:, perm], "fired": d.fired[:, perm], "onset": d.onset}
            for p, a in parts.items():
                assert _sha(a) == want[env][p], (slug, env, p)
