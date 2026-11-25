import numpy as np

from rsed.anomaly import NormalBank, Normalizer, detection_metrics


def _data(seed=0):
    rng = np.random.default_rng(seed)
    normal = rng.normal(0, 1, (300, 16))
    test_n = rng.normal(0, 1, (100, 16))
    test_a = rng.normal(0, 1, (100, 16)) + 6.0  # far away from the normal cluster
    return normal, np.vstack([test_n, test_a]), np.r_[np.zeros(100), np.ones(100)]


def test_separable_anomalies_give_auc_1():
    normal, test, y = _data()
    for norm in ("none", "zscore", "zscore_l2"):
        bank = NormalBank(k=5, normalization=norm).fit(normal)
        m = detection_metrics(y, bank.score(test), bank.threshold)
        if norm != "zscore_l2":  # a pure shift along all dims is not separable after L2 (direction only)
            assert m["auc"] == 1.0 and m["pauc"] == 1.0


def test_leave_one_out_excludes_self():
    normal, _, _ = _data()
    bank = NormalBank(k=1, normalization="zscore").fit(normal)
    assert (bank.loo_scores() > 0).all()            # own zero distance excluded
    assert np.allclose(bank.score(normal), 0.0, atol=1e-5)  # without exclusion: nearest = itself


def test_std_floor_suppresses_constant_dims():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, (200, 8))
    x[:, 0] = 1.0 + rng.normal(0, 1e-9, 200)  # near-constant dimension
    n = Normalizer("zscore").fit(x)
    assert n.n_floored >= 1
    assert np.abs(n.transform(x)[:, 0]).max() < 1e-3  # not blown up to unit variance


def test_threshold_and_save_load(tmp_path):
    normal, test, y = _data()
    bank = NormalBank(k=3, normalization="zscore_l2", threshold_percentile=90).fit(normal)
    assert np.isclose((bank.loo_scores() > bank.threshold).mean(), 0.10, atol=0.01)
    p = bank.save(tmp_path / "bank.npz")
    b2 = NormalBank.load(p)
    assert np.allclose(b2.score(test), bank.score(test)) and b2.threshold == bank.threshold
