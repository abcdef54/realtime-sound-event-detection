# Python adapters

[Documentation](../README.md) › Part 7. Development › Page 3 of 10 · [Tiếng Việt](../../vi/7-development/3-python-adapters.md)

A Python adapter lets the RSED command line and dashboard run your own preprocessing and event detection code. This example builds a package that reports the first loud sample in a recording.

For a model that accepts audio samples directly, see [ONNX and TFLite packages](../6-reference/6-detector-packages.md#run-a-waveform-detector). To inspect existing predictions, [import a result file](../6-reference/5-result-files.md).

Install [Desktop](../1-get-started/2-installation.md) first. Use the Desktop environment for `rsed` and a separate Python environment for the adapter.

## Build a detector

Create a new folder named `pulse_demo`. Save this as `pulse_demo/adapter.py`. The input is 8 kHz mono audio. A sample triggers an event when its absolute value exceeds 20,000.

```python
import numpy as np
from rsed.sdk import Detection, Prediction, check_cancelled

class Pulse:
    def __init__(self, info):
        self.info = info

    def predict(self, audio, *, cancel=None):
        if audio.format != self.info.audio:
            raise ValueError("Wrong input format")
        check_cancelled(cancel)
        loud = np.flatnonzero(np.abs(audio.samples[:, 0].astype(float)) > 20000)
        if not len(loud):
            return Prediction()
        i, rate = int(loud[0]), audio.sample_rate
        return Prediction((Detection("pulse", i / rate, (i + 1) / rate),))

    def close(self):
        pass

def build(info):
    return Pulse(info)
```

Save the following as `pack.py` **beside** the folder and run `python pack.py` from that directory. Include model weights as additional artifacts when needed and resolve their paths relative to `__file__`. Keep your virtual environment and generated files outside the package.

```python
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

folder = Path("pulse_demo")
payload = (folder / "adapter.py").read_bytes()
manifest = dict(
    manifest_version=1, api_version=1, id="pulse_demo", version="1.0",
    name="First pulse", runtime="python", model="adapter.py",
    artifacts={"adapter.py": sha256(payload).hexdigest()},
    audio={"sample_rate": 8000, "channels": 1}, labels=["pulse"],
    preprocessing={"type": "none"}, outputs={"type": "events", "score_kind": "raw"},
    capabilities=[],
)
(folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
with ZipFile("pulse_demo.zip", "w") as package:
    for name in ("manifest.json", "adapter.py"):
        package.write(folder / name, name)
```

## Check the package and allow execution

Run these commands from the directory containing `pack.py`. Validation and installation check filenames, metadata and SHA-256 hashes. Neither step imports the adapter. Listing detectors and opening the dashboard also leave it inactive.

```text
rsed detectors validate pulse_demo
rsed detectors install pulse_demo.zip
rsed detectors pulse_demo
```

### Authorize the interpreter

> **Warning**
> Review the code and dependencies before using `--trust-python`. The adapter has your account's filesystem, network and process permissions. A virtual environment separates library versions and provides no access restrictions.

RSED never installs plugin dependencies automatically. Use Python 3.10 or newer and install NumPy plus any reviewed libraries the adapter needs. RSED supplies its own SDK.

On Linux or WSL run the following from the directory containing the ZIP.

```sh
python3 -m venv .pulse-env
.pulse-env/bin/python -m pip install "numpy>=1.24"
rsed detectors pulse_demo --trust-python .pulse-env/bin/python
```

On Windows use PowerShell.

```powershell
py -3.12 -m venv .pulse-env
.\.pulse-env\Scripts\python.exe -m pip install "numpy>=1.24"
rsed detectors pulse_demo --trust-python .\.pulse-env\Scripts\python.exe
```

Authorization covers this interpreter path and the installed manifest and artifact hashes. Changes to packages in that environment can change executed code. Review them separately. RSED starts a fresh worker to check construction before inference and a worker per file. Each worker has a ten-minute limit. Keep top-level code and `build` free of side effects.

```text
rsed detectors pulse_demo --test --json
rsed tui --model pulse_demo
```

Press **3** and **A** to add audio, then **R** to run. A recording with no samples above the threshold returns an empty event list.

### Revoke access or update the package

To stop future launches, use `rsed detectors pulse_demo --revoke`. Uninstalling with `rsed detectors remove pulse_demo` clears trust and keeps saved runs. After changing the package, regenerate hashes, reinstall and review it again.

## Test and debug

- Run `rsed detectors validate PATH` first. Check for undeclared files such as `__pycache__`, missing artifacts and stale hashes. Use `rsed detectors ID` to diagnose missing runtimes or trust.
- Run `rsed detectors ID --test` to execute format, label, short-clip, score and timestamp checks. A Python traceback comes from the dedicated environment. Install missing dependencies there. A timestamp is measured in seconds from the recording start, including across stream chunks.
- In your tests call `rsed.sdk.check_detector(detector, labels=("pulse",))` with the expected label order and close the detector afterwards. Compare against known clips to verify what each score means. Shape and order checks alone cannot detect swapped weights.
- The report times one file prediction after warm-up on synthetic PCM. `real_time_factor` is inference time divided by audio duration. Below 1 means this call finished faster than the audio played. `peak_rss_bytes` is the process lifetime peak resident memory, including the interpreter and libraries. For Python packages these numbers come from inside the worker and exclude launch and transport. They are smoke checks for this machine, not deployment benchmarks.

## API version and capabilities

Manifest format and adapter API are separate integer versions. RSED accepts version 1 of each and rejects unknown versions before execution. Compatible additions can introduce optional fields. Breaking contract changes require a new API version. Keep your own detector version in `version`.

Return an object with the supplied `info`, independent `predict(audio, *, cancel=None)` calls and an idempotent `close()`. The host resamples to the declared rate and supplies read-only mono int16 PCM with shape (frames, 1). This package interface accepts one environment or none. Use ordinary Python numbers and tuples for outputs.

Declare optional `window_scores` with a window plan and ordered scores, `evidence` for explanations, and `streaming` for `open_stream()`. The validator compares chunked inference to file predictions, including after resetting a partial and a completed stream. See [windows and streaming](2-python-sdk.md#windows-and-streaming). Installed Python workers support file and queue inference. Live mic, board execution and calibration require their own host integrations.

---

**Previous:** [Python SDK](2-python-sdk.md) · **Next:** [Test changes to a detector](4-tests.md)
