# Selected Strix 1 FP32 inference latency

12th Gen Intel(R) Core(TM) i7-12700H, WSL, PyTorch 2.11.0+cu128, one CPU thread pinned to logical CPU 0. Each invocation uses one synthetic 2 s mono 32 kHz window. The variants use the same eight inputs in rotation. Within each trial the order is randomized. Each timing has 30 warmup trials.

Waveform timing includes log-mel, the convolutional backbone, pooling, FC1 and the output heads through the required logits. Head timing starts after FC1 and block pooling. Both omit audio capture, thresholding and temporal alert logic. Standardization is absorbed into all heads before timing. Waveform: 600 timed windows per variant. Head: 3000 invocations per variant.

| Backbone | Variant | Waveform p50 ms | p95 ms | Head p50 µs | Head p95 µs | Faster than original, paired windows |
|---|---|---:|---:|---:|---:|---:|
| MN02 | Original | 4.166 | 5.285 | 21.8 | 29.3 | — |
| MN02 | Folded | 4.125 | 5.139 | 8.6 | 12.2 | 56% |
| MN02 | 1B | 4.134 | 5.202 | 9.3 | 10.6 | 57% |
| MN04 | Original | 5.036 | 6.167 | 35.2 | 53.3 | — |
| MN04 | Folded | 4.989 | 6.256 | 9.9 | 14.8 | 53% |

- MN02 1B: 8,389,447 to 8,253,878 convolution and dense MACs per window (1.62% reduction).
- MN02 Folded: 8,389,447 to 8,254,592 convolution and dense MACs per window (1.61% reduction).
- MN04 Folded: 23,110,535 to 22,846,080 convolution and dense MACs per window (1.14% reduction).

Reproduce with `.venv/bin/python scripts/strix_compact_latency.py`. Host latencies apply to this eager PyTorch CPU implementation. The ESP32-S3 deployment uses a different architecture, memory system and runtime.
