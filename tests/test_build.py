"""rsed.build: threshold calibration, event counting, relabelling choice; the freeze against the golden snapshot."""
from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from rsed.build.data import crying_labels
from rsed.build.evaluate import event_hits
from rsed.build.recipe import RECIPES, RelabelProtocol
from rsed.build.relabel import choose
from rsed.build.system import Scored, System
from rsed.detector import EvidenceFallback, HazardRule, HazardSpec, KofN, Site
from rsed.detector.calibration import calibrate, episode_counts, primary_threshold
from rsed.detector.sources import ScoreSource
from rsed.hazards.mixtures import HazardWindows

ROOT = Path(__file__).resolve().parents[1]


def _hw(n_rows: int, per_row: int, onset=None, offset=None, hazards=None) -> HazardWindows:
    row = np.repeat(np.arange(n_rows), per_row)
    start = np.tile(np.arange(per_row, dtype=np.float32), n_rows)
    rows = [SimpleNamespace(hazard=(hazards or [""] * n_rows)[i]) for i in range(n_rows)]
    return HazardWindows(np.zeros((len(row), 1), np.float32), row, start,
                         np.full(n_rows, np.nan) if onset is None else np.asarray(onset, float),
                         np.full(n_rows, np.nan) if offset is None else np.asarray(offset, float), rows,
                         {"window_seconds": 2.0, "hop_seconds": 1.0})


def test_episode_counts_match_a_direct_count():
    rng = np.random.default_rng(0)
    s = rng.random(500).astype(np.float32)
    row = np.repeat(np.arange(5), 100)
    for t in (0.2, 0.5, 0.9):
        above = s >= t
        direct = int((above & ~np.r_[False, above[:-1] & (row[1:] == row[:-1])]).sum())
        assert episode_counts(s, row, np.array([t]))[0] == direct


def test_calibrated_thresholds_respect_the_budget():
    rng = np.random.default_rng(1)
    s = rng.random(36000).astype(np.float32) ** 4  # 10 h of 1 s hops
    row = np.zeros(len(s), np.int64)
    rule = HazardRule(KofN(2, 3), EvidenceFallback(3, "equal", "logit"))
    t, u = calibrate(s, row, 10.0, 0.5, rule)
    p = rule.primary(s >= t, row)
    from rsed.detector import episode_starts
    assert episode_starts(p, row).sum() <= 5
    assert episode_starts(rule.fallback.score(s, row, p) >= u, row).sum() <= 5
    assert t <= primary_threshold(s, row, 10.0, 0.1, rule.primary)  # a smaller budget needs a higher threshold


def test_event_hits_count_the_earliest_episode_start_on_the_event():
    hw = _hw(2, 6, onset=[2.0, 10.0], offset=[3.0, 11.0])
    alert = np.array([0, 0, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0], bool)
    det, delay = event_hits(alert, Scored(hw, {}), lag_s=0.0)
    assert det.tolist() == [True, False] and delay[0] == 2.0  # window 2 starts at 2 s, ends at 4 s


def test_crying_labels_use_the_window_length_from_the_table():
    windows = {"row": np.array([0, 1]), "start_s": np.zeros(2),
               "onset": np.array([5.0, 9.9]), "offset": np.array([6.0, 10.1])}
    positive, use = crying_labels(windows)
    assert positive.tolist() == [0, 0]
    assert use.tolist() == [True, True]

    positive, use = crying_labels({**windows, "window_seconds": 10.0})
    assert positive.tolist() == [1, 0]
    assert use.tolist() == [True, False]


def _system():
    head = ScoreSource.from_json({"type": "head", "head": "h", "output": "a"})
    return System((HazardSpec("a", head, KofN(1, 1)), HazardSpec("b", head, KofN(1, 1))),
                  EvidenceFallback(3, "equal", "logit"), 1.0)


