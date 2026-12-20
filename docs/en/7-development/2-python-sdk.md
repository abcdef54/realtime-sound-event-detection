# Python SDK

[Documentation](../README.md) › Part 7. Development › Page 2 of 10 · [Tiếng Việt](../../vi/7-development/2-python-sdk.md)

Use `rsed.sdk` to run Strix or implement a detector in Python. The Strix example runs independently. The next two examples share a Python session and show how to [review your own predictions](../6-reference/5-result-files.md) without installing your model in the dashboard.

Follow the [installation guide](../1-get-started/2-installation.md) first. Run the example with the Python interpreter from that environment. On Windows, use `.\.venv\Scripts\python.exe`. On Linux or WSL, use `.venv/bin/python`.

## Run Strix on a recording

From the repository root, try the included glass-break sample. The code loads a detector, converts the input to the audio format it expects and prints the time each alert occurred.

```python
from pathlib import Path
from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES
from rsed.sdk import Audio, predict_once

sample = SAMPLES["glass_break"]
detector = load_builtin("strix_4.0")
rate = detector.info.audio.sample_rate
pcm = to_int16(load_audio(sample, rate))
prediction = predict_once(detector, Audio(pcm, rate))
for event in prediction.events:
    print(event.profile, event.label, event.alert_s)
```

You should see a glass-break alert at 6 seconds for each of the two environments. The profile ID `home` means Quiet and `hospital` means Hospital. The detector processes the recording once and applies each profile's thresholds to the results. Run `rsed detectors` to list models. Pass a built-in model ID to `load_builtin`.

## Try a detector that returns only events

The code below creates one second of silence and inserts a single pulse halfway through. The detector marks each nonzero sample. The final line checks that it found the pulse at 0.5 seconds.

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

## Review your own predictions

Continue in the same Python session as the pulse example. Use a folder where you can create two new files, `pulse.wav` and `predictions.json`. The WAV file lets the dashboard play the audio and the JSON file tells it what the detector found.

```python
import json
from pathlib import Path
from rsed.reallife.run import predict_document

import soundfile as sf

sf.write("pulse.wav", pcm, 16000, subtype="PCM_16")
doc = predict_document(Pulses(), Audio(pcm, 16000), "pulse", runtime="NumPy", hardware="CPU")
Path("predictions.json").write_text(json.dumps(doc), encoding="utf-8")
```

From a terminal in that folder, prepare the recording and attach the predictions.

```text
rsed real-life prepare pulse.wav --parts 1
rsed real-life import-results pulse predictions.json
rsed tui
```

In **Recordings**, select `pulse`, press **K** and then **Enter**. The marker should appear at 0.5 seconds. For your own audio, use the recording ID printed by the prepare command. The ID and duration must match when you [import predictions](../6-reference/5-result-files.md). To run inference directly in the app, [package a compatible ONNX or TFLite waveform detector](../6-reference/6-detector-packages.md) or [build a Python adapter](3-python-adapters.md).

## What a detector must provide

A detector implements the [Detector protocol](../../../src/rsed/sdk/contracts.py) by providing `info`, `predict` and `close`. Inheritance is optional.

- **Identity.** Keep `id` stable across releases, change `version` for a release and use a reproducible fingerprint of the artifacts and configuration that affect predictions. The example uses a constant for its fixed algorithm. Declare unique label IDs in score order. Declare profile IDs only if the detector distinguishes environments.
- **Audio.** The caller supplies nonempty native signed 16-bit PCM at the declared rate in Hz and channel count. [Audio](../../../src/rsed/sdk/audio.py) exposes a borrowed, read-only NumPy view shaped `(frames, channels)`. A one-dimensional array becomes mono. Keep the buffer unchanged during the call. Adapters must copy any data they retain. The caller handles decoding, resampling and channel conversion.
- **Time.** Each detection covers `[start_s, end_s)` in seconds from the first frame of the recording. Events may overlap. Use `alert_s` for the time an alert became available. Bounds include any final model padding. For example, a one-second clip padded to two seconds can trigger a two-second alert. Keep the actual audio duration for playback.
- **Results.** Return `Prediction()` for no detections. Each event names a declared label. Events and windows use a declared profile or `None` when profiles are absent. Scores are optional and finite. Describe their meaning with `score_kind` (default `raw`). A logit and a probability require different interpretations.
- **Lifetime.** `predict_once` owns the supplied instance, checks the input format and output, then always closes it, including on failure. For reuse, call `predict` independently for each recording, call `validate_prediction` with the frame count and close in a `finally` block. Repeated closure must be safe.
- **Cancellation.** The caller owns an optional signal such as `threading.Event`. Call `check_cancelled(cancel)` between chunks or batches. Propagate `InterruptedError` and discard incomplete output. The one-shot helper also checks before and after inference.

### Windows and streaming

Leave `windowing` unset for a detector without fixed windows. Otherwise use `Windowing(window_frames, hop_frames, tail)` in frames at the declared rate. A frame contains one sample per channel. The hop is the distance between successive window starts. It must be positive and no longer than the window.

| Final window policy | Behavior | Starts for 7 frames, window 4, hop 2 |
|---|---|---|
| `ALIGN_END` | Align the last full window to the end. Pad only clips shorter than one window. | 0, 2, 3 |
| `PAD` | If frames remain uncovered, add a window at the next hop with silence on the right. | 0, 2, 4 |
| `DROP` | Use only complete windows on the hop grid. | 0, 2 |

No policy adds a window for an empty stream. All capabilities are optional.

- `STREAMING` requires `open_stream()`. Push consecutive chunks in the declared format. Each `push` returns only newly finalized results in recording time. Validate against cumulative frames with `final=False`. Call `finish` once to flush the tail and validate with `final=True`. After completion or cancellation, `reset` clears buffered audio, decision history and the clock before reuse. Close streams before their detector.
- `WINDOW_SCORES` permits one finite value per declared label in each returned window. `EVIDENCE` permits explanations on events.
- `CALIBRATION` and `EMBEDDED` declare availability only. Deployment and calibration require separate tools.

## Process a recording in chunks

Use a stream when audio arrives in chunks. The example splits the bundled sample into blocks of roughly half a second. The last call collects any alert that was still active when the recording ended.

```python
from contextlib import closing
from rsed.adapters import load_builtin
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES
from rsed.sdk import Audio

sample = SAMPLES["glass_break"]
with closing(load_builtin()) as detector, closing(detector.open_stream()) as stream:
    rate = detector.info.audio.sample_rate
    samples = to_int16(load_audio(sample, rate))
    step = rate // 2
    events = []
    for i in range(0, len(samples), step):
        update = stream.push(Audio(samples[i:i + step], rate))
        events.extend(update.events)
    events.extend(stream.finish().events)
    print([(e.profile, e.label, e.alert_s) for e in events])
```

For immediate feedback, inspect `update.windows`. Each built-in window reports the labels active at that instant in `fired` and whether a new alert began in `onset`. Several windows can belong to one event, so `update.events` reports that event only when its end is known.

## Related guides

[View or export predictions](../6-reference/5-result-files.md) · [Test detector changes](4-tests.md#reproduce-the-reference-results) · [Python types](../../../src/rsed/sdk)

---

**Previous:** [Source code structure](1-source-structure.md) · **Next:** [Python adapters](3-python-adapters.md)
