"""The alert log of the board (rsed_c/firmware/main/alert_log.h) on a simulated flash that loses its power."""
import shutil
import subprocess
from pathlib import Path

import pytest

SOURCE = Path(__file__).parents[1] / "rsed_c" / "tests" / "alert_log.cc"


@pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")
def test_a_power_cut_loses_no_finished_alert(tmp_path):
    program = tmp_path / "alert_log"
    subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-missing-field-initializers",
                    str(SOURCE), "-o", str(program)], check=True)
    for seed in ("1", "2"):
        result = subprocess.run([str(program), "1000", seed], capture_output=True, text=True)
        assert result.returncode == 0, result.stdout
