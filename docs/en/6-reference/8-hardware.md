# Supported microphones and boards

[Documentation](../README.md) › Part 6. Reference › Page 8 of 10 · [Tiếng Việt](../../vi/6-reference/8-hardware.md)

This page lists what RSED works with, how each part was tested, and what it does not support. The steps are in [Use a microphone on the ESP32](../4-esp32/3-board-microphone.md#step-1-connect-a-microphone-to-the-board) and [Listen for hours](../2-app/5-live-listening.md#listen-for-hours). The commands `rsed listen` and `rsed board mic` have the same limits.

| Mark | Meaning |
|---|---|
| **Tested** | Ran on real hardware with the result described here |
| **Simulated** | The code ran in a test without the real device. Try it before you rely on it |
| **Not supported** | RSED refuses it, or it has no effect |

## Choose a setup

| You have | Listen with | Run on |
|---|---|---|
| A computer with a microphone | The microphone of the computer | PC |
| A computer with a microphone and an ESP32 | The microphone of the computer | PC or ESP32 |
| An ESP32 with a microphone module | ESP32 microphone | PC or ESP32 |
| An ESP32 with a microphone module, away from the computer | Nothing to choose. The ESP32 listens when it has power | ESP32 |
| An ESP32 and no microphone at all | Use recordings on page 3, or the sample clips | PC or ESP32 |

The combinations work with these detectors:

| Listen with | Run on | Built-in detectors | Custom waveform models |
|---|---|---|---|
| Computer | PC | Yes | Yes |
| Computer | ESP32 | Yes | Yes, after [Flash model](../5-custom-detectors/6-run-on-esp32.md#use-the-app) |
| ESP32 | PC | Yes | Yes, while the board runs a built-in detector |
| ESP32 | ESP32 | Yes | **Not supported** |
| ESP32 without a computer | ESP32 | Yes | **Not supported**. The board repeats the audio clip in its flash |

## Microphones of the computer

RSED uses every input that FFmpeg lists, such as a laptop microphone, a USB microphone or a headset.

| System | State |
|---|---|
| Windows 10 and 11 | Simulated |
| WSL 2 with `ffmpeg.exe` from Windows | Tested for the list of inputs. Simulated for recording |
| Linux with PulseAudio, PipeWire or ALSA | Simulated |
| macOS | Simulated |

Not supported: two microphones at the same time, network cameras and phones, and the sound that the computer itself plays.

## Boards for the built-in detectors

| Board | State |
|---|---|
| ESP32-S3 **N16R8**: 16 MB flash, 8 MB octal PSRAM | Tested |
| ESP32-S3 with 4 or 8 MB of flash and octal PSRAM, such as N8R8 or the Seeed XIAO ESP32S3 Sense | Supported. The firmware and its flash layout were tested on an N16R8 |
| ESP32-S3 with quad PSRAM or without PSRAM, such as N8R2, N8 or N16 | Supported. The firmware does not use PSRAM and was tested on an N16R8 with its PSRAM off |
| ESP32 with two cores and 4 MB of flash or more | Experimental. The firmware gives the right results in an emulator. It has never run on a real board, so its speed, microphone and Wi-Fi are unknown |
| ESP32-S3 with octal flash, such as N32R8V | Not supported |
| ESP32 with one core, S2, C2, C3, C5, C6, C61, H2, P4 | Not supported |

The app checks the chip, the flash and the PSRAM before it writes. It refuses the boards that are not supported. On an ESP32-S3, connect the **native USB port** of the board. Its USB-to-UART port cannot talk to the detector firmware. On an original ESP32, the firmware uses the USB-to-UART port.

All kinds of boards run the same detector and give the same results. They differ in the memory for the time when the computer or the network is busy.

| | With octal PSRAM | Without it |
|---|---|---|
| Audio that waits for the analysis or for the app | 41 seconds | 1.3 seconds |
| Results that wait for the app | 64 | 8 |
| Alerts that the board sends to an MQTT server in one group | 16 | 4 |
| Alerts in flash | About 8,000 | About 8,000 |

Custom INT8 models run on more chips. See [Flash a standalone model](../5-custom-detectors/6-run-on-esp32.md#use-the-app).

## Microphones on the ESP32

The board reads one microphone at 32 kHz.

| Microphone | State |
|---|---|
| I2S with 24-bit samples in 32-bit slots, such as INMP441 or ICS-43434 | Tested with a real microphone module. The board listened for almost 9 hours and lost no audio |
| PDM, such as SPM1423 | The input is tested with a signal that the chip sent to its own data pin. It has **not** been tested with a real microphone |
| Analog modules, such as MAX4466, MAX9814 or KY-037 | Not supported |
| Boards with an audio codec, such as ESP32-S3-BOX | Not supported |
| Microphones that need an MCLK signal, TDM and microphone arrays | Not supported |
| USB microphone connected to the ESP32 | Not supported |

In the I2S test the recorded audio matched the source within one step of 16 bits. The alerts from the board's own input equaled the alerts from a USB replay of the same audio. Use **Test microphone** to check your module.

On an ESP32-S3, use GPIO 1 to 18, 21, 38 to 42, 47 or 48. On an original ESP32, use GPIO 4, 5, 13, 14, 18, 19, 21 to 23, 25 to 27, 32 or 33. For the data pin, you can also use GPIO 34 to 36 and 39. The other pins serve the flash, the PSRAM, USB, the serial console or the boot mode.

## Alerts

| Output | State |
|---|---|
| Sound and notification on Windows through WSL 2 | Windows accepted the notification and ran the sound player without volume. Press **Try it** in **Alerts** (Ctrl+N) to see and hear them |
| Sound and notification on Windows, Linux and macOS | Simulated |
| Banner in the app and alert log | Tested |
| GPIO of the ESP32, high or low during an alert | The level of the pin is tested. No lamp or buzzer was connected |
| Passive buzzer, or an RGB LED such as the one on GPIO 48 of many boards | Not supported. Both need a signal, not a level |
| Alerts of the ESP32 to an [MQTT server](../4-esp32/5-board-commands.md#step-7-send-the-alerts-to-an-mqtt-server) over Wi-Fi | Tested with Mosquitto 2.1 on a local network. The alerts survived a stopped server, a lost network and a restart of the board. No test has run for a full day yet |
| Bluetooth, email and phone messages | Not supported |

A GPIO can drive an LED through a resistor. Use a transistor or a module for an active buzzer or a relay.

## ESP32 without a computer

[How the board works alone](../8-how-it-works/5-board-alone.md) explains the complete path from flashing to unplugging.

| Question | Answer |
|---|---|
| When does it listen? | Whenever it has power, after you save its microphone once |
| Which rule does it use? | The profile and the silenced sounds of the last session with the ESP32 microphone |
| What does it keep? | About 8,000 alerts, or about 4,000 with an MQTT server, also without power. It keeps no audio |
| When are the alerts lost? | When the flash area is full, new alerts replace the oldest ones. Another detector with other sounds or profiles drops them. The command `rsed board erase` clears them |
| What happens when the firmware hangs? | [The watchdog restarts the board](../8-how-it-works/5-board-alone.md#what-happens-when-the-firmware-hangs) after 10 seconds, and the board listens again |
| Does the app restart it? | Only to install, back up, restore or erase firmware. It saves the alerts to the alert log first |
| How does it know the time? | From the internet, when it has Wi-Fi. Without Wi-Fi, it counts the seconds since power-on, and the computer turns them into a date. After a power cut, the time of the earlier alerts is then unknown |
| What pauses it? | Audio from the computer. The board listens again 10 seconds after the last request |

## Safety

RSED misses some sounds and reports some that did not happen. Do not use it as the only fire, medical or burglar alarm. Compare the detectors on [the scores page](5-result-files.md).

## What was tested

The commands and examples of this documentation ran on WSL 2 on 19 December 2026.

| Part | Tested | Not tested |
|---|---|---|
| Computer | Commands, app and Python examples on WSL 2 | The commands for Windows and macOS were not run again |
| Microphone of the computer | A simulated microphone | A real microphone |
| Board | Commands, Python examples and the ESP-IDF build on one ESP32-S3 N16R8. The firmware for 4, 8 and 16 MB of flash, with and without PSRAM, on the same board | Other modules of the ESP32-S3. The original ESP32 outside of an emulator. The images for custom INT8 detectors on other chips, which were built but never ran |
| Microphone on the board | One I2S microphone module, and the PDM input with a signal from the chip itself | A PDM microphone |
| Wi-Fi and MQTT | One ESP32-S3 with a Mosquitto server and its own certificate. The network was off for 20 minutes | A run of 24 hours, a power cut while the board sends, and a full connection to a server with a public certificate |
| Alert pin | The level of the pin | A lamp, a buzzer or a relay |
| Custom detector | `beeps` on the PC and `beeps_int8` on the PC and on the board | The installation command for training, which was checked with `--dry-run` only |

---

**Previous:** [Detectors and scores](7-detectors-and-scores.md) · **Next:** [Troubleshooting](9-troubleshooting.md)
