"""DyMN teacher tagger: structure vs the official checkpoint, temperature, batch independence."""
from pathlib import Path

import pytest
import torch

from rsed.checkpoints import DEFAULT_CHECKPOINT_DIR
from rsed.config import DYMN_SPECS, MODEL_SPECS
from rsed.models.dymn import DyMN, DynamicConv
from rsed.taggers import DyMNTagger, tagger_names

SPEC = DYMN_SPECS["dymn20"]
CKPT = Path(DEFAULT_CHECKPOINT_DIR) / SPEC.checkpoint_file


def test_teacher_kept_out_of_device_models():
    assert "dymn20" not in MODEL_SPECS  # HEAR / anomaly / export pipelines must not offer it
    assert tagger_names()[-1] == "dymn20" and set(MODEL_SPECS) < set(tagger_names())


def test_temperature_is_pretrained_value():
    net = DyMN(SPEC.width_mult, temperature=SPEC.temperature)
    temps = {m.temperature for m in net.modules() if isinstance(m, DynamicConv)}
    assert temps == {1.0}


def test_shapes_and_batch_independence():
    torch.manual_seed(0)
    net = DyMN(0.4).eval()  # small width, random weights (structure only)
    for p in net.parameters():
        torch.nn.init.normal_(p, std=0.05)
    x = torch.randn(3, 1, 128, 100)
    with torch.no_grad():
        logits, pooled = net(x)
        one = torch.cat([net(x[i:i + 1])[0] for i in range(3)])
    assert logits.shape == (3, 527) and pooled.shape == (3, net.pooled_dim)
    # dynamic conv folds the batch into conv groups: samples must not leak into each other
    torch.testing.assert_close(logits, one, atol=1e-4, rtol=1e-4)


@pytest.mark.skipif(not CKPT.exists(), reason="dymn20 checkpoint not downloaded")
def test_checkpoint_loads_strict():
    sd = torch.load(CKPT, map_location="cpu", weights_only=True)
    net = DyMN(SPEC.width_mult)
    assert set(net.state_dict()) == set(sd)
    net.load_state_dict(sd, strict=True)
    m = DyMNTagger.from_pretrained("dymn20", device="cpu")
    wav = torch.zeros(1, 32000)
    assert m.logits(wav).shape == (1, 527)
