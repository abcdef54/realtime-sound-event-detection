# What RSED does

[Documentation](../README.md) › Part 1. Get started › Page 1 of 3 · [Tiếng Việt](../../vi/1-get-started/1-introduction.md)

RSED (Real-time Sound Event Detection) finds sounds in audio and gives the time of each one. All processing happens on your computer or on your board. RSED sends no audio to the internet.

## Sounds that RSED recognizes

The built-in detectors recognize eight kinds of sound.

| Sound | Also includes |
|---|---|
| Explosion | Fireworks |
| Breaking glass | |
| Scream | |
| Alarm | |
| Baby crying | |
| Siren | |
| Dog barking | |
| Adult crying | Cries of distress |

To recognize other sounds, [create your own detector](../5-custom-detectors/1-choose-a-way.md).

## Where RSED runs

| Place | What you can do |
|---|---|
| Computer with Windows, Linux or WSL 2 | Test recordings, listen with a microphone, score and compare detectors |
| ESP32-S3 N16R8 connected to the computer | Run the same detector on the board and compare the results |
| ESP32-S3 N16R8 with a microphone and without a computer | Listen alone, switch on a lamp or a buzzer, and keep a list of alerts |

## Three ways to use it

All three ways use the same detectors and the same saved files.

| Way | Use it when |
|---|---|
| [A. Use the app](3-first-detection.md#open-the-app) | You want to see, hear and compare results on the screen |
| [B. Use the `rsed` commands](../3-commands-and-python/1-command-line.md) | You want to run many files or write a script |
| [C. Use the Python API](../3-commands-and-python/2-python.md) | You want to call the detector from your own program |

## How a sound becomes an alert

RSED converts audio to 32 kHz mono and analyzes a two-second window every second. An 8-bit [EfficientAT](https://github.com/fschmid56/EfficientAT) network extracts features. The [detector](../../../src/rsed/detector) scores each sound, checks recent windows and groups consecutive detections into one alert.

The decision rules use one of two profiles. Both profiles use the same network and have different alert thresholds. [The two profiles and their tuning](../8-how-it-works/2-profiles-and-tuning.md) shows why, with numbers.

| Profile | ID | Use it in |
|---|---|---|
| Quiet | `home` | A quiet room, such as a bedroom |
| Hospital | `hospital` | A busy indoor space |

## Words used in this documentation

| Word | Meaning |
|---|---|
| Detector | The model and the rules that find sounds. The default detector is `strix_4.0` |
| Alert | RSED decided that a sound is present. An alert has a time, a sound and a profile |
| Recording | An audio file that you added to RSED |
| Label | Your own note of which sound is in a recording and when. RSED needs labels to calculate a score |
| Workspace | A folder with your recordings, labels and results. The first workspace is `Default` |
| Page | One of the eight screens of the app. Press **1** to **8** to open one |
| Firmware | The program on the ESP32 |
| Flash | The memory of the ESP32 that keeps the firmware without power. To flash means to write the firmware |
| INT8 | A smaller copy of a model that uses 8-bit numbers. The ESP32 needs this form |

## Limits

RSED misses some sounds and gives some false alarms. Do not use it as the only fire alarm, medical alarm or burglar alarm. The page [Detectors and scores](../6-reference/7-detectors-and-scores.md) has the measured results.

---

**Previous:** [Contents](../README.md) · **Next:** [Install RSED](2-installation.md)
