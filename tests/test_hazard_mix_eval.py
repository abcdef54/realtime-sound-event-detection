"""Mixture manifest / event preparation and the branch-A evaluation logic (synthetic data, no model)."""
import math

import numpy as np

from rsed.hazard_data import HazardEvent
from rsed.hazard_eval import choose_threshold, event_hits, poisson_upper, stream_hours
from rsed.hazard_mix import SR, Background, HazardWindows, MixRow, band_limit, build_mixtures, build_streams, prepare_event


def _events():
    return [HazardEvent("gunshot", "fsd50k", "test", "eval/1", "x"), HazardEvent("scream", "fsd50k", "test", "eval/2", "y"),
            HazardEvent("scream", "fsd50k", "tune", "dev/3", "z")]


def test_manifest_is_deterministic_and_independent_of_other_hazards():
    bgs = [Background(f"b{i}", f"/b{i}.wav", "home", 30.0) for i in range(5)]
    rows = build_mixtures(_events(), bgs, "test", "asc")
    # each hazard's own levels: gunshot 5 (default), scream 5; plus as many background-only rows
    assert len(rows) == (5 + 5) * 2
    assert sorted(r.ebr for r in rows if r.hazard == "scream") == [6.0, 10.0, 12.0, 20.0, 30.0]
    assert sorted(r.ebr for r in rows if r.hazard == "gunshot") == [0.0, 6.0, 10.0, 20.0, 30.0]
    assert len(build_mixtures(_events(), bgs, "test", "asc", ebrs=(-6.0, 0.0, 6.0))) == 2 * 3 * 2  # explicit levels
    assert rows == build_mixtures(_events(), bgs, "test", "asc")
    only_scream = build_mixtures(_events()[1:], bgs, "test", "asc")
    scream_rows = [r for r in rows if r.hazard == "scream"]
    assert scream_rows == [r for r in only_scream if r.hazard == "scream"]  # gunshot does not reshuffle scream
    assert all(0 <= r.bg_offset <= 20 for r in rows)
    assert [r.bg_offset for r in build_streams(bgs, "test", "asc")] == [-1.0] * 5


def test_prepare_event_trims_silence_and_crops_to_loudest_part():
    y = np.zeros(SR * 10, np.float32)
    y[SR * 2:SR * 3] = 0.1 * np.sin(np.arange(SR) / 5)  # 1 s tone in 10 s of silence
    e = prepare_event(y)
    assert 0.95 * SR < len(e) < 1.1 * SR
    long = np.random.default_rng(0).normal(0, 0.01, SR * 8).astype(np.float32)
    long[SR * 5:SR * 6] *= 20  # loud second
    c = prepare_event(long, max_seconds=2.0)
    assert len(c) == 2 * SR and np.abs(c).max() > 0.1
    assert len(prepare_event(y, start=2.0, end=2.5)) <= int(0.5 * SR) + 1


def test_band_limit_removes_content_above_8k():
    t = np.arange(SR) / SR
    y = (np.sin(2 * np.pi * 1000 * t) + np.sin(2 * np.pi * 12000 * t)).astype(np.float32)
    Y = np.abs(np.fft.rfft(band_limit(y)))
    f = np.fft.rfftfreq(SR, 1 / SR)
    assert Y[np.argmin(abs(f - 12000))] < 1e-3 * Y[np.argmin(abs(f - 1000))]


def _hw(rows, probs, onset, offset, win=1.0, hop=0.5):
    k = len(probs[0])
    p = np.clip(np.array(probs, np.float32).reshape(-1), 1e-4, 1 - 1e-4)
    logits = np.zeros((len(p), 527), np.float16)
    logits[:, 0] = np.log(p / (1 - p))
    return HazardWindows(logits, np.repeat(np.arange(len(rows)), k).astype(np.int32),
                         np.tile(np.arange(k) * hop, len(rows)).astype(np.float32), np.array(onset, np.float32),
                         np.array(offset, np.float32), rows, {"window_seconds": win, "hop_seconds": hop})


