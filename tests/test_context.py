"""Scene-event matrix, window tiling, dataset parsers and leakage helpers (synthetic data, no audio)."""
import math
from pathlib import Path

import numpy as np
import pytest

from rsed.context import (SceneEventMatrix, WindowTable, asc_cross_validation, background_recordings, build_matrix,
                          check_background_scenes,
                          exclude_recordings, rare_context_eval, tile_starts)
from rsed.context.evaluate import error_free_windows
from rsed.datasets.tut_asc2016 import AscClip, load_clips
from rsed.datasets.tut_rare2017 import Mixture, parse_recipes


def test_tile_starts():
    assert tile_starts(30, 10, 10) == [0, 10, 20]
    assert tile_starts(30, 10, 5) == [0, 5, 10, 15, 20]
    assert tile_starts(25, 10, 10) == [0, 10, 15]  # last window ends at the clip end
    assert tile_starts(5, 10, 10) == [0]


def _matrix(alpha=1.0):
    # scene 0: event 0 in all windows; scene 1: event 1 in half of the windows; event 2 never
    probs = np.array([[0.9, 0.0, 0.0]] * 4 + [[0.0, 0.8, 0.0], [0.0, 0.1, 0.0]] * 2)
    return SceneEventMatrix.build(probs, np.array([0] * 4 + [1] * 4), ["a", "b"], threshold=0.5, alpha=alpha)


def test_matrix_estimates_and_smoothing():
    m = _matrix(alpha=0.0)
    np.testing.assert_allclose(m.occurrence, [[1, 0, 0], [0, 0.5, 0]])
    np.testing.assert_allclose(m.mean_prob[1], [0, 0.45, 0])
    np.testing.assert_allclose(m.pooled, [(4 + 0.5) / 9, (2 + 0.5) / 9, 0.5 / 9])
    m = _matrix(alpha=2.0)
    assert np.all((m.prob > 0) & (m.prob < 1))  # finite surprisal everywhere
    # never-seen event 2 falls back to the pooled rate; seen events stay ordered
    np.testing.assert_allclose(m.prob[:, 2], 2 * m.pooled[2] / (4 + 2))
    assert m.surprisal("a")[1] > m.surprisal("b")[1]  # event 1 is rarer in scene a
    assert m.scene_loglik(np.array([[0.9, 0, 0]])).argmax() == 0


def test_matrix_save_load(tmp_path):
    m = _matrix()
    m.meta = {"tagger": "x"}
    m2 = SceneEventMatrix.load(m.save(tmp_path / "m.npz"))
    np.testing.assert_array_equal(m.prob, m2.prob)
    assert m2.scenes == ["a", "b"] and m2.meta == {"tagger": "x"} and m2.estimator == "occurrence"
    path = m.write_csv(tmp_path / "m.csv", ["e0", "e1", "e2"])
    assert path.read_text().splitlines()[0] == "index,audioset_label,a,b,pooled"


def _table(probs_per_clip, window=10.0):
    k = probs_per_clip.shape[1]
    n = probs_per_clip.shape[0]
    p = np.clip(probs_per_clip.reshape(n * k, -1), 1e-6, 1 - 1e-6)
    return WindowTable(np.log(p / (1 - p)).astype(np.float32), np.repeat(np.arange(n), k),
                       np.tile(np.arange(k) * window, n).astype(np.float32), np.array([f"c{i}" for i in range(n)]),
                       np.zeros(n, int), np.zeros(n, int), {"window_seconds": window, "tagger": "t", "hop_seconds": window})


def _clip(scene, fold, rec, errors=()):
    return AscClip(Path(f"{rec}_0_30.wav"), "dev", scene, fold, errors)


def test_error_windows_and_exclusion():
    clips = [_clip("home", 1, "a001", errors=((12.0, 13.0),)), _clip("bus", 2, "a002")]
    t = _table(np.full((2, 3, 4), 0.5))
    np.testing.assert_array_equal(error_free_windows(t, clips), [True, False, True, True, True, True])
    np.testing.assert_array_equal(exclude_recordings(clips, {"dev/a002"}), [True, False])
    m = build_matrix(t, clips, ["home", "bus"], threshold=0.4)
    assert m.meta["n_windows"] == 5 and m.meta["dropped_error_windows"] == 1 and list(m.n_windows) == [2, 3]
    with pytest.raises(ValueError, match="no windows"):  # excluding the only 'bus' recording leaves it empty
        build_matrix(t, clips, ["home", "bus"], exclude_recordings(clips, {"dev/a002"}))


