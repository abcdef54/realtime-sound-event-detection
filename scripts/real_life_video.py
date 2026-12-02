"""Video for the real-life review app, and short clips cut from long videos (user request 2026-12-01).

    PYTHONPATH=src .venv-export/bin/python scripts/real_life_video.py cut            # 1. clips listed with times
    PYTHONPATH=src .venv-export/bin/python scripts/real_life_run.py prepare <clip.wav> --parts 1   # 2. as usual
    PYTHONPATH=src .venv-export/bin/python scripts/real_life_run.py pc <slug>
    PYTHONPATH=src .venv-export/bin/python scripts/real_life_video.py attach all     # 3. video for the app

cut:    reads research/real_vids.txt. A line "url - (8:44 - 8:52) (15:34 - 15:43) - <file>.mp4" means: run the model
        on these clips of data/real_life/<file>.mp4 only, not on the whole video. Each clip becomes its own
        recording (its own stream: the model's history starts at the clip start, as in a fresh deployment).
        Written: data/real_life/clips/yt_<id>__08m44s-08m52s.wav (the original audio track, uncompressed) and a
        .json sidecar with the source video, start and end.
attach: gives each prepared recording (results/real_life/<slug>/) a silent H.264 video, results/real_life/<slug>/
        video.mp4, on the same timeline as the audio the model heard. The sound in the app still comes from the
        part MP3s; the video only follows them. Video source:
        - a clip: the sidecar (same start and duration as its audio);
        - otherwise data/real_life/<same name>.mp4, or else any other .mp4 there not used by another recording.
        In both cases the alignment is checked, not assumed: the audio track of the video is cross-correlated with
        the recording (8 kHz). It is accepted at a normalised correlation >= MIN_CORR, and the measured offset is
        used to cut the video. Recordings with no matching video keep the spectrogram only.

ffmpeg: $RSED_FFMPEG, else ffmpeg on PATH, else the Windows build at C:\\ffmpeg\\bin (WSL interop; paths are passed
as Windows paths).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
DATA = ROOT / "data/real_life"
CLIPS = DATA / "clips"
OUT = ROOT / "results/real_life"
VIDS = ROOT / "research/real_vids.txt"
FFMPEG = os.environ.get("RSED_FFMPEG") or shutil.which("ffmpeg") or "/mnt/c/ffmpeg/bin/ffmpeg.exe"
FFPROBE = re.sub(r"ffmpeg(\.exe)?$", lambda m: "ffprobe" + (m[1] or ""), FFMPEG)
SR, CORR_SR = 32000, 8000
MIN_CORR = 0.6
VIDEO_SIDE = 480  # shorter side of the app video, in pixels


def host(p: Path) -> str:
    return subprocess.check_output(["wslpath", "-w", str(p)], text=True).strip() if FFMPEG.endswith(".exe") else str(p)


def ff(*args: str) -> None:
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def probe(p: Path) -> dict:
    out = subprocess.check_output([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height:format=duration", "-of", "json", host(p)], text=True)
    d = json.loads(out)
    return {"width": d["streams"][0]["width"], "height": d["streams"][0]["height"], "duration": float(d["format"]["duration"])}


def video_audio(p: Path, start: float = 0.0, dur: float | None = None) -> np.ndarray:
    args = [FFMPEG, "-hide_banner", "-loglevel", "error", "-ss", f"{start:.3f}", "-i", host(p)]
    args += ["-t", f"{dur:.3f}"] if dur else []
    raw = subprocess.run(args + ["-vn", "-ac", "1", "-ar", str(CORR_SR), "-f", "s16le", "-"], check=True,
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def fmt(s: float) -> str:
    return f"{int(s // 60)}:{int(s % 60):02d}"


def tag(s: int) -> str:
    return f"{s // 60:02d}m{s % 60:02d}s"


# ----------------------------------------------------------------------------------------------- cut
def listed() -> list[dict]:
    """research/real_vids.txt: 'url - name' (old) or 'url - (m:ss - m:ss) ... - file.mp4' (new)."""
    out = []
    for line in VIDS.read_text().splitlines():
        if not line.startswith("http"):
            continue
        fields = [f.strip() for f in re.split(r"\s+[-=](?=\s)", line)]  # "url - name", also "url = name"
        url, name = fields[0], fields[-1] if len(fields) > 1 else ""
        # "(m:ss - m:ss)", also with spaces inside the brackets or ":" between the two times
        ranges = [(int(a) * 60 + int(b), int(c) * 60 + int(d))
                  for a, b, c, d in re.findall(r"\(\s*(\d+):(\d+)\s*[-:]\s*(\d+):(\d+)\s*\)", line)]
        vid = re.search(r"(?:v=|shorts/)([A-Za-z0-9_-]{11})", url)
        out.append({"url": url, "id": vid[1] if vid else None, "name": name, "ranges": ranges})
    return out


def cut() -> None:
    CLIPS.mkdir(parents=True, exist_ok=True)
    for v in listed():
        if not v["ranges"]:
            continue
        src = DATA / v["name"]
        if not src.exists() and (DATA / f"{v['name']}.mp4").exists():  # name given without its extension
            src = DATA / f"{v['name']}.mp4"
        if not src.exists():
            print(f"missing {src.relative_to(ROOT)}; skipped", flush=True)
            continue
        for a, b in v["ranges"]:
            assert b > a, (v["name"], a, b)
            stem = f"yt_{v['id']}__{tag(a)}-{tag(b)}"
            wav = CLIPS / f"{stem}.wav"
            if not wav.exists():
                ff("-ss", str(a), "-i", host(src), "-t", str(b - a), "-vn", "-c:a", "pcm_s16le", host(wav))
            sep = "&" if "?" in v["url"] else "?"
            (CLIPS / f"{stem}.json").write_text(json.dumps({
                "video": str(src.relative_to(ROOT)), "start": a, "end": b, "youtube_id": v["id"],
                "youtube": f"{v['url']}{sep}t={a}s", "title": f"{v['id']} · {fmt(a)}–{fmt(b)}"}, indent=1) + "\n")
            print(f"{wav.relative_to(ROOT)}  ({fmt(a)}-{fmt(b)} of {v['name'][:40]})", flush=True)


# -------------------------------------------------------------------------------------------- attach
def recording_audio(slug: str) -> np.ndarray:
    pcm = np.load(OUT / slug / "pcm.npy").astype(np.float32) / 32768.0
    n = len(pcm) // 4 * 4
    return pcm[:n].reshape(-1, 4).mean(1)  # 32 kHz -> 8 kHz (box filter; enough for locating the offset)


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


def candidates(meta: dict, used: set[str]) -> list[tuple[Path, float, float | None]]:
    """(video, start in the video, duration) to try, best guess first."""
    src = ROOT / meta["source_file"]
    side = src.with_suffix(".json")
    if side.exists():
        s = json.loads(side.read_text())
        return [(ROOT / s["video"], float(s["start"]), float(s["end"] - s["start"]))]
    same = [p for p in DATA.glob("*.mp4") if p.stem == src.stem or p.stem.startswith(src.stem + ".")]
    others = sorted(p for p in DATA.glob("*.mp4") if p not in same and str(p) not in used and "__" not in p.stem)
    return [(p, 0.0, None) for p in same + others]


def fill_youtube(meta: dict, video: Path) -> bool:
    """The YouTube link of a recording whose video is listed in research/real_vids.txt (by file name or video id)."""
    if meta.get("youtube"):
        return False
    meta["youtube"] = next((v["url"] for v in listed() if v["name"] in (video.name, video.stem) or (v["id"] and v["id"] == video.stem)), None)
    return bool(meta["youtube"])


def attach(slug: str, used: set[str], redo: bool = False, min_corr: float = MIN_CORR) -> None:
    d = OUT / slug
    meta = json.loads((d / "meta.json").read_text())
    if meta.get("video") and (d / "video.mp4").exists() and not redo:
        if fill_youtube(meta, ROOT / meta["video"]["source"]):
            (d / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
        print(f"{slug[:50]}: has a video", flush=True)
        return
    x = recording_audio(slug)
    dur = meta["duration"]
    for p, start, length in candidates(meta, used):
        info = probe(p)
        if length is None and abs(info["duration"] - dur) > max(5.0, 0.2 * dur):
            continue  # an unrelated video: skip without decoding it
        y = video_audio(p, start, length)
        off, corr = align(x, y)
        if corr < min_corr:
            continue
        v0 = start + off
        if v0 < -0.05 or v0 + dur > info["duration"] + 0.5:
            print(f"{slug[:50]}: {p.name[:40]} matches (r={corr:.2f}) but does not cover the recording; skipped", flush=True)
            continue
        scale = f"scale=-2:{VIDEO_SIDE}" if info["width"] >= info["height"] else f"scale={VIDEO_SIDE}:-2"
        ff("-ss", f"{max(0.0, v0):.3f}", "-i", host(p), "-t", f"{dur:.3f}", "-an", "-vf", scale, "-c:v", "libx264",
           "-preset", "veryfast", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", host(d / "video.mp4"))
        meta["video"] = {"file": "video.mp4", "source": str(p.relative_to(ROOT)), "start_in_source_s": round(v0, 3),
                         "alignment_correlation": round(corr, 3)}
        side = (ROOT / meta["source_file"]).with_suffix(".json")
        if side.exists():
            s = json.loads(side.read_text())
            meta.update(title=s["title"], youtube=s["youtube"], clip={"video": s["video"], "start": s["start"], "end": s["end"]})
        else:
            fill_youtube(meta, p)
        (d / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
        used.add(str(p))
        print(f"{slug[:50]}: {p.name[:45]} at {v0:+.2f} s (r={corr:.2f})", flush=True)
        return
    print(f"{slug[:50]}: no matching video; spectrogram only", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["cut", "attach"])
    ap.add_argument("target", nargs="?", default="all", help="attach: a slug or 'all'")
    ap.add_argument("--redo", action="store_true", help="attach: make the video again")
    ap.add_argument("--min-corr", type=float, default=MIN_CORR,
                    help="attach: lowest accepted alignment correlation (lower it only for one slug after checking it)")
    a = ap.parse_args()
    if a.stage == "cut":
        cut()
        return
    slugs = [m.parent.name for m in sorted(OUT.glob("*/meta.json"))] if a.target == "all" else [a.target]
    used = {str(ROOT / json.loads((OUT / s / "meta.json").read_text())["video"]["source"])
            for s in (m.parent.name for m in OUT.glob("*/meta.json"))
            if json.loads((OUT / s / "meta.json").read_text()).get("video")}
    # recordings with a same-name video or a clip first, so that the unnamed videos are left for the others
    def direct(s: str) -> bool:
        c = candidates(json.loads((OUT / s / "meta.json").read_text()), set())
        return bool(c) and (c[0][1] > 0 or c[0][0].stem.startswith(Path(json.loads((OUT / s / "meta.json").read_text())["source_file"]).stem))
    slugs.sort(key=lambda s: not direct(s))
    for s in slugs:
        attach(s, used, a.redo, a.min_corr)


if __name__ == "__main__":
    main()
