# Test changes to a detector

[Documentation](../README.md) › Part 7. Development › Page 4 of 10 · [Tiếng Việt](../../vi/7-development/4-tests.md)

Run these checks after you change a detector, the SDK or the app.

## Check a fresh Desktop install

From a clean checkout, run the following commands with Python 3.12 and a C compiler. On Windows, use PowerShell with the [Windows compiler setup](../1-get-started/2-installation.md#windows-10-and-11).

```sh
uv sync --locked --python 3.12 --extra desktop --no-editable
uv run --no-sync python -I tests/check_desktop_install.py
```

The check runs the installed package in a temporary directory. It opens the dashboard, scores all three samples on CPU, exports an offline report, and imports scores into a second workspace. A successful run prints `Desktop check passed`. The temporary workspaces are removed when the check ends.

## Run the sample tests

Use the [Full environment](../1-get-started/2-installation.md#choose-another-installation-profile) from the repository root. These tests use bundled examples. You can run them without the research recordings or an ESP32-S3.

```text
python -m pytest -q tests/test_detector_api.py tests/test_detector_baseline.py tests/test_builtin_adapter.py
```

[Sample fixtures](../../../tests/golden/detector_samples.npz) contain int8 features and prediction documents for one second of silence, the ten-second glass-break sample and the same sample shortened by 137 frames. The [tests](../../../tests/test_detector_baseline.py) replay saved features without a model engine. With LiteRT and the sample present, they also run audio end to end. They compare decisions, onsets and episodes exactly. Six-decimal serialization and float32 accumulation allow absolute score differences of 0.0000025 for feature replay and 0.000003 for audio replay.

## What to check

| Component | Behavior to preserve |
|---|---|
| [Model discovery](../../../src/rsed/detector/__init__.py) and [batch jobs](../../../src/rsed/tui/batch.py) | A saved job refers to a model by its bundle name. Verify the bundle specification and file hashes before use. |
| [Audio](../../../src/rsed/audio.py) and [storage](../../../src/rsed/recordings/store.py) | RSED mixes channels and saves 32 kHz mono audio. Use the original recording for a detector that needs stereo. |
| [Inference](../../../src/rsed/runtime/tflm.py) and [decisions](../../../src/rsed/detector/detector.py) | Compare feature extraction, per-class scores and decisions. The built-in models process two-second windows one second apart. The final window ends at the recording boundary. Shorter clips use trailing silence to fill one window. |
| [Microphone](../../../src/rsed/reallife/live.py) | A new recording starts with empty history. The same audio split across different input chunks must produce the same alerts. |
| [Feature cache](../../../src/rsed/adapters/features.py) | Cache entries depend on the audio, preprocessing, feature model, metadata and window settings. |
| [Results](../../../src/rsed/recordings/document.py) and [evaluation](../../../src/rsed/reallife/evaluate.py) | Keep the event span and the alert time distinct. The benchmark needs individual window scores and decisions. |
| [Dashboard](../../../src/rsed/tui/app.py) | Check the Quiet and Hospital profiles independently. Some models have only one profile. |
| [Board replay](../../../src/rsed/reallife/board.py) | Check firmware, model hashes, class and profile order and matching PC features before comparing devices. |

## Reproduce the reference results

Run `python -m pytest tests/test_detector_baseline.py tests/test_golden.py` to check the bundled fixtures. These tests use short examples and saved feature arrays. You can run them without a private recording library.

The optional full check needs the original recordings, cached features, Strix 4.0 board predictions, and matching labels.

1. Open a workspace with the original recordings. Use `rsed workspace import OLD_RECORDINGS --labels OLD_LABELS` to copy an older library.
2. Copy `real_life_digest.json` and `detector_corpus.json` from the [reference archive](https://github.com/abcdef54/realtime-sound-event-detection/tree/research/tests/golden) into a separate folder.
3. Pass that folder and your label directory to the verifier.

```sh
python tests/test_detector_baseline.py --reference /path/to/archive --labels /path/to/annotations
```

The verifier checks model hashes, scores, decisions, alerts, and evaluation metrics. It writes predictions in a temporary folder. Use `--capture path/to/new-directory` to save a separate baseline.

---

**Previous:** [Python adapters](3-python-adapters.md) · **Next:** [Rebuild a built-in detector](5-rebuild-a-detector.md)
