# Real-time Sound Event Detection

RSED detects explosions, breaking glass, screams, alarms, baby crying, sirens, dog barking, and adult crying or distress in recordings and on the ESP32-S3. The repository ships ready-to-run detectors with separate thresholds for quiet and crowded indoor settings.

- [Run a detector on a recording](#run-a-detector-on-a-recording)
- [Run it on an ESP32-S3](#esp32-s3)
- [Build and evaluate a detector](#rebuild-a-detector)

## Detector bundles

| Detector | Available profiles | EfficientAT backbone | Features per window | Dataset evaluation |
|---|---|---|---:|---|
| [Strix 3.8.1](src/rsed/metadata/detectors/strix_3.8.1) | Quiet and hospital-like | MN04 | 221 | [Release notes and benchmarks](research/benchmark_results/labelled_hazards/strix_3.8.1/README.md) |
| [Strix 3.8](src/rsed/metadata/detectors/strix_3.8) | Quiet and hospital-like | MN04 | 221 | [Release report (VI)](research/benchmark_results/labelled_hazards/strix_3.8/README.md) |
| [Strix 3.7 Quiet](src/rsed/metadata/detectors/strix_3.7_quiet) | Quiet | MN04 | 223 | [Quiet profile verification](research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md) |
| [Strix 3.6](src/rsed/metadata/detectors/strix_3.6) | Quiet and hospital-like | MN04 | 221 | [Development and comparison](research/benchmark_results/labelled_hazards/strix_3.6/README.md) |
| [Tyto 3.6](src/rsed/metadata/detectors/tyto_3.6) | Quiet and hospital-like | MN02 | 54 | [Release and results](research/benchmark_results/labelled_hazards/tyto_3.6/README.md) |

Each detector converts mono 32 kHz audio to log-mel features using 2-second windows and a 1-second hop. The INT8 EfficientAT backbone returns pooled features and selected AudioSet logits. Linear heads score the eight hazards. The detector applies site-specific thresholds, a k-of-n rule, an evidence fallback and relabelling rules to produce alert episodes. A bundle contains the TFLite model, its quantization metadata, the head weights and a specification used to verify those files by SHA-256. [EfficientAT](https://github.com/fschmid56/EfficientAT) · [Python detector](src/rsed/detector)

**Strix 3.8.1** is the latest detector and the default for single-model `rsed real-life` commands. It updates the Hospital early alerts for screams and baby crying. The Quiet profile and the four trained heads are unchanged from 3.8. [Hospital study](research/benchmark_results/labelled_hazards/strix_3.8/hospital_early.md) · [98-recording evaluation](research/benchmark_results/real_life_review/strix_3.8.1/results.json)

Strix 3.8 shares the four N_all heads across both profiles. Use `--model strix_3.8` and the schema 4 runtime from this checkout. For ESP32-S3, pair the `strix_3_8` C header and updated detector core with the bundle's `features_int8.tflite`. [Verification](research/benchmark_results/labelled_hazards/strix_3.8/verification.json)

Strix 3.7 Quiet adds Speech and Laughter to the adult-cry head for the quiet profile. [Strix 3.7 Quiet release report](research/benchmark_results/labelled_hazards/strix_3.7_quiet/README.md)

Strix 3.6 uses one +6-logit glass head in both sites. Its early-alert branch supplements k-of-n and evidence accumulation, and each site has its own thresholds. [Strix 3.6 release report](research/benchmark_results/labelled_hazards/strix_3.6/README.md)

Tyto 3.6 uses `b5`, `b11` and the selected AudioSet logits. It ships both `home` and `hospital` thresholds at the nominal budget of two false alarms per day per hazard. [MN02 block sweep](research/benchmark_results/labelled_hazards/mn02_block_sweep/README.md)

## Setup

Run the Python commands from the repository root. Use the main environment for review apps, dataset preparation, head training and tests. The Python 3.12 export environment supplies TensorFlow, LiteRT and TFLite Micro for model export, INT8 feature extraction and running a detector on new recordings.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,board]'

python3.12 -m venv .venv-export
.venv-export/bin/python -m pip install -e '.[export,board]'

.venv/bin/python -m rsed build recipes
```

The `board` extra installs USB serial support. If you need a specific CPU or CUDA build of PyTorch, install the matching `torch` and, for the `dev` extra, `torchaudio` wheels before installing the project. Pretrained checkpoints download to `checkpoints/` by default. Set `RSED_CHECKPOINT_DIR` to use another location. [Project dependencies](pyproject.toml)

## Run a detector on a recording

Use any of the bundled model IDs. The example assumes the input file is named `clip.wav`, which becomes the recording ID `clip`. A local WAV file is enough to try the shipped bundle.

```bash
.venv/bin/python -m rsed real-life prepare /path/to/clip.wav
.venv-export/bin/python -m rsed real-life run clip --model strix_3.8.1
.venv/bin/python -m rsed review real-life
```

Open [the local review app](http://127.0.0.1:8765) to listen, inspect alerts, and mark events. Prepared audio, cached features and detector output go to `results/real_life/<recording>/`. The review app saves labels under `research/real_life_labels/`. Use `run all` to process all prepared recordings. Once you have event labels, `rsed real-life eval --model strix_3.8.1` reports event recall and alert precision.

The recording's feature cache stores the TFLite outputs as two INT8 arrays in window order.

- `main` contains the pooled backbone features and the selected direct AudioSet logits.
- `extra` contains the four crying-related logits. Strix 3.6, 3.8 and 3.8.1 append six glass and kitchen logits. Strix 3.7 Quiet also appends Speech and Laughter.

`Detector.features()` combines and dequantizes the two arrays into the shared feature vector used by the heads. Strix 3.5 has 211 `main` values and four `extra` values per window. Strix 3.6, 3.8 and 3.8.1 have 211 and ten. Strix 3.7 Quiet has 211 and twelve. [Feature layout](src/rsed/detector/features.py)

```python
import numpy as np
from rsed.detector import Detector, bundle_path

detector = Detector.load(bundle_path("strix_3.8.1"))
with np.load("results/real_life/clip/features_strix_3.8.1.npz") as cached:
    features = detector.features(cached["main"], cached["extra"])
decisions = detector.run(features, "hospital")  # or "home"
```

## ESP32-S3

The reference hardware is an ESP32-S3 N16R8 with 16 MB flash and 8 MB PSRAM. The ESP-IDF project provides `detect` for USB audio replay through the full detector and `bench` for timing the embedded models. Stage the feature model and C header from the same bundle. Staging uses an ESC-50 glass-break clip and a pretrained checkpoint to make a reference input and output.

```bash
.venv/bin/python -m rsed data download esc50
.venv/bin/python -m rsed build c-header strix_3.8.1
.venv-export/bin/python rsed_c/host/stage_models.py \
  src/rsed/metadata/detectors/strix_3.8.1/features_int8.tflite

source ~/esp/esp-idf/export.sh
(cd rsed_c/firmware && idf.py -B build_detect -D SDKCONFIG=build_detect/sdkconfig \
  -D RSED_APP=detect -D RSED_DETECTOR=strix_3_8_1 -p /dev/ttyACM0 flash)
.venv/bin/python -m rsed real-life board clip --model strix_3.8.1 --port /dev/ttyACM0
```

Use the serial device path assigned by your system. The detector uses one core by default. Add `-D RSED_DETECT_DUAL_CORE=ON` to use the second core when the ESP-NN worker is available. The board timing reports identify the model files and test conditions. Published MN05 board timings cover an earlier speed-test feature model. [Firmware and WSL setup](rsed_c/README.md) · [ESP32-S3 latency](research/benchmark_results/esp32s3_latency/README.md) · [Board replay and parity](research/benchmark_results/esp32s3_detector/README.md)

## Rebuild a detector

Download SINS Node 1, FSD50K and ESC-50 with the CLI. Prepare two other dataset inputs before running `hazards select` and rendering windows.

- **CochlScene.** Put `CochlScene.z01` through `CochlScene.z05` and `CochlScene.zip` in one directory and point `RSED_COCHLSCENE` to it. The reader opens the archives directly. [CochlScene download](https://zenodo.org/records/7080122)
- **Dataset-AOB evaluation.** Place `metadata_DatasetEVAL-AOB.csv` under `data/aob/downloads/` and extract `EVALUATION_dataset_AOB.zip` under `data/aob/extracted/`. The expected audio paths start with `data/aob/extracted/EVALUATION_dataset_AOB/`. [Dataset-AOB download](https://zenodo.org/records/4319802)

```bash
export RSED_COCHLSCENE=/path/to/cochlscene
.venv/bin/python -m rsed data download all
.venv/bin/python -m rsed hazards select

render_windows() {
  .venv/bin/python -m rsed hazards extract --taggers mn04 --cache-dir cache/v6 \
    --window-seconds 2 --hop-seconds 1 "$@"
}

render_windows --conditions sins_8k --splits tune --kinds stream \
  --sins-stride 1 --sins-first-hours 24 --cache-suffix _first24h
render_windows --conditions sins_8k --splits test --kinds mix stream
render_windows --conditions cochl_full --splits tune --kinds mix \
  --repeats-tune 3 --cache-suffix _r3
render_windows --conditions cochl_full --splits tune val --kinds stream

.venv/bin/python -m rsed build mixtures
.venv-export/bin/python -m rsed build export --recipe strix_3.5
.venv-export/bin/python -m rsed build features --recipe strix_3.5
.venv/bin/python -m rsed build freeze --recipe strix_3.5
```

The bundled recipes share these window tables. Use `tyto_3.6` or `bubo_3.5` in the recipe commands to rebuild another detector. The build reuses compatible caches and checks a sample of newly extracted INT8 features against TFLite Micro. On Linux x86-64 with AVX2 and AVX-VNNI, an optional C++ delegate speeds up feature extraction. Freeze trains or reuses the linear heads, calibrates site thresholds, and writes the packaged bundle and evaluation results. [Recipe definitions](src/rsed/build/recipe.py) · [Host INT8 delegate](rsed_c/host/int8/README.md)

### Evaluation protocol

- **Quiet setting (`home`).** Calibrate on the first 24 hours of the SINS Node 1 tuning split. Measure event recall on SINS test mixtures and false alarms on SINS test background.
- **Crowded setting (`hospital`).** Calibrate on five 24-hour draws of CochlScene Train recordings in hospital-like scenes. Measure recall on held-out mixtures and false alarms on the corresponding CochlScene Val scenes. Recordings marked as containing a real hazard are excluded from calibration and the Val background evaluation. The 3.5 build uses Train and Val. The earlier weight-decay study evaluated CochlScene Test. [Site protocols](src/rsed/build/sites.py) · [Background listening labels](src/rsed/metadata/background_review.csv) · [Weight-decay study](research/benchmark_results/head_weight_decay/)

Use `rsed build false-alarms --recipe strix_3.5` to prepare false-alarm clips for `rsed review false-alarms --model strix_3.5`. [Real-world evaluations](research/benchmark_results/real_life_review)

## Repository guide

| Path | Contents |
|---|---|
| [`src/rsed/detector/`](src/rsed/detector) | Bundle loading, heads, scoring and alert rules |
| [`src/rsed/build/`](src/rsed/build) | Recipes, feature caches, training, calibration and evaluation |
| [`src/rsed/models/`](src/rsed/models), [`export/`](src/rsed/export), [`runtime/`](src/rsed/runtime) | Log-mel frontend, EfficientAT, TFLite export and inference |
| [`src/rsed/datasets/`](src/rsed/datasets), [`hazards/`](src/rsed/hazards) | Dataset readers, hazard definitions, event selection and mixture rendering |
| [`src/rsed/recordings/`](src/rsed/recordings), [`reallife/`](src/rsed/reallife), [`review/`](src/rsed/review) | Recording preparation, evaluation and listening apps |
| [`rsed_c/`](rsed_c) | Portable C detector, ESP-IDF firmware and host tools |
| [`research/`](research), [`tests/`](tests) | Benchmark results, listening labels and regression tests |

Local data and generated artifacts live under `data/`, `checkpoints/`, `cache/`, `exports/` and `results/`.

## Tests

```bash
.venv/bin/python -m pytest
.venv-export/bin/python -m pytest tests/test_export.py
```

The golden tests compare the 3.5 bundles against a small checked-in fixture. The C detector test also checks Tyto 3.6 on the retained Tyto fixture values. If the prepared real-world corpus is available under `results/real_life/`, the tests also check it against recorded digests. With the build caches and trained heads available, run `RSED_GOLDEN_FREEZE=1 .venv/bin/python -m pytest tests/test_build.py` to verify calibration, relabelling and dataset results. [Golden fixtures](tests/golden)

## Research journal and sources

The Vietnamese research journal includes a model timeline, benchmark library and reports. Visit the [published journal](https://abcdef54.github.io/realtime-sound-event-detection/) or run it locally with `npm --prefix research/model_timeline ci` and `npm --prefix research/model_timeline run dev`. Use `npm --prefix research/model_timeline run build` for the static site.

- **Models.** [EfficientAT](https://github.com/fschmid56/EfficientAT) · [EfficientAT_HEAR](https://github.com/fschmid56/EfficientAT_HEAR) · [EfficientAT checkpoints](https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1) · [Paper on efficient audio tagging](https://arxiv.org/abs/2211.04772) · [Low-Complexity Audio Embedding Extractors](https://arxiv.org/abs/2303.01879)
- **Datasets.** [SINS](https://zenodo.org/records/2546677) · [FSD50K](https://zenodo.org/records/4060432) · [CochlScene](https://zenodo.org/records/7080122) · [ESC-50](https://github.com/karolpiczak/ESC-50)
