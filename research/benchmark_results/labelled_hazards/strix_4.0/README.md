# Strix 4.0

Strix 4.0 updates the Hospital profile for screams and baby crying. The scream early alert keeps its eight-window history and uses a threshold of 5.6. Baby crying gains a single-window early alert above 5.6. The MN04 INT8 feature extractor, four N_all heads and Quiet profile are unchanged from 3.8.

## Benchmark

Both versions ran on the same 98 recordings with 355 labelled events. Recall counts class-aware detections within five seconds. Both profiles use the same recordings.

| Measure | Strix 3.8 | Strix 4.0 |
|---|---:|---:|
| Hospital recall | 247/355 (69.58%) | **251/355 (70.70%)** |
| Quiet recall | 287/355 (80.85%) | **287/355 (80.85%)** |
| Hospital exact-class detections | 239/355 | 243/355 |
| Hospital mixtures on CochlScene Val | 1,369/2,275 | 1,376/2,275 |
| Hospital calibration episodes in 23.85 hours | 15 | 15 |
| Screened Hospital background episodes in 6.47 hours | 4 | 4 |

Hospital gained four labelled events across three recordings. One window detected two adjacent screams. Two other recordings contributed one baby cry each. No previously detected label was lost. The threshold study used this benchmark to compare candidates. The hospital-like background is drawn from CochlScene, with some overlap between training and calibration. These numbers describe the benchmark and do not establish performance at a new hospital.

[Both profiles on quiet and crowded audio](profiles/README.md) compares the alerts and the recall of each profile in the wrong kind of place.

## Model asset

The release asset `strix_4.0.zip` follows the Strix 3.6 layout. It contains a single top-level directory with two paths relative to the repository root.

- `src/rsed/metadata/detectors/strix_4.0/` contains the INT8 feature model, quantization metadata, four head files and `spec.json`.
- `rsed_c/core/models/strix_4_0.h` contains the matching ESP32-S3 detector configuration.

The optional checksum file sits beside the ZIP. Run `sha256sum -c strix_4.0.zip.sha256` from the download directory. Extract the ZIP, then copy the `src/` and `rsed_c/` trees from inside `strix_4.0/` to the root of a checkout with schema 4 support. Strix 4.0 uses the runtime from Strix 3.8 or later.

With the project's Python runtime installed, you can also load the extracted bundle directly from the download directory.

```python
from rsed.detector import Detector

detector = Detector.load("strix_4.0/src/rsed/metadata/detectors/strix_4.0")
print(detector.spec.name, list(detector.spec.sites))
```

The matching source checkout already includes this bundle. Use `rsed real-life run clip --model strix_4.0` on a prepared recording in the export environment. The profile names are `home` for Quiet and `hospital` for Hospital.

For the ESP32-S3 detect build, stage `src/rsed/metadata/detectors/strix_4.0/features_int8.tflite` and set `RSED_DETECTOR=strix_4_0`. Use the matching header from the ZIP with the C core from the source checkout. Follow the ESP32-S3 setup in the repository README.

## Reproduce the release from the repository

From the repository root, run the packaging command to regenerate the model, header, ZIP and its external checksum. Verification additionally requires the prepared recordings and cached outputs from the 3.8 benchmark.

```bash
release=research/benchmark_results/labelled_hazards/strix_4.0
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
.venv/bin/python "$release/package.py"
.venv-export/bin/python -m rsed real-life run all --model strix_4.0
.venv/bin/python -m rsed real-life eval --model strix_4.0
.venv/bin/python "$release/verify.py"
```
