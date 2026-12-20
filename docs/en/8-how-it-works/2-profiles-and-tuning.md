# The two profiles and their tuning

[Documentation](../README.md) › Part 8. How RSED works › Page 2 of 6 · [Tiếng Việt](../../vi/8-how-it-works/2-profiles-and-tuning.md)

A built-in detector has two profiles, Quiet (`home`) and Hospital (`hospital`). Both use the same neural network and the same trained heads. Each profile has its own thresholds, which were tuned on about 24 hours of background audio.

## Why one set of thresholds is not enough

A detector meets the sounds of a place all day. In a quiet room there is little to confuse it, so it can use sensitive thresholds and find more real events. In a crowded room, voices, dishes and machines get high scores many times an hour. The same thresholds would then give false alerts all day, and people would stop trusting them.

Tuning sets the thresholds for the background of a kind of place. The goal is to find as many events as possible while the number of false alerts stays low.

## What each profile was tuned on

| Profile | For | Background audio | Length |
|---|---|---|---:|
| Quiet (`home`) | Bedrooms, homes, quiet wards | SINS: the first day of recordings from a real home | 23.97 hours |
| Hospital (`hospital`) | Crowded indoor places | CochlScene: cafes, crowded indoor spaces, elevators and restaurants, 6 hours of each | 23.85 hours |

There is no public set of 24 hours of hospital audio. The Hospital profile uses the four scenes as an approximation. None of this audio was recorded in a hospital.

## How the tuning works

1. Run the detector on the background audio. This audio has no target events, so every alert counts as false.
2. For each sound, find the most sensitive threshold that keeps the number of false alerts within a limit.
3. Do the same for the accumulation rule. Set the early alerts and the shift of each sound.
4. Store the numbers in [`spec.json`](../../../src/rsed/resources/detectors/strix_4.0/spec.json). The weights of the network and the heads do not change.

Every alert on the tuning audio counts as a false positive. The tuning used audio with full precision. The app and the board use 16-bit audio, which moves the scores a little, so some scores pass a threshold that is very close.

| Audio used for the tuning | Alerts in the tuning | Alerts with 16-bit audio |
|---|---:|---:|
| SINS, 23.97 hours, Quiet | 12 (0.50 per hour) | 29 (1.21 per hour) |
| CochlScene, 23.85 hours, Hospital | 15 (0.63 per hour) | 21 (0.88 per hour) |

The test results [below](#what-happens-with-the-wrong-profile) use 16-bit audio.

A full day matters because a home sounds different in the morning, at noon and at night. An earlier test tuned an INT8 MN04 detector with 5-second windows on the first hours of SINS, which start at night. Then it counted the false alerts on later days.

| Audio used for the tuning | False alerts per hour on later days |
|---|---:|
| First hour | 61.85 |
| First 6 hours | 9.13 |
| First 12 hours | 6.77 |
| First 24 hours | **0.66** |

[Report of this test](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/site_calibration.md)

### Find it in the code

| Number in `spec.json` | Code that finds it |
|---|---|
| Thresholds of the k-of-n rule and the accumulation rule | [`calibration.py`](../../../src/rsed/detector/calibration.py) |
| Base levels of explosion and fireworks | `CalibratedOr` in [`sources.py`](../../../src/rsed/detector/sources.py) |
| Score that renames a similar sound | [`relabel.py`](../../../src/rsed/build/relabel.py) |
| Thresholds of breaking glass | [`selected_early.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_full_audioset/selected_early.py) |
| Shift of each sound | `shifts` in [`separate.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/glass_retrain/separate.py) |
| Early alerts | [`final_validation.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_score_history/final_validation.py), [`hospital_early.py`](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_3.8/hospital_early.py) |

The first three are in RSED, and `rsed build freeze` runs them for the [Strix 3.5 recipe](../7-development/5-rebuild-a-detector.md). Strix 4.0 keeps those numbers. The last three were added later by scripts on the `research` branch. These scripts need intermediate files that the repository does not contain.

To run the threshold search on your own audio, read [Find the thresholds for your own place](../7-development/10-tune-thresholds.md).

## What happens with the wrong profile

This test runs both profiles of Strix 4.0 on both kinds of background. The thresholds of each profile come from the 24 hours of tuning above. The alerts are counted on other background audio, which the first column names. That audio has no labeled events, so **every alert in that time counts as a false positive**.

| Background for the test | Profile | False positives | False positives per hour | Recall on loud events |
|---|---|---:|---:|---:|
| Quiet home, SINS, 21.57 hours | **Quiet** | 20 | **0.93** | **82.2%** |
| | Hospital | 6 | 0.28 | 68.1% |
| Crowded places, CochlScene Val, 6.47 hours | Quiet | 54 | 8.35 | 91.4% |
| | **Hospital** | 4 | **0.62** | **81.9%** |
| Crowded places, CochlScene Test, 6.61 hours | Quiet | 109 | 16.49 | 91.2% |
| | **Hospital** | 13 | **1.97** | **82.6%** |

Recall counts the events that get the correct name within 5 seconds, when the event is 20 or 30 dB above the background. Quieter events have a lower recall. [Detectors and scores](../6-reference/7-detectors-and-scores.md#event-clips-mixed-into-real-backgrounds) has the recall at each level and the results on 98 real recordings.

- In a crowded place, the Quiet profile gives 8 to 14 times as many alerts as the Hospital profile.
- In a quiet home, the Hospital profile finds about 14 percentage points fewer loud events.
- The lower number of alerts has a price. In the crowded places, the recall of the Hospital profile is about 9 percentage points lower than that of the Quiet profile.

Some background recordings can contain a real event that nobody labeled, so the true number of false positives can be lower. The developer listened to the suspicious clips of CochlScene Val, and the test leaves out the clips with a real or unclear event. Nobody has checked all of CochlScene Test. Compare the two profiles in the same background. Do not compare the recall of SINS with that of CochlScene, because the SINS audio stops at 8 kHz.

[Method and data of this test](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_4.0/profiles/README.md)

## Before and after 24 hours of tuning

These tests used earlier detectors with the same MN04 network, before its conversion to INT8. "Before" means general thresholds from TUT ASC, a public dataset of other places. "After" means thresholds from 24 hours of the place in the first column. Strix 4.0 itself was never measured with general thresholds.

| Place | Detector | False alerts per hour | Recall on loud events |
|---|---|---:|---:|
| Quiet home, SINS | MN04 without trained heads | 0.74 → **0.07** | 65.3% → 58.8% |
| Crowded places, CochlScene | An early Strix with trained heads | 5.30 → **1.06** | 82.4% → 69.2% |

Loud means 20 to 30 dB above the background. Quieter events lose more: in the crowded places, recall on events at 6 to 12 dB fell from 60.8% to 35.4%. In the second row, "after" is the median of five choices of 24 hours. [Quiet home report](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/baseline_0h_to_24h.md) · [Crowded places report](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/labelled_hazards/strix_hospital_calibration_fp32.md)

## Choose a profile

- Use **Quiet** in a bedroom, a home or a quiet room.
- Use **Hospital** where people talk, eat or walk by most of the day.
- If you are not sure, run each one for a day with [live listening](../2-app/5-live-listening.md) and compare the alert logs.

RSED does not tune itself to your room. Neither the app nor the board changes the thresholds. You can [find thresholds for your own place](../7-development/10-tune-thresholds.md) with a Python script. If one sound gives false alerts in your room, you can [silence that sound](../2-app/5-live-listening.md).

---

**Previous:** [From sound to alert](1-architecture.md) · **Next:** [Computer and ESP32: what differs](3-pc-and-esp32.md)
