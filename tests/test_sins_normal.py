import importlib
from datetime import date
from pathlib import Path

import numpy as np
import pytest

from rsed.anomaly.sins_data import US, DayWindows, Interval
from rsed.anomaly.sins_normal import activity_coverage, alarm_mask, calibrate, merged_intervals
from rsed.hazard_eval import kofn


def test_calibration_stops_before_a_low_threshold_can_merge_alerts():
    scores = np.zeros(400)
    scores[10:13] = [9, 7, 8]
    connections = np.r_[False, np.ones(399, dtype=bool)]
    cutoff = calibrate(scores, connections, hours=1, budget=1)
    assert cutoff == 8
    np.testing.assert_array_equal(np.flatnonzero(alarm_mask(scores, connections, cutoff)), [10])
    assert alarm_mask(scores, connections, 6).sum() == 1


def test_seam_continuity_and_activity_hours_use_covered_audio():
    starts = (np.array([0, 0.5, 2.0, 5.0]) * US).astype(np.int64)
    day = DayWindows(date(2017, 1, 30), [], starts)
    np.testing.assert_array_equal(day.connections, [False, True, True, False])
    np.testing.assert_array_equal(alarm_mask(np.ones(4), day.connections, 0), [True, False, False, True])
    assert day.hours * 3600 == pytest.approx(3.5)
    rows = [Interval("working", int(1.25 * US), 2 * US), Interval("working", 2 * US, 5 * US)]
    assert activity_coverage(day, merged_intervals(rows))["working"] * 3600 == pytest.approx(1.25)


def test_ac_snr_keeps_sins_background_unchanged(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts" / "anomaly_datasets"))
    mix_at_snr = importlib.import_module("benchmark_sins_fsd50k").mix_at_snr
    time = np.arange(32_000) / 16_000
    background = (0.518 + 0.005 * np.sin(2 * np.pi * 400 * time)).astype(np.float32)
    foreground = (0.1 * np.sin(2 * np.pi * 700 * time[:8000])).astype(np.float32)
    start, stop = 8000, 16_000
    mixed, achieved = mix_at_snr(background, foreground, start, 6)
    assert achieved == pytest.approx(6)
    np.testing.assert_array_equal(mixed[:start], background[:start])
    np.testing.assert_array_equal(mixed[stop:], background[stop:])
    inserted = mixed[start:stop] - background[start:stop]
    assert 10 * np.log10(inserted.var() / background[start:stop].var()) == pytest.approx(6, abs=1e-4)

    near_ceiling = background + np.float32(0.43)
    bounded, achieved = mix_at_snr(near_ceiling, foreground, start, 50)
    assert achieved < 50
    assert np.abs(bounded).max() <= 1
    np.testing.assert_array_equal(bounded[:start], near_ceiling[:start])


def test_confirmation_scores_match_shared_k_of_n_and_reset_at_breaks(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts" / "anomaly_datasets"))
    confirmation_scores = importlib.import_module("benchmark_sins_window_sweep").confirmation_scores
    raw = np.array([3, 4, 0, 2, 8, 7, 0, 8, 0, 9], dtype=np.float32)
    connections = np.array([False, True, False, True, True, True, True, False, True, True])
    stream = (~connections).cumsum()
    for rule in ((1, 1), (2, 2), (2, 3), (3, 4)):
        transformed = confirmation_scores(raw, connections, rule)
        for threshold in (0, 2, 4, 7, 8):
            np.testing.assert_array_equal(transformed > threshold, kofn(raw > threshold, stream, rule))
