# Install and inspect an external detector

A detector package contains a model, a description of the audio it expects and the names of the sounds it recognizes. RSED can check the package and keep a local copy for inspection. **Only built-in detectors can currently run inference in RSED.** To review predictions from another tool, [import the results](results.md) directly.

After [installing RSED](../README.md#quick-start), open `rsed tui` and press **2** for Detectors. Press **F7** to browse ZIP files and folders. Press **↓** to focus the list, **Enter** to open a folder and **Backspace** to go up. Select one ZIP with **Space** or a click, then press **Ctrl+Enter** or click **Install selected ZIP**. For an unpacked package, open the folder containing `manifest.json` and choose **Install this folder**. You can also paste a ZIP or package folder path and press **Enter**. Use the arrow keys to highlight the new row and **Enter** to inspect it. **F8** asks for confirmation before removing your local copy. Press **F5** to refresh after changes made outside the app.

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
