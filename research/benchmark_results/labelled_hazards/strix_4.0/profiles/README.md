# Both profiles of Strix 4.0 on quiet and crowded audio

The two profiles share one network and one set of heads. Only the thresholds, the logit shifts and the early alerts differ. This test runs each profile on both kinds of audio and shows what the choice of profile changes.

## The audio format of this test

The app and the board receive int16 audio and calculate the spectrum in C. The sections below use the same input. The thresholds of Strix 4.0 come from float audio and the PyTorch spectrum. The section [Earlier results on float audio](#earlier-results-on-float-audio) keeps the first measurement.

Both measurements use the same network file, the same recordings and the same rules. The rounding to int16 moves some inputs of the INT8 network by a small step. The network rounds in every layer, so most of its outputs then change a little. An alert can appear or disappear when a score is close to its threshold.

## Alerts on background audio

These recordings have no labeled events, so every alert counts as false.

| Background | Hours | Quiet (`home`) | Hospital (`hospital`) |
|---|---:|---:|---:|
| SINS Test | 13.58 | 13 (0.96 per hour) | 3 (0.22 per hour) |
| SINS, later days | 7.99 | 7 (0.88 per hour) | 3 (0.38 per hour) |
| SINS Test, 8 kHz filter | 13.58 | 8 (0.59 per hour) | 3 (0.22 per hour) |
| SINS, later days, 8 kHz filter | 7.99 | 6 (0.75 per hour) | 2 (0.25 per hour) |
| CochlScene Val, screened by listeners | 6.47 | 54 (8.35 per hour) | 4 (0.62 per hour) |
| CochlScene Test, not screened | 6.61 | 109 (16.49 per hour) | 13 (1.97 per hour) |

SINS is 16 kHz audio with a constant offset, and every test here removes the offset. The first two rows have no other change, which is how the app reads these files. The next two rows add the 8 kHz filter that the mixtures and the earlier measurement use.

### Alerts on the audio of the tuning

| Tuning audio | Hours | Profile | Float audio | Int16 audio |
|---|---:|---|---:|---:|
| SINS, first day | 23.97 | Quiet | 12 (0.50 per hour) | 29 (1.21 per hour) |
| CochlScene Train, four scenes | 23.85 | Hospital | 15 (0.63 per hour) | 21 (0.88 per hour) |

The thresholds were set just above the highest scores of the float audio. The same hours therefore give more alerts as int16 audio. The SINS row uses the 8 kHz filter, as the tuning did.

## Recall on mixtures

Each cell counts detected events. Class-aware needs the exact class. Class-agnostic accepts an alert of any class. Explosion and fireworks are one class.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 2,275 | Quiet | 1,236 (54.33%) | 1,278 (56.18%) | 1,276 (56.09%) | 1,326 (58.29%) |
| | | Hospital | 1,018 (44.75%) | 1,053 (46.29%) | 1,060 (46.59%) | 1,101 (48.40%) |
| CochlScene Val | 2,275 | Quiet | 1,648 (72.44%) | 1,705 (74.95%) | 1,691 (74.33%) | 1,751 (76.97%) |
| | | Hospital | 1,379 (60.62%) | 1,416 (62.24%) | 1,420 (62.42%) | 1,455 (63.96%) |
| CochlScene Test | 2,185 | Quiet | 1,607 (73.55%) | 1,662 (76.06%) | 1,643 (75.19%) | 1,694 (77.53%) |
| | | Hospital | 1,359 (62.20%) | 1,392 (63.71%) | 1,406 (64.35%) | 1,433 (65.58%) |

### Loud events only

These events are 20 or 30 dB above the background. The table above pools them with the events at 0 to 12 dB, which are harder to hear.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 886 | Quiet | 728 (82.17%) | 739 (83.41%) | 741 (83.63%) | 757 (85.44%) |
| | | Hospital | 603 (68.06%) | 615 (69.41%) | 617 (69.64%) | 631 (71.22%) |
| CochlScene Val | 886 | Quiet | 810 (91.42%) | 823 (92.89%) | 820 (92.55%) | 832 (93.91%) |
| | | Hospital | 726 (81.94%) | 739 (83.41%) | 737 (83.18%) | 748 (84.42%) |
| CochlScene Test | 850 | Quiet | 775 (91.18%) | 786 (92.47%) | 783 (92.12%) | 791 (93.06%) |
| | | Hospital | 702 (82.59%) | 714 (84.00%) | 715 (84.12%) | 724 (85.18%) |

CochlScene Test has no adult crying mixtures. SINS audio stops at 8 kHz, so compare the two profiles within one background and not the backgrounds with each other.

[`results_int16.json`](results_int16.json) also has the recall at each level.

## Earlier results on float audio

The release checks and the first version of this report used float audio. Only the CochlScene Val mixtures already used int16 audio, with the PyTorch spectrum.

### Alerts on background audio

These recordings have no labeled events, so every alert counts as false.

| Background | Hours | Quiet (`home`) | Hospital (`hospital`) |
|---|---:|---:|---:|
| SINS Test | 13.58 | 7 (0.52 per hour) | 2 (0.15 per hour) |
| SINS, later days | 7.99 | 5 (0.63 per hour) | 0 |
| CochlScene Val, screened by listeners | 6.47 | 51 (7.89 per hour) | 4 (0.62 per hour) |
| CochlScene Test, not screened | 6.61 | 110 (16.65 per hour) | 10 (1.51 per hour) |

### Recall on mixtures

Each cell counts detected events. Class-aware needs the exact class. Class-agnostic accepts an alert of any class. Explosion and fireworks are one class.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 2,275 | Quiet | 1,198 (52.66%) | 1,243 (54.64%) | 1,242 (54.59%) | 1,295 (56.92%) |
| | | Hospital | 997 (43.82%) | 1,036 (45.54%) | 1,042 (45.80%) | 1,085 (47.69%) |
| CochlScene Val | 2,275 | Quiet | 1,650 (72.53%) | 1,706 (74.99%) | 1,693 (74.42%) | 1,753 (77.05%) |
| | | Hospital | 1,376 (60.48%) | 1,414 (62.15%) | 1,419 (62.37%) | 1,453 (63.87%) |
| CochlScene Test | 2,185 | Quiet | 1,605 (73.46%) | 1,657 (75.84%) | 1,640 (75.06%) | 1,690 (77.35%) |
| | | Hospital | 1,354 (61.97%) | 1,384 (63.34%) | 1,400 (64.07%) | 1,429 (65.40%) |

#### Loud events only

These events are 20 or 30 dB above the background. The table above pools them with the events at 0 to 12 dB, which are harder to hear.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 886 | Quiet | 714 (80.59%) | 726 (81.94%) | 726 (81.94%) | 741 (83.63%) |
| | | Hospital | 588 (66.37%) | 606 (68.40%) | 604 (68.17%) | 624 (70.43%) |
| CochlScene Val | 886 | Quiet | 811 (91.53%) | 823 (92.89%) | 820 (92.55%) | 832 (93.91%) |
| | | Hospital | 727 (82.05%) | 741 (83.63%) | 739 (83.41%) | 750 (84.65%) |
| CochlScene Test | 850 | Quiet | 781 (91.88%) | 791 (93.06%) | 787 (92.59%) | 797 (93.76%) |
| | | Hospital | 706 (83.06%) | 718 (84.47%) | 716 (84.24%) | 726 (85.41%) |

CochlScene Test has no adult crying mixtures. SINS audio stops at 8 kHz, so compare the two profiles within one background and not the backgrounds with each other.

The counts 4, 1,198 and 1,376 match the [release checks](../verification.json) of Strix 4.0. [`results.json`](results.json) also has the recall at each level and the two calibration backgrounds, which are not tests.

## Reproduce

The test needs the rendered SINS and CochlScene parts and the cached INT8 features of Strix 3.7 Quiet, which has the same feature model. It ran with the source code of RSED 0.22.0 from `main`. From the repository root of this branch, set `RSED_SRC` to the `src` folder of that version.

```bash
OMP_NUM_THREADS=2 PYTHONPATH="$RSED_SRC" .venv/bin/python \
	research/benchmark_results/labelled_hazards/strix_4.0/profiles/measure.py
```

`measure.py` writes the results on float audio. `measure_int16.py` writes the results on int16 audio. It also needs the source recordings, because it renders every row again. Before the run, it extracts six rows of each set in the earlier format and requires the same features as the cache. It uses `results/strix_4.0_int16` for its own features. The number is the count of worker processes.

```bash
OMP_NUM_THREADS=1 PYTHONPATH="$RSED_SRC" .venv-export/bin/python \
	research/benchmark_results/labelled_hazards/strix_4.0/profiles/measure_int16.py 12
```
