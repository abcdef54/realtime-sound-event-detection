"""Video for the real-life review app.

A prepared recording gets a silent H.264 video.mp4 on the timeline of the audio the model heard (the app's sound still
comes from the part MP3s). Video source: the clip's .json sidecar (a clip of a long video: source video, start, end),
else data/real_life/<same name>.mp4, else any other unused .mp4 there. The alignment is checked, not assumed: the
video's audio track is cross-correlated with the recording (8 kHz) and accepted at a normalised correlation >=
MIN_CORR; the measured offset is used to cut the video.

ffmpeg: $RSED_FFMPEG, else ffmpeg on PATH (a Windows build under WSL gets Windows paths).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

from ..recordings import RecordingStore, write_json

DATA = Path("data/real_life")
CORR_SR = 8000
MIN_CORR = 0.6
VIDEO_SIDE = 480  # shorter side of the app video, in pixels


class FFmpeg:
    def __init__(self, exe: str | None = None):
        self.exe = exe or os.environ.get("RSED_FFMPEG") or shutil.which("ffmpeg")
        if not self.exe:
            raise FileNotFoundError("ffmpeg not found: put it on PATH or set RSED_FFMPEG")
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

    def attach(self, slug: str, redo: bool = False) -> bool:
        d = self.store.path(slug)
        meta = self.store.meta(slug)
        if meta.get("video") and (d / "video.mp4").exists() and not redo:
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