def test_event_hits_need_an_episode_starting_on_the_event():
    rows = [MixRow(f"m{i}", "test", "asc", "", "b", "b", 0.0, "home", "gunshot") for i in range(3)]
    probs = [[0, 0, 0.9, 0.9, 0], [0.9, 0.9, 0.9, 0.9, 0], [0, 0, 0, 0, 0]]  # windows start 0, .5, 1, 1.5, 2 s
    hw = _hw(rows, probs, [1.2, 1.2, 1.2], [1.4, 1.4, 1.4])
    det, delay = event_hits(hw.probs([0]), 0.5, hw)
    # row 0: the episode starts at the window [1.0, 2.0], which overlaps the event -> detected, delay 2.0 - 1.2
    # row 1: the episode already started at 0 s, before the event -> window [0, 1] does not overlap -> missed
    assert det.tolist() == [True, False, False] and math.isclose(delay[0], 0.8, abs_tol=1e-5)


def test_threshold_respects_the_budget_and_hours():
    rows = [MixRow(f"s{i}", "tune", "asc", "", "b", "b", -1.0, "home") for i in range(2)]
    probs = [[0.1, 0.8, 0.1, 0.6, 0.1], [0.1, 0.1, 0.7, 0.1, 0.1]]
    hw = _hw(rows, probs, [np.nan] * 2, [np.nan] * 2)
    hours = float(stream_hours(hw).sum())
    assert math.isclose(hours, 2 * 3.0 / 3600)
    thr = choose_threshold(hw.probs([0]), hw.row, hours, budget=1 / hours)  # one episode allowed
    assert 0.7 < thr <= 0.801  # logits are stored as float16
    assert math.isclose(poisson_upper(0), 2.9957, rel_tol=1e-3)


