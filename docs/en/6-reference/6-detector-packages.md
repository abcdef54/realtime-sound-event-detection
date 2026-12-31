# Detector packages

[Documentation](../README.md) › Part 6. Reference › Page 6 of 10 · [Tiếng Việt](../../vi/6-reference/6-detector-packages.md)

A package describes the input audio, model files and sound labels in a `manifest.json` file. RSED runs compatible [ONNX and TFLite models](#run-a-waveform-detector) on the CPU. For custom preprocessing, see [Python adapters](../7-development/3-python-adapters.md). If you already have predictions, [import the JSON file](5-result-files.md) directly.

## Fields of `manifest.json`

| Field | Value |
|---|---|
| `manifest_version`, `api_version` | Always `1` |
| `id` | ID for the commands. It starts with a lowercase letter or a digit and has lowercase letters, digits, `_`, `-` and `.`, up to 64 characters. It cannot be the ID of a built-in detector |
| `name`, `version` | Your own name and version |
| `runtime` | `tflite`, `onnx` or `python` |
| `model` | Name of the model file in the package |
| `artifacts` | Every file in the package except `manifest.json`, with its SHA-256 hash |
| `audio` | The sample rate that the model needs, and the number of channels. `channels` is `1` |
| `labels` | Label IDs in the order of the output. Use the same IDs in the [JSON label files](3-label-files.md) |
| `profiles` | At most one profile. Leave it out if you do not need one |
| `capabilities` | `["window_scores"]` for TFLite and ONNX |
| `windowing.window_frames` | Samples in one window, equal to the input size |
| `windowing.hop_frames` | Samples between two windows. Not greater than `window_frames` |
| `windowing.tail` | What happens at the end of the file: `pad` adds silence, `align_end` moves the last window back, `drop` leaves out the rest |
| `preprocessing` | `type` is `waveform`. `layout` is `NT` for `[1, samples]` or `NTC` for `[1, samples, 1]`. `mean` and `std` default to 0 and 1 |
| `outputs.score_kind` | `probability`, `logit` or `raw` |
| `outputs.thresholds` | One threshold for each label, in the units of the output |

An ONNX package also needs `--extra onnx` in the `uv sync` command.

## Model requirements

- Set `runtime` to `onnx` or `tflite`. Use a self-contained model with one fixed-size input and one output. Use `preprocessing.type` of `waveform` with layout `NT` for [1, frames] or `NTC` for [1, frames, 1].
- RSED converts the recording to 32 kHz mono PCM, resamples with SoXR HQ to the declared rate, then applies the [window and tail settings](../7-development/2-python-sdk.md#windows-and-streaming). Each signed 16-bit sample becomes `(sample / 32768 - mean) / std`. The optional preprocessing fields `mean` and `std` default to 0 and 1.
- ONNX takes float32 and returns float32. TFLite also accepts per-tensor int8 or uint8 at either end. RSED uses the tensor's scale and zero point to round and clip inputs and convert output integers back to scores.
- Return [1, number of labels] in manifest label order. Set `outputs.type` to `window_scores`, specify `outputs.score_kind` and provide one numeric `outputs.thresholds` entry per label in the same units as the model output. There is no implicit sigmoid or softmax.
- Declare `window_scores` in capabilities. You may include `evidence` and a single profile. An event spans consecutive windows at or above threshold for that class. Its alert time is the end of the first matching window. Its score is the maximum observed value. Multiple classes can overlap.
- The [example generator](../../../examples/detectors/build_examples.py) shows the complete configuration. The ONNX example uses float32 and the TFLite example uses int8. You only need TensorFlow and ONNX to rebuild the examples.

## Rules for the package

- Place UTF-8 `manifest.json` at the root. Use version 1 for both the manifest format and detector API. Give the model its own version string. IDs start with a lowercase ASCII letter or digit and may contain lowercase letters, digits, underscores, hyphens and dots. Use at most 64 characters.
- List every payload file under `artifacts` with its lowercase SHA-256 digest. Set `model` to one of these paths. Use relative paths with forward slashes and portable ASCII filenames. Links, encrypted entries, duplicate paths and undeclared files are rejected.
- Describe the required runtime, sample rate in Hz, channel count, ordered class IDs and preprocessing. Use optional `profiles` for named environments. Each class ID and profile must be unique within its list.
- For event intervals use `outputs.type` of `events`. For scores per audio window use `window_scores`, declare the matching capability and supply `windowing` with `window_frames`, `hop_frames` and `tail`. See [window and streaming conventions](../7-development/2-python-sdk.md#windows-and-streaming). Use `score_kind` to distinguish raw scores, logits and probabilities.
- Available capability names are `streaming`, `window_scores`, `evidence`, `calibration` and `embedded`. These describe the detector's intended features.
- Use stored or deflated ZIP entries. The archive and its expanded contents must each fit within 512 MiB. Limits are 256 entries and a 256 KiB manifest.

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

The repository includes [two small packages](../../../examples/detectors) that measure the strongest positive and negative audio samples in a window. These are signal measurements, not trained sound classifiers. They use one profile named `studio`. From the repository root, run the TFLite example with Desktop. Only run models from sources you trust.

```text
rsed detectors install examples/detectors/peaks_tflite.zip
rsed detect --sample glass_break --model peaks_tflite --json
```

The JSON contains peak scores for the sample. To save predictions, [prepare a recording](../3-commands-and-python/1-command-line.md#step-4-save-a-recording-and-review-it-in-the-browser) and run `rsed real-life run glass_break --model peaks_tflite`. Open **Recordings → K** to inspect them. Each package revision has its own file under `predictions/`. Repeating a run with the same revision replaces that file.

For the entire prepared library, use `rsed real-life run all --model peaks_tflite`. To score a folder of audio, use `rsed benchmark run FOLDER --model peaks_tflite`.

To run a float32 TFLite package on an ESP32, make an INT8 copy with `rsed detectors convert ID --audio clip.wav`. Then run `rsed board install ID_int8`.

For the ONNX example, add `--extra onnx` to the [Desktop installation command](../1-get-started/2-installation.md) and substitute `peaks_onnx` for `peaks_tflite` above. With pip, install `onnxruntime` in the RSED environment. The TFLite adapter uses `ai-edge-litert` from the `lite` extra. RSED loads the model on demand.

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

## Storage

Windows uses `%LOCALAPPDATA%\rsed\detectors`. Linux and WSL use `$XDG_DATA_HOME/rsed/detectors` or `~/.local/share/rsed/detectors`. Set `RSED_DETECTOR_DIR` to a dedicated writable directory to override the location. Use a filesystem that supports hard links so installation can publish a complete package without overwriting an existing one.

---

**Previous:** [Format of result files](5-result-files.md) · **Next:** [Detectors and scores](7-detectors-and-scores.md)
