"""Video for the real-life review app, and short clips cut from long videos (user request 2026-12-01).

cut:    research/real_vids.txt lines "url - (8:44 - 8:52) (15:34 - 15:43) - <file>.mp4" mean: run the model on these
        clips of data/real_life/<file>.mp4 only. Each clip becomes its own recording (the model's history starts at
        the clip start, as in a fresh deployment): data/real_life/clips/yt_<id>__08m44s-08m52s.wav (the original
        audio track) and a .json sidecar with the source video, start and end.
attach: gives a prepared recording a silent H.264 video.mp4 on the timeline of the audio the model heard (the app's
        sound still comes from the part MP3s). Video source: the clip sidecar, else data/real_life/<same name>.mp4,
        else any other unused .mp4 there. The alignment is checked, not assumed: the video's audio track is
        cross-correlated with the recording (8 kHz) and accepted at a normalised correlation >= MIN_CORR; the
        measured offset is used to cut the video.

ffmpeg: $RSED_FFMPEG, else ffmpeg on PATH, else the Windows build at C:\\ffmpeg\\bin (WSL interop; paths are passed as
Windows paths).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from .store import RecordingStore, listed_videos, write_json

DATA = Path("data/real_life")
CLIPS = DATA / "clips"
CORR_SR = 8000
MIN_CORR = 0.6
VIDEO_SIDE = 480  # shorter side of the app video, in pixels


class FFmpeg:
    def __init__(self, exe: str | None = None):
        self.exe = exe or os.environ.get("RSED_FFMPEG") or shutil.which("ffmpeg") or "/mnt/c/ffmpeg/bin/ffmpeg.exe"
        self.probe_exe = re.sub(r"ffmpeg(\.exe)?$", lambda m: "ffprobe" + (m[1] or ""), self.exe)

    def host(self, p: Path) -> str:
        """A path as the ffmpeg build sees it (Windows path for the Windows build)."""
        if self.exe.endswith(".exe"):
            return subprocess.check_output(["wslpath", "-w", str(p)], text=True).strip()
        return str(p)

    def __call__(self, *args: str) -> None:
        subprocess.run([self.exe, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

    def probe(self, p: Path) -> dict:
        out = subprocess.check_output([self.probe_exe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                       "stream=width,height:format=duration", "-of", "json", self.host(p)], text=True)
        d = json.loads(out)
        return {"width": d["streams"][0]["width"], "height": d["streams"][0]["height"],
                "duration": float(d["format"]["duration"])}

    def audio(self, p: Path, start: float = 0.0, dur: float | None = None) -> np.ndarray:
        args = [self.exe, "-hide_banner", "-loglevel", "error", "-ss", f"{start:.3f}", "-i", self.host(p)]
        args += ["-t", f"{dur:.3f}"] if dur else []
        raw = subprocess.run(args + ["-vn", "-ac", "1", "-ar", str(CORR_SR), "-f", "s16le", "-"], check=True,
                             capture_output=True).stdout
        return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def fmt(s: float) -> str:
    return f"{int(s // 60)}:{int(s % 60):02d}"


def tag(s: int) -> str:
    return f"{s // 60:02d}m{s % 60:02d}s"


def cut(ff: FFmpeg) -> list[Path]:
    """Cuts every listed clip that does not exist yet; returns the clip audio files."""
    CLIPS.mkdir(parents=True, exist_ok=True)
    out = []
    for v in listed_videos():
        if not v["ranges"]:
            continue
        src = DATA / v["name"]
        if not src.exists() and (DATA / f"{v['name']}.mp4").exists():  # name given without its extension
            src = DATA / f"{v['name']}.mp4"
        if not src.exists():
            print(f"missing {src}; skipped", flush=True)
            continue
        for a, b in v["ranges"]:
            if b <= a:
                raise ValueError(f"{v['name']}: clip {a}-{b} s ends before it starts")
            stem = f"yt_{v['id']}__{tag(a)}-{tag(b)}"
            wav = CLIPS / f"{stem}.wav"
            if not wav.exists():
                ff("-ss", str(a), "-i", ff.host(src), "-t", str(b - a), "-vn", "-c:a", "pcm_s16le", ff.host(wav))
            sep = "&" if "?" in v["url"] else "?"
            write_json(CLIPS / f"{stem}.json", {"video": str(src), "start": a, "end": b, "youtube_id": v["id"],
                                                "youtube": f"{v['url']}{sep}t={a}s", "title": f"{v['id']} · {fmt(a)}–{fmt(b)}"})
            out.append(wav)
            print(f"{wav}  ({fmt(a)}-{fmt(b)} of {v['name'][:40]})", flush=True)
    return out


def align(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Offset (s) of recording x inside video audio y, and the normalised correlation at that offset."""
    n = 1 << int(np.ceil(np.log2(len(x) + len(y))))
    c = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(x, n)), n)
    lags = np.r_[np.arange(0, len(y)), np.arange(-len(x) + 1, 0)]
    vals = np.r_[c[:len(y)], c[n - len(x) + 1:]]
    i = int(np.argmax(vals))
    lag = int(lags[i])
    a, b = max(0, lag), min(len(y), lag + len(x))
    xs = x[a - lag:b - lag]
    den = float(np.linalg.norm(xs) * np.linalg.norm(y[a:b])) or 1e-12
    return lag / CORR_SR, float(vals[i] / den)


