import numpy as np

from rsed.evaluation import ESC50_TO_AUDIOSET, evaluate, validate_mapping
from rsed.evaluation.esc50_mapping import UNSUPPORTED
from rsed.labels import audioset_classes

ESC50_NAMES = [m.esc50 for m in ESC50_TO_AUDIOSET]


def test_mapping_valid_and_unique():
    validate_mapping()
    used = [i for m in ESC50_TO_AUDIOSET for i, _ in m.audioset]
    assert len(used) == len(set(used))


def test_unsupported_classes_explicit():
    unsupported = {m.esc50 for m in ESC50_TO_AUDIOSET if m.tier == UNSUPPORTED}
    assert unsupported == {"drinking_sipping", "mouse_click", "can_opening", "washing_machine"}


def test_no_invalid_lookalike_mapping():
    names = {c.name: c.index for c in audioset_classes()}
    used = {i for m in ESC50_TO_AUDIOSET for i, _ in m.audioset}
    assert names["Mouse"] not in used  # the animal, not a computer mouse
    assert names["Chicken, rooster"] not in used  # ambiguous rooster/hen


def test_rejected_candidates_are_real_audioset_labels():
    names = {c.name for c in audioset_classes()}
    for m in ESC50_TO_AUDIOSET:
        for n, _ in m.rejected:
            assert n in names, f"{m.esc50}: rejected candidate '{n}' is not an AudioSet label"


def test_evaluate_perfect_synthetic_logits():
    targets = np.repeat(np.arange(50), 2)
    logits = np.full((100, 527), -10.0)
    for row, t in enumerate(targets):
        for idx, _ in ESC50_TO_AUDIOSET[t].audioset[:1]:
            logits[row, idx] = 10.0
    res = evaluate(logits, targets, np.ones(100, dtype=int), ESC50_NAMES)
    agg = res["aggregate"]["all_supported"]
    assert agg["n_classes"] == 46 and agg["mAP"] == 1.0 and agg["top1_acc"] == 1.0 and agg["macro_f1"] == 1.0
    assert res["n_clips_supported"] == 92
    assert sorted(res["unsupported_predictions"]) == sorted(res["unsupported_classes"])


def test_aob_mapping_valid_and_unique():
    from rsed.datasets.aob import CLASSES
    from rsed.evaluation.aob_mapping import AOB_TO_AUDIOSET
    validate_mapping(list(CLASSES), AOB_TO_AUDIOSET)
    names = {c.name for c in audioset_classes()}
    for m in AOB_TO_AUDIOSET:
        for n, _ in m.rejected:
            assert n in names, f"{m.esc50}: rejected candidate '{n}' is not an AudioSet label"
    used = {i for m in AOB_TO_AUDIOSET for i, _ in m.audioset}
    gun_confusers = {c.index for c in audioset_classes() if c.name in ("Explosion", "Fireworks", "Firecracker")}
    assert not used & gun_confusers
