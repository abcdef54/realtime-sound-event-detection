"""The messages of the board for an MQTT server (rsed_c/firmware/main/mqtt_message.h)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from rsed.detector import Detector, bundle_path

RSED_C = Path(__file__).parents[1] / "rsed_c"


@pytest.mark.skipif(shutil.which("g++") is None, reason="needs g++")
def test_messages_are_json_with_the_names_of_the_detector(tmp_path):
    program = tmp_path / "mqtt_message"
    subprocess.run(["g++", "-std=c++17", "-O1", "-Wall", "-Wextra", "-Werror", "-Wno-missing-field-initializers",
                    "-I", str(RSED_C / "core"), str(RSED_C / "tests" / "mqtt_message.cc"), "-o", str(program)], check=True)
    topic, *lines = subprocess.run([str(program)], capture_output=True, text=True, check=True).stdout.splitlines()
    assert topic == "rsed/0a1b2c3d/alerts"
    first, second, longest, unknown, test = map(json.loads, lines)
    keys = Detector.load(bundle_path("strix_4.0")).keys
    assert first == dict(id="0a1b2c3d-0000001f-127", device="0a1b2c3d", time="2026-12-31T01:15:42Z", sounds=[keys[1]], silenced=[],
                         profile="hospital", detector="Strix 4.0", uptime_s=86412)
    assert second["time"] is None and second["sounds"] == keys[:2] and second["silenced"] == [keys[1]]
    assert longest["sounds"] == longest["silenced"] == keys and longest["time"].startswith("2106") and unknown["profile"] == ""
    assert test == dict(first, id="0a1b2c3d-0000001f-test3", sounds=[], uptime_s=60, test=True)
