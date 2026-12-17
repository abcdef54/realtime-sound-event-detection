"""External packages remain inert, independent of built-in detectors and saved results."""
import asyncio
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

import pytest

from rsed.detector import DEFAULT_BUNDLE, bundle_names
from rsed import packages
from rsed.packages import discover, install_package, package_dir, remove_package, validate_package

DATA = b"from pathlib import Path\nPath('executed').touch()\n"


def manifest():
    return dict(manifest_version=1, api_version=1, id="birds", name="Bird calls", version="2.0",
                runtime="custom", model="model.py", artifacts={"model.py": hashlib.sha256(DATA).hexdigest()},
                audio={"sample_rate": 16000, "channels": 1}, labels=["chirp"], capabilities=[],
                preprocessing={"type": "none"}, outputs={"type": "events", "score_kind": "raw"})


def archive(doc=None, *, extra=None, data=DATA):
    path = Path("gói thử.zip")
    with ZipFile(path, "w") as z:
        z.writestr("manifest.json", json.dumps(manifest() if doc is None else doc))
        z.writestr("model.py", data)
        if extra:
            z.writestr(extra, "bad")
    return path


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "packages"))
    yield
    assert not Path("executed").exists()


def cli(*args):
    return subprocess.check_output([sys.executable, "-m", "rsed", "detectors", *args], text=True)


def test_cli_persistence_and_separate_results():
    src = archive()
    assert json.loads(cli("validate", src, "--json")) == manifest()
    assert not package_dir().exists()
    cli("install", src)
    src.unlink()
    assert "birds" not in bundle_names()
    row = json.loads(cli("birds", "--json"))
    assert row["external"] and not row["runnable"]
    assert "birds" in cli()
    saved = Path("results/real_life/clip/predictions/birds.json")
    saved.parent.mkdir(parents=True)
    saved.write_text("untouched")
    cli("remove", "birds")
    assert saved.read_text() == "untouched"
    assert "birds" not in cli()
    assert DEFAULT_BUNDLE in cli()


def test_directory_and_duplicate():
    src = Path("my_detector")
    src.mkdir()
    (src / "model.py").write_bytes(DATA)
    (src / "manifest.json").write_text(json.dumps(manifest()))
    assert validate_package(src) == install_package(src)
    with pytest.raises(ValueError, match="already installed"):
        install_package(archive())
    assert discover() == ({"birds": manifest()}, [])
    remove_package("birds")
    assert (src / "model.py").read_bytes() == DATA


@pytest.mark.parametrize("member", ["../other", "/tmp/bad", r"..\bad", "C:/bad", "a/../b", "bad:stream",
                                    "x/CON.txt", "a//b", "MODEL.py", "unexpected.py"])
def test_reject_unsafe_or_extra_members(member):
    with pytest.raises(ValueError):
        install_package(archive(extra=member))
    assert not list(package_dir().iterdir())


@pytest.mark.parametrize("patch", [
    {"id": DEFAULT_BUNDLE}, {"id": "install"}, {"id": "../evil"}, {"id": "NUL"}, {"api_version": 2},
    {"manifest_version": True}, {"version": ""}, {"name": "\x1b[0m"}, {"artifacts": {}},
    {"audio": {"channels": 0, "sample_rate": 16000}}, {"labels": ["same", "same"]},
    {"preprocessing": {}}, {"outputs": {}}, {"capabilities": ["unknown"]}, {"model": "missing"},
    {"windowing": {"window_frames": 1, "hop_frames": 2, "tail": "drop"}},
])
def test_reject_bad_metadata(patch):
    with pytest.raises(ValueError):
        install_package(archive({**manifest(), **patch}))
    assert not list(package_dir().iterdir())


