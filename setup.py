"""Build the same portable PCM frontend used by the ESP32 firmware."""
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig

from setuptools import Extension, setup
from setuptools.command.build_ext import build_ext


class BuildFrontend(build_ext):
    def build_extension(self, ext):
        # CPython's standard Windows compiler is MSVC. MSYS2 UCRT64 also
        # links against the import library in official x64 Python installs.
        gcc = shutil.which("gcc") if sys.platform == "win32" else None
        if not gcc or subprocess.check_output([gcc, "-dumpmachine"], text=True).strip() != "x86_64-w64-mingw32":
            return super().build_extension(ext)
        output = Path(self.get_ext_fullpath(ext.name))
        output.parent.mkdir(parents=True, exist_ok=True)
        lib = Path(sys.base_prefix) / "libs" / f"python{sys.version_info.major}{sys.version_info.minor}.lib"
        self.spawn([gcc, "-shared", "-O2", "-static-libgcc", "-ffp-contract=off",
                    "-I" + sysconfig.get_path("include"), *["-I" + d for d in ext.include_dirs],
                    *ext.sources, str(lib), "-o", str(output)])


setup(cmdclass={"build_ext": BuildFrontend}, ext_modules=[Extension(
    "rsed.runtime._mel",
    sources=["src/rsed/runtime/_melmodule.c", "rsed_c/core/rsed_mel.c"],
    include_dirs=["rsed_c/core"],
    depends=["rsed_c/core/rsed_mel.h", "rsed_c/core/rsed_mel_tables.h"],
    libraries=[] if sys.platform == "win32" else ["m"],
    extra_compile_args=["/fp:strict"] if sys.platform == "win32" else ["-ffp-contract=off"],
)])
