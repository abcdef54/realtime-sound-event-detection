"""The feature cache: window selections and reuse of cached windows (no audio, no model)."""
from types import SimpleNamespace

import numpy as np

from rsed.build.extract import Table, _save, cached, feature_file
from rsed.build.selection import AllWindows, BackgroundSample, Scenes, Union, union
from rsed.hazards.mixtures import MixRow


def _row(key, scene):
    return MixRow(key, "tune", "cochl", "", f"bg/{key}", "x.wav", 0.0, scene)


def _table(keys_scenes, windows_per_row=3):
    rows = [_row(k, s) for k, s in keys_scenes]
    from dataclasses import asdict
    row = np.repeat(np.arange(len(rows)), windows_per_row)
    start = np.tile(np.arange(windows_per_row, dtype=np.float32), len(rows))
    return Table(rows, [asdict(r) for r in rows], row, start, f"sha-{len(rows)}", False)


def test_union_simplifies():
    assert union(Scenes(("Cafe",)), AllWindows()) == AllWindows()
    assert union(Scenes(("Cafe",)), Scenes(("Bus", "Cafe"))) == Scenes(("Bus", "Cafe"))
    want = Union((Scenes(("Cafe",)), BackgroundSample()))
    assert union(Scenes(("Cafe",)), BackgroundSample(), BackgroundSample()) == want


def test_scenes_select_whole_rows():
    t = _table([("a", "Cafe"), ("b", "Bus"), ("c", "Cafe")])
    assert np.flatnonzero(Scenes(("Cafe",)).mask(t)).tolist() == [0, 1, 2, 6, 7, 8]


def _recipe(tmp_path):
    model = tmp_path / "model.tflite"
    model.write_bytes(b"model")
    return SimpleNamespace(window_features=tmp_path / "feat", features_key="m", feature_model=model)


def test_cached_windows_are_found_by_content_after_rows_change(tmp_path):
    r = _recipe(tmp_path)
    old = _table([("a", "Cafe"), ("b", "Bus")])
    feats = np.arange(6 * 2, dtype=np.int8).reshape(6, 2)
    _save(r, feature_file(r, "p"), old, old.keys(), np.arange(6), feats, feats[:, :1])
    new = _table([("x", "Bus"), ("b", "Bus"), ("a", "Cafe")])  # row added in front, order changed
    idx, main, _ = cached(r, "p", new, new.keys())
    assert idx.tolist() == [3, 4, 5, 6, 7, 8]
    assert np.array_equal(main, np.r_[feats[3:], feats[:3]])  # b's windows, then a's


def test_cached_windows_of_another_model_are_not_reused(tmp_path):
    r = _recipe(tmp_path)
    t = _table([("a", "Cafe")])
    _save(r, feature_file(r, "p"), t, t.keys(), np.arange(3), np.zeros((3, 2), np.int8), np.zeros((3, 1), np.int8))
    r.feature_model.write_bytes(b"another model")
    assert len(cached(r, "p", t, t.keys())[0]) == 0


def test_window_key_depends_on_bandwidth_and_start():
    t = _table([("a", "Cafe")])
    k = t.keys()
    assert len(set(k)) == 3
    t.eight_k = True
    assert not set(k) & set(t.keys())
