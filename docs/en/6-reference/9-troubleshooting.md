# Troubleshooting

[Documentation](../README.md) › Part 6. Reference › Page 9 of 10 · [Tiếng Việt](../../vi/6-reference/9-troubleshooting.md)

## Computer and app

| You see | What to do |
|---|---|
| The command `rsed` is not found | Activate the environment again, or use `.venv/bin/rsed` on Linux and `.\.venv\Scripts\rsed.exe` on Windows |
| `_mel` fails to compile during installation | Install the C compiler from the install section. On Windows, set `$env:Path` again and rerun `uv sync` |
| The list has no microphone | Press **F2** to install FFmpeg and allow microphone access for desktop apps. Then press **F5** on page 6 |
| The app plays no sound | Press **F3** to see whether RSED finds `ffplay`. Press **F2** to install FFmpeg |
| `No labeled runs to score` | The recording has no labels. Add them with `rsed review real-life` |
| `Unknown annotation class` | The detector does not have a label from the JSON file. Use the correct [label IDs](3-label-files.md#label-ids) |

The page [Label files](3-label-files.md#check-a-folder) explains the messages about label files.

## ESP32

| You see | What to do |
|---|---|
| `No RSED reply` | The board has no RSED firmware. Install a detector. If you already did, close other programs that use the port |
| The board is not found | Use a USB cable that carries data. Connect it to the native USB port of the chip |
| The connection fails while writing | Hold the **BOOT** button while you connect USB again, then try again |
| The app says that esptool is missing | Run the command that the app shows. The profile `desktop` already includes esptool |
| The board prints `waiting for download` | Unplug the cable and connect it again without holding **BOOT** |
| RSED refuses the board | The chip or the size of the flash is not supported, or the flash is encrypted. See [check your board](../4-esp32/1-prepare-the-board.md#check-your-board) |
| `Expected a matching ESP-IDF bootloader and application` | The board has no bootloader. On an ESP32-S3, install a built-in detector first and then the INT8 detector |
| `No signal` in the microphone test | Check 3V3, GND, the GPIO numbers and the left or right channel |
| `Use GPIO` with a list of numbers | Flash, PSRAM, USB or the boot process uses the pin that you chose. Choose a pin from the list |
| The write was interrupted | Hold **BOOT** while you connect the board and install again, or restore a backup |
| `The board connects when it has Wi-Fi and knows the time` | Check the network with `rsed board wifi`. If the state is `Connected` but there is no line `Clock`, the board cannot reach `pool.ntp.org` |
| `The server did not answer` | Check the name, the port and the firewall of the server. The port must use TLS |
| `The board does not trust the certificate of the server` | The name that you typed must be in the certificate, and the certificate must not be expired. For your own authority, add its certificate with `--ca` |
| `The server did not accept the user name or the password` | Run `rsed board mqtt --server` again with the right login |
| `The server did not confirm the test message` | The server or the network stopped during the test. Check the state with `rsed board mqtt`, then send the test again |
| The server confirms alerts but your program gets none | Allow the user of the board to publish to [both topics](10-mqtt-messages.md#topics) |

## Custom detectors

| You see | What to do |
|---|---|
| `SHA-256 mismatch` | The model file changed after you created the manifest. Create the package again |
| `Missing or undeclared artifacts` | The package has a file that `artifacts` does not list, such as `__pycache__`. Create the package again |
| `Probability outside [0, 1]` | The output has no sigmoid. Add one to the model, or change `score_kind` to `logit` and set new thresholds |
| `Install ONNX Runtime with the onnx extra` | Install again with `--extra onnx` |
| `Unknown annotation class` | A label file uses an ID that is not in the `labels` of the detector |
| `This detector cannot stream live audio` on page 6 | Convert the TFLite model to INT8, or use `rsed listen` |
| The detector alerts all the time | Raise `thresholds`, or add background audio to the training data |

---

**Previous:** [Supported microphones and boards](8-hardware.md) · **Next:** [MQTT messages of the ESP32](10-mqtt-messages.md)
