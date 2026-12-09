# Tyto 3.6

Tyto 3.6 uses EfficientAT MN02 INT8 at a 2 s window and a 1 s hop. The shared feature vector contains 32 pooled values from `b5` and `b11`, 18 direct AudioSet logits and four crying-related logits. The three heads were refit with the 3.5 training recipe. One bundle contains the separately calibrated `home` and `hospital` thresholds at the nominal budget of two false alarms per day per hazard. [Detector bundle](../../../../src/rsed/metadata/detectors/tyto_3.6) · [Block sweep](../mn02_block_sweep/README.md)

## Results on real recordings

The packaged feature model and heads were run through the standard PC replay and evaluation commands. All 54 retained INT8 values matched the Tyto 3.5 output byte for byte on 5,909 windows. Each class's 5 s recall matched the `b5+b11` level-2 experiment on 98 recordings, with 353 labelled events.

| Site | Tyto 3.5 recall within 5 s | Tyto 3.6 recall within 5 s | Background alarms, 3.5 → 3.6 |
|---|---:|---:|---:|
| Home · 13.58 h of SINS test | 212/353 (60.1%) | 215/353 (60.9%) | 5 → 6 |
| Hospital · 6.48 h of CochlScene Val | 144/353 (40.8%) | 164/353 (46.5%) | 8 → 7 |

The comparison uses each version's default calibration. Going from 3.5 to 3.6, the hospital replay detects 49 rather than 38 baby cries and 9 rather than 12 sirens. The home replay detects 32 rather than 38 screams and 31 rather than 26 adult cries. [Real-life evaluation](../../real_life_review/tyto_3.6/results.json) · [Dataset evaluation](results.json)

## ESP32-S3

The dual-core detect firmware processed 196 windows from 24 PCM excerpts covering all eight hazards. Buffered PCM through log-mel, inference and both sets of alert rules took **195.0 ms median**, **233.9 ms p95** and **234.2 ms maximum**. The timings measure on-board processing. The board reproduced the PC TFLite Micro outputs byte for byte on 24 identical quantized mel inputs.

The C detector and Python made identical primary decisions, fired decisions and alert onsets from the same features. That parity holds on the board excerpts and on 132,218 cached windows in a portable C replay. With each runtime computing features from the PCM, the board and PC differed on two home alert onsets and three hospital alert onsets in the on-device sample. [ESP32-S3 verification](esp32s3.json)

Stage the new TFLite model and select its generated header when building the detect app. [Tyto 3.6 C header](../../../../rsed_c/core/models/tyto_3_6.h) · [ESP32-S3 build instructions](../../../../rsed_c/README.md#detector-on-the-board)

## Reproduce the release

Run from the repository root with the prepared Tyto 3.5 dataset feature caches. Use the export environment to project the released INT8 model and cached columns, then the main environment to refit and freeze. The projection leaves the retained tensors' quantization parameters intact and removes the two unused pooling outputs.

```bash
study=research/benchmark_results/labelled_hazards/tyto_3.6
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 CUDA_VISIBLE_DEVICES=
.venv-export/bin/python "$study/reproduce.py" project
.venv/bin/python "$study/reproduce.py" freeze
.venv/bin/python -m rsed build c-header tyto_3.6
.venv-export/bin/python -m rsed real-life run all --model tyto_3.6
.venv/bin/python -m rsed real-life eval --model tyto_3.6
```

The same recipe can also rebuild the INT8 dataset caches using `rsed build export --recipe tyto_3.6`, `rsed build features --recipe tyto_3.6` and `rsed build freeze --recipe tyto_3.6`.
