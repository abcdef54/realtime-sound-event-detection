# Tyto MN02 block sweep at 2 s / 1 s

The study tests all 16 subsets of the four pooled feature blocks already exported by Tyto 3.5, including the logits-only and all-four controls. It uses the released INT8 model, a 2 s audio window and a 1 s hop. Every arm keeps the same 18 direct AudioSet logits and four crying-related logits. The full readout has 118 values and the logits-only readout has 22. [Shipped feature layout](../../../../src/rsed/metadata/detectors/tyto_3.5/features.json)

Tyto 3.6 packages the two-block `b5+b11` configuration with home and hospital thresholds at 2/day. [Tyto 3.6 release](../tyto_3.6/README.md)

## Result

**Keep all four blocks for the general Tyto 3.5 detector.** The complete readout has the highest mean mixture recall across the two sites and budgets at comparable background false alarms. The all-four refit reproduces the shipped replay and dataset results. The best eligible smaller readout by the overall selection rule is `b5+b13`, with a mean 5 s mixture recall of 37.62% versus 40.75% for all four. Dropping `b13` alone costs 3.86 percentage points in this mean, the largest loss among the four single-block removals.

In the hospital-only dataset selection, `b5+b11+b13` gains only 0.15 percentage points in mean mixture recall over all four. On the real recordings it detects 141 and 155 events at the two budgets, versus 144 and 167 with all four. The paired drop at 2/day is 3.40 points (95% interval −6.15 to −0.76). The small mixture gain fails to transfer to the real recordings.

### Hospital operating points

The alternative `b5+b11` is more interesting at the lower observed false-alarm rates. At 1/day it ties `b5+b13` for the most detected real events among all 16 readouts. The 8-event gain over full Tyto corresponds to +2.27 points with a paired interval of −2.84 to +7.61. It also has weaker 5 s mixture recall at that nominal budget.

| Readout | Nominal budget per hazard | Hospital mixture recall @5 s | CochlScene Val alarms, median / replay draw | Real hits @5 s |
|---|---:|---:|---:|---:|
| All four | 1/day | 40.75% | 8 / 8 | 144/353 (40.8%) |
| b5+b11 | 1/day | 36.11% | 3 / 4 | 152/353 (43.1%) |
| b5+b11 | 2/day | 41.32% | 7 / 7 | 164/353 (46.5%) |
| b5+b13+b15 | 2/day | 43.47% | 6 / 6 | 157/353 (44.5%) |
| All four | 2/day | 45.48% | 10 / 10 | 167/353 (47.3%) |

At the 2/day calibration, `b5+b11` detects 20 more real events than full Tyto at 1/day, with 7 versus 8 observed Val alarms. The 5.67-point gain has an exploratory paired interval of +1.02 to +10.47 points. This is a cross-budget observation from the sweep, with an interval unadjusted for comparing multiple readouts. Full Tyto at 2/day still catches three more events and has 10 observed Val alarms. Baby crying accounts for 11 of the 20 net gains over full Tyto at 1/day. The two-block readout detects fewer sirens at that comparison point, 9/16 versus 12/16.

### All readouts

Mixture recall within 5 s is averaged across the four operating points, with equal weight per site and budget. Hospital and home replay columns show real detected events at the 1/day and 2/day settings. The detailed data includes both budgets and sites, each hospital draw, per-hazard counts and paired intervals for the selected arms. [Full results](results.json)

| Blocks | Values | Mean mixture recall @5 s | Meets all background alarm limits | Real hospital @5 s | Real home @5 s |
|---|---:|---:|:---:|---:|---:|
| `b5+b11+b13+b15` | 118 | 40.75% | Yes | 144 / 167 | 212 / 222 |
| `b5+b13+b15` | 94 | 40.18% | No | 140 / 157 | 200 / 209 |
| `b11+b13+b15` | 110 | 39.33% | No | 136 / 163 | 196 / 210 |
| `b5+b11+b13` | 86 | 39.16% | No | 141 / 155 | 199 / 213 |
| `b13+b15` | 86 | 38.54% | No | 142 / 150 | 180 / 193 |
| `b5+b13` | 62 | 37.62% | Yes | 152 / 159 | 202 / 209 |
| `b11+b13` | 78 | 37.23% | No | 140 / 160 | 191 / 200 |
| `b5+b11+b15` | 86 | 36.89% | No | 149 / 161 | 201 / 218 |
| `b13` | 54 | 35.73% | No | 133 / 145 | 179 / 192 |
| `b11+b15` | 78 | 34.96% | No | 139 / 155 | 195 / 212 |
| `b5+b15` | 62 | 34.20% | No | 138 / 151 | 192 / 205 |
| `b5+b11` | 54 | 33.92% | Yes | 152 / 164 | 204 / 215 |
| `b15` | 54 | 32.62% | No | 136 / 145 | 163 / 173 |
| `b11` | 46 | 32.44% | Yes | 138 / 159 | 188 / 203 |
| `b5` | 30 | 28.43% | No | 129 / 146 | 171 / 187 |
| Logits only | 22 | 26.71% | No | 118 / 135 | 144 / 150 |

The INT8 cache passed byte comparisons against TFLite Micro on 380 sampled windows across all ten dataset parts. All 98 real-life caches match the shipped model hash. The build and real-life test suite passed 17 tests. Three optional full-freeze fixtures were skipped.

## Protocol

- **Training.** Each subset refits every 3.5 head from the same cached INT8 windows with the standard optimizer, weight-decay rules and held-out splits. The all-four arm is refit under the same conditions as the other 15 arms. The separately reported shipped replay uses the released final heads and default thresholds and provides a check against the existing detector.
- **Calibration.** Each arm uses the standard k-of-n, fallback, relabelling and per-site calibration. The two nominal budgets are one and two false alarms per day per hazard. The hospital-like results use the standard five reviewed CochlScene calibration draws and held-out mixture events, with false alarms counted on reviewed CochlScene Val. The quiet-site arm uses the first 24 hours of SINS for calibration and the SINS test mixtures and background for evaluation.
- **Selection.** Choose by class-aware mixture recall within 5 s, averaged equally over the two sites and two budgets. Eligible arms have at most as many observed background alarm episodes as the all-four refit at every corresponding operating point, using the median of the five hospital draws. The per-site selections use the same rule within that site. Ties favour fewer alarm episodes, then fewer feature values.
- **Real replay.** Reuse the same 98 labelled recordings, window starts and 353 events for all detector arms. Hospital replay uses the designated threshold draw. The standard class-aware metric allows the two paired class swaps when the true class also scores at least 0.9. The report also includes strict-label counts and any-hazard counts. Fixed-threshold paired intervals resample whole recordings 3,000 times. These recordings provide a retrospective comparison across the preselected variant and the all-four control.
- **Scope.** The subset is applied to the head input. Timing and firmware export remain separate measurements.

## Reproduce

Use the standard Tyto 3.5 feature caches, SINS and CochlScene manifests, crying mixtures, head build artifacts for the shipped replay and cached Tyto features for the real-life PCM. From the repo root, run the experiment with five independent one-thread workers.

```bash
export PYTHONPATH=src CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 MALLOC_ARENA_MAX=2
.venv/bin/python research/benchmark_results/labelled_hazards/mn02_block_sweep/experiment.py --workers 5
```

The runner stores each arm atomically in `results/mn02_block_sweep/arms/` and writes a combined summary when the sweep finishes.