def test_relabel_choice_takes_the_smallest_theta_that_loses_few_labels():
    system = _system()
    p = RelabelProtocol("a", "b", "smallest", lag_s=0.0, thetas=(0.5, 0.9), max_lost=0.1)
    own = Scored(_hw(1, 3, onset=[0.0], offset=[3.0], hazards=["a"]),
                 {"a": np.full((3, 1), 5.0, np.float32), "b": np.array([[1.0], [1.0], [1.0]], np.float32)})
    other = Scored(_hw(1, 3, onset=[0.0], offset=[3.0], hazards=["b"]),
                   {"a": np.full((3, 1), 5.0, np.float32), "b": np.full((3, 1), 5.0, np.float32)})
    site = Site("s", "", {"a": (0.5, np.inf), "b": (0.5, np.inf)})
    res = choose(system, p, own, other, {"home": [site]})
    # b scores sigmoid(1) = 0.73 on the a event: theta 0.5 would move the a label away, 0.9 keeps it
    assert res["theta"] == 0.9
    assert res["by_theta"]["0.9"]["home_b_labels_taken_back"] == 1.0


def test_hospital_background_leaves_out_the_clips_with_a_heard_hazard(tmp_path):
    from dataclasses import replace
    from rsed.build import data
    from rsed.build.sites import HOME, HOSPITAL
    review = tmp_path / "review.csv"
    review.write_text("bg_key,result\ncochl/a,hazard\ncochl/b,none\ncochl/c,unsure\n")
    hw = _hw(4, 2)
    for r, k in zip(hw.rows, "abcd"):
        r.bg_key = f"cochl/{k}"
    s = Scored(hw, {"a": np.arange(8, dtype=np.float32)[:, None]})
    kept = replace(HOSPITAL, background_review=review).without_hazards(s)
    assert [r.bg_key for r in kept.hw.rows] == ["cochl/b", "cochl/c", "cochl/d"]  # only a confirmed hazard leaves
    assert kept.raw["a"][:, 0].tolist() == [2, 3, 4, 5, 6, 7]
    assert replace(HOSPITAL, background_review=None).without_hazards(s) is s and HOME.without_hazards(s) is s
    assert data.background_hazard_clips(review) == {"cochl/a"}
    with pytest.raises(FileNotFoundError, match="Supply your review CSV"):
        data.background_hazard_clips(tmp_path / "absent.csv")


# ---------------------------------------------------------------------------------------- golden freeze
GOLDEN = {"strix_3.5": "Strix 3.5", "tyto_3.5": "Tyto 3.5", "bubo_3.5": "Bubo 3.5"}


def _ready(name: str) -> bool:
    if not os.environ.get("RSED_GOLDEN_FREEZE"):  # loads several GB: on request only
        return False
    r = RECIPES.get(name)
    return (ROOT / r.work_dir / "heads" / "report.json").exists() and (ROOT / r.window_features).exists() \
        and (ROOT / r.feature_model).exists()


def _norm(x):
    if isinstance(x, dict):
        return {k: _norm(v) for k, v in x.items()}
    return [_norm(v) for v in x] if isinstance(x, (list, tuple)) else x


@pytest.mark.parametrize("name", sorted(GOLDEN))
def test_freeze_reproduces_the_golden_snapshot(name, tmp_path, monkeypatch):
    if not _ready(name):
        pytest.skip("set RSED_GOLDEN_FREEZE=1; needs the cached features and trained heads (rsed build features / heads)")
    from rsed.build.freeze import freeze
    from rsed.detector import DetectorSpec
    monkeypatch.chdir(ROOT)
    g = json.loads((ROOT / "tests/golden/freeze.json").read_text())[GOLDEN[name]]
    out = freeze(RECIPES.get(name), bundle_root=tmp_path / "b", results_root=tmp_path / "r", frozen="2026-12-03")
    spec = DetectorSpec.load(out)
    for k, h in g["hazards"].items():
        assert list(spec.sites["home"].thresholds[k]) == [h["primary_threshold"], h["fallback_threshold"]], k
        assert list(spec.sites["hospital"].thresholds[k]) == g["hospital_thresholds"][k], k
    assert spec.sites["home"].params["explosion"]["offsets"] == g["hazards"]["explosion"]["offsets"]
    assert spec.sites["hospital"].params["explosion"]["offsets"] == g["hospital_offsets"]["explosion"]
    assert [(r.rename, r.to, r.theta) for r in spec.relabelling] == [(a["rename"], a["to"], a["theta"]) for a in g["arbitration"]]
    res = json.loads((tmp_path / "r" / name / "results.json").read_text())
    assert res["relabelling_in_evaluation"]
    want = g["dataset_results_relabelled"]
    for part in ("home_sins_test", "hospital_like"):
        assert _norm(res[part]) == _norm(want[part]), part


