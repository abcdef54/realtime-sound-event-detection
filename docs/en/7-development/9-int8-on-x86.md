# Faster INT8 models on x86

[Documentation](../README.md) › Part 7. Development › Page 9 of 10 · [Tiếng Việt](../../vi/7-development/9-int8-on-x86.md)

The host delegate accelerates pointwise convolution with AVX-VNNI dot products and depthwise convolution with AVX2. Both accumulate in 32 bits and apply the per-channel multiplier, the two reference rounding steps and the fused activation clamp. LiteRT runs the other layers with its reference kernels. Each extraction worker owns its interpreter and packed weights.

## Build and use

Run these commands from the repository root on Linux x86-64 with AVX2 and AVX-VNNI. The measured build used GCC 15.2, CMake and ai-edge-litert 2.4.0 in the export environment. CMake fetches six checksum-pinned headers. For an offline build, pass `-DLITERT_SOURCE_DIR=/path/to/LiteRT-v2.4.0` at configure time.

```bash
cmake -S rsed_c/host/int8 -B build/host-int8 -DCMAKE_BUILD_TYPE=Release
cmake --build build/host-int8
export RSED_INT8_DELEGATE="$PWD/build/host-int8/librsed_int8.so"
.venv-export/bin/python -m pytest -q tests/test_int8_delegate.py
.venv-export/bin/python -m rsed build features --recipe strix_3.5 --workers 8
```

The same variable accelerates `rsed real-life run` and `rsed real-life split`, which check 1% of the windows of every recording against TFLite Micro, and study scripts that construct `TFLiteRefFeatureModel`. Standard builds reuse cached windows and run their TFLite Micro spot check on newly extracted rows. Unset the variable to benchmark the reference resolver alone.

## Measurements on the i7-12700H

| Model | Reference, one thread | Delegate, one thread | Reference extraction, 8 workers | Delegate extraction, 8 workers |
|---|---:|---:|---:|---:|
| Study MN04 | 22.50 ms/window | 7.19 ms/window | 21.03 s | 11.39 s |
| Study MN05 | 28.16 ms/window | 8.52 ms/window | 25.92 s | 11.70 s |

The one-thread measurement timed input copy and invocation on 64 identically ordered tensors per model, including constant and random INT8 inputs. The extraction measurement used one run per configuration on 4,608 real windows. It includes worker startup, audio rendering, filtering, log-mel, inference and collection of the features in memory. Timing ended before the TFLite Micro comparison and cache writing. Each model used its own flatbuffer and quantization metadata from the quiet-home study.

For the extraction comparison, call `rsed.build.extract.run` with the MN04 or MN05 feature model and layout, `workers=8` and the `sins_8k_test_mix_w2_h1` table. Select 512 row indices using `np.linspace(0, len(table.rows) - 1, 512, dtype=int)` and pass all window indices belonging to those rows. Set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1` for both runs. The packaged Strix 3.5 model on a smaller sample of 1,152 windows took 11.10 / 7.97 / 7.65 s with 4 / 8 / 12 reference workers and 5.56 / 5.13 / 4.97 s with the delegate.

`rsed real-life run` with Bubo 3.5 on 98 recordings (99.8 minutes), no cached features, one process per recording and eight at a time, one thread each:

| Feature extraction | Time |
|---|---:|
| TFLite Micro only (before) | 69.4 s |
| LiteRT reference kernels + TFLite Micro check | 53.0 s |
| Delegate + TFLite Micro check | 37.0 s |

The features and decision files of the three runs are byte-identical.

## Byte comparisons

- Both study models matched all main and extra reference outputs on all 4,608 windows. TFLite Micro independently reproduced every byte on the 288 windows from every sixteenth selected row.
- The regression tests compare Tyto and Strix 3.5 directly with TFLite Micro and expose intermediate convolution outputs in a copy of the Strix graph to check them before subsequent layers round or clamp them.
- Replaying the model, input and expected output embedded in the archived ESP32-S3 benchmark firmware produced all 118 expected bytes for MN02, 215 for MN04 and 263 for MN05. The board log records zero maximum output difference on that same benchmark fixture. The MN05 firmware fixture uses its own speed-test export. [ESP32-S3 benchmark log](https://github.com/abcdef54/realtime-sound-event-detection/blob/research/research/benchmark_results/esp32s3_latency/mn05_dymn04.log)

---

**Previous:** [Detector examples](8-detector-examples.md) · **Next:** [Find the thresholds for your own place](10-tune-thresholds.md)