def test_asc_cross_validation_separable():
    rng = np.random.default_rng(0)
    scenes = ["s0", "s1", "s2"]
    clips, rows = [], []
    for i in range(24):
        s = i % 3
        clips.append(_clip(scenes[s], i % 4 + 1, f"r{i:03d}"))
        p = rng.uniform(0, 0.1, (3, 6))
        p[:, s] = 0.9  # scene s always shows event s
        rows.append(p)
    cv = asc_cross_validation(_table(np.stack(rows)), clips, scenes, threshold=0.5)
    assert cv["accuracy"] == 1.0 and set(cv["per_fold"]) == {1, 2, 3, 4}


def test_rare_eval_scores_events_higher():
    scenes = ["home", "bus"]
    probs = np.full((8, 1, 527), 1e-3)
    mixtures = []
    for i in range(8):
        present = i % 2 == 1
        if present:
            probs[i, 0, 427] = 0.6  # gunshot
        mixtures.append(Mixture(Path(f"m{i}.wav"), "evaltest", "gunshot", present,
                                1.0 if present else math.nan, 2.0 if present else math.nan,
                                0.0 if present else -math.inf, scenes[i % 2 == 0], f"audio/{i}.wav"))
    table = _table(probs)
    table.keys = np.array([m.key for m in mixtures])
    mat = SceneEventMatrix.build(np.full((10, 527), 1e-3), np.array([0, 1] * 5), scenes)
    res = rare_context_eval(mat, table, mixtures)
    assert res["classes"]["gunshot"]["auc"]["target"] == 1.0
    assert res["classes"]["gunshot"]["auc"]["novelty_scene"] == 1.0
    assert math.isnan(res["classes"]["babycry"]["auc"]["target"])


def test_parse_recipes():
    text = ('- annotation_string: "mix_001.wav\\t\\\n    3.49\\t5.57\\tgunshot"\n  bg_classname: cafe\n'
            '  bg_path: audio/a019_0_30.wav\n  ebr: -6.0\n  event_present: true\n'
            '  mixture_audio_filename: mix_001.wav\n- annotation_string: mix_000.wav\n  bg_classname: beach\n'
            '  ebr: -.inf\n  event_present: false\n  mixture_audio_filename: mix_000.wav\n')
    e = parse_recipes(text)
    assert [x["mixture_audio_filename"] for x in e] == ["mix_001.wav", "mix_000.wav"]
    assert e[0]["bg_classname"] == "cafe" and e[0]["ebr"] == "-6.0" and e[1]["event_present"] == "false"


def test_background_check_and_recording_ids():
    m = Mixture(Path("x.wav"), "devtest", "gunshot", False, math.nan, math.nan, -math.inf,
                "home", "audio/a040_30_60.wav")
    assert m.bg_recording == "dev/a040"
    ok = AscClip(Path("a040_30_60.wav"), "dev", "home", 1)
    bad = AscClip(Path("a040_30_60.wav"), "dev", "bus", 1)
    assert check_background_scenes([m], [ok]) == {"checked": 1, "mismatched": 0, "examples": []}
    assert check_background_scenes([m], [bad])["mismatched"] == 1
    ev = Mixture(Path("y.wav"), "evaltest", "gunshot", False, math.nan, math.nan, -math.inf,
                 "home", "audio/17.wav")
    assert ev.bg_recording == "eval/17"  # clip only: renamed eval clips need the ASC table
    renamed = AscClip(Path("17.wav"), "eval", "home", -1, source="audio/a042_53_83.wav")
    assert renamed.recording == "eval/a042"
    assert background_recordings([m, ev], [ok, renamed]) == {"dev/a040", "eval/a042"}
    assert background_recordings([ev], []) == {"eval/17"}  # fallback without the ASC eval meta


