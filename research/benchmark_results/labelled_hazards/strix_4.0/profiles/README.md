# Both profiles of Strix 4.0 on quiet and crowded audio

The two profiles share one network and one set of heads. Only the thresholds, the logit shifts and the early alerts differ. This test runs each profile on both kinds of audio and shows what the choice of profile changes.

## Alerts on background audio

These recordings have no labeled events, so every alert counts as false.

| Background | Hours | Quiet (`home`) | Hospital (`hospital`) |
|---|---:|---:|---:|
| SINS Test | 13.58 | 7 (0.52 per hour) | 2 (0.15 per hour) |
| SINS, later days | 7.99 | 5 (0.63 per hour) | 0 |
| CochlScene Val, screened by listeners | 6.47 | 51 (7.89 per hour) | 4 (0.62 per hour) |
| CochlScene Test, not screened | 6.61 | 110 (16.65 per hour) | 10 (1.51 per hour) |

## Recall on mixtures

Each cell counts detected events. Class-aware needs the exact class. Class-agnostic accepts an alert of any class. Explosion and fireworks are one class.

| Mixtures | Events | Profile | Class-aware @5s | Class-agnostic @5s | Class-aware @any | Class-agnostic @any |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 2,275 | Quiet | 1,198 (52.66%) | 1,243 (54.64%) | 1,242 (54.59%) | 1,295 (56.92%) |
| | | Hospital | 997 (43.82%) | 1,036 (45.54%) | 1,042 (45.80%) | 1,085 (47.69%) |
| CochlScene Val | 2,275 | Quiet | 1,650 (72.53%) | 1,706 (74.99%) | 1,693 (74.42%) | 1,753 (77.05%) |
| | | Hospital | 1,376 (60.48%) | 1,414 (62.15%) | 1,419 (62.37%) | 1,453 (63.87%) |
| CochlScene Test | 2,185 | Quiet | 1,605 (73.46%) | 1,657 (75.84%) | 1,640 (75.06%) | 1,690 (77.35%) |
| | | Hospital | 1,354 (61.97%) | 1,384 (63.34%) | 1,400 (64.07%) | 1,429 (65.40%) |

### Loud events only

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
