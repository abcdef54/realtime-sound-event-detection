"""The C detector (rsed_c/core) against rsed.detector, and its committed configuration headers."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from rsed.detector import Detector, bundle_names, bundle_path
from rsed.runtime.cdetector import OUT, header, run

GOLD = Path(__file__).parent / "golden"
TAGS = {"strix_3.5": "strix", "strix_3.6": "strix", "strix_3.7_quiet": "strix", "strix_3.8": "strix",
        "strix_3.8.1": "strix", "tyto_3.5": "tyto", "tyto_3.6": "tyto", "bubo_3.5": "bubo"}


@pytest.mark.parametrize("bundle", bundle_names())
def test_committed_header_is_up_to_date(bundle):
    name, text = header(bundle)
    assert (OUT / name).read_text() == text, f"regenerate it: rsed build c-header {bundle}"


@pytest.mark.skipif(shutil.which("gcc") is None, reason="needs gcc")
@pytest.mark.parametrize("bundle", sorted(TAGS))
def test_c_detector_decides_like_python_on_the_fixture(bundle):
    with np.load(GOLD / "real_life_fixture.npz") as z:
        meta = json.loads(str(z["meta_json"]))
        n = len(meta["recordings"])
        main = np.vstack([z[f"{i}/{TAGS[bundle]}/raw"] for i in range(n)])
        extra = np.vstack([z[f"{i}/{TAGS[bundle]}/cry4"] for i in range(n)])
        row = np.concatenate([np.full(len(z[f"{i}/{TAGS[bundle]}/raw"]), i) for i in range(n)])
    det = Detector.load(bundle_path(bundle))
    if bundle == "tyto_3.6":
        original = Detector.load(bundle_path("tyto_3.5")).layout
        # Tyto 3.6 exposes the first two of the old pooled blocks and the same logits.
        main = np.hstack([main[:, :det.layout.n_blocks], main[:, original.n_blocks:]])
    if bundle in ("strix_3.6", "strix_3.7_quiet", "strix_3.8", "strix_3.8.1"):
        # Exercise the wider release layout on the historical shared-feature fixture.
        n_added = det.layout.width - main.shape[1] - extra.shape[1]
        extra = np.column_stack([extra, np.full((len(main), n_added), 64, dtype=np.int8)])
    c = run(bundle, main, extra, row)
    f = det.features(main, extra, row)
    for s, site in enumerate(c.sites):
        d = det.run(f, site)
        assert np.array_equal(c.primary[s], d.primary) and np.array_equal(c.fired[s], d.fired)
        assert np.array_equal(c.onset[s], d.onset)
        np.testing.assert_allclose(c.scores[s], d.scores, atol=2e-6, rtol=0)
