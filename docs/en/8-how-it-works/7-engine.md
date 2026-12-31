# The RSED engine

[Documentation](../README.md) › Part 8. How RSED works › Page 7 of 7 · [Tiếng Việt](../../vi/8-how-it-works/7-engine.md)

An engine is the code that runs a neural network on a chip. RSED has its own engine for the built-in detectors on the ESP32. It is written for this project in C and assembly, and it replaces TensorFlow Lite Micro, which ran the detectors up to version 0.26.0.

For Strix 4.0 on an ESP32-S3, the two compare as follows. The window is 2 seconds long and a new one starts every second.

| | TensorFlow Lite Micro in 0.26.0 | RSED engine |
|---|---:|---:|
| Time for each window, from the audio to the alert | 347.6 ms | **115.5 ms** |
| Time of the network alone | 301.9 ms | **89.5 ms** |
| Working memory of the network | 554,584 bytes in PSRAM | **63,712 bytes in internal RAM** |
| Results | | The same bytes |
| Boards | ESP32-S3 with 16 MB of flash and octal PSRAM | ESP32-S3 with 4 MB of flash or more, with or without PSRAM |

The engine also has a version for the original ESP32. That version has only run in an emulator so far. The emulator shows that the results are correct, but it cannot measure the speed.

This page explains why RSED needs an engine of its own, how it works and how the project knows that its results are right.

## Why RSED has its own engine

TensorFlow Lite Micro can run almost any TFLite model. RSED used it with ESP-NN, a library from Espressif with fast layers for the ESP32-S3. A general engine has two costs that a detector for live audio does not need to pay.

**It keeps whole tensors in memory.** A tensor is the table of numbers between two layers. The first layers of Strix 4.0 have large tensors, because they see the whole window of 2 seconds. Together with the other working data they need 554,584 bytes. The ESP32-S3 has 512 KB of internal RAM, and the system uses a part of it. So the tensors had to stay in PSRAM, which is slower and which many boards do not have.

**It forgets everything after each window.** Two neighboring windows share one second of audio. TensorFlow Lite Micro does not know that, so it calculates the shared second twice.

The RSED engine knows only the networks of the built-in detectors and only this one use: audio that never stops, a window of 2 seconds and a step of 1 second. In exchange, it can avoid both costs.

## What is different

| Question | TensorFlow Lite Micro with ESP-NN | RSED engine |
|---|---|---|
| Which models can it run? | Almost any TFLite model | The networks of the built-in detectors |
| What does it read on the chip? | The `.tflite` file, which it interprets | A network file that is ready for the chip |
| When does it work? | After a window is complete | The first part works on every 10 ms of audio, and the second part at the end of a window |
| What does it keep between two windows? | Nothing | The results of the shared second |
| Where are the tensors? | In PSRAM | In internal RAM |
| Which instructions does it use on the ESP32-S3? | The vector unit, through ESP-NN | The vector unit, with loops for these layers |
| Does it allocate memory? | One block of a size that you estimate | Two blocks. The network file states both sizes |

## Where each engine runs

RSED still uses other engines where they fit better.

