"""The optional copy of FFmpeg. Every download here is a small local archive."""
import asyncio
import hashlib
import io
import sys
import tarfile
from urllib.error import URLError

import pytest

from rsed import ffmpeg

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the stand-in programs are shell scripts")
SCRIPT = b"#!/bin/sh\nexit 0\n"


@pytest.fixture
def release(monkeypatch):
    """Serve an archive as the download of this computer."""
    monkeypatch.setattr(ffmpeg.shutil, "which", lambda name: None)

    def serve(files, sha256=None):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w:xz") as t:
            for name, body in files.items():
                info = tarfile.TarInfo(name)
                info.size = len(body)
                t.addfile(info, io.BytesIO(body))
        body = data.getvalue()
        choice = ffmpeg.Build("ffmpeg-test.tar.xz", len(body), sha256 or hashlib.sha256(body).hexdigest())
        monkeypatch.setattr(ffmpeg, "build", lambda: choice)
        monkeypatch.setattr(ffmpeg, "urlopen", lambda url, timeout: io.BytesIO(body))

    return serve


def archive(script=SCRIPT):
    return {"top/LICENSE.txt": b"GPL", "top/doc/ffmpeg.txt": b"unused", "../../escape": b"unsafe",
            "top/bin/extra": b"unused", **{f"top/bin/{name}": script for name in ffmpeg.PROGRAMS}}


def leftovers():
    tools = ffmpeg.folder().parent
    return [p.name for p in tools.iterdir()] if tools.exists() else []


def test_install_find_and_remove(release):
    from rsed.reallife.video import FFmpeg
    from rsed.tui.player import ffplay
    release(archive())
    assert ffmpeg.find("ffmpeg") is None and ffplay() is None
    with pytest.raises(FileNotFoundError, match="F2"):
        FFmpeg()
    steps = []
    folder = ffmpeg.install(lambda done, total: steps.append(done / total))
    assert sorted(p.name for p in folder.iterdir()) == ["LICENSE.txt", "ffmpeg", "ffplay", "ffprobe"]
    assert steps[-1] == 1 and leftovers() == ["ffmpeg"] and ffmpeg.complete()
    assert FFmpeg().exe == str(folder / "ffmpeg") and FFmpeg().probe_exe == str(folder / "ffprobe")
    assert ffplay() == str(folder / "ffplay")
    from rsed.reallife.microphone import microphones
    if sys.platform == "linux":
        assert [m.args[1] for m in microphones()] == ["pulse"]
    ffmpeg.install()  # A second install replaces the first.
    ffmpeg.remove()
    ffmpeg.remove()
    assert not leftovers() and not ffmpeg.complete()


@pytest.mark.parametrize("files,sha256,message", [
    (archive(), "0" * 64, "SHA-256"),
    ({"top/bin/ffmpeg": SCRIPT}, None, "incomplete"),
    (archive(b"#!/bin/sh\nexit 1\n"), None, "does not start"),
])
def test_a_bad_download_installs_nothing(release, files, sha256, message):
    release(files, sha256)
    with pytest.raises((ValueError, RuntimeError), match=message):
        ffmpeg.install()
    assert not leftovers()


def test_stop_and_network_error_install_nothing(release, monkeypatch):
    release(archive())

    def stop(done, total):
        raise InterruptedError

    with pytest.raises(InterruptedError):
        ffmpeg.install(stop)

    def offline(url, timeout):
        raise URLError("offline")

    monkeypatch.setattr(ffmpeg, "urlopen", offline)
    with pytest.raises(OSError, match="internet connection"):
        ffmpeg.install()
    assert not leftovers()


def test_builds_for_each_system(monkeypatch):
    for system, machine, found in (("linux", "x86_64", "linux64"), ("win32", "AMD64", "win64"),
                                   ("win32", "ARM64", "winarm64"), ("darwin", "arm64", None)):
        monkeypatch.setattr(ffmpeg.sys, "platform", system)
        monkeypatch.setattr(ffmpeg.platform, "machine", lambda machine=machine: machine)
        choice = ffmpeg.build()
        assert choice is None if found is None else f"-{found}-gpl" in choice.file


@pytest.mark.parametrize("size", [(64, 24), (80, 24), (110, 32)])
def test_settings_install_and_uninstall(tmp_path, monkeypatch, release, size):
    pytest.importorskip("textual")
    from rsed.reallife import microphone
    from rsed.tui.app import RsedApp
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(microphone, "microphones", lambda: [])
    release(archive())

    async def settle(app, pilot):
        await pilot.pause()
        while app.busy or app.workers:
            await asyncio.sleep(.02)
        await pilot.pause()

    async def press(app, pilot, button):
        app.screen.query_one(button).scroll_visible(animate=False)
        await pilot.pause()
        assert await pilot.click(button)
        await pilot.pause()

    async def exercise():
        app = RsedApp(state_dir=tmp_path / "prefs", lang="en")
        async with app.run_test(size=size) as pilot:
            await pilot.press("f2")
            await press(app, pilot, "#ffmpeg-install")
            assert any("GPL" in str(s.content) for s in app.screen.query("Static"))
            await pilot.press("escape")
            assert app.screen.query("#settings-panel") and not ffmpeg.installed()
            await press(app, pilot, "#ffmpeg-install")
            await press(app, pilot, "#confirm-extra")
            await settle(app, pilot)
            assert ffmpeg.installed() and "ready" in str(app.query_one("#status").content)
            await pilot.press("f2")
            assert "Installed by RSED" in str(app.screen.query_one("#ffmpeg-state").content)
            await press(app, pilot, "#ffmpeg-remove")
            await press(app, pilot, "#confirm-extra")
            await settle(app, pilot)
            assert not ffmpeg.installed() and len(app.screen_stack) == 1

    asyncio.run(exercise())
