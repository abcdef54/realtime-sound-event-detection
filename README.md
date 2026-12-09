# realtime-sound-event-detection

An audio hazard detector for the ESP32-S3 (N16R8): explosion, glass break, scream, alarm, baby crying, siren, dog
bark and adult crying / distress, for hospital-like places. A frozen detector is

- an **int8 feature model** (EfficientAT MobileNetV3 backbone, AudioSet pretrained): pooled block features, the
  AudioSet logits of a few classes ("direct") and four crying-like AudioSet logits, per 2 s window (1 s hop),
  dequantised into one feature vector (118 values on MN02, 215 on MN04, 263 on MN05);
- three small **linear heads** that run in float on that vector (main 7-output head, baby cry head, adult crying head
  with 2 windows of context), and a calibrated OR of two AudioSet parts for explosion / fireworks;
- **decision rules** per hazard: a k-of-n primary rule plus an evidence fallback, thresholds calibrated per kind of
  place (quiet home / ward, crowded hospital-like place) under a false-alarm budget, and relabelling rules
  (dog bark -> adult crying, scream -> baby cry).

| Detector | Backbone | Bundle |
|---|---|---|
| **Tyto 3.5** | MN02 | `src/rsed/metadata/detectors/tyto_3.5/` |
| **Strix 3.5** | MN04 | `src/rsed/metadata/detectors/strix_3.5/` |
| **Bubo 3.5** | MN05 | `src/rsed/metadata/detectors/bubo_3.5/` |

Model families are named after owl genera by backbone size: Micrathene (MN01), Tyto (MN02), Strix (MN04), Bubo (MN05).
They run on the PC (`rsed.detector`); the C port (`rsed_c/`) gives the same decisions from the same features. On the
ESP32-S3 only the feature model of Bubo has been timed, not the complete detector.

## Layout

```
src/rsed/
  detector/    the runtime: spec bundles (versioned schema, sha256-checked), score sources, decision rules, Detector
  build/       recipes -> bundles: feature-model export, mixtures, int8 features, heads, sites (calibration and
               evaluation per kind of place), relabelling
  recordings/  recordings prepared for listening: the store, and the detector-run document the apps read
  reallife/    real-world recordings: run a detector, event-level evaluation, inferred verdicts, video, the board
  review/      local listening / labelling apps (one server, static apps)
  export/      TensorFlow / TFLite conversion of the MobileNetV3 and its int8 calibration audio
  runtime/     TFLite Micro runner (bit-exact with the board)
  models/      EfficientAT MobileNetV3 and the log-mel front end
  datasets/    CochlScene and SINS backgrounds, split-ZIP volumes, ESC-50 / FSD50K / SINS download
  hazards/     the hazard event classes of the data, their example clips, mixtures and window tables
rsed_c/        the on-device C port (mel front end, detector, ESP-IDF firmware, host tools)
research/      benchmark results, reports, labels and listening reviews (not code)
tests/         unit tests and the golden snapshot of Tyto, Strix and Bubo 3.5
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate          # Python 3.14, torch 2.11 (cu128)
pip install torch --index-url https://download.pytorch.org/whl/cu128   # or the CPU wheel
pip install -e '.[dev,board]'                              # board: pyserial, for the ESP32-S3
```

TensorFlow and TFLite Micro have no Python 3.14 wheels: feature-model export (`rsed build export`) and TFLite Micro
feature extraction (`rsed build features`, `rsed real-life run` on new audio) run in a second, Python 3.12 environment
`.venv-export` with rsed installed the same way plus the export extra (`pip install -e '.[export,board]'`: tensorflow,
tflite-micro, ai-edge-litert). Feature extraction runs the model under LiteRT's reference kernels, which give the bytes
TFLite Micro gives 1.7x faster; 1 % of every extraction is re-run under TFLite Micro and must match. Run them as `.venv-export/bin/python -m rsed ...` from the repository root. Checkpoints download to `./checkpoints`
(`RSED_CHECKPOINT_DIR`), each checked against a pinned SHA-256. Data (`data/`), caches (`cache/`), outputs
(`results/`) and exports (`exports/`) are git-ignored. Run every command from the repository root.

Linux x86-64 hosts with AVX2 and AVX-VNNI can accelerate INT8 feature extraction with the optional C++ delegate. [Build instructions and measured performance](rsed_c/host/int8/README.md)

