import hashlib
import json
from pathlib import Path
import sys
import venv
from zipfile import ZipFile

import numpy as np
import pytest

from rsed.adapters.external import load_external, unavailable
from rsed.adapters.plugin import set_trust
from rsed.cli import main
from rsed.packages import install_package, package_dir, remove_package, validate_package
from rsed.sdk import (AudioFormat, Capability, Detection, DetectorInfo, Prediction,
                      WindowScores, check_detector)


class Tiny:
    info = DetectorInfo("tiny", "1", "test", ("pulse", "tone"), AudioFormat(8000))

    def predict(self, audio, *, cancel=None):
        if audio.format != self.info.audio:
            raise ValueError("wrong format")
        return Prediction((Detection("pulse", 0, audio.duration_s),))

    def close(self):
        pass


def test_contract():
    tiny = Tiny()
    report = check_detector(tiny, labels=["pulse", "tone"])
    assert report["latency_ms"] > 0 and report["peak_rss_bytes"] > 0
    assert report["real_time_factor"] == pytest.approx(report["latency_ms"]/1000/report["duration_s"])
    with pytest.raises(ValueError, match="order"):
        check_detector(tiny, labels=["tone", "pulse"])
    with pytest.raises(ValueError, match="finite"):
        WindowScores(0, 1, (float("nan"),))
    with pytest.raises(ValueError, match="finite"):
        Detection("pulse", 0, float("inf"))
    tiny.predict = lambda *args, **kw: Prediction()
    with pytest.raises(ValueError, match="wrong audio"):
        check_detector(tiny)


def test_stream_reset_detects_stale_state():
    class Bad(Tiny):
        info = DetectorInfo("bad", "1", "a", ("pulse",), AudioFormat(8000),
                            capabilities=frozenset({Capability.STREAMING}))
        frames = 0

        def open_stream(self):
            return self

        def push(self, audio):
            self.frames += len(audio.samples)
            return Prediction()

        def reset(self):
            pass

        def finish(self):
            return Prediction((Detection("pulse", 0, self.frames/8000),))

    with pytest.raises(ValueError, match="exceeds processed audio"):
        check_detector(Bad())


@pytest.fixture
def plugin(tmp_path, monkeypatch):
    monkeypatch.setenv("RSED_DETECTOR_DIR", str(tmp_path / "store"))
    path = tmp_path / "plugin.zip"
    marker = tmp_path / "executed"
    data = f"""
from pathlib import Path
Path({str(marker)!r}).touch()
from rsed.sdk import Prediction
class build:
    def __init__(self, info):
        self.info = info
    def predict(self, audio, *, cancel=None):
        if audio.format != self.info.audio:
            raise ValueError()
        return Prediction()
    def close(self):
        pass
""".encode()
    doc = dict(id="tiny", version="1", manifest_version=1, api_version=1, name="Tiny",
               model="main.py", runtime="python", artifacts={"main.py": hashlib.sha256(data).hexdigest()},
               audio=dict(sample_rate=8000, channels=1), labels=["pulse"], capabilities=[],
               preprocessing=dict(type="none"), outputs=dict(type="events", score_kind="raw"))
    with ZipFile(path, "w") as archive:
        archive.writestr("main.py", data)
        archive.writestr("manifest.json", json.dumps(doc))
    assert validate_package(path) == install_package(path) == doc
    return doc, marker


def test_trust_is_explicit_and_scoped(plugin, tmp_path):
    doc, marker = plugin
    main(["detectors", "tiny"])
    with pytest.raises(ValueError, match="trust-python"):
        load_external("tiny")
    with pytest.raises(ValueError, match="dedicated"):
        set_trust("tiny", sys.executable)
    root = tmp_path / "isolated"
    venv.EnvBuilder().create(root)
    python = root / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    main(["detectors", "tiny", "--trust-python", str(python)])
    assert not unavailable(doc)
    assert unavailable(dict(doc, version="2"))
    assert not marker.exists()
    with pytest.raises(ValueError, match="numpy"):
        load_external("tiny")
    assert not marker.exists()
    main(["detectors", "tiny", "--revoke"])
    assert unavailable(doc)
    set_trust("tiny", python)
    remove_package("tiny")
    assert not (package_dir() / "tiny.trust.json").exists()
