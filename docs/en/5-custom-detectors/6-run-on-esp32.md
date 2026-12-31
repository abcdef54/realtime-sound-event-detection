# Run your detector on an ESP32

[Documentation](../README.md) › Part 5. Custom detectors › Page 6 of 6 · [Tiếng Việt](../../vi/5-custom-detectors/6-run-on-esp32.md)

A custom INT8 detector runs on the ESP32-S3 and can run on other ESP32 chips. It repeats the audio that you store on the board, or takes audio over USB. It cannot use a microphone on the board.

## Use the app

Use this part when you have your own TFLite model, or when no built-in detector runs on your board. The model must take the audio waveform as input. The [custom detector guide](1-choose-a-way.md) describes how to train and package one.

The board must already run an ESP-IDF app, because RSED keeps the bootloader and only replaces the app. If an ESP32-S3 is blank, install a built-in detector first.

**Install the package.** Press **2** and then **F7**.

![Dialog to install a detector with a path field and the demo button](../../images/en/package-install.png)

1. Paste the path of your ZIP file.
2. If you have no package yet, select **Install demo · FP32**. The demo recognizes a 440 Hz tone.

**Convert it to INT8.** Press **8**. Skip this part if your package is already INT8.

![INT8 page with an FP32 model](../../images/en/int8-convert.png)

1. Page **8 INT8**.
2. Select the model.
3. Press **Ctrl+K**.

![Dialog to choose audio for the INT8 conversion](../../images/en/int8-calibration.png)

1. **Demo tone** fits the demo model.
2. For your own model, select **Choose WAV** and use audio like that in the place of use.

**Flash it to the board.**

![INT8 page with a model that is ready to flash](../../images/en/int8-flash.png)

1. Select the INT8 row.
2. Select **Flash model**.
3. After that, **Test this model on page 4** scores it on the PC or on the board.

![Dialog to choose the audio that the board repeats](../../images/en/int8-audio.png)

1. **Demo audio** stores a short test tone on the board.
2. **Choose WAV** stores your own audio.

Then confirm as in [Install a detector on the board](../4-esp32/2-install-a-detector.md#step-3-confirm). Without a computer, the board repeats this audio. A custom INT8 detector cannot use a microphone on the board yet.

## Use the commands

Only a `float32` TFLite model can become INT8. For `--audio`, use audio like that in the place of use.

```text
rsed detectors convert beeps --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8
```

```text
Largest score difference 0.0039 over 4 windows
Converted  beeps_int8
```

Score the INT8 copy on the PC as above to see whether the conversion lowers the score. Then put it on the board. If an ESP32-S3 is blank, install a built-in detector first, because it brings the bootloader.

```text
rsed board install strix_4.0
rsed board install beeps_int8 --audio beeps/test/clip_01.wav
rsed benchmark run beeps/test --model beeps_int8 --board
```

The PC and the board give the same score for the practice data.

```text
PC  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
ESP32  beeps_int8  12 files, 48 s, 12 with labels
  home      9 alerts, 675.0 per hour  ·  found 9/9 events  ·  precision 100%
```

To try the same steps with the demo instead of `beeps`, run these commands.

```text
rsed detectors install demo
rsed detectors convert rsed_demo_tone
rsed board install rsed_demo_tone_int8
```

## Read the result on the board

On page **5**, press **U** and open **Details**.

- **Windows** counts the windows that the board processed. The second number must be higher than the first one.
- **Above threshold** counts the windows where at least one sound reached its threshold. One long sound can fill many windows.

Neither number measures accuracy. To measure it, score a folder on page 4 and select **Run on ESP32**.

## Know the limits

| Limit | Value |
|---|---|
| Source model | 8 MiB |
| INT8 model | 2 MiB |
| Tensor memory | 2 MiB on an ESP32-S3 with octal PSRAM. Other boards use internal RAM, so only small models fit |
| Audio stored on the board | Four million frames in the source file, and 2,097,152 samples after the sample rate conversion, if the app partition has room. A board with a built-in detector of this version has 6 MiB for the program, the model and the audio |

The model must be a mono TFLite waveform model with one input and one output of fixed size, in the layout `NT` or `NTC`. For an ONNX model or a Python detector, export TFLite from your training code. You cannot convert a model by changing its file extension.

This firmware runs the model with TensorFlow Lite Micro and not with [the RSED engine](../8-how-it-works/7-engine.md), because your model can have other layers. It supports these operators: `FULLY_CONNECTED`, `CONV_2D`, `DEPTHWISE_CONV_2D`, `MAX_POOL_2D`, `AVERAGE_POOL_2D`, `MEAN`, `REDUCE_MAX`, `REDUCE_MIN`, `ADD`, `MUL`, `NEG`, `ABS`, `PAD`, `RESHAPE`, `CONCATENATION`, `QUANTIZE`, `SOFTMAX`, `LOGISTIC`, `RELU`, `RELU6` and `HARD_SWISH`. Page 8 names an operator that is not supported.

## Check another board

RSED writes a custom INT8 detector only when all these points are true. Otherwise it stops and changes nothing.

- The board already has an ESP-IDF bootloader and an ESP-IDF app that fit the chip.
- The partition table is at `0x8000` and has a checksum.
- The OTA data names the app that starts, or it is empty. RSED stops while an update still waits for its first check.
- Secure Boot and flash encryption are off.

Keep a [backup](../4-esp32/4-backup-restore-erase.md) so that you can return to the old firmware.

## Why a board with Strix does not accept an INT8 model

The INT8 conversion creates a copy on the PC. The firmware is the program that runs on the board. The Strix 4.0 firmware only runs its own built-in model. To replace Strix with a custom model, use **Flash model** on page 8. Keep a backup of Strix if you want to restore it.

- To test the INT8 copy now, select its row on page 8, press **Enter** and run the demo dataset on the **PC**.
- To test a board that runs Strix 4.0, choose a dataset and `strix_4.0` on page 4. Check the ESP32 and select **Run on ESP32**.
- To measure a custom model, select the INT8 copy that the board runs. After you change the board or its firmware, press **U** on page 5. RSED never replaces firmware without asking.

---

**Previous:** [Install and use your detector](5-install-and-use.md) · **Next:** [App pages and keys](../6-reference/1-app-pages-and-keys.md)
