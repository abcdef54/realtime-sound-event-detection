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
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..recordings import SR, RecordingStore, write_json

DATA = Path("data/real_life")
CORR_SR = 8000
MIN_CORR = 0.6
VIDEO_SIDE = 480  # shorter side of the app video, in pixels


@dataclass(frozen=True)
class MediaTracks:
    has_video: bool
    audio_end: float | None = None


class FFmpeg:
    def __init__(self, exe: str | None = None):
        self.exe = exe or os.environ.get("RSED_FFMPEG") or shutil.which("ffmpeg")
        if not self.exe and os.environ.get("WSL_DISTRO_NAME"):
            self.exe = shutil.which("ffmpeg.exe")
        if not self.exe:
            raise FileNotFoundError("ffmpeg not found: put it on PATH or set RSED_FFMPEG")
        self.probe_exe = re.sub(r"ffmpeg(\.exe)?$", lambda m: "ffprobe" + (m[1] or ""), self.exe, flags=re.IGNORECASE)

    def host(self, p: Path) -> str:
        """A path as the ffmpeg build sees it (Windows path for the Windows build)."""
        if sys.platform == "linux" and self.exe.lower().endswith(".exe"):
            return subprocess.check_output(["wslpath", "-w", str(p.resolve())], text=True).strip()
        return str(p)

    def __call__(self, *args: str) -> None:
        subprocess.run([self.exe, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

    def tracks(self, path: Path) -> MediaTracks:
        """Check the actual streams. Embedded cover art is not a video track."""
        cmd = [self.probe_exe, "-v", "error", "-show_entries",
               "stream=codec_type,start_time,duration:stream_disposition=attached_pic:format=start_time",
               "-of", "json", self.host(path)]
        try:
            info = subprocess.run(cmd, capture_output=True, check=True)
        except FileNotFoundError as exc:
            raise FileNotFoundError("Install ffprobe alongside ffmpeg to import video.") from exc
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"Cannot read media streams from {path.name}.") from exc
        data = json.loads(info.stdout)
        streams = data.get("streams", [])
        audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if not audio:
            raise ValueError("This file has no audio track. Choose a recording with sound.")
        video = any(s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
                    for s in streams)
        # An incomplete last AAC frame may otherwise add a spurious final window.
        end = None
        if audio.get("duration") not in (None, "N/A"):
            origin = float(data.get("format", {}).get("start_time", 0))
            end = float(audio["duration"]) + float(audio.get("start_time", origin)) - origin
        return MediaTracks(video, end)

    def extract(self, path: Path, audio: Path, preview: Path | None, tracks: MediaTracks) -> None:
        """Decode the first audio track and optionally a muted, browser-ready preview.

        Both filters use the same input time origin, including a late first
        audio packet or video frame. Do not independently reset the two clocks.
        """
        args = [self.exe, "-nostdin", "-v", "error", "-i", self.host(path), "-map", "0:a:0",
                "-af", f"aresample={SR}:async=1:first_pts=0", "-ac", "1", "-c:a", "pcm_s16le"]
        if tracks.audio_end and tracks.audio_end > 0:
            args += ["-t", str(tracks.audio_end)]
        args.append(self.host(audio))
        if preview is not None:
            args += ["-map", "0:V:0", "-an", "-vf",
                     "fps=30:start_time=0,scale='min(960,iw)':'min(540,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p",
                     "-movflags", "+faststart", self.host(preview)]
        try:
            subprocess.run(args, capture_output=True, check=True)
        except subprocess.CalledProcessError as exc:
            detail = exc.stderr.decode(errors="replace").strip().splitlines()
            raise ValueError("Could not extract media. " + (detail[-1] if detail else "Check the file.")) from exc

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
            s = json.loads(side.read_text(encoding="utf-8"))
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
                s = json.loads(side.read_text(encoding="utf-8"))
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
