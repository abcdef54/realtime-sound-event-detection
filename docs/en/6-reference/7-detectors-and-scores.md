# Detectors and scores

[Documentation](../README.md) › Part 6. Reference › Page 7 of 9 · [Tiếng Việt](../../vi/6-reference/7-detectors-and-scores.md)

The app and the commands use these detectors without any download.

## Built-in detectors

Use `rsed detectors` to find built-in IDs for `rsed real-life run --model`. Each [bundle](../../../src/rsed/resources/detectors) contains the feature model, its settings, the trained classifiers and the alert rules.

```bash
rsed detectors                   # List installed detectors and profiles
rsed detectors strix_4.0         # Inspect sound classes, features and timing
rsed models                      # List EfficientAT backbones for rsed infer
rsed real-life run --help        # Show options and examples for a command
```

Add `--json` to `rsed detectors` or `rsed models` for scripts. Use `rsed --help` for all commands.

| Bundle ID | Backbone | Profiles | When to use it |
|---|---|---|---|
| [`strix_4.0`](../../../src/rsed/resources/detectors/strix_4.0) | MN04 | Both | Start here for new recordings |
| [`tyto_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/tyto_3.6/README.md) | MN02 | Both | Try a smaller model with 54 features per window |
| [`strix_3.8`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/README.md) | MN04 | Both | Compare the previous alert thresholds |
| [`strix_3.7_quiet`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md) | MN04 | Quiet | Compare adult crying detection in quiet rooms |
| [`strix_3.6`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.6/README.md) | MN04 | Both | Reproduce the glass-break study |

## Strix 4.0 results

The Strix 4.0 release benchmark used the same 98 recordings on the PC and ESP32-S3. The recordings came from YouTube, film, and television. Each result shows how many of the 355 labeled events the detector found, followed by that fraction as a percentage (recall).

**Class-aware** checks the sound type, with [limited exceptions for similar sounds](../../../src/rsed/reallife/evaluate.py). **@5s** counts detections within five seconds of the event starting. **@any** removes that deadline but still requires a time match.

| Profile | Platform | Class-aware @5s | Class-aware @any |
|---|---|---:|---:|
| Quiet (`home`) | PC | 287/355 (80.85%) | 305/355 (85.92%) |
| Quiet | ESP32-S3 | 284/355 (80.00%) | 303/355 (85.35%) |
| Hospital (`hospital`) | PC | 251/355 (70.70%) | 272/355 (76.62%) |
| Hospital | ESP32-S3 | 244/355 (68.73%) | 270/355 (76.06%) |

A later Linux run used the C audio frontend introduced in RSED 0.5.0. Quiet detected 289 events within five seconds and 306 without the deadline. Hospital counts stayed the same. For regression tests, [match the label set and runtime](../7-development/4-tests.md#reproduce-the-reference-results) before comparing counts.

On PC, Strix 4.0 caught two more screams and two more baby cries within five seconds than 3.8 under the `hospital` profile. Quiet results stayed the same. The team used these recordings to tune the detector. Performance in a new hospital remains unverified.

[Release notes](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/README.md) · [PC results](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0/results.json) · [ESP32-S3 results](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0_board/results.json) · [Compare 16 model versions](https://abcdef54.github.io/realtime-sound-event-detection/#strix-progress)

## Speed on the ESP32-S3

The **ESP32-S3 N16R8** runs Strix 4.0 in real time at 240 MHz. The `detect` firmware receives audio over USB and evaluates both profiles on the board. The following measurements cover 247 streaming windows from 31 clips and exclude USB transfer time.

| Inference cores | Median per 1 s of audio | 95th percentile | Free internal heap after replay |
|---|---:|---:|---:|
| 1 (default) | 344.4 ms | 344.5 ms | 104.9 KiB |
| 2 | 319.2 ms | 319.8 ms | 75.3 KiB |

The application takes **1.35 MiB** of 16 MiB flash and leaves **6.87 MiB** of 8 MiB PSRAM free. The default build leaves the second core available for other tasks.

[Strix 4.0 board measurements and raw data](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/strix_4.0/README.md) · [Earlier board tests](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_detector/README.md)

---

**Previous:** [Detector packages](6-detector-packages.md) · **Next:** [Supported microphones and boards](8-hardware.md)