def test_links_corruption_and_size_limits(monkeypatch):
    link = ZipInfo("link")
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    with pytest.raises(ValueError, match="member"):
        install_package(archive(extra=link))
    with pytest.raises(ValueError, match="SHA-256"):
        install_package(archive(data=b"broken"))
    path = archive()
    monkeypatch.setattr(packages, "MAX_ENTRIES", 1)
    with pytest.raises(ValueError, match="limit"):
        install_package(path)
    monkeypatch.setattr(packages, "MAX_BYTES", 1)
    with pytest.raises(ValueError):
        install_package(path)
    assert not list(package_dir().iterdir())


def test_damage_does_not_hide_other_packages():
    install_package(archive())
    other = package_dir() / "other.zip"
    other.write_bytes(b"broken")
    good, warnings = discover()
    assert list(good) == ["birds"] and "other.zip" in warnings[0]
    for name in ("other", "../birds", DEFAULT_BUNDLE):
        with pytest.raises(ValueError):
            remove_package(name)
    assert other.exists()


def test_ui_install_restart_inspect_remove():
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    src = archive()

    async def exercise():
        app = RsedApp(store="demo")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("2", "f7")
            app.screen.query_one("Input").value = str(src)
            await pilot.press("enter")
            for _ in range(50):
                await pilot.pause()
                if not app.busy:
                    break
            assert app.highlighted_model() == "birds"
            assert "Inspection only" in str(app.query_one("#models").get_row("birds"))
        app = RsedApp(store="demo")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("2", "g", *(["down"] * len(bundle_names())))
            assert app.highlighted_model() == "birds"
            await pilot.press("enter")
            assert app.model == DEFAULT_BUNDLE
            assert "Chưa hỗ trợ" in app.screen.body.plain
            assert "birds" in app.packages
            await pilot.press("escape", "f8", "escape")
            assert discover()[0]
            await pilot.press("f8")
            assert await pilot.click("#remove-package")
            assert not discover()[0]
            assert app.model == DEFAULT_BUNDLE
    asyncio.run(exercise())


def test_detector_browser_selects_one_zip_and_remembers_folder(tmp_path):
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp
    from rsed.tui.browser import DetectorPicker

    folder = Path("Models")
    folder.mkdir()
    (folder / "audio.wav").touch()
    (folder / "first.zip").write_bytes(b"not selected")
    archive().rename(folder / "second.ZIP")

    async def exercise():
        app = RsedApp(store="demo", state_dir=tmp_path / ".prefs")
        async with app.run_test(size=(80, 24)) as pilot:
            await pilot.press("2")
            assert await pilot.click("#install-detector")
            picker = app.screen
            assert isinstance(picker, DetectorPicker)
            await pilot.press("down", "enter")
            assert [p.name for p in picker.entries[1:]] == ["first.zip", "second.ZIP"]
            assert picker.query_one("#add-folder").disabled
            await pilot.press("space", "down", "space")
            assert list(picker.selected) == [folder.absolute() / "second.ZIP"]
            await pilot.press("ctrl+enter")
            for _ in range(50):
                await pilot.pause()
                if not app.busy:
                    break
            assert "birds" in app.packages
            assert not app.state.prefs.folders
            await pilot.press("f7")
            assert app.screen.folder == folder.absolute()
            await pilot.press("backspace", "escape")
            assert app.page == 2
    asyncio.run(exercise())


def test_detector_browser_installs_folder_by_mouse():
    pytest.importorskip("textual")
    from rsed.tui.app import RsedApp

    folder = Path("Thư mục")
    folder.mkdir()
    (folder / "model.py").write_bytes(DATA)
    (folder / "manifest.json").write_text(json.dumps(manifest()))

    async def exercise():
        app = RsedApp(store="demo")
        async with app.run_test(size=(64, 24)) as pilot:
            await pilot.press("2", "g", "f7")
            assert await pilot.click("#files", offset=(3, 1))
            assert app.screen.folder == folder.absolute()
            assert await pilot.click("#add-folder")
            for _ in range(50):
                await pilot.pause()
                if not app.busy:
                    break
            assert "birds" in app.packages
    asyncio.run(exercise())
