import numpy as np

from rsed.build.training import train_linear_head, window_labels
from rsed.detector.head import LinearHead
from rsed.hazards.mixtures import HazardWindows, MixRow


def _hw():
    rows = [MixRow("s", "test", "asc", "", "b", "b", 0.0, "home", "scream", ebr=6.0),
            MixRow("g", "test", "asc", "", "b", "b", 0.0, "home", "gunshot", ebr=6.0),
            MixRow("bg", "test", "asc", "", "b", "b", 0.0, "home")]
    start = np.array([0.0, 1.0, 2.0, 3.0] * 3, np.float32)
    row = np.repeat([0, 1, 2], 4)
    return HazardWindows(np.zeros((12, 527), np.float16), row, start, np.array([2.5, 2.5, np.nan]),
                         np.array([3.5, 3.5, np.nan]), rows, {"window_seconds": 2.0, "hop_seconds": 1.0})


def test_window_labels():
    y, use = window_labels(_hw(), ["scream", "siren"], min_overlap=0.2)
    # scream event 2.5-3.5 s; windows [0,2] [1,3] [2,4] [3,5]: overlaps -inf, 0.5, 1.0, 0.5
    assert y[:4, 0].tolist() == [0, 1, 1, 1] and y[:, 1].sum() == 0
    assert use[:4].tolist() == [True, True, True, True]
    assert use[4:8].tolist() == [True, False, False, False]  # gunshot is not in the head: its windows are left out
    assert use[8:].all() and y[8:].sum() == 0


def test_head_learns_its_outputs():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(24000, 527)).astype(np.float32)  # enough samples for 527 features
    y = np.stack([(x[:, 14] > 1.0), (x[:, 396] > 1.5)], 1).astype(np.uint8)
    head, rep = train_linear_head(x[:20000], y[:20000], ["scream", "siren"], x[20000:], y[20000:], epochs=5,
                                  min_steps=1500, weight_decays=(0.0, 1e-2), device="cpu")
    assert set(rep["val_mean_ap"]) and rep["val_mean_ap"][rep["weight_decay"]] > 0.8
    assert head.logits(x[:12]).shape == (12, 2)


def test_head_roundtrip(tmp_path):
    h = LinearHead(["a"], np.zeros(3, np.float32), np.ones(3, np.float32), np.ones((3, 1), np.float32),
                   np.zeros(1, np.float32), meta={"x": 1})
    g = LinearHead.load(h.save(tmp_path / "h.npz"))
    assert g.keys == ["a"] and g.meta == {"x": 1} and np.allclose(g.logits(np.ones((2, 3))), 3.0)


def test_mlp_head_and_embedding_inputs(tmp_path):
    rng = np.random.default_rng(1)
    x = rng.normal(size=(20000, 40)).astype(np.float32)
    y = ((x[:, 0] * x[:, 1]) > 0.5).astype(np.uint8)[:, None]  # not linearly separable
    lin, _ = train_linear_head(x[:16000], y[:16000], ["scream"], x[16000:], y[16000:], weight_decays=(0.0,),
                               min_steps=1500, device="cpu")
    mlp, rep = train_linear_head(x[:16000], y[:16000], ["scream"], x[16000:], y[16000:], weight_decays=(0.0,),
                                 min_steps=1500, device="cpu", hidden=(32,), feature="blocks")
    from sklearn.metrics import average_precision_score as ap
    assert ap(y[16000:, 0], mlp.logits(x[16000:])[:, 0]) > ap(y[16000:, 0], lin.logits(x[16000:])[:, 0]) + 0.2
    assert rep["n_params"] == 40 * 32 + 32 + 32 + 1
    g = LinearHead.load(mlp.save(tmp_path / "m.npz"))
    assert [w.shape for w, _ in g.hidden] == [(40, 32)] and np.allclose(g.logits(x[:5]), mlp.logits(x[:5]), atol=1e-5)
    deep, rep = train_linear_head(x[:4000], y[:4000], ["scream"], weight_decays=(0.0,), min_steps=50, device="cpu",
                                  hidden=(16, 8))
    assert rep["n_params"] == 40 * 16 + 16 + 16 * 8 + 8 + 8 + 1
    g = LinearHead.load(deep.save(tmp_path / "d.npz"))
    assert [w.shape for w, _ in g.hidden] == [(40, 16), (16, 8)] and np.allclose(g.logits(x[:5]), deep.logits(x[:5]))
    assert "hidden_weight_0" not in np.load(lin.save(tmp_path / "l.npz")).files
    hw = _hw()
    hw.extra["blocks"] = np.zeros((12, 40), np.float16)
    kept = hw.select_rows(np.array([True, False, True]))
    assert kept.extra["blocks"].shape == (8, 40) and kept.row.tolist() == [0] * 4 + [1] * 4
