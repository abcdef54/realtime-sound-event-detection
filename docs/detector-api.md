# Detector API · RSED 0.11.0

[Roadmap](tui-roadmap.md#third-party-detectors) · [Python types](../src/rsed/sdk) · [Contract tests](../tests/test_detector_api.py)

P3.1 gives Python developers an experimental interface for testing a detector in memory. The CLI and TUI still use the eight bundled detectors. [Portable results](results.md) are available in 0.12.0. Migration of the bundled detectors and external installation are separate milestones.

## Try a detector that returns only events

Run this with Python in an environment containing RSED. The example marks each nonzero sample in a synthetic recording. It needs no model files, hardware or inference engine.

```python
import numpy as np
from rsed.sdk import (
    Audio, AudioFormat, Cancellation, Detection, DetectorInfo, Prediction,
    check_cancelled, predict_once,
)

class Pulses:
    info = DetectorInfo("pulses", "1.0", "pulses-v1", ("pulse",), AudioFormat(16000))

    def predict(self, audio: Audio, *, cancel: Cancellation | None = None) -> Prediction:
        check_cancelled(cancel)
        rate = audio.sample_rate
        events = tuple(
            Detection("pulse", i / rate, (i + 1) / rate)
            for i in np.flatnonzero(audio.samples[:, 0])
        )
        return Prediction(events)

    def close(self) -> None:
        pass

pcm = np.zeros(16000, dtype=np.int16)
pcm[8000] = 100
result = predict_once(Pulses(), Audio(pcm, 16000))
assert result.events[0].start_s == 0.5
```

## Contract

A detector implements the [Detector protocol](../src/rsed/sdk/contracts.py) by providing `info`, `predict` and `close`. Inheritance is optional.

- **Identity.** Keep `id` stable across releases, change `version` for a release and use a reproducible fingerprint of the artifacts and configuration that affect predictions. The example uses a constant for its fixed algorithm. Declare unique label IDs in score order. Declare profile IDs only if the detector distinguishes environments.
- **Audio.** The caller supplies nonempty native signed 16-bit PCM at the declared rate in Hz and channel count. [Audio](../src/rsed/sdk/audio.py) exposes a borrowed, read-only NumPy view shaped `(frames, channels)`. A one-dimensional array becomes mono. Keep the buffer unchanged during the call. Adapters must copy any data they retain. The caller handles decoding, resampling and channel conversion.
- **Time.** Each detection covers `[start_s, end_s)` in seconds from the first frame of the recording. Events may overlap. Use `alert_s` for the time an alert became available. Bounds include any final model padding. For example, a one-second clip padded to two seconds can trigger a two-second alert. Keep the actual audio duration for playback.
- **Results.** Return `Prediction()` for no detections. Each event names a declared label. Events and windows use a declared profile or `None` when profiles are absent. Scores are optional and finite. Describe their meaning with `score_kind` (default `raw`). A logit and a probability require different interpretations.
- **Lifetime.** `predict_once` owns the supplied instance, checks the input format and output, then always closes it, including on failure. For reuse, call `predict` independently for each recording, call `validate_prediction` with the frame count and close in a `finally` block. Repeated closure must be safe.
- **Cancellation.** The caller owns an optional signal such as `threading.Event`. Call `check_cancelled(cancel)` between chunks or batches. Propagate `InterruptedError` and discard incomplete output. The one-shot helper also checks before and after inference.

### Windows and streaming

Leave `windowing` unset for a detector without fixed windows. Otherwise use `Windowing(window_frames, hop_frames, tail)` in frames at the declared rate. A frame includes all channels. A hop is positive and at most one window long.

| Final window policy | Behavior | Starts for 7 frames, window 4, hop 2 |
|---|---|---|
| `ALIGN_END` | Align the last full window to the end. Pad only clips shorter than one window. | 0, 2, 3 |
| `PAD` | If frames remain uncovered, add a window at the next hop with silence on the right. | 0, 2, 4 |
| `DROP` | Use only complete windows on the hop grid. | 0, 2 |

No policy adds a window for an empty stream. All capabilities are optional.

- `STREAMING` requires `open_stream()`. Push consecutive chunks in the declared format. Each `push` returns only newly finalized results in recording time. Validate against cumulative frames with `final=False`. Call `finish` once to flush the tail and validate with `final=True`. After completion or cancellation, `reset` clears buffered audio, decision history and the clock before reuse. Close streams before their detector.
- `WINDOW_SCORES` permits one finite value per declared label in each returned window. `EVIDENCE` permits explanations on events.
- `CALIBRATION` and `EMBEDDED` declare availability only. They provide no deployment or calibration operations in P3.1.

## Audit of the existing pipeline

| Area | Current assumption | Migration work |
|---|---|---|
| [Discovery](../src/rsed/detector/__init__.py) and [batch jobs](../src/rsed/tui/batch.py) | A detector is a packaged directory with a verified [specification](../src/rsed/detector/spec.py). Jobs identify it by bundle name. | Resolve identity and revision before loading an adapter. |
| [Audio](../src/rsed/audio.py) and [storage](../src/rsed/recordings/store.py) | Prepared audio is 32 kHz mono. The current path mixes channels, resamples and quantizes. | Convert from a suitable source for each detector. Lost channels cannot be recovered from the mono cache. |
| [Inference](../src/rsed/runtime/tflm.py) and [decisions](../src/rsed/detector/detector.py) | C log-mel features, int8 models, feature layouts, heads and temporal rules are coupled. The [scoring registry](../src/rsed/detector/sources.py) handles only part of inference. | Put this entire pipeline in the built-in adapter. Keep its two-second windows, one-second hops and end alignment. |
| [Microphone](../src/rsed/reallife/live.py) | Live processing keeps feature history and per-profile state. Final replay handles the last window. | Gate live mode on streaming and keep recording state in each stream. |
| [Cache](../src/rsed/reallife/run.py) | Feature keys depend on PCM, frontend, model, metadata and window settings. Saved runs use recording and model names. | Separate reusable features from predictions. Include detector revision and relevant configuration in result identity. |
| [Results](../src/rsed/recordings/document.py) and [benchmark](../src/rsed/reallife/evaluate.py) | Per-window scores, fired flags, onsets and rule traces drive review and some metrics. The first alert is timed at a window end. | Preserve alert time separately from span start. Identify metrics that require unavailable window data. |
| [Dashboard](../src/rsed/tui/app.py) | Some views assume built-in feature layouts and Quiet or Hospital profiles. | Derive labels, profiles and available controls from metadata. |
| [Board replay](../src/rsed/reallife/board.py) | The [serial runtime](../src/rsed/runtime/board.py) expects compatible firmware, model and spec hashes, ordered classes and profiles, 32 kHz audio and matching PC features. | Retain compatibility checks. A PC detector alone cannot enable board replay. |

## Reference runs before migration

The reference uses the runtime at `a07317c` and all eight shipped bundles. Run these checks from the repository root with the project environment's Python and pytest.

```text
python -m pytest -q tests/test_detector_api.py tests/test_detector_baseline.py
```

[Sample fixtures](../tests/golden/detector_samples.npz) contain int8 features and prediction documents for one second of silence, the ten-second glass-break sample and the same sample shortened by 137 frames. The [tests](../tests/test_detector_baseline.py) replay saved features without a model engine. With LiteRT and the sample present, they also run audio end to end. They compare decisions, onsets and episodes exactly. Six-decimal serialization and float32 accumulation allow absolute score differences of 0.0000025 for feature replay and 0.000003 for audio replay.

The [98-recording reference](../tests/golden/detector_corpus.json) stores hashes of window starts, scores, decisions and episodes, plus recall, precision and F1 for all four class and timing modes. Each run covers 5,909 windows. PC runs reuse cached int8 features. ESP32-S3 figures use archived Strix 4.0 board output. Compare each runtime with its own reference.

| Label snapshot (SHA-256 prefix) | Strix 4.0 PC Quiet | PC Hospital | ESP32-S3 Quiet | ESP32-S3 Hospital |
|---|---:|---:|---:|---:|
| Committed at `a07317c` · `458fe9a84951` | 304/353 | 271/353 | 303/353 | 270/353 |
| Local labels used for the README · `cabdea887962` | 305/355 | 272/355 | 303/355 | 270/355 |

These are class-aware hits at any time. Both rows use the same predictions. The local label edits remain outside the fixtures.

To recheck the corpus, the original 98 prepared recordings, feature caches, archived board predictions and either matching label snapshot must be available locally. The script writes temporary results and leaves existing runs untouched.

```text
python tests/test_detector_baseline.py --labels research/real_life_labels
```

Pass multiple label directories after `--labels` to check both snapshots together. Use `--capture path/to/new-directory` only when deliberately creating a separate reference. Review changes against the original before replacing any fixtures.
