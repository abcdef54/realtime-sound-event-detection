"""Ablation studies: arm recipes, head cache keys, the glass break review in the labels and the shared-input heads'
training sets (no features)."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from rsed.build import ablation, data
from rsed.build.heads import _training_key
from rsed.build.recipe import STRIX_32, TYTO_32
from rsed.build.training_sets import ExtraPositives, HazardMixtures, TrainingData, _apply_glass_review
from rsed.detector.sources import ContextHeadOutput, HeadOutput


def test_arms_change_only_the_main_set_and_the_baby_negatives():
    r = ablation.STUDIES["augmentation"].arms["rir"](STRIX_32)
    main, baby, adult = r.heads
    assert main.training == HazardMixtures(glass_review=True, augmented=("rir",), glass_like=("rir",))
    assert baby.training == ExtraPositives("baby_train", "main", plain_negatives=True)
    assert adult == STRIX_32.heads[2] and r.held_out_glass_review and r.name == "strix_3.2_rir"
    assert set(main.training.parts()) == {data.TRAIN_MIX, data.TRAIN_STREAM, "aug_train", "glass_like_train"}
    # the head cache tells the arms apart, and a set without parameters keeps its old key
    keys = {str(_training_key(ablation.ARMS[a])) for a in ablation.ARMS}
    assert len(keys) == len(ablation.ARMS) and _training_key(HazardMixtures()) == "HazardMixtures"


def test_glass_review_relabels_and_drops(monkeypatch):
    monkeypatch.setattr(data, "glass_verdicts", lambda: {"dev/1": "glass_break", "dev/2": "negative", "dev/3": "drop"})
    rows = [SimpleNamespace(hazard="glass_break", event_clip=f"dev/{i}") for i in (1, 2, 3)]
    rows.append(SimpleNamespace(hazard="scream", event_clip="dev/2"))
    hw = SimpleNamespace(rows=rows, row=np.repeat(np.arange(4), 2))
    y = np.ones((8, 2), np.uint8)
    use = np.array([True, False] * 4)
    _apply_glass_review(hw, y, use, ["glass_break", "scream"])
    assert y[:, 0].tolist() == [1, 1, 0, 0, 0, 0, 1, 1]  # the negative clip (and the dropped one) carry no hazard
    assert use.tolist() == [True, False, True, True, False, False, True, False]


def test_budgets_admit_that_many_false_alarms_in_a_calibration_day():
    assert ablation.budget_per_hour(1) == STRIX_32.budget_per_hour
    for hours in (23.97, 24.0):  # the home calibration day and a hospital-like draw
        assert [int(hours * ablation.budget_per_hour(b)) for b in ablation.BUDGETS_PER_DAY] == list(ablation.BUDGETS_PER_DAY)


@pytest.mark.parametrize("base", [STRIX_32, TYTO_32])
def test_shared_feature_arms_change_only_what_the_heads_read(base):
    arms = ablation.STUDIES["shared_features"].arms
    assert arms["base"](base) is base
    shared, noctx = arms["shared"](base), arms["shared_noctx"](base)
    for r in (shared, noctx):
        assert all(h.with_extra for h in r.heads)
        assert [replace(h, with_extra=False, context_windows=1) for h in r.heads] == \
            [replace(h, with_extra=False, context_windows=1) for h in base.heads]  # same sets, decays, fits
        assert [h.rule for h in r.hazards] == [h.rule for h in base.hazards] and r.relabelling == base.relabelling
    assert shared.head("adult_cry") == base.head("adult_cry")
    assert noctx.head("adult_cry").context_windows == 1 and noctx.head("main") == shared.head("main")
    assert noctx.hazard("adult_cry").source == HeadOutput("adult_cry", "adult_cry", True)
    assert isinstance(shared.hazard("adult_cry").source, ContextHeadOutput)
    assert shared.hazard("scream").source == HeadOutput("main", "scream", True)
    assert shared.hazard("explosion").source == base.hazard("explosion").source  # the calibrated OR reads no head
    # the base recipe's spec is written as before the option existed
    assert base.hazard("scream").source.to_json() == {"type": "head", "head": "main", "output": "scream"}
    assert HeadOutput.from_json(shared.hazard("scream").source.to_json()) == shared.hazard("scream").source
    assert len({s.out for s in ablation.STUDIES.values()}) == len({s.work for s in ablation.STUDIES.values()}) == 2


def test_shared_input_sets_refuse_mismatched_widths_and_context():
    head = ablation.shared_input(STRIX_32).head("baby_cry")
    base = TrainingData(np.zeros((3, 211), np.float32), np.zeros((3, 7), np.uint8), np.zeros(3, bool))
    cache = SimpleNamespace(crying_part=lambda part, with_extra=False: ([], {}, np.zeros((2, 215 if with_extra else 211))))
    with pytest.raises(ValueError, match="differ"):
        head.training.build(cache, head, lambda name: base)
    with pytest.raises(ValueError, match="context"):
        HazardMixtures().build(cache, replace(STRIX_32.head("main"), context_windows=2), lambda name: base)
