# Write a sound detector in Python

A sound detector takes an audio recording and reports which sounds it found and when. With `rsed.sdk`, you can test your own detector in Python and [open its predictions in the RSED dashboard](results.md) without installing the model in the app.

Follow the [installation guide](../README.md#quick-start) first. Run the example with the Python interpreter from that environment. On Windows, use `.\.venv\Scripts\python.exe`. On Linux or WSL, use `.venv/bin/python`.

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

## What a detector must provide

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
- `CALIBRATION` and `EMBEDDED` declare availability only. Deployment and calibration require separate tools.

## Related guides

[View or export predictions](results.md) · [Test detector changes](detector-testing.md) · [Python types](../src/rsed/sdk)
