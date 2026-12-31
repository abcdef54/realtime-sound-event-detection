# Prepare the ESP32-S3

[Documentation](../README.md) › Part 4. ESP32-S3 › Page 1 of 6 · [Tiếng Việt](../../vi/4-esp32/1-prepare-the-board.md)

Read this page before you connect a board for the first time. [Install RSED on the computer](../1-get-started/2-installation.md) first.

## Check your board

Boards differ. Read the text on the ESP32 module or the shop page to find the chip and the size of the flash.

| Your board | Built-in detectors, such as `strix_4.0` | Custom INT8 detectors |
|---|---|---|
| ESP32-S3 with 4 MB of flash or more, with or without PSRAM | Yes, also when the board is blank | Yes |
| ESP32, the original chip with two cores and 4 MB of flash or more | Experimental. This firmware has only run in an emulator | Possible. See [install an INT8 detector](../5-custom-detectors/6-run-on-esp32.md#use-the-app) |
| ESP32 with one core, S2, C2, C3, C5, C6, C61, H2, P4 | No | Possible. See [install an INT8 detector](../5-custom-detectors/6-run-on-esp32.md#use-the-app) |

RSED reads the chip, the flash and the PSRAM before it writes, and it chooses the firmware for them. If no firmware fits, RSED stops and changes nothing.

PSRAM is extra memory on some modules. A built-in detector gives the same results with and without it. On an ESP32-S3 with **octal** PSRAM, such as the N16R8, the board keeps 41 seconds of audio and the last 64 results while the computer is busy. The other boards keep 1.3 seconds and the last 8 results.

The [page about microphones and boards](../6-reference/8-hardware.md) says which parts were tested on real hardware.

## Connect the board and find the port

1. Use a USB cable that carries data. On an ESP32-S3, connect it to the **native USB port** of the chip, often marked `USB`. On a board with two ports, the port marked `UART` or `COM` does not work for the built-in detectors. An original ESP32 has only a port with a USB adapter chip, and RSED uses that one.
2. Close programs that use the port, such as Arduino IDE, a serial monitor or another RSED window.
3. With an ESP32 on its native USB port, RSED finds the port. Find the port name yourself only for a USB adapter.

| System | How to find the port | Example |
|---|---|---|
| Windows | **Device Manager → Ports** | `COM8` |
| Linux | `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| macOS | `ls /dev/cu.usbmodem*` | `/dev/cu.usbmodem101` |
| WSL 2 | [Forward USB from Windows to WSL](../7-development/6-firmware.md#forward-usb-to-wsl-2), then do the same as on Linux | `/dev/ttyACM0` |

The names in this table are for the native USB port. The adapter of an original ESP32 usually appears as `/dev/ttyUSB0` on Linux and as `/dev/cu.usbserial` with a number on macOS. In the app, press **O** on page 5 and choose it.

If Linux denies access to the port, find the group that owns it with `ls -l /dev/ttyACM0` and your own groups with `id`. Add your account to that group and log in again. On Ubuntu the group is usually `dialout`, so run `sudo usermod -aG dialout "$USER"`.

## Connection in the app

Open page **5**. The app finds one board on its native USB port and connects again after you unplug it. Choose **Automatic connection** under **O** to return to this behavior.

With several boards, press **O**. The list shows what each board runs, its port and the end of its ID. The app remembers the board that you choose, even when its port changes. For a USB adapter, choose or enter its port.

On WSL 2, the app can attach the board for you. It needs usbipd-win on Windows and a board that you shared once, as [Forward USB to WSL 2](../7-development/6-firmware.md#forward-usb-to-wsl-2) describes. Windows cannot use the port while WSL has it.

## Know this before you write

- A detector replaces the program on the board.
- RSED offers to back up the whole flash first. This takes about 90 seconds for a 16 MB board.
- Keep the USB cable and the power connected until RSED says that it finished.

## Choose how to work with the board

| Way | Use it when | Read |
|---|---|---|
| App | You install for the first time and want to see each step | [Install a detector on the board](2-install-a-detector.md) |
| `rsed` commands | You install on many boards or write a script | [Control the board with commands](5-board-commands.md) |
| Python | You want to control the board from your own program | [Control the board from Python](6-board-python.md) |
| ESP-IDF | You want to change the firmware | [Build the ESP32 firmware](../7-development/6-firmware.md) |

---

**Previous:** [Use RSED from Python](../3-commands-and-python/2-python.md) · **Next:** [Install a detector on the board](2-install-a-detector.md)