class VideoAttacher:
    def __init__(self, store: RecordingStore, ff: FFmpeg, min_corr: float = MIN_CORR):
        self.store, self.ff, self.min_corr = store, ff, min_corr
        self.used = {str(Path(self.store.meta(s)["video"]["source"])) for s in store.slugs()
                     if self.store.meta(s).get("video")}

    def recording_audio(self, slug: str) -> np.ndarray:
        pcm = self.store.pcm(slug).astype(np.float32) / 32768.0
        n = len(pcm) // 4 * 4
        return pcm[:n].reshape(-1, 4).mean(1)  # 32 kHz -> 8 kHz (box filter; enough for locating the offset)

    def candidates(self, meta: dict) -> list[tuple[Path, float, float | None]]:
        """(video, start in the video, duration) to try, best guess first."""
        src = Path(meta["source_file"])
        side = src.with_suffix(".json")
        if side.exists():
            s = json.loads(side.read_text())
            return [(Path(s["video"]), float(s["start"]), float(s["end"] - s["start"]))]
        same = [p for p in DATA.glob("*.mp4") if p.stem == src.stem or p.stem.startswith(src.stem + ".")]
        others = sorted(p for p in DATA.glob("*.mp4") if p not in same and str(p) not in self.used and "__" not in p.stem)
        return [(p, 0.0, None) for p in same + others]

    def has_direct_source(self, slug: str) -> bool:
        meta = self.store.meta(slug)
        c = self.candidates(meta)
        return bool(c) and (c[0][1] > 0 or c[0][0].stem.startswith(Path(meta["source_file"]).stem))

    @staticmethod
    def fill_youtube(meta: dict, video: Path) -> bool:
        """The YouTube link of a recording whose video is listed in research/real_vids.txt."""
        if meta.get("youtube"):
            return False
        meta["youtube"] = next((v["url"] for v in listed_videos() if v["name"] in (video.name, video.stem)
                                or (v["id"] and v["id"] == video.stem)), None)
        return bool(meta["youtube"])

    def attach(self, slug: str, redo: bool = False) -> bool:
        d = self.store.path(slug)
        meta = self.store.meta(slug)
        if meta.get("video") and (d / "video.mp4").exists() and not redo:
            if self.fill_youtube(meta, Path(meta["video"]["source"])):
                write_json(d / "meta.json", meta)
            return True
        x = self.recording_audio(slug)
        dur = meta["duration"]
        for p, start, length in self.candidates(meta):
            info = self.ff.probe(p)
            if length is None and abs(info["duration"] - dur) > max(5.0, 0.2 * dur):
                continue  # an unrelated video: skip without decoding it
            off, corr = align(x, self.ff.audio(p, start, length))
            if corr < self.min_corr:
                continue
            v0 = start + off
            if v0 < -0.05 or v0 + dur > info["duration"] + 0.5:
                print(f"{slug[:50]}: {p.name[:40]} matches (r={corr:.2f}) but does not cover the recording", flush=True)
                continue
            scale = f"scale=-2:{VIDEO_SIDE}" if info["width"] >= info["height"] else f"scale={VIDEO_SIDE}:-2"
            self.ff("-ss", f"{max(0.0, v0):.3f}", "-i", self.ff.host(p), "-t", f"{dur:.3f}", "-an", "-vf", scale,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags",
                    "+faststart", self.ff.host(d / "video.mp4"))
            meta["video"] = {"file": "video.mp4", "source": str(p), "start_in_source_s": round(v0, 3),
                             "alignment_correlation": round(corr, 3)}
            side = Path(meta["source_file"]).with_suffix(".json")
            if side.exists():
                s = json.loads(side.read_text())
                meta.update(title=s["title"], youtube=s["youtube"],
                            clip={"video": s["video"], "start": s["start"], "end": s["end"]})
            else:
                self.fill_youtube(meta, p)
            write_json(d / "meta.json", meta)
            self.used.add(str(p))
            print(f"{slug[:50]}: {p.name[:45]} at {v0:+.2f} s (r={corr:.2f})", flush=True)
            return True
        print(f"{slug[:50]}: no matching video; spectrogram only", flush=True)
        return False

    def attach_all(self, slugs: list[str], redo: bool = False) -> None:
        # recordings with a same-name video or a clip first, so the unnamed videos are left for the others
        for s in sorted(slugs, key=lambda s: not self.has_direct_source(s)):
            self.attach(s, redo)
