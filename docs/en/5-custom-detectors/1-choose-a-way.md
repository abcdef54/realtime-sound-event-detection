# Choose how to create a detector

[Documentation](../README.md) › Part 5. Custom detectors › Page 1 of 6 · [Tiếng Việt](../../vi/5-custom-detectors/1-choose-a-way.md)

You can add your own detector to RSED. After you install it, you use it in the app, in the `rsed` commands and in Python like a built-in detector.

## Choose a way

| You have | Way |
|---|---|
| Labeled audio and no model | [A. Train a small model](2-train-a-model.md) |
| A `.tflite` or `.onnx` file that takes the audio waveform | [B. Package an existing model](3-package-a-model.md) |
| A model with its own processing, such as log-mel or PyTorch | [C. Write a detector in Python](4-python-detector.md) |

Each kind of detector runs in these places.

| Place | TFLite | ONNX | Python |
|---|---|---|---|
| Audio file, page 3 | Yes | Yes | Yes |
| Score a folder, page 4 | Yes | Yes | Yes |
| Compare, page 7 | Yes | Yes | Yes |
| Microphone of the computer, command `rsed listen` | Yes | Yes | No |
| Microphone of the computer, page 6 | After conversion to INT8 | No | No |
| ESP32 over USB, page 8 | After conversion to INT8 | No | No |
| Microphone on the ESP32, without a computer | No | No | No |

## Try the whole path with the demo

The demo detects a 440 Hz tone. It shows each step without any training.

1. Press **2** and then **F7**. Select **Install demo · FP32** and press **Enter**.
2. Press **4** and then **Ctrl+T**. Choose `rsed_demo_tone` and select **Run on PC**. The demo dataset has two files of one second each. The result is 1 of 1 event and an F1 of 100%.
3. Press **8**. Select the FP32 row, press **Enter** and choose **Demo tone**. RSED installs an INT8 copy.
4. Press **Enter** on the INT8 row to open page 4. Run the demo dataset again on the PC.
5. Press **1** and select **Reset demo** to remove the demo results and the two demo packages. Your own recordings and labels stay.

The score of two generated files says nothing about real sounds.

---

**Previous:** [Control the board from Python](../4-esp32/6-board-python.md) · **Next:** [Train a small model](2-train-a-model.md)
