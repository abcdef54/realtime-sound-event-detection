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


def test_losing_the_board_keeps_the_recording(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    det = Detector.load(bundle_path(DEFAULT_BUNDLE))
    pcm = to_int16(load_audio(SAMPLE))
    notices, windows = [], []
    monkeypatch.setattr(microphone, "blocks", lambda mic, stop: (pcm[i:i + SR] for i in range(0, len(pcm), SR)))
    slug = live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(), lambda _, __, rows: windows.extend(rows), pytest.fail,
                       board=FirmwareBoard(det, pcm, drop_after=4), notice=notices.append)
    assert notices == [live.LOST]
    assert [w.end for w in windows] == list(range(2, 11)) and any(w.onsets for w in windows)
    assert store.meta(slug)["duration"] == 10 and store.model_file(slug, DEFAULT_BUNDLE).is_file()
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


def monitoring(profile="home", muted=()):
    """The alert rule of the app, without its interface."""
    from datetime import datetime
    from rsed.reallife.monitor import Alert
    new, alerts = live.NewSounds(), []

    def update(seconds, peak, rows):
        found = [Alert(w.end, datetime.now(), profile, sounds, tuple(k for k in sounds if k not in muted), "Glass")
                 for w in rows if (sounds := new(w, profile))]
        alerts.extend(found)
        return found

    return update, alerts


def quiet_then_glass(quiet_s, after_s=25):
    glass = to_int16(load_audio(SAMPLE))
    noise = np.random.default_rng(0).normal(0, 20, (quiet_s + after_s) * SR).astype(np.int16)
    return np.concatenate((noise[:quiet_s * SR], glass, noise[quiet_s * SR:]))


@pytest.mark.parametrize("on_board", [False, True])
def test_monitoring_keeps_only_the_audio_around_an_alert(tmp_path, monkeypatch, on_board):
    from rsed.reallife.monitor import read_log
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    det = Detector.load(bundle_path(DEFAULT_BUNDLE))
    pcm = quiet_then_glass(20)
    update, alerts = monitoring()
    published, windows = [], []
    monkeypatch.setattr(microphone, "blocks", lambda mic, stop: (pcm[i:i + 3501] for i in range(0, len(pcm), 3501)))

    def seen(seconds, peak, rows):
        windows.extend(rows)
        return update(seconds, peak, rows)

    board = FirmwareBoard(det, pcm) if on_board else None
    assert live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(), seen, pytest.fail, board=board,
                       keep="alerts", notice=pytest.fail, published=published.append) is None
    assert store.slugs() == published and len(published) == 1 and len(alerts) == 1
    slug = published[0]
    start, clip = round(alerts[0].end) - 12, store.pcm(slug)  # Strix 4.0 decides with 12 seconds of audio.
    np.testing.assert_array_equal(clip, pcm[start * SR:][:len(clip)])
    assert 15 <= len(clip) / SR <= 30 and store.meta(slug)["title"] == "Glass"
    # The saved clip must explain the alert that the user received.
    fired = {w.end: w.fired for w in windows}
    for name in (DEFAULT_BUNDLE, *((DEFAULT_BUNDLE + "_board",) if on_board else ())):
        doc = json.loads(store.model_file(slug, name).read_text())
        assert [e["t_on"] + start for e in doc["episodes"]["home"]] == [alerts[0].end]
        for i, row in enumerate(doc["decisions"]["home"]["fired"]):
            if i >= 10:
                assert fired[start + 2 + i]["home"] == tuple(k for k, on in zip(det.keys, row) if on)
    rows = read_log(store.alert_log)
    assert [r["event"] for r in rows] == ["stopped", "alert", "started"]
    assert (rows[1]["sound"], rows[1]["recording"], rows[1]["device"]) == ("glass_break", slug, "ESP32" if on_board else "PC")
    assert not list(store.root.glob("unsaved-*"))


