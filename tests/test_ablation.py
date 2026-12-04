"""Ablation studies: arm recipes, head cache keys and the glass break review in the labels (no features)."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from rsed.build import ablation, data
from rsed.build.heads import _training_key
from rsed.build.recipe import STRIX_33
from rsed.build.training_sets import ExtraPositives, HazardMixtures, _apply_glass_review


def test_arms_change_only_the_main_set_and_the_baby_negatives():
    r = ablation.STUDIES["augmentation"].arms["rir"](STRIX_33)
    main, baby, adult = r.heads
    assert main.training == HazardMixtures(glass_review=True, augmented=("rir",), glass_like=("rir",))
    assert baby.training == ExtraPositives("baby_train", "main", plain_negatives=True)
    assert adult == STRIX_33.heads[2] and r.held_out_glass_review and r.name == "strix_3.3_rir"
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
    assert ablation.budget_per_hour(1) == STRIX_33.budget_per_hour
    for hours in (23.97, 24.0):  # the home calibration day and a hospital-like draw
        assert [int(hours * ablation.budget_per_hour(b)) for b in ablation.BUDGETS_PER_DAY] == list(ablation.BUDGETS_PER_DAY)



def test_context_arms_change_only_the_adult_crying_head():
    arms = ablation.STUDIES["adult_cry_context"].arms
    assert arms["3s"](STRIX_33) is STRIX_33
    for name, f in arms.items():
        r = f(STRIX_33)
        assert [h for h in r.heads if h.name != "adult_cry"] == [h for h in STRIX_33.heads if h.name != "adult_cry"]
        assert [h for h in r.hazards if h.key != "adult_cry"] == [h for h in STRIX_33.hazards if h.key != "adult_cry"]
        assert r.hazard("adult_cry").rule == STRIX_33.hazard("adult_cry").rule
        assert name == "3s" or r.name == f"strix_3.3_adult_cry_{name}"
    assert arms["6s_3win"](STRIX_33).hazard("adult_cry").source.head_context() == (3, 2)


def test_architecture_arms_change_only_the_heads_layers_decay_and_seed():
    arms = ablation.STUDIES["head_architecture"].arms
    assert arms["linear"](STRIX_33) is STRIX_33
    for name in ("linear_tuned", "h256_64_16", "h64_s2"):
        r = arms[name](STRIX_33)
        assert r.hazards == STRIX_33.hazards and r.name == f"strix_3.3_heads_{name}"
        for h, b in zip(r.heads, STRIX_33.heads):
            assert replace(h, hidden=b.hidden, seed=b.seed, fit=b.fit, weight_decays=b.weight_decays) == b
            assert h.fit == "hold_out_ap" and h.weight_decays == ablation.TUNED_DECAYS
    assert arms["h256_64_16"](STRIX_33).head("main").hidden == (256, 64, 16)
    assert arms["h64_s2"](STRIX_33).head("adult_cry").seed == 2 and arms["linear_tuned"](STRIX_33).head("main").hidden == ()


def test_decay_arms_change_only_the_named_heads_decay():
    arms = ablation.STUDIES["head_weight_decay"].arms
    assert arms["linear"](STRIX_33) is STRIX_33
    assert arms["both_wd0.01"](STRIX_33) is STRIX_33  # Strix 3.3 already trains both heads at 0.01
    for name, named, decay in (("main_wd0.1", {"main"}, 0.1), ("baby_wd0.1", {"baby_cry"}, 0.1),
                               ("both_wd0.1", {"main", "baby_cry"}, 0.1), ("both_wd3", {"main", "baby_cry"}, 3.0)):
        r = arms[name](STRIX_33)
        assert r.hazards == STRIX_33.hazards and r.name == f"strix_3.3_{name}"
        for h, b in zip(r.heads, STRIX_33.heads):
            if h.name in named:
                assert h.weight_decays == (decay,) and h.fit == "fixed"
                assert replace(h, weight_decays=b.weight_decays) == b
            else:
                assert h == b
