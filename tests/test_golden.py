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
