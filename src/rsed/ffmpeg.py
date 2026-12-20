"""Find FFmpeg, or install a private copy of it in the RSED folder.

RSED runs FFmpeg as a separate program for microphones, sound playback, video and some audio files. Detection works
without it. The copy comes from https://github.com/BtbN/FFmpeg-Builds, which keeps the last build of each month for two
years. RELEASE must move to a newer month before 2028-11. The builds contain libx264, so their licence is the GPL.
"""
from __future__ import annotations

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

from .workspace import home

PROGRAMS = ("ffmpeg", "ffprobe", "ffplay")
SUFFIX = ".exe" if sys.platform == "win32" else ""
VERSION = "8.1.3"
RELEASE = "https://github.com/BtbN/FFmpeg-Builds/releases/download/autobuild-2026-11-30-12-45/"
MISSING = "FFmpeg not found. Install it in the app with F2, add it to PATH or set RSED_FFMPEG."


@dataclass(frozen=True)
class Build:
    file: str
    size: int
    sha256: str


BUILDS = {
    ("linux", "x64"): Build("ffmpeg-n8.1.3-1018-g945159fc5b-linux64-gpl-8.1.tar.xz", 62407624,
                            "3bd3f0fbc19de29dc1ab395ca8539cd4f202d6a95be6a7ff7a8e2ddb966f92da"),
    ("linux", "arm64"): Build("ffmpeg-n8.1.3-1018-g945159fc5b-linuxarm64-gpl-8.1.tar.xz", 52312220,
                              "ecc3b94e08441bbb1d1ed4e1d27c6000d8f8e7069a74661db639b8228fce6fdd"),
    ("win32", "x64"): Build("ffmpeg-n8.1.3-1018-g945159fc5b-win64-gpl-shared-8.1.zip", 90965317,
                            "c857d67074b27ebbe31f22aaffea840dbf471d199c141b7fa89f1f18c28c4022"),
    ("win32", "arm64"): Build("ffmpeg-n8.1.3-1018-g945159fc5b-winarm64-gpl-shared-8.1.zip", 63786408,
                              "7505a91e3e3c5a044e229c6ac44e059bb575e547c7f72a88a18b751e60e18745"),
}


def build() -> Build | None:
    """The download for this computer. There is none for macOS."""
    machine = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine().lower())
    return BUILDS.get((sys.platform, machine))


def folder() -> Path:
    return home() / "tools" / "ffmpeg"


def installed() -> bool:
    return all((folder() / (name + SUFFIX)).is_file() for name in PROGRAMS)


def installed_path(name: str) -> str | None:
    return str(folder() / (name + SUFFIX)) if installed() else None


def find(name: str) -> str | None:
    """The copy that RSED installed, else PATH, else the Windows program under WSL."""
    if found := installed_path(name):
        return found
    return shutil.which(name) or (shutil.which(name + ".exe") if os.environ.get("WSL_DISTRO_NAME") else None)


def complete() -> bool:
    return all(map(find, PROGRAMS))


@contextmanager
def members(archive: Path):
    """Yield (path, size, open) of every regular file. Links are left out."""
    if archive.suffix == ".zip":
        with ZipFile(archive) as z:
            yield [(i.filename, i.file_size, lambda i=i: z.open(i)) for i in z.infolist() if not i.is_dir()]
    else:
        with tarfile.open(archive) as t:
            yield [(i.name, i.size, lambda i=i: t.extractfile(i)) for i in t.getmembers() if i.isfile()]


def unpack(archive: Path, target: Path, progress) -> None:
    """Copy only the programs, their DLLs and the licence. Names inside the archive never choose a folder."""
    wanted = {name + SUFFIX for name in PROGRAMS}
    with members(archive) as files:
        chosen = []
        for path, size, source in files:
            parts = PurePosixPath(path).parts
            if (len(parts) == 3 and parts[1] == "bin" and (parts[2] in wanted or parts[2].endswith(".dll"))
                    or len(parts) == 2 and parts[1] == "LICENSE.txt"):
                chosen.append((parts[-1], size, source))
        if not wanted <= {name for name, _, _ in chosen}:
            raise ValueError("The FFmpeg download is incomplete. Nothing was installed.")
        total, done = sum(size for _, size, _ in chosen), 0
        for name, _, source in chosen:
            with source() as src, (target / name).open("xb") as out:
                while block := src.read(1 << 20):
                    out.write(block)
                    done += len(block)
                    progress(done, total)
            (target / name).chmod(0o755)


def install(progress=lambda done, total: None) -> Path:
    """Download, check, unpack and start FFmpeg before it becomes visible to RSED. `progress` may raise to stop."""
    choice = build()
    if choice is None:
        raise ValueError("RSED has no FFmpeg download for this system. Install FFmpeg yourself and add it to PATH.")
    tools = folder().parent
    tools.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".ffmpeg-", dir=tools) as tmp:
        archive, staging = Path(tmp) / choice.file, Path(tmp) / "ffmpeg"
        digest, done = hashlib.sha256(), 0
        try:
            with urlopen(RELEASE + choice.file, timeout=30) as response, archive.open("xb") as out:
                while done <= choice.size and (block := response.read(1 << 18)):
                    out.write(block)
                    digest.update(block)
                    done += len(block)
                    progress(min(done, choice.size), choice.size)
        except (URLError, TimeoutError) as exc:
            raise OSError("Cannot download FFmpeg. Check the internet connection.") from exc
        if digest.hexdigest() != choice.sha256:
            raise ValueError("The FFmpeg download does not match its SHA-256. Nothing was installed.")
        staging.mkdir()
        unpack(archive, staging, progress)
        for name in PROGRAMS:
            try:
                subprocess.run([staging / (name + SUFFIX), "-version"], capture_output=True, timeout=60, check=True)
            except (OSError, subprocess.SubprocessError) as exc:
                raise RuntimeError("FFmpeg does not start on this system. Nothing was installed.") from exc
        remove()
        staging.rename(folder())
    return folder()


def remove() -> None:
    """Remove the copy of RSED. An FFmpeg from another source stays."""
    if folder().exists():
        with TemporaryDirectory(prefix=".ffmpeg-", dir=folder().parent) as tmp:
            # Windows refuses the rename while a program runs, so the folder is never left half empty.
            folder().rename(Path(tmp) / "old")
