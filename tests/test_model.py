import pytest
import torch

from rsed.config import MODEL_SPECS
from rsed.models import EfficientATExtractor


@pytest.fixture(scope="module")
def mn01_cpu():
    return EfficientATExtractor.from_pretrained("mn01", device="cpu")


@pytest.mark.parametrize("name,dim", [("mn01", 184), ("mn02", 224), ("mn04", 320)])
def test_official_embedding_dims(name, dim):
    m = EfficientATExtractor.from_pretrained(name, device="cpu")  # strict state-dict load inside
    assert m.embedding_dim == dim == MODEL_SPECS[name].embedding_dim
    out = m.scene(torch.zeros(1, 32000))
    assert out["embedding"].shape == (1, dim) and out["logits"].shape == (1, 527)


def test_mn01_layout(mn01_cpu):
    assert [(s.name, s.start, s.stop) for s in mn01_cpu.layout] == [
        ("mel_avgs", 0, 128), ("b5", 128, 136), ("b11", 136, 152), ("b13", 152, 168), ("b15", 168, 184)]


def test_mel_avgs_slice_is_mean_log_mel(mn01_cpu):
    x = torch.randn(2, 32000 * 3) * 0.1
    emb = mn01_cpu.scene(x)["embedding"]
    torch.testing.assert_close(emb[:, :128], mn01_cpu.frontend(x).mean(dim=2))


def test_batch_invariance(mn01_cpu):
    x = torch.randn(3, 32000 * 5) * 0.1
    full = mn01_cpu.scene(x)
    single = [mn01_cpu.scene(x[i:i + 1]) for i in range(3)]
    for k in ("embedding", "logits"):
        torch.testing.assert_close(full[k], torch.cat([s[k] for s in single]), atol=1e-5, rtol=1e-5)


def test_long_audio_and_timestamps(mn01_cpu):
    x = torch.randn(2, 32000 * 23) * 0.1  # > 10 s -> windowed scene path
    out = mn01_cpu.scene(x)
    assert out["embedding"].shape == (2, 184) and out["logits"].shape == (2, 527)
    out, ts = mn01_cpu.timestamps(torch.randn(1, 32000) * 0.1)
    emb = out["embedding"]
    assert emb.shape == (1, 21, 184) and ts.shape == (1, 21)  # 1 s / 50 ms hop, centred windows
    assert ts[0, 1].item() == 50.0


@pytest.mark.skipif(not torch.cuda.is_available(), reason="CUDA not available")
def test_cpu_cuda_consistency(mn01_cpu):
    x = torch.randn(2, 32000 * 5) * 0.1
    cpu = mn01_cpu.scene(x)
    gpu32 = EfficientATExtractor.from_pretrained("mn01", device="cuda", precision="fp32").scene(x)
    gpu16 = EfficientATExtractor.from_pretrained("mn01", device="cuda", precision="fp16").scene(x)
    torch.testing.assert_close(gpu32["embedding"].cpu(), cpu["embedding"], atol=1e-4, rtol=1e-4)
    torch.testing.assert_close(gpu32["logits"].cpu(), cpu["logits"], atol=1e-3, rtol=1e-3)
    # fp16 autocast (official CUDA setting) deviates more (measured on ESC-50: max |dprob| ~0.07),
    # but must stay strongly correlated with fp32
    a, b = gpu16["logits"].cpu().flatten(), cpu["logits"].flatten()
    assert torch.isfinite(a).all() and torch.corrcoef(torch.stack([a, b]))[0, 1] > 0.99
