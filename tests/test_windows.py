"""Windows path handling and optional native video integration."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from rsed.cli.base import build_parser, install_command
from rsed.reallife.video import FFmpeg
from rsed.tui import services


def test_native_paths_do_not_use_wsl(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    path = Path(r"C:\Âm thanh\Kính vỡ.mp4")
    ff = FFmpeg("ffmpeg.EXE")
    assert ff.host(path) == str(path)
    assert ff.probe_exe.lower() == "ffprobe.exe"
    assert services.audio_path(f'"{path}"') == path
    assert "--no-editable" in install_command("desktop")


def test_usb_ports():
    default = "COM3" if sys.platform == "win32" else "/dev/ttyACM0"
    for argv, port in ((["tui"], default), (["real-life", "board", "clip"], "auto"), (["board", "info"], "auto")):
        parser = build_parser(argv=argv)
        assert parser.parse_args(argv).port == port
        assert parser.parse_args([*argv, "--port", "COM12"]).port == "COM12"


@pytest.mark.skipif(sys.platform != "win32" or not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
                    reason="needs native Windows FFmpeg")
def test_windows_video_import(tmp_path, monkeypatch):
    sample = services.SAMPLE.resolve()
    monkeypatch.chdir(tmp_path)
    video = tmp_path / "Kính vỡ.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=size=160x90:rate=5:duration=10",
                    "-i", sample, "-c:v", "libx264", "-c:a", "aac", video], check=True)
    store = services.RecordingStore.named("demo")
    slug = services.import_audio(store, video, keep_video=True)
    assert store.meta(slug)["title"] == video.stem
    assert (store.path(slug) / "video.mp4").is_file()
    assert (store.path(slug) / "part_01.png").is_file()
    doc = services.detect(store, slug, "strix_4.0")
    for site in ("home", "hospital"):
        assert any("glass_break" in e["hazards"] for e in doc["episodes"][site])
