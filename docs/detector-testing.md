# Test changes to a detector

## Run the sample tests

Use the [Full environment](../README.md#development) from the repository root. These tests use bundled examples. You can run them without the research recordings or an ESP32-S3.

```text
python -m pytest -q tests/test_detector_api.py tests/test_detector_baseline.py tests/test_builtin_adapter.py
```

[Sample fixtures](../tests/golden/detector_samples.npz) contain int8 features and prediction documents for one second of silence, the ten-second glass-break sample and the same sample shortened by 137 frames. The [tests](../tests/test_detector_baseline.py) replay saved features without a model engine. With LiteRT and the sample present, they also run audio end to end. They compare decisions, onsets and episodes exactly. Six-decimal serialization and float32 accumulation allow absolute score differences of 0.0000025 for feature replay and 0.000003 for audio replay.

## What to check

| Component | Behavior to preserve |
|---|---|
| [Model discovery](../src/rsed/detector/__init__.py) and [batch jobs](../src/rsed/tui/batch.py) | A saved job refers to a model by its bundle name. Verify the bundle specification and file hashes before use. |
| [Audio](../src/rsed/audio.py) and [storage](../src/rsed/recordings/store.py) | RSED mixes channels and saves 32 kHz mono audio. Use the original recording for a detector that needs stereo. |
| [Inference](../src/rsed/runtime/tflm.py) and [decisions](../src/rsed/detector/detector.py) | Compare feature extraction, per-class scores and decisions. The built-in models process two-second windows one second apart. The final window ends at the recording boundary. Shorter clips use trailing silence to fill one window. |
| [Microphone](../src/rsed/reallife/live.py) | A new recording starts with empty history. The same audio split across different input chunks must produce the same alerts. |
| [Feature cache](../src/rsed/adapters/features.py) | Cache entries depend on the audio, preprocessing, feature model, metadata and window settings. |
| [Results](../src/rsed/recordings/document.py) and [evaluation](../src/rsed/reallife/evaluate.py) | Keep the event span and the alert time distinct. The benchmark needs individual window scores and decisions. |
| [Dashboard](../src/rsed/tui/app.py) | Check the Quiet and Hospital profiles independently. Some models have only one profile. |
| [Board replay](../src/rsed/reallife/board.py) | Check firmware, model hashes, class and profile order and matching PC features before comparing devices. |

## Reproduce the reference results

Use this check when you need to compare a change with the runtime at `a07317c`. The reference covers the eight detector bundles shipped at that commit.

The [98-recording reference](../tests/golden/detector_corpus.json) stores hashes of window starts, scores, decisions and episodes, plus recall, precision and F1 for all four class and timing modes. Each run covers 5,909 windows. PC runs reuse cached int8 features. ESP32-S3 figures use archived Strix 4.0 board output. Compare each runtime with its own reference.

Each cell shows the number of labeled events detected out of the total number of labels. A detection must match the sound class and event timing. There is no five-second deadline. The predictions are identical in both rows. The label sets differ.

Use the first characters of the label set’s SHA-256 digest to identify the matching reference. The second set includes local edits outside the fixtures.

| Label snapshot (SHA-256 prefix) | Strix 4.0 PC Quiet | PC Hospital | ESP32-S3 Quiet | ESP32-S3 Hospital |
|---|---:|---:|---:|---:|
| Committed at `a07317c` · `458fe9a84951` | 304/353 | 271/353 | 303/353 | 270/353 |
| Local labels used for the README · `cabdea887962` | 305/355 | 272/355 | 303/355 | 270/355 |

To recheck the corpus, the original 98 prepared recordings, feature caches, archived board predictions and either matching label snapshot must be available locally. The script writes temporary results and leaves existing runs untouched.

```text
python tests/test_detector_baseline.py --labels /path/to/reference-labels
```

Pass multiple label directories after `--labels` to check both snapshots together. Use `--capture path/to/new-directory` only when deliberately creating a separate reference. Review changes against the original before replacing any fixtures.
