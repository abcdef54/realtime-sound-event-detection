from pathlib import Path

import numpy as np

from rsed.anomaly.rare2017 import alert_starts, calibrate, evaluate
from rsed.anomaly.rare2017_data import CLASSES, Mixture, unique_backgrounds


def mixture(target, background, onset=None, offset=None):
    return Mixture(Path("unused.wav"), target, "development/a001", background, "home",
                   onset, offset, 0 if onset is not None else None)


def test_bank_excludes_positive_clips_and_deduplicates_backgrounds():
    positive = mixture("babycry", "bg.wav", 1.0, 2.0)
    negative = mixture("glassbreak", "bg.wav")
    assert unique_backgrounds([positive, negative, mixture("gunshot", "bg.wav")]) == [negative]


def test_preexisting_alarm_does_not_get_credit_for_an_event():
    clips = []
    for target in CLASSES:
        clips += [mixture(target, "background.wav"), mixture(target, "mixed.wav", 1.5, 2.5)]
    scores = np.array([[0, 0, 0, 0], [1, 1, 1, 0]] * len(CLASSES))
    starts = np.arange(4, dtype=float)
    result = evaluate(clips, scores, starts, 1, threshold=0.5)
    assert result["clip_auroc"] == 1
    assert result["detected_events"] == 0

    scores[1::2, :2] = 0
    result = evaluate(clips, scores, starts, 1, threshold=0.5)
    assert result["detected_events"] == len(CLASSES)
    assert result["median_detection_delay_seconds"] == 1.5
    assert result["event_recall_by_max_delay_seconds"] == {"1": 0.0, "2": 1.0, "5": 1.0}


def test_calibration_uses_alert_runs_and_supports_zero_alarm_budget():
    scores = np.array([[0, 3, 4, 0], [0, 2, 0, 2]])
    np.testing.assert_array_equal(alert_starts(scores, 2), [[False, True, False, False], [False] * 4])
    assert not alert_starts(scores, calibrate(scores, 0)).any()
