"""Build the same portable PCM frontend used by the ESP32 firmware."""
import sys

from setuptools import Extension, setup

setup(ext_modules=[Extension(
    "rsed.runtime._mel",
    sources=["src/rsed/runtime/_melmodule.c", "rsed_c/core/rsed_mel.c"],
    include_dirs=["rsed_c/core"],
    depends=["rsed_c/core/rsed_mel.h", "rsed_c/core/rsed_mel_tables.h"],
    libraries=[] if sys.platform == "win32" else ["m"],
    extra_compile_args=[] if sys.platform == "win32" else ["-ffp-contract=off"],
)])
