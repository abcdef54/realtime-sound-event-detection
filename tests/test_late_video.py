"""A video that the user adds after the recording, under the same name."""
import json
import shutil
from pathlib import Path
from time import monotonic, sleep

import numpy as np
import pytest
import soundfile as sf

from rsed.reallife import video
from rsed.recordings import SR, RecordingStore
from rsed.review.server import Reply, RecordingsAPI


class FakeFFmpeg:
    """Videos are WAV files under a video name. Their sound starts three seconds before the recording."""
    calls = []

    def host(self, path):
        return str(path)

    def probe(self, path):
        return {"width": 640, "height": 360, "duration": sf.info(path).duration}

    def audio(self, path, start=0.0, dur=None):
        return sf.read(path, dtype="float32")[0].reshape(-1, 4).mean(1)

    def __call__(self, *args):
        self.calls.append(args)
        Path(args[-1]).write_bytes(b"mp4")


@pytest.fixture
def sound(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "FFmpeg", FakeFFmpeg)
    FakeFFmpeg.calls = []
    rng = np.random.default_rng(1)
    envelope = np.repeat(rng.uniform(.05, .6, 60), SR // 4)
    return np.repeat(rng.standard_normal(15 * SR // 8), 8) * envelope * .3  # 15 s


def write(path, samples):
    sf.write(path, samples, SR, format="WAV", subtype="PCM_16")
    return path


def wait(api, slug):
    end = monotonic() + 20
    while (answer := api.get(f"video/{slug}"))["state"] == "working":
        assert monotonic() < end
        sleep(.02)
    return answer


def test_page_finds_aligns_and_shows_a_video_added_later(tmp_path, sound):
    store = RecordingStore("demo", tmp_path / "recordings", tmp_path / "labels")
    folder = tmp_path / "my files"
    folder.mkdir()
    slug = store.prepare(write(folder / "Kitchen.wav", sound[3 * SR:13 * SR]), parts=1)
    api = RecordingsAPI(store)
    assert api.get(f"video/{slug}") == {"state": "none"}
    write(folder / "other.mp4", sound)  # The page never takes a video with another name.
    assert api.get(f"video/{slug}") == {"state": "none"}

    late = write(folder / "kitchen.MP4", np.random.default_rng(2).standard_normal(15 * SR) * .1)
    assert wait(api, slug) == {"state": "failed", "code": "different", "name": late.name}
    assert api.get(f"video/{slug}")["state"] == "failed" and not FakeFFmpeg.calls

    write(late, sound[4 * SR:])
    sleep(.01)
    write(late, sound[4 * SR:14 * SR])
    assert wait(api, slug)["code"] == "partial"

    write(late, sound)  # A new file under the same name is tried again.
    answer = wait(api, slug)
    assert answer["state"] == "ready"
    assert answer["video"]["start_in_source_s"] == pytest.approx(3, abs=.01)
    assert store.meta(slug)["video"] == answer["video"]
    assert sorted(p.name for p in store.path(slug).glob("*.mp4")) == ["video.mp4"]
    with pytest.raises(Reply):
        api.get("video/missing")


def test_missing_ffmpeg_is_reported(tmp_path, sound, monkeypatch):
    def missing():
        raise FileNotFoundError

    monkeypatch.setattr(video, "FFmpeg", missing)
    store = RecordingStore("demo", tmp_path / "recordings", tmp_path / "labels")
    slug = store.prepare(write(tmp_path / "a.wav", sound[:SR * 5]), parts=1)
    write(tmp_path / "a.mkv", sound)
    assert wait(RecordingsAPI(store), slug) == {"state": "failed", "code": "ffmpeg", "name": "a.mkv"}


def test_command_uses_the_folder_of_the_audio_or_another_one(tmp_path, sound, monkeypatch, capsys):
    from rsed.cli.base import main
    monkeypatch.chdir(tmp_path)
    store = RecordingStore.named("demo")
    audio, videos = tmp_path / "audio", tmp_path / "videos"
    audio.mkdir(), videos.mkdir()
    slug = store.prepare(write(audio / "a.wav", sound[3 * SR:13 * SR]), parts=1)
    # A label file with the name of the audio is not a description of a video.
    (audio / "a.json").write_text(json.dumps({"events": [{"hazard": "alarm", "start": 1, "end": 2}]}))
    main(["real-life", "video", slug, "--store", "demo"])
    assert "no matching video" in capsys.readouterr().out
    write(videos / "holiday.mp4", sound[2 * SR:14 * SR])
    main(["real-life", "video", slug, "--store", "demo", "--folder", str(videos)])
    assert "holiday.mp4 at +1.00 s" in capsys.readouterr().out


def test_long_audio_is_aligned_in_pieces(monkeypatch):
    rate = video.CORR_SR
    monkeypatch.setattr(video, "WHOLE", 20 * rate)
    monkeypatch.setattr(video, "PIECE", 5 * rate)
    y = np.random.default_rng(3).standard_normal(60 * rate).astype(np.float32)
    x = y[17 * rate:47 * rate].copy()
    x[:20 * rate] *= .01
    offset, corr = video.locate(x, y)
    assert offset == pytest.approx(17, abs=1e-3) and corr > .99


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_page_scripts_parse():
    import subprocess
    root = Path(video.__file__).parents[1] / "review" / "real_life"
    for name in ("video.js", "app.js", "events.js"):
        subprocess.run(["node", "--check", root / name], check=True)
        page = "events.html" if name == "events.js" else "index.html"
        assert name in (root / page).read_text(encoding="utf-8")
