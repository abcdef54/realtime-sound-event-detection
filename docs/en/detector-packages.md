# Use an external detector

[Tiếng Việt](../vi/detector-packages.md)

A package describes the input audio, model files and sound labels in a `manifest.json` file. RSED runs compatible [ONNX and TFLite models](#run-a-waveform-detector) on the CPU. For custom preprocessing, see [Python adapters](python-adapters.md). If you already have predictions, [import the JSON file](results.md) directly.

## Run in the dashboard

1. [Install Desktop](../../README.md#quick-start), open `rsed tui` and press **2** for **Detectors**.
2. Press **F7**. Paste a ZIP or folder path and press **Enter**, or press **↓** to browse. **Enter** opens a folder and **Backspace** goes up one level.
3. For a ZIP, select it with **Space** or a click and press **Ctrl+Enter** or **Install selected ZIP**. For a folder, open the directory containing `manifest.json` and choose **Install this folder**.
4. Highlight the installed detector and press **Enter**. If it says **Inspection only**, the package is installed but cannot run. Press **Enter** to see why.
5. Press **3**, select a recording and press **R**. Select an alert to inspect it. **W** opens web review and **X** exports CSV.

Use **F6** for a batch. **F5** refreshes the detector list after external changes. **F8** asks before removing an installed copy. Saved results remain under **Recordings → K**.

Waveform packages process recordings on the PC. Use [page 8](desktop.md) for INT8 conversion and page 4 for hardware testing with [Waveform v1](../../rsed_c/README.md#waveform-v1). Live audio requires streaming support, and ESP32 replay requires matching firmware.

### Score saved runs

On page **4**, press **E** and then **Enter** for scores by sound. A recording needs at least one labeled event other than `other`. Every such label must belong to the selected detector. Compare runs on the same recordings using the same [interval matching rules](results.md#how-scoring-works).

## Use the command line

Use your own ZIP and detector ID, or [create the inspection-only sample](#create-a-sample-package) first. Run the commands beside `birds.zip`.

```text
rsed detectors validate birds.zip
rsed detectors install birds.zip
rsed detectors
rsed detectors birds --json
```

Validation checks the package structure and every file's SHA-256 checksum. A checksum tells you whether a file matches the description in the package. It cannot identify the publisher or establish that the model works. Installation stores the archive without extracting it, running its code or installing dependencies. Listing reads the manifest only.

Run `rsed detectors remove birds` to uninstall the package. This leaves the source ZIP, recordings and saved predictions alone. To replace a package, validate the new file first, remove the old ID, then install the replacement. RSED rejects duplicates and IDs reserved for built-in detectors.

## Run a waveform detector

The repository includes [two small packages](../../examples/detectors) that measure the strongest positive and negative audio samples in a window. These are signal measurements, not trained sound classifiers. They use one profile named `studio`. From the repository root, run the TFLite example with Desktop. Only run models from sources you trust.

```text
rsed detectors install examples/detectors/peaks_tflite.zip
rsed detect --sample glass_break --model peaks_tflite --json
```

The JSON contains peak scores for the sample. To save predictions, [prepare a recording](../../README.md#run-a-detector-on-a-recording) and run `rsed real-life run glass_break --model peaks_tflite`. Open **Recordings → K** to inspect them. Each package revision has its own file under `predictions/`. Repeating a run with the same revision replaces that file.

For the entire prepared library, use `rsed real-life run all --model peaks_tflite`. To score a folder of audio, use `rsed benchmark run FOLDER --model peaks_tflite`.

To run a float32 TFLite package on an ESP32, make an INT8 copy with `rsed detectors convert ID --audio clip.wav`. Then run `rsed board install ID_int8`.

For the ONNX example, add `--extra onnx` to the [Desktop installation command](../../README.md#quick-start) and substitute `peaks_onnx` for `peaks_tflite` above. With pip, install `onnxruntime` in the RSED environment. The TFLite adapter uses `ai-edge-litert` from the `lite` extra. RSED loads the model on demand.

### Model requirements

- Set `runtime` to `onnx` or `tflite`. Use a self-contained model with one fixed-size input and one output. Use `preprocessing.type` of `waveform` with layout `NT` for [1, frames] or `NTC` for [1, frames, 1].
- RSED converts the recording to 32 kHz mono PCM, resamples with SoXR HQ to the declared rate, then applies the [window and tail settings](detector-api.md#windows-and-streaming). Each signed 16-bit sample becomes `(sample / 32768 - mean) / std`. The optional preprocessing fields `mean` and `std` default to 0 and 1.
- ONNX takes float32 and returns float32. TFLite also accepts per-tensor int8 or uint8 at either end. RSED uses the tensor's scale and zero point to round and clip inputs and convert output integers back to scores.
- Return [1, number of labels] in manifest label order. Set `outputs.type` to `window_scores`, specify `outputs.score_kind` and provide one numeric `outputs.thresholds` entry per label in the same units as the model output. There is no implicit sigmoid or softmax.
- Declare `window_scores` in capabilities. You may include `evidence` and a single profile. An event spans consecutive windows at or above threshold for that class. Its alert time is the end of the first matching window. Its score is the maximum observed value. Multiple classes can overlap.
- The [example generator](../../examples/detectors/build_examples.py) shows the complete configuration. The ONNX example uses float32 and the TFLite example uses int8. You only need TensorFlow and ONNX to rebuild the examples.

## Create a sample package

Use an empty folder and save the following Python script as `make_package.py`. Run it with the Python interpreter from your RSED installation. The script creates a small example with placeholder bytes so you can try the commands above without training a model.

```python
import hashlib
import json
from zipfile import ZipFile

model = b"Example data for testing package installation"
manifest = {
    "manifest_version": 1,
    "api_version": 1,
    "id": "birds",
    "name": "Bird calls",
    "version": "1.0",
    "runtime": "custom",
    "model": "model.bin",
    "artifacts": {"model.bin": hashlib.sha256(model).hexdigest()},
    "audio": {"sample_rate": 16000, "channels": 1},
    "labels": ["chirp", "whistle"],
    "preprocessing": {"type": "none"},
    "outputs": {"type": "events", "score_kind": "raw"},
    "capabilities": [],
}
with ZipFile("birds.zip", "x") as package:
    package.writestr("manifest.json", json.dumps(manifest))
    package.writestr("model.bin", model)
```

## Package format

- Place UTF-8 `manifest.json` at the root. Use version 1 for both the manifest format and detector API. Give the model its own version string. IDs start with a lowercase ASCII letter or digit and may contain lowercase letters, digits, underscores, hyphens and dots. Use at most 64 characters.
- List every payload file under `artifacts` with its lowercase SHA-256 digest. Set `model` to one of these paths. Use relative paths with forward slashes and portable ASCII filenames. Links, encrypted entries, duplicate paths and undeclared files are rejected.
- Describe the required runtime, sample rate in Hz, channel count, ordered class IDs and preprocessing. Use optional `profiles` for named environments. Each class ID and profile must be unique within its list.
- For event intervals use `outputs.type` of `events`. For scores per audio window use `window_scores`, declare the matching capability and supply `windowing` with `window_frames`, `hop_frames` and `tail`. See [window and streaming conventions](detector-api.md#windows-and-streaming). Use `score_kind` to distinguish raw scores, logits and probabilities.
- Available capability names are `streaming`, `window_scores`, `evidence`, `calibration` and `embedded`. These describe the detector's intended features.
- Use stored or deflated ZIP entries. The archive and its expanded contents must each fit within 512 MiB. Limits are 256 entries and a 256 KiB manifest.

## Storage

Windows uses `%LOCALAPPDATA%\rsed\detectors`. Linux and WSL use `$XDG_DATA_HOME/rsed/detectors` or `~/.local/share/rsed/detectors`. Set `RSED_DETECTOR_DIR` to a dedicated writable directory to override the location. Use a filesystem that supports hard links so installation can publish a complete package without overwriting an existing one.