| Place | Engine |
|---|---|
| Built-in detectors on the ESP32-S3 and the ESP32 | RSED engine |
| [Custom INT8 detectors](../5-custom-detectors/6-run-on-esp32.md) on the ESP32 | TensorFlow Lite Micro, because your model can have other layers |
| The [Waveform v1](../7-development/7-waveform-firmware.md) and [`bench`](../7-development/6-firmware.md#speed-benchmark) test applications | TensorFlow Lite Micro |
| Built-in detectors on the computer | LiteRT, the TensorFlow Lite of a computer |

## From the model to the network file

The computer and the board use the same model, `features_int8.tflite`. The board does not get this file. The computer converts it to a network file when it installs a detector, and [`network.py`](../../../src/rsed/deployment/network.py) contains the converter. The conversion takes less than a second and needs no compiler.

```mermaid
flowchart LR
	A["features_int8.tflite"] --> B["Join each layer<br/>with its activation"]
	B --> C["Split the network<br/>into two parts"]
	C --> D["Give each tensor<br/>a place in memory"]
	D --> E["Arrange the weights<br/>for the chip"]
	E --> F["Prove the rounding<br/>of each channel"]
	F --> G["Network file"]
```

The converter makes every decision that does not depend on the audio. On the chip, the engine only follows the list of layers. If the converter finds a layer that the engine does not know, or a number that it cannot represent exactly, it stops with an error. A wrong network file never reaches a board.

Each chip has its own arrangement of the weights, which is called a layout.

| Layout | Chip | Arrangement |
|---|---|---|
| `vector` | ESP32-S3 | 16 values of 8 bits next to each other, at an address that is a multiple of 16. One instruction reads all of them |
| `words` | ESP32 | Two values in each 32-bit word, in the order in which the multiplier of this chip reads them |

The network file of Strix 4.0 has 865,408 bytes in the `vector` layout. The model has 969,552 bytes, because it also stores names and other data that the chip does not need.

The file contains the SHA-256 of the model and a checksum. The firmware compares both at each start. If the file does not belong to the detector or is damaged, the board does not start the analysis.

## The first part runs while the audio arrives

A new column of the spectrum is ready every 10 ms. The engine sends each column through the first 13 layers at once and does not wait for the end of the window.

A filter in these layers looks at 3 or 5 neighboring moments. So the engine keeps only the last 3 or 5 rows of the input of each such layer, where one row is one moment. For Strix 4.0, these rows take 24,448 bytes, together with the results that the next window needs again.

```mermaid
flowchart LR
	A["10 ms of audio"] --> B["One column<br/>of the spectrum"]
	B --> C["First 13 layers<br/>keep 3 or 5 rows"]
	C --> D["Results of<br/>this second"]
	D --> E["Current window"]
	D --> F["Kept for<br/>the next window"]
```

The results of the first part belong to the audio and not to a window. When a new window starts, the engine already has the results of its first second, because the previous window ended with that second. Only a few rows at the two ends of a window are different, because the spectrum mirrors the audio there. The engine calculates those rows separately in short extra passes.

You can see the gain in the first window after a start. It has no earlier second to use, and its network takes 118.8 ms instead of 89.5 ms.

## The second part shares one block of memory

After the first 13 layers, the tensors are small. The engine runs the other layers at the end of each window, one after the other, on whole tensors.

All these tensors share one block of 39,264 bytes. The converter knows when each tensor is created and when it is read for the last time, so it gives the same bytes to tensors that never exist at the same time. Some layers write their result over their own input. Between two windows, the free part of the block is the working space of the first part.

Three layers in the middle of Strix 4.0 would need the largest tensors of the second part. The engine runs these three layers row by row too, so these tensors never exist as a whole.

## The loops for each chip

Most of the time goes into three kinds of layers. A 1x1 convolution mixes the channels of one position. A depthwise filter looks at 3x3 or 5x5 neighbors of one channel. A squeeze block multiplies each channel by a factor.

- **ESP32-S3.** The vector unit multiplies 16 pairs of 8-bit numbers and adds the products in one instruction. The loops in [`rsed_net_pie.S`](../../../rsed_c/core/rsed_net_pie.S) load the next values with the same instruction, so the unit rarely waits. The converter also turns the sum of two tensors and the multiplication by a factor into 16-bit multiplications. The chip then calculates 8 of them at once and needs no tables.
- **ESP32.** This chip has no vector unit. It has a 16-bit unit that multiplies, adds and loads a value in one instruction. [`rsed_net_mac16.S`](../../../rsed_c/core/rsed_net_mac16.S) uses it.
- **Every other machine.** [`rsed_net_vector.h`](../../../rsed_c/core/rsed_net_vector.h) and [`rsed_net_kernels.h`](../../../rsed_c/core/rsed_net_kernels.h) contain the same loops in C. The tests on the computer use them.

The weights stay in flash. The engine reads them in the order in which the file stores them. The firmware uses cache lines of 64 bytes, so each access to the flash brings the next weights as well.

## The spectrum has its own code

The firmware up to 0.26.0 calculated the spectrum with the FFT of ESP-DSP. [`rsed_spectrum.c`](../../../rsed_c/core/rsed_spectrum.c) now calculates it, with the innermost loops in assembly for the floating-point unit. It gives the same bytes as before.

It is faster for two reasons:

- The FFT takes two of its steps at a time in the registers of the chip, so it reads and writes each number half as often.
- The code needs no logarithm while audio arrives. A table contains the smallest power for each of the 256 possible bytes, so a few comparisons find the byte.

## Why the results are the same

A network with whole numbers rounds after each layer. TensorFlow Lite rounds twice, first the product with a multiplier of 31 bits and then the shift, and halves go away from zero. A faster way of rounding can change a result by one. That is not acceptable here, because the heads and the thresholds of a detector were made for the exact results.

The engine combines both into one step, with fewer instructions. The converter proves that this gives the same byte:

- For each channel, it calculates the smallest and the largest sum that the weights allow. It then compares the engine with TensorFlow Lite at every point where the result changes. Both never decrease, so the results between two such points are equal too.
- For the sum of two tensors and for the factors of a squeeze block, it compares all 65,536 pairs of input bytes.

This proof runs again for each installation. If it fails, the converter stops.

The project also compares complete results. The tests run on the computer with every change of the code. The checks on a board ran for this version.

| Check | Windows | Different results |
|---|---:|---:|
| C code on the computer against TensorFlow Lite Micro, all 8 detectors, both layouts | 19 for each detector and layout | 0 |
| Network on an ESP32-S3 against TensorFlow Lite Micro, all 8 detectors | 50 for each detector | 0 |
| Complete detector on an ESP32-S3 against version 0.26.0, Strix 4.0 | 5,918 | 0 |
| Complete detector in the emulator of the ESP32 against version 0.26.0, Strix 4.0 | 50 | 0 |

## Where the speed comes from

The times are medians for Strix 4.0 on an ESP32-S3 at 240 MHz, for each second of audio.

| Firmware | Spectrum | Network | Heads and rules | Total |
|---|---:|---:|---:|---:|
| TensorFlow Lite Micro with ESP-NN, version 0.26.0 | 44.0 ms | 301.9 ms | 1.7 ms | 347.6 ms |
| RSED engine without the vector unit | 23.6 ms | 209.8 ms | 1.6 ms | 235.0 ms |
| RSED engine | 24.3 ms | 89.5 ms | 1.7 ms | **115.5 ms** |

- **Vector unit:** 120 ms. The second row of the table uses the loops of the original ESP32 on the ESP32-S3.
- **Shared second:** 29 ms. This is the difference between the network of the first window and of the later ones.
- **Spectrum:** 20 ms.
- **Internal RAM:** The table does not separate this part. The old engine used the vector unit too, but it read and wrote its tensors in PSRAM.

Version 0.26.0 already contained ESP-NN, ESP-DSP and a faster first layer from RSED. Compared with TensorFlow Lite Micro and ESP-NN alone, which took 380.0 ms, the new firmware is 3.3 times as fast. [How RSED became fast enough for the ESP32](4-speed.md) lists every step.

The other detectors have different sizes.

| Detector | Network | Total for each second of audio | Working memory of the network |
|---|---:|---:|---:|
| Strix 4.0 | 89.5 ms | 115.5 ms | 63,712 bytes |
| Strix 3.8 | 89.5 ms | 115.5 ms | 63,712 bytes |
| Strix 3.7 Quiet | 89.0 ms | 114.2 ms | 63,712 bytes |
| Strix 3.6 | 89.5 ms | 115.5 ms | 63,712 bytes |
| Strix 3.5 | 88.9 ms | 113.9 ms | 63,712 bytes |
| Tyto 3.6 | 48.3 ms | 72.2 ms | 39,904 bytes |
| Tyto 3.5 | 48.3 ms | 72.6 ms | 39,904 bytes |
| Bubo 3.5 | 117.2 ms | 142.6 ms | 78,176 bytes |

Each row is the median of 50 windows from 12 recordings on an ESP32-S3 N16R8.

## What the engine cannot do

- It runs only the kinds of layers in the built-in networks: a first layer with 3x3 filters, 1x1 convolutions, 3x3 and 5x5 depthwise filters, sums, averages and squeeze blocks.
- The window of 2 seconds and the step of 1 second are fixed in [`rsed_stream.h`](../../../rsed_c/core/rsed_stream.h).
- It uses one core. The other core runs Wi-Fi, MQTT and USB.
- It needs whole numbers of 8 bits. It cannot run an FP32 model.

If you train a detector with another network, [install it as a custom INT8 detector](../5-custom-detectors/6-run-on-esp32.md).

## Find it in the code

| Part | File |
|---|---|
| Converter, layouts and proofs | [`network.py`](../../../src/rsed/deployment/network.py) |
| Audio to features, every 10 ms | [`rsed_stream.c`](../../../rsed_c/core/rsed_stream.c) |
| Order of the layers, kept rows and shared memory | [`rsed_net.c`](../../../rsed_c/core/rsed_net.c) |
| Loops for the ESP32-S3 | [`rsed_net_pie.S`](../../../rsed_c/core/rsed_net_pie.S) and [`rsed_net_vector.h`](../../../rsed_c/core/rsed_net_vector.h) |
| Loops for the ESP32 | [`rsed_net_mac16.S`](../../../rsed_c/core/rsed_net_mac16.S), [`rsed_net_glue.h`](../../../rsed_c/core/rsed_net_glue.h) and [`rsed_net_kernels.h`](../../../rsed_c/core/rsed_net_kernels.h) |
| Spectrum | [`rsed_spectrum.c`](../../../rsed_c/core/rsed_spectrum.c) and [`rsed_spectrum_fpu.S`](../../../rsed_c/core/rsed_spectrum_fpu.S) |
| Connection to the firmware | [`engine.h`](../../../rsed_c/firmware/main/engine.h) |
| Checks on the computer | [`check_net.py`](../../../rsed_c/tests/check_net.py) and [`check_stream.py`](../../../rsed_c/tests/check_stream.py) |

[Build the ESP32 firmware](../7-development/6-firmware.md) has the commands for a build and for these checks.

---

**Previous:** [How a detector gets onto the ESP32](6-flashing.md) · **Next:** [Contents](../README.md)
