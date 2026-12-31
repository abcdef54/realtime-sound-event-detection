# Detectors and scores

[Documentation](../README.md) › Part 6. Reference › Page 7 of 10 · [Tiếng Việt](../../vi/6-reference/7-detectors-and-scores.md)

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

Three kinds of audio test the detector. They use the same two ways to count and the same two time limits.

| Term | Meaning |
|---|---|
| Recall | The part of the labeled events that the detector found |
| Class-aware | The alert must name the correct sound |
| Class-agnostic | An alert with any name counts, because it still warned you in time |
| @5s | The alert comes within 5 seconds after the event starts |
| @any | The alert comes at any time during the event |
| Precision | The part of the alerts that were correct |
| F1 | One number that combines recall and precision |

Choose class-agnostic recall when you only need to know that something happened. Choose class-aware recall when the name of the sound decides what you do.

### Real recordings

98 recordings from YouTube, films and television with 355 labeled events, 99.8 minutes in total. The same recordings ran on the PC and on the ESP32-S3.

| Profile | Device | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---|---:|---:|---:|---:|
| Quiet (`home`) | PC | 287/355 (80.85%) | 310/355 (87.32%) | 305/355 (85.92%) | 323/355 (90.99%) |
| Quiet | ESP32-S3 | 284/355 (80.00%) | 311/355 (87.61%) | 303/355 (85.35%) | 322/355 (90.70%) |
| Hospital (`hospital`) | PC | 251/355 (70.70%) | 276/355 (77.75%) | 272/355 (76.62%) | 292/355 (82.25%) |
| Hospital | ESP32-S3 | 244/355 (68.73%) | 271/355 (76.34%) | 270/355 (76.06%) | 291/355 (81.97%) |

| Profile | Device | Alert precision | F1 @5s |
|---|---|---:|---:|
| Quiet (`home`) | PC | 70.09% | 75.08% |
| Quiet | ESP32-S3 | 70.81% | 75.13% |
| Hospital (`hospital`) | PC | 75.58% | 73.06% |
| Hospital | ESP32-S3 | 77.60% | 72.90% |

F1 uses class-aware recall. The scorer accepts [two pairs of similar sounds](../../../src/rsed/reallife/evaluate.py), alarm with siren and scream with adult crying, when the score of the labeled sound is also very high.

Each sound on the PC, within 5 seconds:

| Sound | Events | Quiet, class-aware | Quiet, class-agnostic | Hospital, class-aware | Hospital, class-agnostic |
|---|---:|---:|---:|---:|---:|
| Explosion | 66 | 58 | 61 | 46 | 54 |
| Adult crying | 64 | 44 | 49 | 36 | 39 |
| Baby crying | 56 | 54 | 56 | 49 | 53 |
| Dog bark | 52 | 45 | 46 | 45 | 46 |
| Scream | 51 | 41 | 45 | 40 | 43 |
| Breaking glass | 44 | 25 | 31 | 15 | 20 |
| Siren | 16 | 15 | 16 | 15 | 16 |
| Alarm | 6 | 5 | 6 | 5 | 5 |

Breaking glass is the weakest sound. It is short, and dishes and cutlery sound similar. Alarm and siren have few events, so one event changes their percentage a lot.

