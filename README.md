# realtime-sound-event-detection

A PyTorch pipeline around the official **EfficientAT** AudioSet checkpoints and the **EfficientAT_HEAR**
embedding configuration `mn01_all_b_mel_avgs` (184-d). One forward pass gives both:

- the **HEAR embedding**, made of 128 mel-band means plus average-pooled outputs of blocks 5/11/13/15, and
- the original **AudioSet logits** (527 classes, untouched).

No model is trained or fine-tuned here.

References: [EfficientAT_HEAR](https://github.com/fschmid56/EfficientAT_HEAR),
[EfficientAT](https://github.com/fschmid56/EfficientAT),
[checkpoints v0.0.1](https://github.com/fschmid56/EfficientAT/releases/tag/v0.0.1),
papers [2303.01879](https://arxiv.org/abs/2303.01879) and [2211.04772](https://arxiv.org/abs/2211.04772),
[ESC-50](https://github.com/karolpiczak/ESC-50).

## Setup

```bash
python -m venv .venv && source .venv/bin/activate          # tested: Python 3.14, torch 2.11 (cu128)
pip install torch --index-url https://download.pytorch.org/whl/cu128   # or the CPU wheel
pip install -e .              # runtime: torch, numpy, soundfile, soxr, tqdm, scikit-learn
pip install -e '.[dev]'       # optional: pytest + torchaudio/librosa for the reference-parity tests
```

The first use downloads checkpoints to `./checkpoints` (change it with `RSED_CHECKPOINT_DIR` or `--checkpoint-dir`).
Each download is checked against a pinned SHA-256. ESC-50 goes to `./data`, caches to `./cache`, reports to `./results`.
All of these are git-ignored. Run the commands from the repo root.

## CLI

```bash
rsed models                                   # mn01 (default), mn02, mn04, mn05, mn10 (+ teacher tagger dymn20, see below)
rsed download-model --model mn01

# AudioSet tagging: files or directories, any length
rsed infer clip.wav some_dir/ --top-k 10 [--json] [--device cpu|cuda] [--save-embeddings emb_dir/]

# Embeddings + logits -> .npz (also works as a cache; reused only if model/files/settings match)
rsed embed my_audio/ --out cache/my_audio.npz --clip-seconds 10 --batch-size 64 [--labels-from-dirs]
#   without --clip-seconds every file is processed alone at its full length
#   (clips >10 s = mean over 10 s windows with a 2.5 s hop, as in EfficientAT_HEAR)

# ESC-50
rsed esc50 download                           # ~650 MB, official meta + 5 folds kept as-is
rsed esc50 mapping -v                         # AudioSet->ESC-50 mapping, rejected candidates, unsupported classes
rsed esc50 embed                              # all 2000 clips -> cache/esc50_mn01_f12345.npz
rsed esc50 eval --folds 1 --per-class 4       # small subset (200 clips)
rsed esc50 eval                               # all folds; reuse a cache with --cache cache/esc50_mn01_f12345.npz
rsed esc50 eval --model mn04                  # other widths via config
```

Common flags: `--model {mn01,mn02,mn04,mn05,mn10}`, `--device auto|cpu|cuda`, `--precision fp32|fp16`, `--workers N`, `--overwrite`.

## Python API

```python
import torch
from rsed.models import EfficientATExtractor
from rsed.audio import load_audio

m = EfficientATExtractor.from_pretrained("mn01", device="auto")      # strict load of the official weights
wav = torch.from_numpy(load_audio("clip.wav"))                        # mono, 32 kHz, float32
out = m.scene(wav)                       # {'embedding': (1,184), 'logits': (1,527), 'clf1': (1,96)}
frames, ts = m.timestamps(wav)           # per 160 ms window / 50 ms hop: (1,T,184), (1,527), timestamps in ms
m.layout                                 # mel_avgs[0:128] b5[128:136] b11[136:152] b13[152:168] b15[168:184]
```

`.npz` cache keys are `embeddings, logits, clf1, keys, labels, folds, label_names, meta_json`.
`meta_json` holds the model, checkpoint hash, front-end config, embedding layout, precision and versions.
Load a cache with `rsed.embeddings.EmbeddingTable.load(path)`.

## Implementation, compared with the original

| Part | Original | Here |
|---|---|---|
| Audio loading | `librosa.load(sr=32000, mono=True)` (soxr_hq) | soundfile + soxr `HQ`. Tested equal to librosa (atol 1e-6) |
| Front-end | `AugmentMelSTFT`, eval mode: pre-emphasis 0.97, STFT 1024/800/320, Kaldi mel 128 bins 0–15 kHz, `(log(x+1e-5)+4.5)/5` | Same. The mel matrix is a constant buffer, equal to torchaudio's (`torch.equal`). Train-time augmentations are left out |
| Network | MobileNetV3 + torchvision `ConvNormActivation` | Same layer layout and state-dict keys, loaded with `strict=True`, no torchvision dependency |
| Embedding | `MNHearWrapper` with mode `b5,b11,b13,b15,mel_avgs` | Same concatenation order and long-clip windowing. Windows are batched (same results) |
| ESC-50 clips | resampled to 32 kHz, padded/truncated to 5 s | same |

**Parity with the official `hear_mn` code** (CPU fp32, random audio, MN01/MN02/MN04): scene embeddings
(5 s and 25 s), timestamp embeddings, logits and log-mel all match to ≤ 1e-5, which is float32 rounding.

**Precision.** The official inference runs CUDA under fp16 autocast. Here the default is `fp32` on every device.
Measured on ESC-50 fold 1 (400 clips):

- CUDA fp32 vs CPU differs by ≤ 1.4e-5 in the embeddings.
- fp16 changes block features by up to 0.18 and the AudioSet top-1 label on 4.5% of clips.
- ESC-50 metrics are equal within 0.002 either way, and fp16 is not faster for these small models.

`--precision fp16` reproduces the official CUDA behaviour (it matches the official CUDA output to about 1e-2).
In fp32 mode, cuDNN TF32 is turned off so CUDA really runs in fp32.

## ESC-50 evaluation of the pretrained AudioSet head

ESC-50 class score = maximum sigmoid probability over the mapped AudioSet classes ([mapping](src/rsed/evaluation/esc50_mapping.py)).
The mapping follows these rules, enforced by `validate_mapping()` and the tests:

- each AudioSet index must match its exact display name;
- no AudioSet class serves two ESC-50 classes (e.g. *Chicken, rooster*, *Door*, *Clock* and *Aircraft* are excluded for that reason);
- look-alike names are not used (AudioSet *Mouse* is the animal).

**Unsupported classes (4)**, excluded from all scores rather than mapped to a wrong label:
`drinking_sipping`, `mouse_click`, `can_opening`, `washing_machine`.
(*Washing machine* exists in the AudioSet ontology but is not one of the 527 trained labels.)
The remaining 46 classes are tagged `direct` (41) or `related` (5: hen, insects, chirping_birds,
breathing, door_wood_creaks), and results are reported for each tier.

Metrics:
- **AP** per supported class, ranking all evaluated clips.
- **Closed-set top-1/top-5 accuracy and per-class P/R/F1**, taking the argmax over the 46 supported classes, on clips of supported classes.
- Argmax is used because there is no data to tune thresholds without training.

Measured results (RTX 4050, fp32; `results/*/esc50_audioset_head.json` and `results/*/esc50_audioset_head_per_class.csv`):

| Model | Clips | mAP (46 cls) | top-1 | top-5 | macro-F1 |
|---|---|---|---|---|---|
| mn01 | fold 1, 4 per class (200) | 0.760 | 0.663 | 0.924 | 0.617 |
| mn01 | all 5 folds (2000) | 0.697 | 0.666 | 0.911 | 0.634 |
| mn02 | all 5 folds (2000) | 0.822 | 0.793 | 0.970 | 0.779 |
| mn04 | all 5 folds (2000) | 0.875 | 0.830 | 0.979 | 0.820 |

mn01 per-fold top-1 ranges from 0.636 to 0.709.
Weak mn01 classes are `water_drops`, `wind`, `door_wood_creaks`, `brushing_teeth`, `rain`, `airplane` and `helicopter` (AP < 0.37).
These numbers are **zero-shot** and use only 46 classes, so they are **not comparable** to published ESC-50 accuracies, which come from training on the folds.

## Downstream heads (not trained yet)

`rsed.heads` provides the building blocks: `fold_split` (official folds), `Standardizer`, `EmbeddingDataset`, and
`build_head(TaskSpec(name, TaskType.TAGGING|SCENE|ANOMALY, n))`:

- tagging uses an MLP with BCE loss;
- scene classification (ASC) uses an MLP with cross-entropy;
- anomaly detection (ASD) uses an autoencoder, with the reconstruction MSE as the anomaly score.

The heads train on cached `.npz` embeddings, so audio is processed only once.

## Labelled hazard model names

The Vietnamese research app includes the model timeline and a searchable library of the benchmark reports in `research/benchmark_results`. [Open Research Journal](https://research-journal.tap-doan-int-3205.chatgpt.site/).

The hosted site uses the Sites project `appgprj_6b0ada39e04c8191b770568802a32829`. The deployment source contains `research/model_timeline`, `research/benchmark_results`, and the reports selected for publication from `research/reports`. Build from that source with `npm --prefix research/model_timeline ci` followed by `npm --prefix research/model_timeline run build -- --outDir ../../dist`. Files uploaded through the browser are local to that browser. To publish a new shared report, include it in the deployment source and redeploy.

Run the app locally with Node.js 20.19+ or 22.12+.

```bash
npm --prefix research/model_timeline ci
npm --prefix research/model_timeline run dev
```

Open [the Vite app](http://127.0.0.1:5173/). Add or update Markdown in `research/benchmark_results` to update the library. Use `npm --prefix research/model_timeline run build` to produce the static site in `research/model_timeline/dist`. Bookmarks, category assignments, and category order are stored in the current browser. The Báo Cáo Tổng Quát tab lists PDF and Word files from `research/reports` and stores additional uploads in the browser’s IndexedDB. It previews PDFs and the text of .docx files and lets you download the original files.

The selected generation 1 models are **Micrathene 1 Refit** (MN01), **Tyto 1 Refit** (MN02) and **Strix 1 Folded** (MN04). [Selection record and benchmark results](research/benchmark_results/labelled_hazards/selected_models_2026-11-28.md)

The family name identifies the backbone size. Generation 1 uses evidence accumulation after a missed primary alert.
For example, **Tyto 1 Folded** uses MN02 with folded output weights, and **Tyto 1 Refit** uses MN02 with the reduced, retrained linear head (experiment 1B).

| Family | Backbone | Generation 1, original | Folded | Refit |
|---|---|---:|---:|---:|
| Micrathene | MN01 | 129,039 parameters | 58,677 | 58,347 |
| Tyto | MN02 | 330,311 parameters | 194,941 | 194,227 |
| Strix | MN04 | 990,079 parameters | 725,110 | 723,631 |

Micrathene takes its name from the genus of the elf owl, the world's smallest owl. [Audubon field guide](https://www.audubon.org/field-guide/bird/elf-owl)

Historical reports and checkpoint filenames use earlier names. In those reports Tyto identifies the logits-only head, while Strix identifies the head using pooled features and logits. Read the recorded backbone to map a result to its current family. [Generation 1 benchmark by backbone](research/benchmark_results/labelled_hazards/strix_compact_24h_with_mn01.md)

## TFLite / TFLite Micro export (ESP32-S3)

TensorFlow has no stable wheel for Python 3.14, so export runs in its own Python 3.12 env:

```bash
uv venv -p 3.12 .venv-export
uv pip install --python .venv-export/bin/python torch --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv-export/bin/python -e '.[export]'
.venv-export/bin/python -m rsed.export --models mn01 mn02 mn04 --window-seconds 1.0 [--quant int8 int16x8]
```

This writes `exports/<model>_w1s_{backbone,audioset}_{float32,int8,int16x8}.tflite` plus
`results/tflite_w1s/report.{md,json}`.

**The `backbone` model** is the one to deploy:
- Input: normalised log-mel `(1, 128, 100, 1)`, i.e. a 1 s window. The front-end is not inside the model.
- Outputs: pooled `b5`, `b11`, `b13`, `b15` and `pooled`.
- On the device, `[mel_avgs | b5 | b11 | b13 | b15]` gives the 184-d HEAR embedding for MN01.

**The `audioset` model** adds the original AudioSet head. It's used only to measure task accuracy.

How the TF graph is built:
- It's built directly from the PyTorch weights in NHWC layout with BatchNorm folded, and matches PyTorch to about 1e-5.
- Linear layers are written as 1×1 `CONV_2D`, so their weights are quantized per channel.
- Global pooling uses `MEAN`. There is no `CONCATENATION`, because it forces all its inputs onto one shared scale and that clipped the residual streams.
- int8 ops used: `CONV_2D, DEPTHWISE_CONV_2D, HARD_SWISH, ADD, MUL, MEAN, LOGISTIC, PAD, RESHAPE`.

The int8 models are also loaded and run in the **TFLite Micro runtime** (the `tflite-micro` Python package, reference kernels). That gives the exact arena size and checks TFLM against TFLite on 100 windows.

### Measured quantization loss

ESC-50 fold 1, 1 s windows with 0.5 s hop, AudioSet head, clip score = max over windows. Calibration uses 400 windows from folds 2–5.
Full details are in `results/tflite_w1s/report.md`.

| model | mode | backbone file | TFLM arena | emb. cosine vs fp32 (mean / min) | ESC-50 mAP | top-1 |
|---|---|---|---|---|---|---|
| mn01 | fp32 | 194 KB | – | 1 | 0.539 | 0.375 |
| mn01 | **int8** | 126 KB | 116 KB | 0.633 / −0.16 | **0.236** | 0.179 |
| mn01 | int16x8 | 168 KB | 256 KB | 0.895 / 0.65 | 0.382 | 0.272 |
| mn02 | fp32 | 568 KB | – | 1 | 0.663 | 0.503 |
| mn02 | **int8** | 265 KB | 157 KB | 0.952 / 0.80 | **0.636** | 0.492 |
| mn02 | int16x8 | 327 KB | 273 KB | 0.994 / 0.97 | 0.666 | 0.503 |
| mn04 | fp32 | 2028 KB | – | 1 | 0.769 | 0.658 |
| mn04 | **int8** | 722 KB | 236 KB | 0.940 / 0.72 | **0.737** | 0.614 |
| mn04 | int16x8 | 824 KB | 404 KB | 0.984 / 0.87 | 0.769 | 0.658 |

TFLM vs TFLite embedding cosine is ≥ 0.976 for int8 and 1.000 for int16x8.

What the results mean:
- **MN01 is not usable with post-training int8.** Its quantization error starts in block 1, where channel ranges within one tensor differ by about 20× and int8 uses a single scale per tensor. MN01 has only 8 channels there.
- **MN02 and MN04 lose 3–4 mAP points in int8**, and essentially nothing with int16 activations.
- **int16x8 costs speed.** It needs about twice the arena, and Espressif's ESP-NN optimisations target int8, so int16 layers likely fall back to slower reference kernels. On-device latency has **not** been measured.
- Per-class AP on one fold uses only 8 clips per class, so it is noisy.

### Window length sweep (1–5 s) and top-k

Run with `.venv-export/bin/python -m rsed.export.window_sweep`. It streams the audio, caps memory at 2.5 GB and writes `results/window_sweep/summary.json`.

Setup: ESC-50 fold 1 (400 clips, never used for calibration). Windows overlap by about 50% and tile the whole 5 s clip. The table shows mAP, then top-1 / top-5 accuracy over the 46 supported classes.
ESC-50 clips are 5 s, so the models' native 10 s window can't be tested here.

| window | mn01 fp32 | mn01 int8 | mn02 fp32 | mn02 int8 | mn04 fp32 | mn04 int8 |
|---|---|---|---|---|---|---|
| 1 s | 0.539 / .375 / .690 | 0.236 / .179 / .394 | 0.663 / .503 / .851 | 0.636 / .492 / .796 | 0.769 / .658 / .921 | 0.737 / .614 / .897 |
| 2 s | 0.632 / .549 / .834 | 0.270 / .196 / .457 | 0.763 / .696 / .935 | 0.750 / .668 / .929 | 0.833 / .774 / .943 | 0.794 / .715 / .927 |
| 3 s | 0.664 / .573 / .859 | 0.248 / .160 / .435 | 0.793 / .723 / .946 | 0.787 / .707 / .932 | 0.856 / .804 / .965 | 0.851 / .791 / .959 |
| 4 s | 0.676 / .611 / .891 | 0.287 / .204 / .500 | 0.799 / .712 / .943 | 0.778 / .682 / .932 | 0.875 / .829 / .976 | 0.850 / .829 / .967 |
| 5 s | 0.710 / .649 / .921 | 0.330 / .258 / .530 | 0.827 / .780 / .959 | 0.808 / .750 / .948 | 0.888 / .848 / .978 | 0.863 / .823 / .970 |

**int8 TFLM arena** for 1 / 2 / 3 / 4 / 5 s:

| model | arena (KB) |
|---|---|
| mn01 | 116 / 192 / 267 / 343 / 419 |
| mn02 | 157 / 258 / 360 / 462 / 563 |
| mn04 | 236 / 388 / 540 / 692 / 845 |

**Compute:** with 50% overlap, MACs per second of audio stay about the same at every window length. What grows with the window is the latency of each inference and the arena.

**Top-k as an alert rule** ("alert if a hazard class is in the top k"), pooled over 7 hazard-relevant classes (56 positives): each extra k raises recall but adds false alarms roughly linearly.
For example, mn02 int8 at 2 s:

| k | recall | false alarms per class (of ~392 non-target clips) |
|---|---|---|
| 1 | 0.66 | 3.0 |
| 2 | 0.80 | 7.4 |
| 3 | 0.86 | 11.6 |
| 5 | 0.93 | 20.9 |

## Contextual anomaly: scene-event matrix P(event | scene)

The AudioSet tagger labels the windows of scene-labelled audio (TUT Acoustic Scenes 2016, 15 scenes).
Counting the events per scene gives a 15 × 527 matrix. Nothing is trained. `-log P(e | scene)` scores
how unusual an event is *in this scene*.

**Tagger.** The matrix is built offline on the PC, so it uses the strongest tagger that runs there:
**dymn20** (Dynamic MobileNet `dymn20_as_mAP_493.pt`, 40 M params; port in `models/dymn.py`, logits equal
to the official `get_model(pretrained_name="dymn20_as")` within 1e-5). It is a separate *teacher* (`config.DYMN_SPECS`),
not one of the device models: `--model` of esc50/dcase/aob/export does not offer it. Everything that
runs on the ESP32 (embeddings, kNN banks, ASC heads) must still come from the device model (mn02/mn04).

**Data.** [TUT ASC 2016](https://zenodo.org/records/45739) ([eval](https://zenodo.org/records/165995)) in
`data/tut_asc2016/`, [TUT Rare Sound Events 2017](https://zenodo.org/records/401395)
([eval](https://zenodo.org/records/1160455)) in `data/tut_rare2017/`. Extract all zips into these folders.

```bash
rsed context all                      # = the steps below with their defaults, writes results/context_dymn20_w10s/
rsed context extract --sets asc2016-dev rare-evaltest     # per-window logits, cached in cache/ctx_*.npz
rsed context matrix  --from asc2016-dev                   # matrix.npz + matrix_{prob,occurrence,mean_prob}.csv
rsed context asc-cv                                       # sanity check (below)
rsed context rare-eval --eval-set rare-evaltest           # contextual-rarity AUC on TUT Rare (below)

# matrix for an on-device tagger: same window length as on the device
rsed context all --tagger mn04 --window-seconds 1
```

How it works:
- **Windows.** Every 30 s clip is tiled with non-overlapping windows (`--window-seconds`, default 10).
  The logits of every window are cached, without padding or averaging. P(e | c) is "e occurs in a
  window of this length", so the window length is part of the cache key.
- **Estimator.** `occurrence` (default) is the fraction of a scene's windows with p ≥ `--threshold`
  (0.2). `mean` is the mean tagger probability, which carries the tagger's false-positive floor.
  Both are shrunk towards the scene-agnostic rate with `--alpha` pseudo-windows, so every entry is in
  (0, 1) and the surprisal is finite.
- **Recording errors.** Windows that overlap the regions annotated in TUT ASC 2016 `error.txt` are dropped.
- **Leakage.** TUT Rare backgrounds are cut from TUT ASC 2016 recordings. `rare-eval` builds its matrix
  without every ASC recording used as a background in the evaluated set (matched by recording id),
  and checks that each background's scene equals the scene of the ASC clip it came from.
  The matrix from ASC dev is clean for `rare-evaltest`, whose backgrounds come from ASC eval.
- **`asc-cv`.** Naive-Bayes scene classification from the matrix on the official 4 folds (chance 1/15).
  This checks that the matrix carries scene information at all.
- **`rare-eval`.** AUC of event-present vs background-only mixtures, per class and per EBR. The
  background scene is the ground truth here (oracle context). Scores:
  - `target`: p of the mapped AudioSet class(es), with no context.
  - `target_x_ctx`: the same, × −log P(target | scene).
  - `novelty_global`: max_j p_j × −log P(e_j), any event.
  - `novelty_scene`: max_j p_j × −log P(e_j | scene), any event.

## Tests

```bash
pytest -q                                          # 20 tests: mel banks vs torchaudio, loader vs librosa,
                                                   # strict loads + dims, batching, windowing, CPU/CUDA,
                                                   # mapping rules, metrics, cache, CLI, heads
.venv-export/bin/python -m pytest -q tests/test_export.py   # TF graph == PyTorch, int8/int16x8 export
```

## Limitations

- The mapping is hand-curated: max-pooling over parent/child labels is a choice, and `related` classes overlap semantically with other classes.
- Scene-level *logits* for clips longer than 10 s are the mean over windows. The original only defines this for embeddings.
- The CLI writes clip-level outputs only. Frame-level (timestamp) embeddings are available through the Python API.
- ESC-50 is licensed CC BY-NC 3.0. The AudioSet label CSV comes from EfficientAT (Apache-2.0; AudioSet ontology CC BY-SA 4.0).
