# Detector examples

This folder contains small detector packages, the scripts that build them and a two-second recording to test them.

| File | Content |
|---|---|
| `peaks_tflite.zip`, `peaks_onnx.zip` | Packages that measure the strongest samples in a window |
| `tone_pair` | A detector written in Python |
| `beeps.zip` | A small trained detector for two beeps |
| `make_beeps.py`, `train_waveform.py` | Create the practice audio and train `beeps.zip` |
| `fixtures` | The recording, its labels and the expected results |
| `build_examples.py`, `build_fixture.py` | Build the packages and the recording again |
| `build_demo.py` | Build the demo detector that the app installs |
| `verify.py` | Check that the packages give the expected results |

- [English: Detector examples](https://github.com/abcdef54/realtime-sound-event-detection/blob/main/docs/en/7-development/8-detector-examples.md)
- [Tiếng Việt: Ví dụ về bộ phát hiện](https://github.com/abcdef54/realtime-sound-event-detection/blob/main/docs/vi/7-development/8-detector-examples.md)

To create your own detector, start with [Choose how to create a detector](https://github.com/abcdef54/realtime-sound-event-detection/blob/main/docs/en/5-custom-detectors/1-choose-a-way.md).
