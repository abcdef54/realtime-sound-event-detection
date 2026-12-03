"""Mixture manifest, event preparation, rendering and loudness (synthetic data, no model)."""
import numpy as np

from rsed.hazards.events import HazardEvent
from rsed.hazards.mixtures import SR, Background, band_limit, build_mixtures, build_streams, prepare_event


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


def test_render_accepts_events_labelled_with_a_merged_hazard_key(tmp_path):
    """Rows whose hazard is disabled (gunshot) still render, e.g. for listening sets."""
    import numpy as np
    import soundfile as sf
    from rsed.hazards.mixtures import SR, MixRow, render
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
    from rsed.hazards.mixtures import SR, MixRow, render
    bg = tmp_path / "bg.wav"
    sf.write(bg, (0.52 + np.random.default_rng(0).normal(0, 0.003, 12 * SR)).astype(np.float32), SR)

    class Ev:
        def load(self, source, ref):
            return np.random.default_rng(1).normal(0, 0.5, SR).astype(np.float32)

    row = MixRow("m", "test", "sins", "", "b", str(bg), 0.0, "home", "scream", "fsd50k", "c", "r", None, None, 0.5, 6.0)
    y, on, off = render(row, Ev())
    from rsed.hazards.mixtures import background_loudness, event_loudness
    a, b = int(on * SR), int(off * SR)
    bg_seg = sf.read(bg, dtype="float32")[0][:len(y)]
    bg_seg = bg_seg - bg_seg.mean()  # what the mixer used as background (offset 0, DC removed)
    assert abs(float(y.mean())) < 1e-3
    assert np.allclose(np.concatenate([y[:a], y[b:]]), np.concatenate([bg_seg[:a], bg_seg[b:]]), atol=1e-5)
    # requested +6 dB in perceived loudness: loudest 0.4 s of the event alone vs the whole background
    assert abs(event_loudness(y[a:b] - bg_seg[a:b]) - background_loudness(bg_seg) - 6.0) < 0.05


def test_loudness_of_a_steady_tone_matches_bs1770():
    import pyloudnorm as pyln
    from rsed.hazards.mixtures import background_loudness, event_loudness
    t = np.arange(3 * SR) / SR
    y = (0.1 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    ref = pyln.Meter(SR).integrated_loudness(y.astype(np.float64))
    assert abs(event_loudness(y) - ref) < 0.1 and abs(background_loudness(y) - ref) < 0.1
    # a short burst is measured at its peak: 0.2 s of the tone in 3 s of silence is as loud as the tone
    burst = np.zeros_like(y)
    burst[SR:SR + SR // 5] = y[:SR // 5]
    assert abs(event_loudness(burst) - ref) < 4.5  # 0.2 s inside a 0.4 s block: about -3 dB
    assert background_loudness(np.zeros(SR, np.float32)) == -70.0
