# Use an external detector

A detector package contains a model, a description of the audio it expects and the names of the sounds it recognizes. RSED can check the package and keep a local copy for inspection. You can run compatible ONNX and TFLite packages on a CPU. For custom code, follow the [Python adapter and trust guide](python-adapters.md). Other packages remain available for inspection. To review predictions from another tool, [import the results](results.md) directly.

After [installing RSED](../README.md#quick-start), open `rsed tui` and press **2** for Detectors. Press **F7** to browse ZIP files and folders. Press **↓** to focus the list, **Enter** to open a folder and **Backspace** to go up. Select one ZIP with **Space** or a click, then press **Ctrl+Enter** or click **Install selected ZIP**. For an unpacked package, open the folder containing `manifest.json` and choose **Install this folder**. You can also paste a ZIP or package folder path and press **Enter**. Use the arrow keys to highlight the new row and **Enter** to select it. If the row says **Inspection only**, press **Enter** to see why. **F8** asks for confirmation before removing your local copy. Press **F5** to refresh after changes made outside the app.

## Run in the dashboard

Select a compatible detector on page **2**. On page **3**, choose a recording and press **R**. Use **F6** for a batch. Select an alert to explore its timeline, **W** for web review or **X** for CSV. **K** also opens saved results after you uninstall the detector. The waveform adapters process recordings on the PC. Live microphone detection requires a streaming implementation and ESP32 replay requires compatible firmware.

On page **4**, press **E** to score runs of the selected package, then **Enter** for recall, precision and F1 by sound. RSED uses recordings with at least one labeled event other than `other` and requires all those class IDs to match the detector's vocabulary. Each prediction can match one overlapping event of the same class and vice versa. Unmatched predictions reduce precision. This metric uses interval overlap, so compare it only with other runs scored by the same rule on the same recordings.

## Use the command line

For a package named `birds.zip` with detector ID `birds`, run these commands from the folder containing the ZIP.

```text
rsed detectors validate birds.zip
rsed detectors install birds.zip
rsed detectors
rsed detectors birds --json
```

Validation checks the package structure and every file's SHA-256 checksum. A checksum tells you whether a file matches the description in the package. It cannot identify the publisher or establish that the model works. Installation stores the archive without extracting it, running its code or installing dependencies. Listing reads the manifest only.

Run `rsed detectors remove birds` to uninstall the package. This leaves the source ZIP, recordings and saved predictions alone. To replace a package, validate the new file first, remove the old ID, then install the replacement. RSED rejects duplicates and IDs reserved for built-in detectors.

## Run a waveform detector

The repository includes [two small packages](../examples/detectors) that measure the strongest positive and negative audio samples in a window. These are signal measurements, not trained sound classifiers. They use one profile named `studio`. Start with the TFLite example on a Desktop install.

```text
rsed detectors install examples/detectors/peaks_tflite.zip
rsed detect research/model_timeline/web-reports/2026-11-30/audio/01-home-hit-glass_break.mp3 --model peaks_tflite --json
rsed real-life run all --model peaks_tflite
```

The last command processes all previously prepared recordings. Open **Recordings → K** to review the results. Each installed package revision has a separate output under `predictions/`. Running the same revision again replaces that recording's previous result for that revision.

For the ONNX example, add `--extra onnx` to the [Desktop installation command](../README.md#quick-start) and substitute `peaks_onnx` for `peaks_tflite` above. With pip, install `onnxruntime` in the RSED environment. The TFLite adapter uses `ai-edge-litert` from the `lite` extra. Model loading happens when you request inference. Only run models from sources you trust.

### Model requirements

- Set `runtime` to `onnx` or `tflite`. Use a self-contained model with one fixed-size input and one output. Use `preprocessing.type` of `waveform` with layout `NT` for [1, frames] or `NTC` for [1, frames, 1].
- RSED converts the recording to 32 kHz mono PCM, resamples with SoXR HQ to the declared rate, then applies the [window and tail settings](detector-api.md#windows-and-streaming). Each signed 16-bit sample becomes `(sample / 32768 - mean) / std`. The optional preprocessing fields `mean` and `std` default to 0 and 1.
- ONNX takes float32 and returns float32. TFLite also accepts per-tensor int8 or uint8 at either end. RSED uses the tensor's scale and zero point to round and clip inputs and convert output integers back to scores.
- Return [1, number of labels] in manifest label order. Set `outputs.type` to `window_scores`, specify `outputs.score_kind` and provide one numeric `outputs.thresholds` entry per label in the same units as the model output. There is no implicit sigmoid or softmax.
- Declare `window_scores` in capabilities. You may include `evidence` and a single profile. An event spans consecutive windows at or above threshold for that class. Its alert time is the end of the first matching window. Its score is the maximum observed value. Multiple classes can overlap.
- The [example generator](../examples/detectors/build_examples.py) shows the complete configuration. The ONNX example uses float32 and the TFLite example uses int8. You only need TensorFlow and ONNX to rebuild the examples.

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
