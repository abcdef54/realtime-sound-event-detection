"""Smoke checks for installations without research dependencies."""
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
import pytest

from rsed.cli import main
from rsed.runtime.mel import log_mel

ROOT = Path(__file__).resolve().parents[1]


def test_pcm_frontend():
    for n in (1, 320, 321, 513, 514, 64000):
        pcm = np.zeros(n * 2, np.int16)[::2]
        mel = log_mel(pcm)
        assert mel.shape == (128, (n + 319) // 320)
        np.testing.assert_allclose(mel, (np.log(1e-5) + 4.5) / 5, atol=1e-5)
    with pytest.raises(ValueError):
        log_mel(np.zeros((2, 4), np.int16))
    with pytest.raises(ValueError):
        log_mel(np.zeros(0, np.int16))


def test_mel_agrees_with_training_frontend():
    torch = pytest.importorskip("torch")
    from rsed.models.frontend import LogMelFrontend
    pcm = np.random.default_rng(100).integers(-30000, 30000, 64000, np.int16)
    with torch.inference_mode():
        expected = LogMelFrontend().eval()(torch.from_numpy(pcm)[None].float() / 32768).numpy()[0]
    np.testing.assert_allclose(log_mel(pcm), expected, atol=0.001)


def test_direct_detection_without_micro(tmp_path, monkeypatch, capsys):
    pytest.importorskip("ai_edge_litert")
    from rsed.reallife.run import _models
    import importlib.util
    original = importlib.util.find_spec
    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None if name == "tflite_micro" else original(name))
    monkeypatch.chdir(tmp_path)
    sample = ROOT / "research/model_timeline/web-reports/2026-11-30/audio/01-home-hit-glass_break.mp3"
    _models.cache_clear()
    try:
        main(["detect", str(sample), "--json"])
    finally:
        _models.cache_clear()
    doc = json.loads(capsys.readouterr().out)
    for site in ("home", "hospital"):
        alert, = doc["episodes"][site]
        assert alert["hazards"] == ["glass_break"] and alert["t_on"] == 6
    assert not list(tmp_path.iterdir())


def test_standalone_embedded_project(tmp_path):
    output = tmp_path / "embedded.zip"
    cmd = [sys.executable, ROOT / "rsed_c/host/package_embedded.py", "--out", output]
    subprocess.run(cmd, check=True)
    before = output.read_bytes()
    subprocess.run(cmd, check=True)
    assert output.read_bytes() == before
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert not any(p.endswith((".py", ".wav", ".mp3", ".json")) for p in archive.namelist())
        prefix = "rsed-embedded-strix_4.0/"
        assert archive.read(prefix + "firmware/models/features_int8.tflite") == (
            ROOT / "src/rsed/metadata/detectors/strix_4.0/features_int8.tflite").read_bytes()
        assert archive.read(prefix + "firmware/main/model_table.inc")
