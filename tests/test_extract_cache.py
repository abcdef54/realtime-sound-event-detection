"""The feature cache: window selections and reuse of cached windows (no audio, no model)."""
from types import SimpleNamespace

import numpy as np
import pytest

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


def test_rows_part_rebuild_renders_only_new_rows(tmp_path, monkeypatch):
    """A rows-JSON part whose rows change: kept rows keep their windows, times and features; only new rows render."""
    import json
    from dataclasses import asdict

    from rsed.build import data, extract
    monkeypatch.setattr(data, "AUGMENTED", tmp_path)
    rendered = []

    def fake_run(recipe, part, windows, workers, table=None, interpreter="ref", tile_rows=None):
        dicts = json.loads((tmp_path / f"{part}_rows.json").read_text())
        rows = np.asarray(tile_rows if tile_rows is not None else np.arange(len(dicts)))
        rendered.extend(dicts[i]["mix_id"] for i in rows)
        onset = np.full(len(dicts), np.nan)
        onset[rows] = [float(dicts[i]["mix_id"][1:]) for i in rows]
        main = np.array([[float(dicts[i]["mix_id"][1:]), s] for i in rows for s in (0, 1)], np.float32)
        return {"main": main, "extra": main[:, :1], "row": np.repeat(rows, 2),
                "start_s": np.tile([0.0, 1.0], len(rows)),
                "onset": onset, "offset": onset + 1, "seconds": 0.0, "windows": np.arange(len(main))}

    monkeypatch.setattr(extract, "run", fake_run)
    monkeypatch.setattr(extract, "spot_check", lambda *a, **k: None)
    recipe = _recipe(tmp_path)

    def write(ids):
        (tmp_path / "aug_train_rows.json").write_text(json.dumps([asdict(_row(i, "Cafe")) for i in ids]))
        extract.extract_part(recipe, "aug_train", AllWindows(), 1)

    write(["r1", "r2", "r3"])
    write(["r2", "r4", "r3"])  # r1 removed, r4 added between kept rows
    assert rendered == ["r1", "r2", "r3", "r4"]
    assert [r.mix_id for r in data._windows_of("aug_train").rows] == ["r2", "r4", "r3"]  # the table matches the rows
    with np.load(tmp_path / "aug_train.npz") as z:
        assert z["row"].tolist() == [0, 0, 1, 1, 2, 2] and z["onset"].tolist() == [2.0, 4.0, 3.0]
    with np.load(extract.feature_file(recipe, "aug_train")) as z:
        assert z["m"][:, 0].tolist() == [2, 2, 4, 4, 3, 3] and z["windows"].tolist() == list(range(6))
    write(["r2", "r4", "r3"])  # unchanged: nothing rendered
    assert len(rendered) == 4
    (tmp_path / "aug_train_rows.json").write_text(json.dumps([asdict(_row(i, "Cafe")) for i in ["r2"]]))
    with pytest.raises(ValueError):  # rows changed, table not rebuilt yet: refused
        data._windows_of("aug_train")
