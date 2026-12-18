"""Exercise the real detector without ever opening a system microphone."""
import json
import subprocess
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from rsed.audio import load_audio, to_int16
from rsed.detector import DEFAULT_BUNDLE, Detector, bundle_path
from rsed.reallife import live, microphone, run
from rsed.recordings import SR, RecordingStore
from rsed.tui.services import SAMPLE

MIC = microphone.Microphone("Test input", "unused", ())


def test_windows_device_list_excludes_cameras(monkeypatch):
    monkeypatch.setenv("RSED_FFMPEG", "ffmpeg.exe")

    def devices(args, **kwargs):
        assert "-list_devices" in args
        stderr = b'[dshow] "Camera" (video)\n[dshow] "Mic A" (audio)\n[dshow] "Mic B" (audio)\n'
        return subprocess.CompletedProcess(args, 1, stderr=stderr)

    monkeypatch.setattr(subprocess, "run", devices)
    first, second = microphone.microphones()
    assert first.name == "Mic A" and second.args[-1] == "audio=Mic B"


def test_linux_inputs_include_default_and_skip_monitors(monkeypatch):
    monkeypatch.setenv("RSED_FFMPEG", "ffmpeg")
    monkeypatch.setattr(microphone.sys, "platform", "linux")
    monkeypatch.setattr(microphone.shutil, "which", lambda name: name)
    sources = b"0\toutput.monitor\tmodule\n1\tusb_input\tmodule\n"
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0, stdout=sources))
    assert [m.args[-1] for m in microphone.microphones()] == ["default", "usb_input", "default"]


@pytest.mark.parametrize("length", [SR // 2, 10 * SR, 23 * SR + 137])
def test_live_matches_independent_file_run(tmp_path, monkeypatch, length):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    pcm = np.resize(to_int16(load_audio(SAMPLE)), length)
    windows = []

    def blocks(mic, stop):
        assert mic == MIC
        for start in range(0, length, 3501):  # cross window boundaries inside a block
            yield pcm[start:start + 3501]
        stop.set()

    monkeypatch.setattr(microphone, "blocks", blocks)
    slug = live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(),
                       lambda _, __, rows: windows.extend(rows), pytest.fail)
    np.testing.assert_array_equal(store.pcm(slug), pcm)
    assert Path(store.meta(slug)["source_file"]).is_file()
    assert store.features_file(slug, DEFAULT_BUNDLE).exists()
    assert (store.path(slug) / "part_01.png").is_file()
    doc = json.loads(store.model_file(slug, DEFAULT_BUNDLE).read_text())
    det = Detector.load(bundle_path(DEFAULT_BUNDLE))
    offline = run(store, slug, det, DEFAULT_BUNDLE, pcm=pcm, out=tmp_path / "offline.json")
    assert doc.pop("performance")["cache_hit"] == 1
    assert offline.pop("performance")["cache_hit"] == 0
    assert doc == offline
    assert [w.end for w in windows] == list(range(2, length // SR + 1))
    for site, decisions in offline["decisions"].items():
        for i, window in enumerate(windows):
            assert window.fired[site] == tuple(k for k, flag in zip(det.keys, decisions["fired"][i]) if flag)
            assert (site in window.onsets) == bool(decisions["onset"][i])
        if length >= 10 * SR:
            assert offline["episodes"][site][0]["t_on"] == 6


def test_interruption_lets_user_discard_without_publishing(tmp_path, monkeypatch):
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    stop, discard = Event(), Event()

    def disconnected(mic, event):
        yield np.zeros(SR // 10, np.int16)
        raise microphone.InputStopped("Device unplugged")

    def interrupted(reason):
        assert "unplugged" in reason
        discard.set()
        stop.set()

    monkeypatch.setattr("rsed.adapters.builtin.feature_models", lambda *args: None)
    monkeypatch.setattr(microphone, "blocks", disconnected)
    assert live.record(store, DEFAULT_BUNDLE, MIC, stop, discard, lambda *args: None, interrupted) is None
    assert not list(store.root.iterdir())


def test_capture_pipe_reads_pcm_and_reports_interruption(monkeypatch):
    import sys

    # Replace FFmpeg with an isolated process writing a known PCM stream, then exiting.
    popen = subprocess.Popen

    def simulate(args, **kwargs):
        assert args[-1] == "pipe:1" and args[args.index("-ar") + 1] == str(SR)
        program = "import sys; sys.stdout.buffer.write(bytes([1, 0]) * 6400); sys.stderr.write('Disconnected')"
        return popen([sys.executable, "-c", program], **kwargs)

    monkeypatch.setattr(microphone.subprocess, "Popen", simulate)
    stream = microphone.blocks(MIC, Event())
    for _ in range(2):
        np.testing.assert_array_equal(next(stream), np.ones(SR // 10, np.int16))
    with pytest.raises(microphone.InputStopped, match="Disconnected"):
        next(stream)


def test_live_custom_int8(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    from rsed.demo import FOLDER, PACKAGE
    from rsed.packages import install_package
    from rsed.adapters.quantize import convert
    from rsed.adapters.external import output_path
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "pkgs"))
    doc, _ = convert(install_package(PACKAGE))
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    pcm = np.tile(to_int16(load_audio(FOLDER / "tone.wav")), 2)
    windows = []

    def blocks(mic, stop):
        for i in range(0, len(pcm), 750):
            yield pcm[i:i + 750]

    monkeypatch.setattr(microphone, "blocks", blocks)
    slug = live.record_waveform(store, doc["id"], MIC, Event(), Event(),
                                lambda _, __, rows: windows.extend(rows), pytest.fail)
    assert windows and windows[0].onsets == {"home"}
    assert json.loads(output_path(store, slug, doc).read_text())["events"][0]["label"] == "alarm"
    assert not output_path(store, slug, doc, "board").exists()
