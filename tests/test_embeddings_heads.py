import numpy as np
import pytest
import soundfile as sf
import torch

from rsed.cli import main as cli_main
from rsed.embeddings import AudioItem, EmbeddingTable, extract_cached
from rsed.heads import EmbeddingDataset, Standardizer, TaskSpec, TaskType, build_head, fold_split
from rsed.models import EfficientATExtractor


@pytest.fixture(scope="module")
def model():
    return EfficientATExtractor.from_pretrained("mn01", device="cpu")


@pytest.fixture()
def wav_dir(tmp_path):
    rng = np.random.default_rng(0)
    for cls in ("a", "b"):
        (tmp_path / cls).mkdir()
        for i in range(3):
            sr = 44100 if i % 2 else 16000
            sf.write(tmp_path / cls / f"{i}.wav", (rng.standard_normal(sr * (i + 1)) * 0.1).astype(np.float32), sr)
    return tmp_path


def test_extract_cache_roundtrip(model, wav_dir, tmp_path):
    files = sorted(wav_dir.rglob("*.wav"))
    items = [AudioItem(f, label=int(f.parent.name == "b"), fold=1 + i % 2, key=f.name) for i, f in enumerate(files)]
    cache = tmp_path / "c.npz"
    t1 = extract_cached(model, items, cache, batch_size=4, num_workers=0, clip_seconds=2.0, progress=False)
    assert t1.embeddings.shape == (6, 184) and t1.logits.shape == (6, 527) and t1.clf1.shape == (6, 96)
    t2 = extract_cached(model, items, cache, batch_size=4, num_workers=0, clip_seconds=2.0, progress=False)
    np.testing.assert_array_equal(t1.embeddings, t2.embeddings)
    assert t2.meta["embedding_layout"][0] == ["mel_avgs", 0, 128]
    with pytest.raises(RuntimeError, match="different settings"):
        extract_cached(model, items, cache, num_workers=0, clip_seconds=3.0, progress=False)
    # variable-length (no clip length) path -> batch size forced to 1
    t3 = extract_cached(model, items, None, batch_size=4, num_workers=0, progress=False)
    assert t3.embeddings.shape == (6, 184)


def test_cli_embed_and_infer(wav_dir, tmp_path, capsys):
    out = tmp_path / "e.npz"
    cli_main(["embed", str(wav_dir), "--out", str(out), "--device", "cpu", "--labels-from-dirs",
              "--clip-seconds", "1", "--workers", "0", "--no-progress"])
    t = EmbeddingTable.load(out)
    assert t.label_names == ["a", "b"] and sorted(t.labels.tolist()) == [0, 0, 0, 1, 1, 1]
    cli_main(["infer", str(wav_dir / "a" / "0.wav"), "--device", "cpu", "--top-k", "3", "--json"])
    assert '"label"' in capsys.readouterr().out


def test_heads_on_embeddings(model, wav_dir):
    files = sorted(wav_dir.rglob("*.wav"))
    items = [AudioItem(f, label=int(f.parent.name == "b"), fold=1 + i % 2) for i, f in enumerate(files)]
    table = extract_cached(model, items, None, batch_size=6, num_workers=0, clip_seconds=1.0, progress=False)
    train, test = fold_split(table, test_fold=1)
    assert len(train) + len(test) == len(table) and set(test.folds.tolist()) == {1}
    norm = Standardizer.fit(train.embeddings)
    ds = EmbeddingDataset(norm(train.embeddings), train.labels)
    x, y = ds[0]
    assert x.shape == (184,)
    for spec in (TaskSpec("t", TaskType.TAGGING, 10), TaskSpec("s", TaskType.SCENE, 2), TaskSpec("a", TaskType.ANOMALY)):
        head = build_head(spec, 184).eval()
        out = head(torch.as_tensor(norm(test.embeddings)))
        assert out.shape == (len(test), spec.n_outputs or 184)
    assert build_head(TaskSpec("a", TaskType.ANOMALY), 184).anomaly_score(torch.zeros(2, 184)).shape == (2,)
