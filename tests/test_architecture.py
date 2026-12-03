"""Registries, CLI command tree, embedding backends / sources and the anomaly evaluator."""
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf
import torch

from rsed.anomaly import AnomalyConfig, AnomalyEvaluator, GroupData, NormalBank, detection_metrics
from rsed.anomaly.windowed import windowed_clip_embeddings
from rsed.backends import BACKENDS, TorchBackend
from rsed.cli import COMMANDS, build_parser
from rsed.datasets import DATASETS
from rsed.embeddings import AudioItem, EmbeddingTable
from rsed.models import EfficientATExtractor
from rsed.registry import Registry
from rsed.sources import LazyModel


@pytest.fixture(scope="module")
def model():
    return EfficientATExtractor.from_pretrained("mn01", device="cpu")


# ---------------------------------------------------------------- registries
def test_registry_add_get_and_errors():
    r = Registry("thing")

    @r.register("a")
    class A:
        pass

    assert r.get("a") is A and "a" in r and r.names() == ["a"]
    with pytest.raises(ValueError):
        r.add("a", object())
    with pytest.raises(KeyError, match="available: a"):
        r.get("b")


def test_builtin_registrations():
    assert BACKENDS.names() == ["torch", "litert"]
    assert set(DATASETS.names()) == {"esc50", "aob", "dcase2020t2", "tut_asc2016", "tut_rare2017"}


def test_cli_exposes_every_command():
    expected = {"models", "download-model", "infer", "embed", "esc50 download", "esc50 mapping", "esc50 embed",
                "esc50 eval", "dcase extract", "dcase eval", "aob mapping", "aob eval",
                "context extract", "context matrix", "context asc-cv", "context quality", "context alerts", "context vocab-normality", "hazards list", "hazards select", "hazards exclude-list", "hazards extract", "hazards eval", "hazards eval-windows", "hazards freeze", "context rare-eval", "context all",
                "real-life prepare", "real-life run", "real-life eval", "real-life verdicts", "real-life video",
                "real-life split", "review real-life", "review false-alarms", "review training", "data download", "data verify",
                "build recipes", "build mixtures", "build features", "build heads", "build freeze", "build false-alarms"}
    assert set(COMMANDS.names()) == expected
    ap = build_parser()
    for path in expected:  # every path parses to its own command's run()
        extra = {"infer": ["x.wav"], "embed": ["x.wav", "--out", "o.npz"], "real-life prepare": ["x.wav"],
                 "real-life run": ["all"], "real-life video": ["cut"], "real-life split": ["slug"],
                 "build features": ["--recipe", "strix_3.2"], "build heads": ["--recipe", "strix_3.2"],
                 "build freeze": ["--recipe", "strix_3.2"], "build false-alarms": ["--recipe", "strix_3.2"]}
        argv = path.split() + extra.get(path, [])
        args = ap.parse_args(argv)
        assert args.func.__self__.path == tuple(path.split())


def test_cli_defaults_unchanged():
    a = build_parser().parse_args(["dcase", "eval"])
    assert (a.norm, a.k, a.scope, a.features, a.backend, a.batch_size, a.workers) == \
        (["zscore_l2"], [5], ["id"], ["hear"], "torch", 32, 2)


# ---------------------------------------------------------------- backends / sources
def test_torch_backend_matches_network(model):
    mel = model.frontend(torch.randn(3, 32000) * 0.1)
    blocks, pooled = TorchBackend(model)(mel)
    with torch.inference_mode():
        _, feats = model.net(mel.unsqueeze(1))
    np.testing.assert_array_equal(blocks, torch.cat(feats["block_features"], 1).numpy())
    np.testing.assert_array_equal(pooled, feats["classifier_features"][0].numpy())