# ---------------------------------------------------------------------------------------- recipe structure
def _toy_recipe(**kw):
    from dataclasses import replace
    return replace(RECIPES.get("strix_3.5"), name="toy", **kw)


def test_a_recipe_extends_with_a_hazard_and_a_site_without_build_code_changes():
    from rsed.build.extract import dataset_parts
    from rsed.build.freeze import system_of
    from rsed.build.recipe import HeadRecipe
    from rsed.build.sites import SITES, RecordedSite
    from rsed.build.training_sets import HazardMixtures
    from rsed.detector.sources import HeadOutput
    base = RECIPES.get("strix_3.5")
    ward = RecordedSite("ward", "a recorded hospital ward", "ward_first24h", "ward_test_stream", "ward_test_mix",
                        result_key="ward", background_key="ward_test", review_tag="ward", review_title="ward")
    r = _toy_recipe(heads=base.heads + (HeadRecipe("gunshot", ("gunshot",), HazardMixtures(), (0.01,)),),
                    hazards=base.hazards + (HazardSpec("gunshot", HeadOutput("gunshot", "gunshot"), KofN(1, 1)),),
                    sites=SITES + (ward,))
    assert r.keys[-1] == "gunshot" and r.rule("gunshot") == KofN(1, 1) and r.head("gunshot").file == "head_gunshot.npz"
    assert system_of(r).keys == r.keys
    assert {"ward_first24h", "ward_test_stream", "ward_test_mix"} <= set(dataset_parts(r))
    assert [s.name for s in r.sites] == ["home", "hospital", "ward"]


def test_recipe_validation():
    from dataclasses import replace
    from rsed.build.sites import HOME
    from rsed.detector.sources import ContextHeadOutput
    base = RECIPES.get("strix_3.5")
    with pytest.raises(ValueError, match="listed once"):
        _toy_recipe(sites=(HOME, HOME))
    with pytest.raises(ValueError, match="relabelling"):
        _toy_recipe(relabelling=(RelabelProtocol("gunshot", "scream", "smallest", lag_s=2.0),))
    with pytest.raises(ValueError, match="twice"):
        _toy_recipe(hazards=base.hazards + base.hazards[:1])
    with pytest.raises(ValueError, match="does not train"):
        _toy_recipe(heads=base.heads[:2])  # adult crying reads a head that is gone
    with pytest.raises(ValueError, match="later / unknown head"):
        _toy_recipe(heads=base.heads[1:])  # baby crying trains on the main head's set
    cry = replace(base.hazard("adult_cry"), source=ContextHeadOutput("adult_cry", 3))
    with pytest.raises(ValueError, match="context windows"):
        _toy_recipe(hazards=tuple(cry if h.key == "adult_cry" else h for h in base.hazards))


def test_tyto_36_projection_preserves_retained_int8_tensors():
    pytest.importorskip("ai_edge_litert.interpreter")
    pytest.importorskip("tflite_micro")
    from rsed.build.export import project_blocks
    from rsed.detector import Detector, bundle_path
    from rsed.runtime.tflm import TFLMFeatureModel

    old, new = (Detector.load(bundle_path(name)) for name in ("tyto_3.5", "tyto_3.6"))
    raw = (old.bundle / old.spec.feature_model).read_bytes()
    meta = json.loads((old.bundle / old.spec.feature_metadata).read_text())
    projected, layout = project_blocks(raw, meta, ("b5", "b11"), "tyto_3.6")
    assert projected == (new.bundle / new.spec.feature_model).read_bytes()
    assert layout == json.loads((new.bundle / new.spec.feature_metadata).read_text())
    assert new.layout.width == 54
    a, b = (TFLMFeatureModel(det.bundle / det.spec.feature_model, det.layout) for det in (old, new))
    order = [old.layout.output_order.index(k) for k in new.layout.output_order]
    shape = tuple(meta["int8"]["input"]["shape"])
    q = np.random.default_rng(36).integers(-128, 128, shape, dtype=np.int8)
    full, selected = a._invoke(q), b._invoke(q)
    for old_ix, value in zip(order, selected, strict=True):
        np.testing.assert_array_equal(full[old_ix], value)
