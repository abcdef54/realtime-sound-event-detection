# Selected Strix 1 FP32 inference latency

12th Gen Intel(R) Core(TM) i7-12700H, WSL, PyTorch 2.11.0+cu128, one CPU thread pinned to logical CPU 0. Each invocation uses one synthetic 2 s mono 32 kHz window. The variants use the same eight inputs in rotation. Within each trial the order is randomized. Each timing has 30 warmup trials.

Waveform timing includes log-mel, the convolutional backbone, pooling, FC1 and the output heads through the required logits. Head timing starts after FC1 and block pooling. Both omit audio capture, thresholding and temporal alert logic. Standardization is absorbed into all heads before timing. Waveform: 600 timed windows per variant. Head: 3000 invocations per variant.

| Backbone | Variant | Waveform p50 ms | p95 ms | Head p50 µs | Head p95 µs | Faster than original, paired windows |
|---|---|---:|---:|---:|---:|---:|
| MN01 | Original | 3.993 | 5.082 | 17.3 | 23.1 | — |
| MN01 | Folded | 4.020 | 5.008 | 7.7 | 11.1 | 50% |
| MN01 | 1B | 3.972 | 4.872 | 8.8 | 9.8 | 56% |
| MN02 | Original | 4.471 | 5.704 | 22.3 | 34.8 | — |
| MN02 | Folded | 4.439 | 5.542 | 8.4 | 13.6 | 53% |
| MN02 | 1B | 4.420 | 5.643 | 9.1 | 11.8 | 55% |
| MN04 | Original | 5.425 | 6.677 | 36.1 | 57.6 | — |
| MN04 | Folded | 5.340 | 6.516 | 10.1 | 16.0 | 58% |
| MN04 | 1B | 5.368 | 6.513 | 9.9 | 12.0 | 57% |

- MN01 1B: 3,755,263 to 3,685,086 convolution and dense MACs per window (1.87% reduction).
- MN01 Folded: 3,755,263 to 3,685,416 convolution and dense MACs per window (1.86% reduction).
- MN02 1B: 8,389,447 to 8,253,878 convolution and dense MACs per window (1.62% reduction).
- MN02 Folded: 8,389,447 to 8,254,592 convolution and dense MACs per window (1.61% reduction).
- MN04 1B: 23,110,535 to 22,844,601 convolution and dense MACs per window (1.15% reduction).
- MN04 Folded: 23,110,535 to 22,846,080 convolution and dense MACs per window (1.14% reduction).

Reproduce with `.venv/bin/python scripts/strix_compact_latency.py --include-mn01`. Host latencies apply to this eager PyTorch CPU implementation. The ESP32-S3 deployment uses a different architecture, memory system and runtime.