def test_monitoring_survives_a_lost_microphone(tmp_path, monkeypatch):
    from rsed.reallife.monitor import read_log
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    glass = to_int16(load_audio(SAMPLE))
    first = np.concatenate((np.zeros(SR // 3, np.int16), quiet_then_glass(0, 12)))
    parts = [first, None, glass]
    notices, published = [], []
    update, alerts = monitoring()

    def blocks(mic, stop):
        part = parts.pop(0)
        if part is None:
            raise microphone.InputStopped("No audio received.")
        for i in range(0, len(part), 3200):
            yield part[i:i + 3200]
        if parts:
            raise microphone.InputStopped("Device unplugged")

    monkeypatch.setattr(live, "RETRY_S", 0)
    monkeypatch.setattr(microphone, "blocks", blocks)
    live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(), update, pytest.fail, keep="alerts",
                notice=lambda *parts: notices.append(" ".join(parts)), published=published.append)
    assert notices == ["Device unplugged Trying again every few seconds.", "Listening again."]
    assert [r["event"] for r in read_log(store.alert_log)][::-1] == ["started", "alert", "interrupted", "resumed", "alert", "stopped"]
    # The second connection starts a new stream in the middle of a second. Its clip starts there.
    assert len(alerts) == 2 and alerts[1].end == pytest.approx(len(first) / SR + 6)
    np.testing.assert_array_equal(store.pcm(published[1]), glass[:len(store.pcm(published[1]))])


def test_silenced_sounds_and_the_log_only_mode_keep_no_audio(tmp_path, monkeypatch):
    from rsed.reallife.monitor import read_log
    pytest.importorskip("ai_edge_litert")
    glass = to_int16(load_audio(SAMPLE))
    monkeypatch.setattr(microphone, "blocks", lambda mic, stop: (glass[i:i + SR] for i in range(0, len(glass), SR)))
    for keep, muted in (("alerts", ("glass_break",)), ("none", ())):
        store = RecordingStore(keep, tmp_path / keep, tmp_path / "labels")
        live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(), monitoring(muted=muted)[0], pytest.fail, keep=keep,
                    notice=pytest.fail)
        assert [p.name for p in store.root.iterdir()] == [".alerts.csv"]
        assert [(r["sound"], r["silenced"], r["recording"]) for r in read_log(store.alert_log)][1] == (
            "glass_break", "yes" if muted else "", "")


def test_recover_a_recording_after_a_crash(tmp_path, monkeypatch):
    import os
    import sys
    import time
    from rsed.reallife import drafts
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    code = f"""
import os, sys
from pathlib import Path
from threading import Event
from rsed.audio import load_audio, to_int16
from rsed.reallife import live, microphone
from rsed.recordings import RecordingStore
pcm = to_int16(load_audio({str(SAMPLE)!r}))
def blocks(mic, stop):
    for i in range(0, len(pcm), 3200):
        yield pcm[i:i + 3200]
    os._exit(9)
microphone.blocks = blocks
live.record(RecordingStore("demo", Path({str(store.root)!r}), Path("labels")), {DEFAULT_BUNDLE!r},
            microphone.Microphone("Test", "", ()), Event(), Event(), lambda *a: None, print)
"""
    assert subprocess.run([sys.executable, "-c", code], cwd=tmp_path).returncode == 9
    assert not store.slugs() and not drafts.unfinished(store)  # It could still be running.
    wav, = store.root.glob("*/*/microphone.wav")
    os.utime(wav, (time.time() - 100,) * 2)
    draft, = drafts.unfinished(store)
    assert drafts.seconds(draft) == pytest.approx(10, abs=0.01)
    slug = drafts.recover(draft, DEFAULT_BUNDLE)
    np.testing.assert_array_equal(store.pcm(slug), to_int16(load_audio(SAMPLE)))
    assert json.loads(store.model_file(slug, DEFAULT_BUNDLE).read_text())["episodes"]["home"][0]["t_on"] == 6
    assert store.slugs() == [slug] and not drafts.unfinished(store) and not list(store.root.glob("unsaved-*"))


def test_a_failed_save_keeps_the_audio(tmp_path, monkeypatch):
    pytest.importorskip("ai_edge_litert")
    store = RecordingStore("demo", tmp_path / "audio", tmp_path / "labels")
    monkeypatch.setattr(microphone, "blocks", lambda mic, stop: (np.ones(SR, np.int16) for _ in range(3)))

    def full(*args, **kwargs):
        raise OSError("No space left on device")

    monkeypatch.setattr(RecordingStore, "prepare", full)
    with pytest.raises(OSError, match="No space"):
        live.record(store, DEFAULT_BUNDLE, MIC, Event(), Event(), lambda *args: None, pytest.fail)
    assert len(list(store.root.glob("*/*/microphone.wav"))) == 1