def test_render_accepts_events_labelled_with_a_merged_hazard_key(tmp_path):
    """Rows whose hazard is disabled (gunshot) still render, e.g. for listening sets."""
    import numpy as np
    import soundfile as sf
    from rsed.hazard_mix import SR, MixRow, render
    bg = tmp_path / "bg.wav"
    sf.write(bg, np.random.default_rng(0).normal(0, 0.01, 12 * SR).astype(np.float32), SR)

    class Ev:
        def load(self, source, ref):
            return np.random.default_rng(1).normal(0, 0.5, SR // 2).astype(np.float32)

    row = MixRow("m", "test", "asc", "", "b", str(bg), 0.0, "home", "gunshot", "fsd50k", "c", "r", None, None, 0.5, 0.0)
    y, on, off = render(row, Ev())
    assert len(y) > 0 and off > on


def test_event_to_background_ratio_ignores_dc_offset(tmp_path):
    """SINS files sit at +0.52 DC: the level of the background must be measured without it."""
    import numpy as np
    import soundfile as sf
    from rsed.hazard_mix import SR, MixRow, render
    bg = tmp_path / "bg.wav"
    sf.write(bg, (0.52 + np.random.default_rng(0).normal(0, 0.003, 12 * SR)).astype(np.float32), SR)

    class Ev:
        def load(self, source, ref):
            return np.random.default_rng(1).normal(0, 0.5, SR).astype(np.float32)

    row = MixRow("m", "test", "sins", "", "b", str(bg), 0.0, "home", "scream", "fsd50k", "c", "r", None, None, 0.5, 6.0)
    y, on, off = render(row, Ev())
    from rsed.hazard_mix import background_loudness, event_loudness
    a, b = int(on * SR), int(off * SR)
    bg_seg = sf.read(bg, dtype="float32")[0][:len(y)]
    bg_seg = bg_seg - bg_seg.mean()  # what the mixer used as background (offset 0, DC removed)
    assert abs(float(y.mean())) < 1e-3
    assert np.allclose(np.concatenate([y[:a], y[b:]]), np.concatenate([bg_seg[:a], bg_seg[b:]]), atol=1e-5)
    # requested +6 dB in perceived loudness: loudest 0.4 s of the event alone vs the whole background
    assert abs(event_loudness(y[a:b] - bg_seg[a:b]) - background_loudness(bg_seg) - 6.0) < 0.05


def test_recall_where_an_alert_is_required_and_per_level():
    from types import SimpleNamespace
    from rsed.hazard_eval import _levels, _required
    rows = [MixRow(f"s{e}", "test", "asc", "", "b", "b", 0.0, "home", "scream", ebr=e) for e in (0.0, 6.0, 20.0)]
    rows += [MixRow("c0", "test", "asc", "", "b", "b", 0.0, "home", "baby_cry", ebr=0.0),
             MixRow("bg", "test", "asc", "", "b", "b", 0.0, "home")]
    tm = SimpleNamespace(rows=rows)
    req = _required(tm)
    assert req.tolist() == [False, True, True, True, False]  # scream from +6 dB, baby cry from 0 dB
    det = np.array([False, True, False, True, False])
    is_ev = np.array([True] * 4 + [False])
    out = _levels(det, is_ev, req, tm)
    assert out["recall_required"] == 2 / 3 and out["n_required"] == 3
    assert out["recall_by_ebr"] == {"+0": 0.5, "+6": 1.0, "+20": 0.0}


def test_disabled_hazard_events_are_left_out_of_the_evaluation():
    from rsed.hazard_eval import keep_hazards
    rows = [MixRow("g", "test", "asc", "", "b", "b", 0.0, "home", "gunshot", ebr=0.0),
            MixRow("s", "test", "asc", "", "b", "b", 0.0, "home", "scream", ebr=6.0),
            MixRow("bg", "test", "asc", "", "b", "b", 0.0, "home")]
    hw = HazardWindows(np.arange(6 * 527, dtype=np.float16).reshape(6, 527), np.array([0, 0, 1, 1, 2, 2]),
                       np.zeros(6, np.float32), np.zeros(3), np.zeros(3), rows, {})
    out = keep_hazards(hw, ["scream"])
    assert [r.mix_id for r in out.rows] == ["s", "bg"]
    assert out.row.tolist() == [0, 0, 1, 1] and out.logits.shape == (4, 527)
    assert np.array_equal(out.logits, hw.logits[2:])
    assert keep_hazards(hw, ["scream", "gunshot"]) is hw


def test_loudness_of_a_steady_tone_matches_bs1770():
    import pyloudnorm as pyln
    from rsed.hazard_mix import background_loudness, event_loudness
    t = np.arange(3 * SR) / SR
    y = (0.1 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    ref = pyln.Meter(SR).integrated_loudness(y.astype(np.float64))
    assert abs(event_loudness(y) - ref) < 0.1 and abs(background_loudness(y) - ref) < 0.1
    # a short burst is measured at its peak: 0.2 s of the tone in 3 s of silence is as loud as the tone
    burst = np.zeros_like(y)
    burst[SR:SR + SR // 5] = y[:SR // 5]
    assert abs(event_loudness(burst) - ref) < 4.5  # 0.2 s inside a 0.4 s block: about -3 dB
    assert background_loudness(np.zeros(SR, np.float32)) == -70.0


def test_unscored_hazard_counts_false_alarms_but_not_recall():
    from rsed.hazard_eval import apply_detectors
    from rsed.hazards import by_key
    fire, scream = by_key()["fire"], by_key()["scream"]
    assert not fire.recall_scored
    lg = np.full((6, 527), -10.0, np.float16)
    lg[0, 14] = lg[4, 298] = 5.0  # scream event detected; fire fires on the stream
    mix_rows = [MixRow("s", "test", "asc", "", "b", "b", 0.0, "home", "scream", ebr=6.0),
                MixRow("f", "test", "asc", "", "b", "b", 0.0, "home", "fire", ebr=6.0)]
    mix = HazardWindows(lg[:4], np.array([0, 0, 1, 1]), np.array([0.0, 1.0, 0.0, 1.0], np.float32),
                        np.array([0.0, 0.0]), np.array([2.0, 2.0]), mix_rows, {"window_seconds": 1.0, "hop_seconds": 1.0})
    st = HazardWindows(lg[4:], np.array([0, 0]), np.array([0.0, 1.0], np.float32), np.array([np.nan]), np.array([np.nan]),
                       [MixRow("bg", "test", "asc", "", "b", "b", -1.0, "home")], {"window_seconds": 1.0, "hop_seconds": 1.0})
    dets = {h.key: {"classes": list(h.indices), "threshold": 0.5, "rule": [1, 1]} for h in (fire, scream)}
    r = apply_detectors(dets, mix, st, (fire, scream))
    assert r["recall_micro"] == 1.0  # only the scream event is scored
    assert r["per_hazard"]["fire"]["fa_episodes"] == 1 and r["fa_episodes"] == 1
    assert r["per_hazard"]["fire"]["recall"] != r["per_hazard"]["fire"]["recall"]  # NaN: not scored
