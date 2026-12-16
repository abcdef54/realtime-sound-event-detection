"""Check the resolved dependency graph, including indirect GPU dependencies."""
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


def packages(profile):
    if not shutil.which("uv"):
        pytest.skip("requires uv")
    output = subprocess.check_output(
        ["uv", "export", "--no-cache", "--offline", "--frozen", "--no-hashes", "--no-emit-project",
         "--no-header", "--extra", profile], cwd=ROOT, text=True)
    return {line.split("==")[0] for line in output.splitlines() if "==" in line and not line.startswith(" ")}


@pytest.mark.parametrize("profile", ["lite", "desktop", "research", "dev", "export", "full", "cuda"])
def test_locked_profiles(profile):
    deps = packages(profile)
    assert "ai-edge-litert" in deps
    assert ("tensorflow" in deps) == (profile in {"export", "full"})
    assert ("textual" in deps) == (profile in {"desktop", "full"})
    assert any(name.startswith(("nvidia-", "cuda-", "triton")) for name in deps) == (profile == "cuda")
    if profile in {"lite", "desktop"}:
        assert deps.isdisjoint({"scikit-learn", "pyloudnorm", "pytest", "torch", "tflite-micro"})
    else:
        assert {"pyloudnorm", "torch", "tflite-micro", "scikit-learn"} <= deps