def test_single_window_equals_scene_embedding(model, tmp_path):
    rng = np.random.default_rng(0)
    items = []
    for i in range(2):
        p = tmp_path / f"{i}.wav"
        sf.write(p, (rng.normal(size=32000) * 0.1).astype(np.float32), 32000)
        items.append(AudioItem(p, key=p.name))
    t = windowed_clip_embeddings(TorchBackend(model), items, clip_seconds=1.0, window_seconds=1.0,
                                 num_workers=0, progress=False)
    assert t.meta["backend"] == "torch" and t.meta["n_windows"] == 1
    wav = torch.stack([torch.from_numpy(sf.read(it.path, dtype="float32")[0]) for it in items])
    np.testing.assert_allclose(t.embeddings, model.scene(wav)["embedding"].numpy(), rtol=1e-5, atol=1e-5)


def test_lazy_model_loads_once():
    calls = []
    lm = LazyModel(lambda: calls.append(1) or "model")
    assert not lm.loaded
    assert lm() == "model" and lm() == "model" and lm.loaded and calls == [1]


# ---------------------------------------------------------------- anomaly evaluator
def _synthetic_group(rng, n_ids=2, n_train=60, n_test=20, dim=8):
    clips, x, y = [], [], []
    for mid in range(n_ids):
        center = rng.normal(0, 3, dim)
        for split, n in (("train", n_train), ("test", n_test)):
            for i in range(n):
                anomaly = int(split == "test" and i % 2 == 1)
                clips.append(SimpleNamespace(key=f"{mid}/{split}/{i}", split=split, machine_id=f"{mid:02d}",
                                             anomaly=anomaly))
                x.append(center + rng.normal(0, 1, dim) + (2.5 if anomaly else 0.0))
                y.append(anomaly)
    x = np.array(x, np.float32)
    table = EmbeddingTable(x, np.zeros((len(x), 0), np.float32), x[:, :4].copy(), np.array([c.key for c in clips]),
                           np.array(y, np.int64), np.zeros(len(x), np.int64))
    return GroupData(clips, table)


def test_evaluator_matches_hand_written_loop():
    rng = np.random.default_rng(1)
    data = {"fan": _synthetic_group(rng), "pump": _synthetic_group(rng)}
    cfg = AnomalyConfig(features="hear", norm="zscore", k=1, scope="id")
    res = AnomalyEvaluator(data).run([cfg], "test")
    for t, g in data.items():
        split = np.array([c.split for c in g.clips])
        ids = np.array([c.machine_id for c in g.clips])
        aucs = []
        for mid in sorted(set(ids)):
            tr, te = (split == "train") & (ids == mid), (split == "test") & (ids == mid)
            bank = NormalBank(k=1, normalization="zscore").fit(g.table.embeddings[tr])
            m = detection_metrics(g.table.labels[te], bank.score(g.table.embeddings[te]), bank.threshold)
            assert res.primary[t]["ids"][mid]["auc"] == m["auc"]
            aucs.append(m["auc"])
        assert res.summary[0]["per_type"][t]["auc"] == float(np.mean(aucs))
    assert len(res.rows) == 4 and res.rows[0]["bank_size"] == 60


@pytest.mark.parametrize("scope,bank_size", [("type", 120), ("all", 240)])
def test_evaluator_shared_banks(scope, bank_size):
    rng = np.random.default_rng(2)
    data = {"fan": _synthetic_group(rng), "pump": _synthetic_group(rng)}
    saved = []
    res = AnomalyEvaluator(data).run([AnomalyConfig(norm="zscore", k=1, scope=scope)], "test",
                                     on_scorer=lambda ci, t, mid, s: saved.append((t, mid, len(s.bank))))
    assert {r["bank_size"] for r in res.rows} == {bank_size}
    assert saved == [("fan", "00", bank_size), ("fan", "01", bank_size), ("pump", "00", bank_size),
                     ("pump", "01", bank_size)]


def test_evaluator_rejects_unknown_scope_and_features():
    data = {"fan": _synthetic_group(np.random.default_rng(3))}
    with pytest.raises(ValueError):
        AnomalyEvaluator(data).run([AnomalyConfig(scope="planet")])
    with pytest.raises(KeyError):
        AnomalyEvaluator(data).run([AnomalyConfig(features="nope")])