## Running a detector

```python
from rsed.detector import Detector, bundle_path
det = Detector.load(bundle_path("strix_3.5"))
f = det.features(int8_main, int8_extra)        # int8 outputs of the feature model, one stream in time order
d = det.run(f, "hospital")                     # scores, primary, fired (after relabelling), alert onsets
```

Real-world recordings (YouTube clips, `data/real_life/`):

```bash
rsed real-life prepare data/real_life/clip.wav            # pcm.npy, display parts (MP3 + log-mel image)
rsed real-life run all --model strix_3.5                  # TFLite Micro features (.venv-export, see Setup) + detector
rsed review real-life                                     # http://127.0.0.1:8765: listen, label, judge alerts
rsed real-life eval --model strix_3.5                     # -> research/benchmark_results/real_life_review/
rsed real-life verdicts                                   # alert verdicts inferred from the labels
```

## Building a detector

A recipe (`rsed.build.recipe`) holds everything that decides a detector; Tyto, Strix and Bubo 3.5 are the same recipe on
three backbones. Each step caches its output and is reused only when its inputs are unchanged.

```bash
rsed data download all                         # SINS Node 1, FSD50K, ESC-50 (CochlScene: split ZIPs on disk)
rsed hazards select                            # example clips per hazard -> results/hazards/events.csv
rsed hazards extract ...                       # rendered dataset parts (window tables) -> cache/v6
rsed build export --recipe strix_3.5           # int8 feature model -> exports/features/ (.venv-export)
rsed build mixtures                            # crying, laughter and baby crying mixture lists
rsed build features --recipe strix_3.5         # TFLite Micro over every window (.venv-export)
rsed build heads --recipe strix_3.5            # main, baby cry and adult crying heads (final + held-out)
rsed build freeze --recipe strix_3.5           # calibration, relabelling, evaluation -> bundle + results
rsed build false-alarms --recipe strix_3.5     # cut the background false alarms; rsed review false-alarms
```

Protocol (`rsed.build.evaluate`): quiet place = SINS Node1, thresholds from its first 24 h, recall on the SINS test
mixtures, false alarms on the SINS test background; crowded hospital-like place = CochlScene, thresholds from 24 h of
calibration users (5 draws), recall on held-out mixtures, false alarms on Val hospital-like scenes. CochlScene labels only
the scene, so clips in which a listener heard a real hazard (`rsed review background`, verdicts in
`src/rsed/metadata/background_review.csv`) are left out of that calibration and of Val. **CochlScene Test**
is the final test set and the build never reads it; the weight decay study behind 3.4 measured its arms on it once
(`research/benchmark_results/head_weight_decay/`), so it is no longer unseen.
Results: `research/benchmark_results/labelled_hazards/<bundle>/`.

## Tests

```bash
pytest
```

`tests/test_golden.py` and `tests/test_build.py` pin the outputs of Tyto, Strix and Bubo 3.5: real-life decisions bit
for bit (a fixture runs anywhere, the whole corpus needs `results/real_life`), and the freeze (thresholds, relabelling
thresholds, dataset results). The freeze check loads several GB (memory guard 8 GB, about 15 s per detector) and
runs only on request: `RSED_GOLDEN_FREEZE=1 pytest tests/test_build.py`. A refactor must keep all of them green; a
deliberate behaviour change updates the golden files in its own commit.

## Research journal

The Vietnamese research app (model timeline, benchmark library, reports) is in `research/model_timeline`
([GitHub Pages](https://abcdef54.github.io/realtime-sound-event-detection/)): `npm --prefix research/model_timeline ci`,
`run dev` locally, `run build` for the static site, published from the `gh-pages` branch.

## References

[EfficientAT](https://github.com/fschmid56/EfficientAT) (checkpoints [v0.0.1](https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1)),
[EfficientAT_HEAR](https://github.com/fschmid56/EfficientAT_HEAR), papers [2211.04772](https://arxiv.org/abs/2211.04772)
and [2303.01879](https://arxiv.org/abs/2303.01879); data: [SINS](https://zenodo.org/records/2546677),
[FSD50K](https://zenodo.org/records/4060432), [CochlScene](https://zenodo.org/records/7080122),
[ESC-50](https://github.com/karolpiczak/ESC-50).