def test_load_asc_dev_layout(tmp_path):
    base = tmp_path / "TUT-acoustic-scenes-2016-development"
    (base / "evaluation_setup").mkdir(parents=True)
    (base / "audio").mkdir()
    files = {"audio/a001_0_30.wav": "home", "audio/a001_30_60.wav": "home", "audio/b002_0_30.wav": "cafe/restaurant",
             "audio/a003_0_30.wav": "bus"}
    (base / "meta.txt").write_text("".join(f"{f}\t{s}\n" for f, s in files.items()))
    folds = {1: ["audio/a001_0_30.wav", "audio/a001_30_60.wav"], 2: ["audio/b002_0_30.wav"], 3: ["audio/a003_0_30.wav"],
             4: []}
    for k, fs in folds.items():
        (base / "evaluation_setup" / f"fold{k}_evaluate.txt").write_text("".join(f"{f}\t{files[f]}\n" for f in fs))
    (base / "error.txt").write_text("audio/a001_30_60.wav\t1.5\t2.0\terror\n")
    for f in files:
        (base / f).touch()
    clips = load_clips(tmp_path, "dev")
    by = {c.key: c for c in clips}
    assert by["dev/a001_30_60.wav"].errors == ((1.5, 2.0),) and by["dev/a001_30_60.wav"].fold == 1
    assert by["dev/b002_0_30.wav"].recording == "dev/b002" and by["dev/b002_0_30.wav"].scene == "cafe/restaurant"
    # a recording split across folds is rejected
    (base / "evaluation_setup" / "fold1_evaluate.txt").write_text("audio/a001_0_30.wav\thome\n")
    (base / "evaluation_setup" / "fold4_evaluate.txt").write_text("audio/a001_30_60.wav\thome\n")
    with pytest.raises(ValueError):
        load_clips(tmp_path, "dev")


def _scene_data(n_clips=24, rare_in=None, seed=0):
    """3 scenes; scene s always shows event s; optional {clip index: event} one-off detections."""
    rng = np.random.default_rng(seed)
    scenes = ["s0", "s1", "s2"]
    clips, rows = [], []
    for i in range(n_clips):
        s = i % 3
        clips.append(_clip(scenes[s], i % 4 + 1, f"r{i:03d}"))
        p = rng.uniform(0, 0.1, (3, 6))
        p[:, s] = 0.9
        if rare_in and i in rare_in:
            p[0, rare_in[i]] = 0.9
        rows.append(p)
    return _table(np.stack(rows)), clips, scenes


def test_quality_cv_separable_scenes():
    from rsed.context import quality_cv
    table, clips, scenes = _scene_data()
    q = quality_cv(table, clips, scenes, threshold=0.5)
    assert q["false_alarms"]["unseen"]["rate"] == 0.0  # every detected event was seen in its scene
    assert q["out_of_place"]["macro_auc"] == 1.0  # each window is surprising under every other row
    assert all(v["gain"] > 0 for v in q["loglik"].values())  # scene rows beat the pooled rate
    assert set(q["learning_curve"]) == {1, 2, 3}
    assert q["false_alarms"]["unseen"]["per_hour"] == 0.0 and q["n_test_windows"] == 72
    assert q["reliability"] and sum(b["heldout_detections"] for b in q["reliability"]) == 72


def test_quality_flags_unseen_event_and_holdout():
    from rsed.context import quality_cv, quality_holdout
    table, clips, scenes = _scene_data(rare_in={0: 5})  # clip 0 (scene s0, fold 1): event 5 once
    q = quality_cv(table, clips, scenes, threshold=0.5, learning_curve=False)
    fa = q["false_alarms"]
    assert fa["unseen"]["rate"] == pytest.approx(1 / 72) and fa["never_seen"]["rate"] == pytest.approx(1 / 72)
    assert fa["unseen"]["per_hour"] == pytest.approx(360 / 72)  # 10 s windows -> 360 per hour
    assert fa["unseen"]["top_pairs"] == [{"scene": "s0", "event": 5, "windows": 1}]
    # errors in a test window drop it from the held-out set
    clips[0] = _clip("s0", 1, "r000", errors=((0.0, 1.0),))
    assert quality_cv(table, clips, scenes, threshold=0.5, learning_curve=False)["false_alarms"]["unseen"]["rate"] == 0
    test_table, test_clips, _ = _scene_data(n_clips=6, seed=1)
    test_clips = [AscClip(Path(f"{i}.wav"), "eval", c.scene, -1) for i, c in enumerate(test_clips)]
    h = quality_holdout(table, clips, test_table, test_clips, scenes, threshold=0.5)
    assert h["n_test_windows"] == 18 and h["out_of_place"]["macro_auc"] == 1.0
