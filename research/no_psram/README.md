# Strix 4.0 on an ESP32-S3 without PSRAM

This prototype runs the Strix 4.0 detector in the internal RAM of the chip. The goal is to support older chips that have no PSRAM, such as the original ESP32.

**Status on 24 December 2026:** the prototype runs on an ESP32-S3 with its PSRAM turned off. It receives audio over USB. It has no microphone input and no Wi-Fi yet. Nobody has run it on another chip.

## What changes

The released firmware runs the network with TensorFlow Lite Micro and needs 554,584 bytes of working memory. The prototype needs 71,424 bytes.

- `gen.py` turns the `.tflite` file into constant tables and a memory plan.
- `net/net.c` reads the tables and calls ESP-NN directly.
- The first layers run one row at a time. Each layer keeps only the rows that the next layer needs.
- Depthwise layers process 8 channels at a time and write over their input.
- The spectrum is stored as INT8 values instead of 32-bit floats.

## Results

All times are medians on an ESP32-S3 at 240 MHz. One analysis covers the spectrum, the network, and the alert rules.

| Firmware | Working memory | Lowest free internal RAM | Network | One analysis |
|---|---:|---:|---:|---:|
| Released design, with PSRAM | 554,584 B | 246,464 B | 301.7 ms | 347.3 ms |
| `vector` | 71,424 B | 51,932 B | 274.2 ms | 324.3 ms |
| `vector`, 32 KB data cache | 71,424 B | 83,928 B | 274.5 ms | 324.5 ms |
| `plain` | 71,424 B | 51,980 B | 1,375.4 ms | 1,425.4 ms |
| `mac16` | 71,424 B | 40,668 B | 624.9 ms | 675 ms |

The features, scores, and alerts are identical to the released design. The `vector` firmware was compared on 34 recordings with 193 windows. The `plain` and `mac16` firmware were each compared on 12 recordings with 50 windows.

`plain` and `mac16` show what a chip without vector instructions can expect. The ESP32 and the ESP32-S3 have the 16-bit multiplier that `mac16` uses. The ESP32-S2 does not. The times on a real ESP32 are not measured.

## Build it

You need ESP-IDF 6.1, version 1.5.0 of ESP-NN, and a Python environment with RSED, `ai-edge-litert`, `flatbuffers`, and `tflite-micro`. A build of `rsed_c/firmware` downloads ESP-NN to `managed_components/espressif__esp-nn`.

1. Fetch the `dev` branch. `build.sh` takes the released firmware from commit `1130013`.
2. Make the tables:

	```bash
	bash research/no_psram/host.sh rsed_c/firmware/managed_components/espressif__esp-nn
	```

3. Compare the network with TensorFlow Lite Micro on your PC. This step needs the recordings in `results/real_life`, which are not in the repository.

	```bash
	python research/no_psram/check_host.py 1
	```

	The last run reported 447 windows and 0 different.

4. Build a firmware in an empty folder:

	```bash
	bash research/no_psram/build.sh vector /tmp/no-psram
	```

	Replace `vector` with `plain` or `mac16` for the other kernels. Add `cache32` at the end for the 32 KB data cache.

## Limits of the prototype

- The microphone does not start, because its buffer needs PSRAM.
- The USB commands `MEL` and `MODEL` return an empty answer.
- The board keeps 8 past windows for the PC instead of 64.
- The model hash comes from the configuration. The board does not calculate it.
- `gen.py` supports the layers of Strix 4.0 and stops at any other layer. The other detectors are not tested.

## Next steps

1. Calculate the spectrum while the audio arrives, so that the board keeps about 34 KB of audio instead of 128 KB.
2. Move a small microphone buffer to internal RAM.
3. Measure the free RAM with Wi-Fi and TLS.
4. Port the firmware to an original ESP32 and measure it.
