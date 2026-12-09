# frame_mn06 versus Strix and Bubo at 2 s / 1 s

This study checks whether the model order on dataset mixtures also holds on labelled real recordings. Strix 3.5 (MN04) and Bubo 3.5 (MN05) are the controls. The MN06 candidate is PretrainedSED's `frame_mn06_strong_1.pt` at the same 2 s audio window and 1 s hop used in the ESP32-S3 timing screen. [ESP32-S3 timings](../../esp32s3_latency/candidates/README.md)

## Result

A follow-up investigates calibration clips, score rankings and alternate MN06 feature readouts. [Diagnostic experiments](diagnostics/README.md)

The tested frame_mn06 configuration trails Strix on both dataset mixtures and real recordings at both budgets and sites. Bubo comes much closer to Strix on the hospital mixtures and leads on the SINS mixtures, while its recall on real recordings drops under the hospital thresholds. The frame_mn06 gap is already visible on the mixtures.

### Hospital-like thresholds

Dataset recall is class-aware over 1,700 held-out mixture events. False alarms are the median count on 6.475 hours of reviewed CochlScene Val background. Real recall is class-aware within 5 seconds on 353 events from 98 labelled recordings (99.8 minutes).

| Nominal budget per hazard | Model | Dataset recall | Val false alarms | Real recall @5 s |
|---|---|---:|---:|---:|
| 1/day | Strix 3.5 | 56.9% | 8 | 227/353 (64.3%) |
| 1/day | Bubo 3.5 | 56.2% | 3 | 178/353 (50.4%) |
| 1/day | frame_mn06 | 36.8% | 6 | 154/353 (43.6%) |
| 2/day | Strix 3.5 | 60.6% | 16 | 243/353 (68.8%) |
| 2/day | Bubo 3.5 | 61.0% | 8 | 207/353 (58.6%) |
| 2/day | frame_mn06 | 43.8% | 8 | 178/353 (50.4%) |

At the 1/day budget, frame_mn06 trails Strix by 20.1 percentage points on the mixtures and 20.7 points on real recordings. The paired recording bootstrap gives a 95% interval of −30.5 to −11.8 points for the real gap. Across all five hospital threshold draws, frame_mn06 detects 154–159 events and Strix detects 227 events in each draw. Exact-label recall within 5 seconds, with the swap allowances removed, is 41.1% for frame_mn06 and 61.5% for Strix.

At the same observed median of eight Val false alarms, frame_mn06 at 2/day scores 43.8% on the mixtures and 50.4% on real recordings. Strix at 1/day scores 56.9% and 64.3%. Those thresholds come from the preselected 1/day and 2/day budgets on CochlScene Train.

#### Real events with the 1/day hospital thresholds

| Hazard | Strix 3.5 | Bubo 3.5 | frame_mn06 |
|---|---:|---:|---:|
| Explosion / fireworks | 46/66 | 43/66 | 27/66 |
| Glass break | 7/44 | 7/44 | 0/44 |
| Scream | 35/50 | 17/50 | 27/50 |
| Alarm | 5/6 | 5/6 | 1/6 |
| Baby cry | 41/56 | 41/56 | 25/56 |
| Siren | 15/16 | 11/16 | 7/16 |
| Dog bark | 45/52 | 46/52 | 44/52 |
| Adult cry | 33/63 | 8/63 | 23/63 |

Relative to Bubo, frame_mn06 recovers more screams and adult cries. It detects fewer explosions, baby cries and sirens, and its overall recall is lower. The largest drops in detection counts relative to Strix are explosion/fireworks (19 events) and baby crying (16).

### Home thresholds

At 1/day, frame_mn06 scores 47.7% on the 2,275 SINS mixture events and 57.2% on real recordings within 5 seconds. Strix scores 52.4% and 75.6%. There are seven alarms on the 13.58-hour SINS test background for frame_mn06 and five for Strix. At 2/day, frame_mn06 scores 51.6% and 61.8% with 14 background alarms. Strix scores 55.4% and 80.5% with eight background alarms. [Exact counts and per-hazard results](results.json)

## Protocol

- **Models.** The candidate uses the timing screen's INT8 graph and native 16 kHz frontend configuration. The study exposes the existing 50-by-576 intermediate frame embeddings as an additional output. It averages each embedding channel in time and rounds back to INT8. It also takes the temporal maximum of each selected native strong logit. The same 19 direct and four crying-related classes as Strix are matched by exact AudioSet label name, yielding 599 input values for the experiment's heads.
- **Heads and decisions.** Each model uses the 3.5 training recipe, weight-decay selection rules, k-of-n confirmation, fallback and relabelling protocol. Strix and Bubo use their released final heads, their corresponding held-out build artifacts and their original feature models and frontends. The script checks the cached final head parameters against the release. Thresholds are fitted independently for every model and site using the same nominal budgets of one and two false alarms per day per hazard. Primary and fallback thresholds follow the existing calibration rules.
- **Dataset.** The home metric uses the SINS test mixtures with thresholds calibrated on the first 24 hours. The hospital-like metric averages held-out mixture recall over the same five CochlScene Train background draws with held-out heads. False alarms are counted on the SINS test background and reviewed hospital-like CochlScene Val background using final heads. [3.5 calibration protocol](../../../../src/rsed/build/sites.py)
- **Real recordings.** The final heads and their home or hospital thresholds replay the same labelled recordings and windows. The 3.5 recall rule counts a correct hazard within 5 s or 10 s. A scream/adult-cry or alarm/siren swap counts only if the labelled class also scores at least 0.9. The results include exact-label recall and any-alert recall separately. The report includes the default hospital threshold draw and recall across all five draws. Paired 95% intervals resample whole recordings 3,000 times at the frozen thresholds. Unreviewed alert episodes on these recordings are counted as alerts.
- **Scope.** These results apply to the tested detector configurations. The pretrained checkpoint, frontend and window representation all vary between the candidate and the controls. They measure accuracy in PC replay using the ESP32-compatible INT8 graph.

## Reproduce

Use the repository's prepared SINS, CochlScene and crying mixtures, the Strix and Bubo 3.5 feature caches and head build artifacts, and the 3.5 real-life PCM and cached features. Run from the repository root in the export environment. Build or locate the [exact host INT8 delegate](../../../../rsed_c/host/int8/README.md) to speed up extraction. The script checks candidate feature bytes against TFLite Micro on a fixed random sample of rows from each dataset part and windows from every real recording. The 582,046 dataset windows included 5,894 byte-exact checks, and the 5,909 real recording windows included 135 byte-exact checks.

```bash
study=research/benchmark_results/labelled_hazards/frame_mn06/experiment.py
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export MALLOC_ARENA_MAX=2
export RSED_INT8_DELEGATE="$PWD/build/host-int8/librsed_int8.so"
.venv-export/bin/python "$study" stage --strong-model exports/speed_test/frame_mn06_strong_int8.tflite
.venv-export/bin/python "$study" dataset --workers 12
.venv-export/bin/python "$study" real --workers 8
CUDA_VISIBLE_DEVICES= .venv/bin/python "$study" evaluate
```

The stage command expects the exported strong-head model from the timing screen. Intermediate features and the default results file are stored under `results/frame_mn06_accuracy/`. [Strong-head export instructions](../../esp32s3_latency/candidates/README.md#reproduce)
