"""Smoke checks for installations without research dependencies."""
import json
from pathlib import Path
import re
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
    _models.cache_clear()
    try:
        main(["detect", "--sample", "glass_break", "--json"])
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
            ROOT / "src/rsed/resources/detectors/strix_4.0/features_int8.tflite").read_bytes()
        assert archive.read(prefix + "firmware/main/model_table.inc")
        # A header that is not in the list of the package would only fail in the build of the user.
        ours = {p.name for folder in ("core", "firmware/main") for p in (ROOT / "rsed_c" / folder).glob("*.h")}
        packed = {Path(p).name: archive.read(p).decode() for p in archive.namelist() if p.endswith((".h", ".c", ".cc"))}
        used = {name for text in packed.values() for name in re.findall(r'#include "([^"/]+)"', text)}
        assert used & ours <= set(packed)


@pytest.mark.parametrize("name", ["glass_break", "dog_bark", "alarm"])
def test_packaged_sample_in_an_empty_library(name, tmp_path, monkeypatch):
    from rsed.recordings import RecordingStore, write_json

    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named("demo")
    main(["real-life", "prepare", "--sample", name, "--store", "demo", "--parts", "1"])
    assert store.slugs() == [name]
    assert len(store.meta(name)["parts"]) == 1
    assert store.labels == store.project.path / "annotations"
    write_json(store.labels / "meta.json", {"events": []})
    assert store.slugs() == [name]
    assert RecordingStore.named().labels_of("meta") is None
    assert not Path("research").exists()


@pytest.mark.parametrize("args", [["eval"], ["verdicts"]])
def test_scoring_an_empty_library_explains_how_to_start(args, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="label"):
        main(["real-life", *args])
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("args", [["run"], ["video"], ["split"], ["report"]])
@pytest.mark.parametrize("name", ["missing", "../clip"])
def test_an_unknown_recording_explains_what_to_do(args, name):
    with pytest.raises(SystemExit, match=f"No recording named {name}. Run 'rsed real-life prepare"):
        main(["real-life", *args, name])


def test_commands_explain_missing_files(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="Audio file not found"):
        main(["detect", str(tmp_path / "missing.wav")])
    with pytest.raises(SystemExit, match="rsed data download"):
        main(["data", "verify", "--data-root", str(tmp_path)])
    main(["real-life", "prepare", "--sample", "glass_break", "--parts", "1"])
    with pytest.raises(SystemExit, match="Cannot analyse glass_break"):
        main(["real-life", "run", "glass_break", "--no-extract"])
    monkeypatch.setattr("rsed.reallife.video.FFmpeg", lambda: (_ for _ in ()).throw(FileNotFoundError("FFmpeg not found.")))
    with pytest.raises(SystemExit, match="FFmpeg not found"):
        main(["real-life", "video", "glass_break"])


def test_split_runs_each_labeled_event_alone(capsys):
    pytest.importorskip("ai_edge_litert")
    main(["real-life", "prepare", "--sample", "glass_break", "--parts", "1"])
    main(["real-life", "run", "glass_break"])
    capsys.readouterr()
    main(["real-life", "split", "glass_break"])
    lines = capsys.readouterr().out.splitlines()
    assert any(line.split() == ["split/home/aware@5s", "1/1"] for line in lines), lines
