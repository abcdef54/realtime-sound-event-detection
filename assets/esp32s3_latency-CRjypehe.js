var e=`# ESP32-S3 inference speed · 2026-11-29

How fast the three Generation 1 backbones run on the project's ESP32-S3 N16R8 board, measured with the board itself. The board runs at 240 MHz with 16 MB flash and 8 MB PSRAM, using ESP-IDF v6.1.1, esp-tflite-micro 1.4.3 and esp-nn 1.5.0 with the optimized kernels.

Each model handles one 2 s window, which is 128 mel bins × 200 frames. The pipeline starts a new window every 1 s, so a model must finish in well under **1000 ms**. The times below cover the neural network only. The mel front end, the hazard thresholds and the alert rules are not included yet.

## Main result

These are the median times of 10 runs for int8 and 3 runs for FP32, with the 64 KB data-cache build, in the fastest memory placement that fits:

| Backbone (model family) | int8 with full AudioSet head | int8 backbone only | int8 backbone on 2 cores | FP32 backbone | int8 working memory | Placement | Share of 1 s used |
|---|---:|---:|---:|---:|---:|---|---:|
| MN01 (Micrathene) | 103.5 ms | 100.6 ms | 95.5 ms | 1036 ms | 237–243 KB | internal RAM | ~10% |
| MN02 (Tyto) | 173.2 ms | 166.7 ms | 157.0 ms | 1855 ms | 256–263 KB | PSRAM | ~17% |
| MN04 (Strix) | 315.8 ms | 299.7 ms | 283.6 ms | 3944 ms | 534–543 KB | PSRAM | ~32% |

- **The deployed model falls between the two int8 columns.** The selected models use 18 or 19 of the 527 AudioSet outputs plus three supervised outputs. So the head costs a little less than the full AudioSet head.
- **On one test window, every int8 output was identical to the PC's TFLite Micro output** (0 LSB difference on all outputs). The window is 2 s of an ESC-50 glass-break clip. FP32 outputs differed by at most 2.6e-6. Checking many windows is part of step 2.
- **All three int8 models run comfortably in real time on one core.** Strix, the largest, uses about a third of one core's time.
- **FP32 is not viable.** It is 10–13× slower than int8. MN02 and MN04 take longer than the 1 s hop, and MN01 takes about the whole 1 s.
- **MN01 int8 is fast but not accurate.** With post-training int8, its embedding cosine to FP32 is only 0.53 ([export report](../../../results/tflite_w2s_neutral/report.md), local only). Its speed is shown for completeness; it would need quantization-aware training to be usable.

## Memory placement and cache size

| Run | 64 KB data cache | 32 KB data cache |
|---|---:|---:|
| MN01 int8 backbone, PSRAM | 114.3 ms | 117.6 ms |
| MN01 int8 backbone, internal RAM | 100.6 ms | 100.7 ms |
| MN02 int8 backbone, PSRAM | 166.7 ms | 175.5 ms |
| MN04 int8 backbone, PSRAM | 299.7 ms | 330.9 ms |
| Largest free internal RAM block | 256 KB | 256 KB |

- **Internal RAM is about 12% faster than PSRAM** for the working memory (MN01: 114.3 → 100.6 ms).
- **The smaller cache does not help.** It freed 31 KB of internal RAM, but the largest single free block stayed at 256 KB, so MN02 still did not fit. Everything in PSRAM ran 3–10% slower. The 64 KB cache stays.
- **MN02 only just misses internal RAM.** Its arena uses 256.x KB (reported as 256 KB). The benchmark asks for that plus a 2 KB margin, and the largest heap block is 256 KB, so the real shortfall is under about 2 KB. Untested ways to get it in: move the benchmark's profiler buffers to PSRAM, shrink the 16 KB main-task stack, allocate the arena statically, or split the arena so its persistent part sits in PSRAM.
- **The board needs more working memory than the PC measured.** On the PC, TFLite Micro needed 192 / 258 / 388 KB; on the board it needs 237 / 256 / 534 KB. The difference is ESP-NN's scratch buffers.

## Where the time goes (int8 backbone, one profiled run)

| Backbone | CONV_2D | DEPTHWISE_CONV_2D | ADD | HARD_SWISH | Other | First convolution alone |
|---|---:|---:|---:|---:|---:|---:|
| MN01 | 54.5 ms (54%) | 28.5 ms (28%) | 11.4 ms (11%) | 3.2 ms | 3.2 ms | **31.3 ms (31%)** |
| MN02 | 91.9 ms (55%) | 46.4 ms (28%) | 13.1 ms (8%) | 6.0 ms | 9.4 ms | **31.4 ms (19%)** |
| MN04 | 152.6 ms (51%) | 99.2 ms (33%) | 18.2 ms (6%) | 10.8 ms | 18.7 ms | **31.4 ms (11%)** |

- **The first convolution is the clearest thing to speed up.** It is identical in all three models: 1 input channel → 8 output channels, 3×3 kernel, stride 2, output 64 × 100 × 8. That is 460,800 multiply-adds, and it takes 31.4 ms, about 15 M per second. The whole MN04 backbone averages roughly 85 M per second. It is the only layer whose input has a single channel, the mel image, and it apparently does not hit ESP-NN's fast path. A dedicated kernel for this one layer could save most of those 31 ms.
- **Using two cores only gains 5–6%.** A likely reason, not yet confirmed with a two-core profile: in one of esp-nn's convolution paths, work is split across both cores only when there are at least 32 output channels. The expensive early layers have fewer channels than that.
- Layer types that run without ESP-NN optimization (MEAN, MUL, LOGISTIC, RESHAPE) cost little: under 4% together.
- **These are best-case times.** They come from a tight loop with a warm cache, with no mel front end and no audio task competing for the cache. The live pipeline will be somewhat slower.

## MN05 and dymn04 against the current models · 2026-12-08

Same board and settings, all models in one firmware. Every model is trimmed like the deployed ones: the 527-class AudioSet output is cut to the classes the detector reads (19, Tyto 18) plus the 4 crying-like ones. Median of 10 runs, int8, working memory in PSRAM, 2 s window.

| Model | Parameters, full → trimmed | Model file | Working memory | 1 core | 2 cores |
|---|---:|---:|---:|---:|---:|
| Tyto 3.4 (MN02) | 325k → 195k | 330 KB | 260 KB | 168.6 ms | 159.2 ms |
| Strix 3.4 (MN04) | 984k → 725k | 943 KB | 540 KB | 306.6 ms | 291.1 ms |
| MN05 | 1,431k → 1,108k | 1,366 KB | 509 KB | **390.7 ms** | 365.5 ms |
| dymn04, kernels mixed first | 1,961k → 1,703k | 2,228 KB | 732 KB | **1272.4 ms** | 1257.2 ms |
| dymn04, 4 parallel convolutions | 1,961k → 1,703k | 2,774 KB | 1513 KB | 4324.9 ms | 4122.9 ms |

- **MN05 takes 27% longer than Strix** and fits the 1 s hop.
- **dymn04 does not fit the 1 s hop.** In the faster version, ADD (545 ms) and MUL (246 ms) take most of the time. They come mainly from its dynamic ReLU and coordinate attention. If both cost nothing, about 481 ms would remain, still more than MN05.
- Every output matched the PC's TFLite Micro on the one test window (0 LSB).
- **Speed only.** MN05 and dymn04 were calibrated for int8 on SINS and FSD50K audio, not the usual CochlScene set, so these files are not for detection. An MN04 calibrated the same way ran at the same speed as Strix (307.0 against 306.5 ms, separate run).

## Files

- \`mn05_dymn04.log\`, \`mn05_dymn04.json\`: the 2026-12-08 run (Tyto, Strix, MN05 and both dymn04 versions).
- \`dcache64.log\`, \`dcache64.json\`: the raw board output and the parsed results for the 64 KB data-cache build, including the per-layer profile.
- \`dcache32.log\`, \`dcache32.json\`: the same for the 32 KB data-cache build (\`rsed_c/firmware/variants/dcache32.defaults\`).

To reproduce: export with \`PYTHONPATH=src .venv-export/bin/python -m rsed.export --models mn01 mn02 mn04 --window-seconds 2 --hop-seconds 1 --calib-source neutral --quant int8 --out-dir exports/calib_neutral --report-dir results/tflite_w2s_neutral\`. Then stage the nine models with \`rsed_c/host/stage_models.py\`, build and flash \`rsed_c/firmware\`, and capture the results with \`rsed_c/host/collect_bench.py\` (see \`rsed_c/README.md\`).

## Batched input convolution on ESP32-S3 · 2026-12-08

The stock and packed builds used the same ESP32-S3 at 240 MHz, 64 KiB data cache, PSRAM tensor arena, model bytes and glass-break input. Times are milliseconds per 2 s window for model inference. Each row summarizes 20 warm calls after a separate first call. p95 uses the nearest rank.

| Model | Cores | Median, stock → packed | p95, stock → packed | Median latency reduction | Arena reported by both |
|---|---:|---:|---:|---:|---:|
| Strix 3.4 (MN04) | 1 | 307.2 → 288.1 | 307.2 → 288.1 | 6.2% | 540 KiB |
| Strix 3.4 (MN04) | 2 | 291.2 → 273.1 | 291.3 → 273.3 | 6.2% | 540 KiB |
| MN05 | 1 | 391.8 → 372.3 | 391.8 → 372.3 | 5.0% | 509 KiB |
| MN05 | 2 | 364.2 → 345.6 | 364.3 → 345.6 | 5.1% | 509 KiB |

On one core the first convolution fell from 31.46 to 12.37 ms for Strix and from 31.45 to 12.37 ms for MN05. ESP-NN 1.5.0 uses its general convolution path for this single-channel input. The firmware packs the nine taps into aligned 16-byte patches with zero weights in the unused lanes, and sends a row of 100 patches to the existing SIMD 1×1 implementation. The detector build reserves 1,856 stack bytes in the packing function. The comparison buffer for the 51,200-byte intermediate tensor is allocated in PSRAM during benchmark verification.

For each model, the real fixture produced the expected TFLite Micro output on one and two cores. Eight paired, untimed probes also matched every intermediate byte of the replaced layer and every model output against the original ESP-NN path. The probes were the real fixture, three constant INT8 tensors and four seeded noise tensors. On the Strix 3.4 detector firmware, all 215 feature bytes on each of 32 SINS mixture windows matched PC TFLite Micro on identical quantized inputs.

The largest remaining layer is depthwise convolution 8 on MN04 (25.39 ms) and convolution 6 on MN05 (30.78 ms). Convolution 6 is also expensive on MN04, making it a candidate for a follow-up across both models.

Model SHA-256: Strix \`35ab73f9b1f4a2a9ea7e2605fa30ff27017340d847ee248e94b51024ef8c6550\`, MN05 \`d215415c99294d5519a68d5eed3b9758de3b9b702bce881b9d993a5f39867271\`. MN05 uses the archived speed-test export. To reproduce, stage those models and run the firmware benchmark with \`-D RSED_S3_STEM=OFF\` and \`-D RSED_S3_STEM=ON\`. [Stock serial log](input_conv_stock.log) · [Packed serial log](input_conv_packed.log)

## Pointwise convolution and internal RAM on ESP32-S3 · 2026-12-08

These experiments used the same ESP32-S3, 240 MHz clock, 64 KiB data cache, model files, golden input and PSRAM tensor arena as the input-convolution benchmark above. The optimized input convolution was enabled in every run. Each A/B mode timed 20 warm invocations. Mode 0 was repeated after the other modes in the same firmware and interpreter to check timing drift.

### One-core memory experiments

The ESP-NN workspace API accepted either 512 bytes in internal RAM, enough for layer 6, or 20 KiB, which also moved workspace for larger pointwise layers. Another experiment used the 512-byte workspace and wrote layer 6 into an internal output tile of 64 positions before copying it to PSRAM. The existing kernel writes individual bytes, so this tested whether fewer scattered PSRAM stores would outweigh additional copies and kernel calls.

| Model | Mode | Layer 6 (ms) | Model median (ms) | p95 (ms) |
|---|---|---:|---:|---:|
| MN04 | PSRAM workspace | 22.970 | 288.149 | 288.161 |
| MN04 | 512 B internal workspace | 22.958 | 288.127 | 288.133 |
| MN04 | 20 KiB internal workspace | 22.958 | 287.612 | 287.619 |
| MN04 | 512 B + internal output tile | 24.285 | 289.033 | 289.043 |
| MN05 | PSRAM workspace | 30.771 | 372.481 | 372.492 |
| MN05 | 512 B internal workspace | 30.756 | 372.436 | 372.442 |
| MN05 | 20 KiB internal workspace | 30.762 | 371.240 | 371.249 |
| MN05 | 512 B + internal output tile | 32.080 | 373.672 | 373.680 |

The first three rows for each model use the workspace experiment. The tile rows come from a separate build with their own paired baseline of 287.712 ms for MN04 and 372.394 ms for MN05. Tiling added about 1.3 ms to each model and used a 2,048-byte stack tile. Moving 20 KiB of workspace saved 0.54–1.24 ms per model and saved at most 0.012 ms at layer 6. All eight output probes per mode matched. The firmware optimization uses spatial splitting with the existing ESP-NN worker.

### Two-core spatial split

Layer 6 expands eight input channels into 24 channels on MN04 or 32 on MN05 across 6,400 spatial positions. Stock ESP-NN's two-core pointwise path targets much larger filters, so this layer ran on the caller. The new path gives each core 3,200 contiguous positions and 192 bytes of aligned workspace on its task stack. Both cores call the same SIMD kernel. The tensor arena sizes in the final benchmark are 540 KiB for MN04 and 509 KiB for MN05.

| Model | Layer 6, stock scheduling → split | Whole model median | Whole model p95 | Median reduction |
|---|---:|---:|---:|---:|
| MN04 | 22.965 → 13.322 ms | 271.885 → 262.349 ms | 272.020 → 262.579 ms | 3.5% |
| MN05 | 30.769 → 18.087 ms | 345.252 → 332.461 ms | 345.400 → 332.771 ms | 3.7% |

The paired benchmark matched each split layer tensor and all final outputs on the real fixture, three constant INT8 tensors and four seeded noise tensors. The final firmware passed \`POINTWISE_CHECK\` for the same probes and measured 263.1 ms for MN04 and 333.6 ms for MN05 with two cores. The Strix 3.4 detector reported two active cores. All 215 output bytes matched PC TFLite Micro for each of 32 quantized SINS inputs. Eleven windows from a USB audio stream also matched the individual model path on the board. Model inference including input quantization took a median of 275.8 ms across ten warm windows of that stream.

The detector can opt into the ESP-NN worker with \`-D RSED_DETECT_DUAL_CORE=ON\`. This uses the second core during inference. For a two-core comparison, build \`bench\` with \`-D RSED_S3_POINTWISE_SPLIT=OFF\` and then \`ON\`, holding the staged models and other build settings fixed. [Experiment timings](pointwise_experiments.log) · [Final firmware benchmark](pointwise_split.log)
`;export{e as t};