The table shows the run from the release. With the C audio code that RSED uses since version 0.5.0, the Quiet profile finds 289 events within 5 seconds and 306 without the limit. The Hospital numbers stay the same. For regression tests, [match the label set and runtime](../7-development/4-tests.md#reproduce-the-reference-results) before you compare counts.

### Event clips mixed into real backgrounds

This test mixes event clips into background audio at several levels. The first table shows loud events, which are 20 or 30 dB above the background. Every event must get exactly its own name in the class-aware columns.

| Background | Place | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---|---|---:|---:|---:|---:|
| SINS Test | Quiet home | Quiet | 728/886 (82.17%) | 739/886 (83.41%) | 741/886 (83.63%) | 757/886 (85.44%) |
| CochlScene Val | Crowded places | Hospital | 726/886 (81.94%) | 739/886 (83.41%) | 737/886 (83.18%) | 748/886 (84.42%) |
| CochlScene Test | Crowded places | Hospital | 702/850 (82.59%) | 714/850 (84.00%) | 715/850 (84.12%) | 724/850 (85.18%) |

Recall is high for loud events and drops for quieter ones. Class-aware recall @5s at each level:

| Level above the background | Quiet on SINS | Hospital on CochlScene Val |
|---|---:|---:|
| Loud, +20 and +30 dB | 728/886 (82.17%) | 726/886 (81.94%) |
| Medium, +6, +10 and +12 dB | 466/1,017 (45.82%) | 563/1,017 (55.36%) |
| As loud as the background, 0 dB | 42/372 (11.29%) | 90/372 (24.19%) |

SINS audio stops at 8 kHz and CochlScene does not, so compare the rows of one background only. CochlScene Test has no adult crying clips. All numbers come from the INT8 model on a PC, with the same 16-bit audio that the app uses.

### Alerts on background audio

The thresholds come from [about 24 hours of tuning](../8-how-it-works/2-profiles-and-tuning.md#how-the-tuning-works). The alerts are counted on other background audio, which the first column names. That audio has no labeled events, so every alert counts as a false positive.

| Background | Profile | Length | False positives | False positives per hour |
|---|---|---:|---:|---:|
| SINS Test and later days, quiet home | Quiet | 21.57 hours | 20 | 0.93 |
| CochlScene Val, crowded places | Hospital | 6.47 hours | 4 | 0.62 |
| CochlScene Test, crowded places | Hospital | 6.61 hours | 13 | 1.97 |

The developer checked the suspicious clips of CochlScene Val and removed the real and unclear events. The other two rows can contain real events. [The two profiles and their tuning](../8-how-it-works/2-profiles-and-tuning.md) shows the same test with the wrong profile.

The CochlScene audio stands for a busy hospital. None of it was recorded in a hospital, so test RSED in your own building first.

### Sources

[Release notes](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/README.md) · [PC results](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0/results.json) · [ESP32-S3 results](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/real_life_review/strix_4.0_board/results.json) · [Mixtures and background](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/profiles/README.md) · [Compare 16 model versions](https://abcdef54.github.io/realtime-sound-event-detection/#strix-progress)

## Speed on the ESP32-S3

Strix 4.0 runs in real time on an ESP32-S3 at 240 MHz, with a 2-second window and a 1-second hop. [The RSED engine](../8-how-it-works/7-engine.md) runs the network. Your own model runs with another engine, so [measure it on the board](../8-how-it-works/4-speed.md#measure-your-own-model).

The next table contains the median time for each second of audio, from the audio to the alert rules of both profiles. It does not include the USB transfer.

| Active on the board | With octal PSRAM | Without PSRAM |
|---|---:|---:|
| Audio over USB only | 115.5 ms | 113.7 ms |
| Microphone, Wi-Fi and MQTT at the same time | 115.6 ms | 114.2 ms |

The first window after a start takes 167 ms, because it has no earlier second to reuse.

| Memory with microphone, Wi-Fi and MQTT | With octal PSRAM | Without PSRAM |
|---|---:|---:|
| Lowest free internal RAM | 60 KiB | 42 KiB |
| Free PSRAM | 5.25 MiB | None |

The memory test took about 35 seconds. The MQTT server restarted three times in that time, and the board connected again each time. Bubo 3.5 is the largest detector. Without PSRAM, its lowest value in the same test was 27 KiB.

Version 0.26.0 had 81 KiB of free internal RAM at its lowest point with PSRAM. The new version has less, because the network now works in internal RAM.

All measurements come from one ESP32-S3 N16R8. For the second column, the firmware ran with the PSRAM off. The first row is the median of 50 windows from 12 recordings, and the second row is the median of 24 windows from the microphone input. With PSRAM, all 99 recordings with 5,918 windows also ran over USB. They took a median of 115.4 ms and gave the same results as version 0.26.0, byte for byte.

The application of Strix 4.0 takes **1.82 MiB** of flash with PSRAM support and 1.78 MiB without it. The detector uses one core, and the other core runs Wi-Fi, MQTT and USB. [How RSED became fast enough for the ESP32](../8-how-it-works/4-speed.md) shows each step before and after, and [The RSED engine](../8-how-it-works/7-engine.md#where-the-speed-comes-from) has the times of the other detectors.

The speed of the original ESP32 is unknown, because its firmware has only run in an emulator.

---

**Previous:** [Detector packages](6-detector-packages.md) · **Next:** [Supported microphones and boards](8-hardware.md)
