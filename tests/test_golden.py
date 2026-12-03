"""Golden snapshot of Strix 3.2 and Tyto 3.2 (2026-12-03), taken from the pre-refactor code.

tests/golden/real_life_fixture.npz
    int8 inputs and exact float32 scores, fired and onset arrays (home and hospital threshold sets) of two real-life
    recordings. Together they exercise every decision path: both relabelling rules, fallback-only fires, the
    calibrated-OR explosion score and the adult crying context head. Only model features are stored, no audio.
tests/golden/real_life_digest.json
    sha256 of the same arrays for all 98 reviewed recordings (the full-corpus check needs results/real_life).
tests/golden/freeze.json
    frozen decision parameters (thresholds, offsets, rules, relabelling thetas, head hashes) and the dataset results.

The snapshot was produced by running scripts/real_life_run.py (Strix 3.2) and scripts/tyto32.py real (Tyto 3.2) and
checking that their outputs equal results/real_life*/<slug>/model_pc.json for every recording. A refactor must
reproduce these values bit for bit; a deliberate behaviour change updates them in its own commit.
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
        for model, tag in (("Strix 3.2", "strix"), ("Tyto 3.2", "tyto")):
            want = digest[model][slug]
            assert len(arrays[f"{i}/{tag}/raw"]) == want["windows"]
            for env in meta["envs"]:
                for part in ("scores", "fired", "onset"):
                    assert _sha(arrays[f"{i}/{tag}/{env}/{part}"]) == want[env][part], (slug, model, env, part)


def test_fixture_exercises_every_decision_path(fixture):
    meta, arrays = fixture
    keys = meta["keys"]
    fired = {(t, e): np.concatenate([arrays[f"{i}/{t}/{e}/fired"] for i in range(len(meta["recordings"]))])
             for t in ("strix", "tyto") for e in meta["envs"]}
    for tag in ("strix", "tyto"):
        assert any(fired[tag, e][:, keys.index("explosion")].any() for e in meta["envs"])
        assert any(fired[tag, e][:, keys.index("adult_cry")].any() for e in meta["envs"])


# ------------------------------------------------------------------------------------------- the detector runtime
MODELS = {"strix": ("Strix 3.2", "strix_3.2"), "tyto": ("Tyto 3.2", "tyto_3.2")}
ULP_ONLY = {"tyto"}  # the pre-refactor Tyto 3.2 run computed the sigmoid in float64 (calibration used float32)


def _check(det, d, want, keys, tag):
    perm = [det.keys.index(k) for k in keys]
    if tag in ULP_ONLY:
        np.testing.assert_array_max_ulp(d.scores[:, perm], want["scores"], maxulp=4)
    else:
        assert np.array_equal(d.scores[:, perm], want["scores"])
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
            _check(det, det.run(f, env), want, meta["keys"], tag)


REAL = Path(__file__).resolve().parents[1] / "results"


def _corpus_inputs(tag: str, slug: str):
    if tag == "strix":
        d = REAL / "real_life" / slug
        return np.load(d / "features_pc.npy"), np.load(d / "features_cry4_pc.npy")
    with np.load(REAL / "gen3_tyto" / f"feat_real_life__{slug}.npz") as z:
        return z["tyto"], z["cry4"]


@pytest.mark.skipif(not (REAL / "real_life").exists() or not (REAL / "gen3_tyto").exists(),
                    reason="needs the real-life features in results/")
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
            parts = {"fired": d.fired[:, perm], "onset": d.onset} | ({} if tag in ULP_ONLY else {"scores": d.scores[:, perm]})
            for p, a in parts.items():
                assert _sha(a) == want[env][p], (slug, env, p)
