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
from rsed.reallife.run import detect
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


class FirmwareBoard:
    """The detect firmware's audio rules, decided by the Python detector."""

    def __init__(self, det, pcm, drop_after=None):
        from rsed.adapters.features import int8_stream
        from rsed.audio import tile_starts
        from rsed.runtime.board import BoardWindow
        self.det, self.drop_after, self.chunks = det, drop_after, []
        padded = np.pad(pcm, (0, max(0, 2 * SR - len(pcm))))
        main, extra = int8_stream(det, padded, tile_starts(len(padded), 2 * SR, SR))
        sites = [det.run(det.features(main, extra), site) for site in det.spec.sites]
        self.replies = iter(BoardWindow(1, 1, 1, np.array([d.onset[i] for d in sites]), np.stack([d.fired[i] for d in sites]),
                                        np.stack([d.primary[i] for d in sites]), np.stack([d.scores[i] for d in sites]),
                                        np.concatenate((main[i], extra[i]))) for i in range(len(main)))

    def info(self):
        from rsed.detector.spec import SPEC_FILE, sha256
        model = self.det.spec.files_sha256[self.det.spec.feature_model]
        return dict(bundle_sha256=sha256(self.det.bundle / SPEC_FILE), feature_model_sha256=model, model_sha256=model,
                    model_ok="1", hazards=self.det.keys, sites=list(self.det.spec.sites))

    def reset(self):
        self.chunks.clear()

    def audio(self, pcm):
        if len(self.chunks) == self.drop_after:
            raise TimeoutError("no reply")
        self.chunks.append(len(pcm))
        return next(self.replies) if sum(self.chunks) >= 2 * SR else None


@pytest.mark.parametrize("length", [SR // 2, 10 * SR, 12 * SR + 137])
def test_live_builtin_on_board(tmp_path, monkeypatch, length):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    det = Detector.load(bundle_path(DEFAULT_BUNDLE))
    pcm = np.resize(to_int16(load_audio(SAMPLE)), length)
    board, windows = FirmwareBoard(det, pcm), []
    monkeypatch.setattr(microphone, "blocks", lambda mic, stop: (pcm[i:i + 3200] for i in range(0, length, 3200)))
    slug = live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(), lambda _, __, rows: windows.extend(rows), pytest.fail,
                       board=board)
    # The firmware decides after every request, so only whole hops may arrive before the end of the clip.
    padded = max(length, 2 * SR)
    assert board.chunks == [SR] * (padded // SR) + ([padded % SR] if padded % SR else [])
    assert [w.end for w in windows] == list(range(2, length // SR + 1))
    pc = json.loads(store.model_file(slug, DEFAULT_BUNDLE).read_text())
    doc = json.loads(store.model_file(slug, DEFAULT_BUNDLE + "_board").read_text())
    assert doc["episodes"] == pc["episodes"] and doc["board"]["comparison"]["features_windows_differ"] == 0
    if length >= 10 * SR:
        assert [w.end for w in windows if "home" in w.onsets] == [6.0]


def test_losing_the_board_keeps_the_pc_result(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    det = Detector.load(bundle_path(DEFAULT_BUNDLE))
    pcm = to_int16(load_audio(SAMPLE))
    stop, reasons = Event(), []
    monkeypatch.setattr(microphone, "blocks", lambda mic, stop: (pcm[i:i + SR] for i in range(0, len(pcm), SR)))

    def interrupted(reason):
        reasons.append(reason)
        stop.set()

    slug = live.record(store, DEFAULT_BUNDLE, MIC, stop, Event(), lambda *args: None, interrupted,
                       board=FirmwareBoard(det, pcm, drop_after=4))
    assert reasons == ["ESP32 stopped responding. Check the USB cable."]
    assert store.meta(slug)["duration"] == 5 and store.model_file(slug, DEFAULT_BUNDLE).is_file()
    assert not store.model_file(slug, DEFAULT_BUNDLE + "_board").exists()


def test_macos_lists_every_input(monkeypatch):
    monkeypatch.setenv("RSED_FFMPEG", "ffmpeg")
    monkeypatch.setattr(microphone.sys, "platform", "darwin")
    monkeypatch.setattr(microphone, "FFmpeg", lambda exe: type("Tool", (), {"exe": "ffmpeg"}))
    stderr = (b"[AVFoundation indev @ 0x7f] AVFoundation video devices:\n[AVFoundation indev @ 0x7f] [0] FaceTime Camera\n"
              b"[AVFoundation indev @ 0x7f] AVFoundation audio devices:\n[AVFoundation indev @ 0x7f] [0] MacBook Pro Microphone\n"
              b"[AVFoundation indev @ 0x7f] [1] USB Mic [mono]\n: Input/output error\n")
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 1, stderr=stderr))
    inputs = microphone.microphones()
    assert [m.name for m in inputs] == ["System microphone", "MacBook Pro Microphone", "USB Mic [mono]"]
    assert inputs[-1].args[-1] == ":1"


@pytest.mark.parametrize("level", [0.05, 0.6])
def test_alert_sound_does_not_trigger_the_default_detector(level):
    pytest.importorskip("ai_edge_litert")
    pytest.importorskip("textual")
    from rsed.tui.alerts import chime
    knock = chime().astype(np.float64) * level
    pcm = np.random.default_rng(0).normal(0, 60, 12 * SR)
    for start in np.arange(1.3, 11, 2.4):
        pcm[int(start * SR):][:len(knock)] += knock
    assert not any(detect(DEFAULT_BUNDLE, pcm.astype(np.int16))["episodes"].values())
