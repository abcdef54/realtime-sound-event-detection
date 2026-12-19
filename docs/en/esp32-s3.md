# Install and use a detector on the ESP32-S3

[Tiếng Việt](../vi/esp32-s3.md)

Follow this guide to put a detector on an ESP32-S3, compare the board with the computer, connect a microphone and let the board listen without a computer.

Install RSED on the computer first, with the [install section of the computer guide](test-on-computer.md#install). Then read [before you start](#before-you-start) and choose a way.

| Way | Use it when |
|---|---|
| [A. Use the app](#a-use-the-app) | You install for the first time and want to see each step |
| [B. Use the `rsed` commands](#b-use-the-rsed-commands) | You install on many boards or write a script |
| [C. Use the Python API](#c-use-the-python-api) | You want to control the board from your own program |
| [D. Build with ESP-IDF](#d-build-the-firmware-with-esp-idf) | You want to change the firmware |

## Before you start

### Check your board

Boards differ. Read the text on the ESP32 module or the shop page to find the chip, the flash and the PSRAM.

| Your board | Built-in detectors, such as `strix_4.0` | Custom INT8 detectors |
|---|---|---|
| ESP32-S3 **N16R8** (16 MB flash, 8 MB octal PSRAM) | Yes, also when the board is blank | Yes |
| ESP32-S3 with other flash or PSRAM | No | Possible. See [install an INT8 detector](#install-an-int8-detector-on-another-board) |
| ESP32, S2, C2, C3, C5, C6, C61, H2, P4 | No | Possible. See [install an INT8 detector](#install-an-int8-detector-on-another-board) |

RSED reads the chip, the flash and the PSRAM before it writes. If the board does not fit, RSED stops and changes nothing.

The [page about microphones and boards](hardware.md) says which parts were tested on real hardware.

### Connect the board and find the port

1. Use a USB cable that carries data. Connect it to the **native USB port** of the chip, often marked `USB`. On a board with two ports, the port marked `UART` or `COM` does not work for the built-in detectors.
2. Close programs that use the port, such as Arduino IDE, a serial monitor or another RSED window.
3. Find the port name if you have more than one board. With one board, RSED finds the port.

| System | How to find the port | Example |
|---|---|---|
| Windows | **Device Manager → Ports** | `COM8` |
| Linux | `ls /dev/ttyACM*` | `/dev/ttyACM0` |
| macOS | `ls /dev/cu.usbmodem*` | `/dev/cu.usbmodem101` |
| WSL 2 | [Forward USB from Windows to WSL](../../rsed_c/README.md#forward-usb-to-wsl-2), then do the same as on Linux | `/dev/ttyACM0` |

If Linux denies access to the port, find the group that owns it with `ls -l /dev/ttyACM0` and your own groups with `id`. Add your account to that group and log in again.

### Know this before you write

- A detector replaces the program on the board.
- RSED offers to back up the whole flash first. This takes about 90 seconds for a 16 MB board.
- Keep the USB cable and the power connected until RSED says that it finished.

## A. Use the app

Open the app with this command.

```text
rsed tui --lang en
```

In each picture, the numbers in red circles match the numbers in the explanation. The pictures use a simulated board on port `COM8`, so your port and measurements differ.

### Step 1. Check the connection

Press **5** and then **U**.

![ESP32 page when the board has no RSED firmware](../images/en/esp32-new.png)

1. Page **5 ESP32**.
2. The port in use. **Automatic** means that the app finds the board.
3. **U Check board** reads the board again.
4. **O Edit port** chooses another port when you have several boards.
5. The state of the board. A new board, or a board with other firmware, does not reply. This is normal. Continue with step 2.

### Step 2. Choose a detector to install

Press **2**. Move to a row and press **F**.

![Detectors page with the ESP32 column and the button to flash](../images/en/esp32-choose.png)

1. The detector to install. If you do not know which one to choose, use `strix_4.0`.
2. The **ESP32** column says which detectors the board can run. **Can install** means that the app has the firmware.
3. **F** checks the board and then asks before it writes.

### Step 3. Confirm

The board restarts so that the app can check the chip and the flash. If the board is blank, you see this dialog.

![Confirmation to write the detector to a blank board](../images/en/esp32-confirm.png)

1. Read what the app will write and the name of the port.
2. Select **Flash model**.

If the board has a program that this computer has no backup of, you see this dialog instead.

![Question to back up the current firmware](../images/en/esp32-backup.png)

1. **Yes, back up** copies the flash to the computer and then installs. Choose this if you still need the old program.
2. **No backup** installs at once. You cannot get the old program back.

### Step 4. Wait until it finishes

![App writing the firmware with the current step](../images/en/esp32-writing.png)

1. The current step and the elapsed time. Do not unplug the cable.

![Dialog that says the detector is on the board](../images/en/esp32-done.png)

1. The app reads the name and the hash of the detector from the board before it reports success. Press **Esc** to close.

### Step 5. See what the board runs

Press **5**.

![ESP32 page when the board runs Strix 4.0](../images/en/esp32-info.png)

1. The detector, memory, profiles and sounds, as the board itself reports them.
2. **Details** shows or hides the full list.
3. **Back up firmware** copies the whole flash to the computer.
4. **Backups and restore** opens the list of backups. See [step 11](#step-11-restore-old-firmware).
5. **Erase board** erases the whole flash. See [step 12](#step-12-erase-the-board).

### Step 6. Compare the board with the computer

Press **3**, select a recording and press **B**. If you have no recording, choose a bundled sample.

![Recordings page where PC and ESP32 alerts match](../images/en/esp32-compare.png)

1. The recording goes to the board over USB. The board needs no microphone in this step.
2. **B Run PC + ESP32** runs the detector on both.
3. The speed of the board. `347.90/1000 ms` means that the board needs about 348 ms for each second of audio.
4. Each row compares one alert. **Match** means that both sides alerted for the same sound at the same time.

### Step 7. Connect a microphone to the board

Skip steps 7 to 10 if you only replay recordings. Use a digital I2S or PDM microphone module, such as INMP441. Analog modules such as MAX4466 or KY-037 do not work.

Disconnect the power of the board and then connect the wires. This table is a suggestion. You can use other GPIOs, because the app lets you enter the numbers.

| Pin of an I2S microphone | Connect to | Pin of a PDM microphone | Connect to |
|---|---|---|---|
| VDD | 3V3 | VDD | 3V3 |
| GND | GND | GND | GND |
| SCK or BCLK | GPIO 4 | CLK | GPIO 42 |
| WS or LRCL | GPIO 5 | DAT | GPIO 41 |
| SD or DOUT | GPIO 6 | | |
| L/R | GND | | |

If your board has a microphone, use the pin numbers from its circuit diagram. On an ESP32-S3 N16R8 you can use GPIO 1 to 18, 21, 38 to 42, 47 and 48.

To switch on a lamp or a buzzer when the board alerts, connect one more GPIO, such as GPIO 7. Connect an LED through a resistor. For a buzzer or a relay, use a transistor or a driver module.

### Step 8. Enter the pins of the microphone

Connect the board again. Press **6**.

![Live mic page after choosing the ESP32 microphone for the first time](../images/en/esp32-mic-select.png)

1. Under **Listen with**, choose **ESP32 microphone**.
2. The app says that the pins are not set.
3. Press **Ctrl+B** to open the settings.

![ESP32 microphone dialog with the type, the GPIO pins and the test result](../images/en/esp32-mic-pins.png)

1. Choose the type of microphone.
2. Enter the GPIO of each wire. The next two fields are the word select pin and the data pin.
3. Enter the alert GPIO if you connected a lamp or a buzzer.
4. Select **Test microphone** and clap near the microphone.
5. The result of the test. If it says that there is no signal, check the wires, the GPIO numbers and the channel.
6. Select **Save**. The board keeps these settings without power.

### Step 9. Listen with the microphone of the board

![Live mic page with the ESP32 microphone and the detector on the ESP32](../images/en/esp32-mic-listen.png)

1. **Listen with** is **ESP32 microphone**.
2. **Run on** is **ESP32**. Choose **PC** if the computer should run the detector.
3. Press **R** to start and **Esc** to stop.
4. The number of alerts that the board heard without the computer.
5. **Ctrl+E Alert log** opens the list of alerts.

### Step 10. Let the board listen without a computer

1. Finish step 8 and listen once in step 9. The board remembers the profile and the sounds that you chose.
2. Connect the board to a USB charger. It starts to listen when it has power. The alert pin goes high when the board alerts.
3. To read the alerts, connect the board to the computer **without cutting its power**. Then open page 6, press **Ctrl+E** and select **Read from ESP32**.

![Alert log with the button Read from ESP32](../images/en/esp32-mic-log.png)

1. **Read from ESP32** moves the alerts from the board to the log on the computer.

The board keeps the last 256 alerts in RAM and keeps no audio. The alerts are lost when the power goes off. To keep them, connect a second power source before you move the USB cable. Check the documentation of your board to see whether it accepts two power sources at the same time.

### Step 11. Restore old firmware

On page **5**, select **Backups and restore**.

![List of firmware backups on the computer](../images/en/esp32-backups.png)

1. Choose a backup by name and time. **This board** means that the backup belongs to the connected board.
2. Press **Enter** to restore it.
3. **Delete** deletes the copy on the computer. The board does not change.

![Confirmation to restore firmware](../images/en/esp32-restore.png)

1. Check the name of the detector, the time and the port.
2. Select **Restore firmware**.

You can only restore a backup to the board that it came from.

### Step 12. Erase the board

Use this step to start from zero. On page **5**, select **Erase board**.

![Confirmation to erase the whole flash](../images/en/esp32-erase.png)

1. This removes the bootloader, the app, the detector and the microphone settings.
2. Select **Erase board** to confirm.

To use an N16R8 board again, go back to step 2. For other boards the app has no bootloader. Back them up before you erase them.

### Install an INT8 detector on another board

Use this part when you have your own TFLite model, or when your board is not an N16R8. The model must take the audio waveform as input. The [custom detector guide](custom-detector.md) describes how to train and package one.

The board must already run an ESP-IDF app, because RSED keeps the bootloader and only replaces the app. If an N16R8 board is blank, install a built-in detector first.

**Install the package.** Press **2** and then **F7**.

![Dialog to install a detector with a path field and the demo button](../images/en/package-install.png)

1. Paste the path of your ZIP file.
2. If you have no package yet, select **Install demo · FP32**. The demo recognizes a 440 Hz tone.

**Convert it to INT8.** Press **8**. Skip this part if your package is already INT8.

![INT8 page with an FP32 model](../images/en/int8-convert.png)

1. Page **8 INT8**.
2. Select the model.
3. Press **Ctrl+K**.

![Dialog to choose audio for the INT8 conversion](../images/en/int8-calibration.png)

1. **Demo tone** fits the demo model.
2. For your own model, select **Choose WAV** and use audio like that in the place of use.

**Flash it to the board.**

![INT8 page with a model that is ready to flash](../images/en/int8-flash.png)

1. Select the INT8 row.
2. Select **Flash model**.
3. After that, **Test this model on page 4** scores it on the PC or on the board.

![Dialog to choose the audio that the board repeats](../images/en/int8-audio.png)

1. **Demo audio** stores a short test tone on the board.
2. **Choose WAV** stores your own audio.

Then confirm as in step 3. Without a computer, the board repeats this audio. A custom INT8 detector cannot use a microphone on the board yet.

## B. Use the `rsed` commands

The commands find the port. With several boards, add `--port COM8` or `--port /dev/ttyACM0`. A command asks before it writes. In a script, add `--yes` to skip the question.

### Step 1. Install a detector

```text
rsed board install strix_4.0
```

For a blank board and `--yes`, the command prints this.

```text
ESP32-S3  16 MB flash  /dev/ttyACM0
The flash is blank.
  · Identify chip and read protection settings
  · Check current flash against backup
  · Write detector firmware
  · Write bootloader and partition table
  · Verify written sectors
  · Confirm the detector starts
strix_4.0 runs on the ESP32.
```

If the board has a program that this computer has no backup of, the command backs it up and then writes. Add `--no-backup` to skip the backup.

### Step 2. See what the board runs

```text
rsed board info
```

```text
Runs        Strix 4.0
Port        /dev/ttyACM0
Profiles    home, hospital
Sounds      explosion, glass_break, scream, alarm, baby_cry, siren, dog_bark, adult_cry
Microphone  not set up
New alerts  0
```

### Step 3. Compare the board with the computer

Run the sample on the computer and then replay it on the board.

```text
rsed real-life prepare --sample glass_break --parts 1
rsed real-life run glass_break
rsed real-life board glass_break
```

This line means that every alert starts at the same time on the board and on the computer. Look at the number of `onsets` for each profile.

```text
1/1 glass_break: 9 windows, features differ in 4, home: vs PC 0 decisions / 0 onsets, hospital: vs PC 1 decisions / 0 onsets
```

To score a whole folder on the board, [prepare the folder `sounds`](test-on-computer.md#prepare-a-test-folder) and use this command.

```text
rsed benchmark run sounds --board
```

```text
ESP32  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
```

On the computer, the `hospital` profile has 5 alerts for the same folder. The spectrum and the network on the board have small rounding differences, so a score very close to the threshold can give another result.

### Step 4. Set up the microphone and the alert pin

Connect the wires as in [step 7 of part A](#step-7-connect-a-microphone-to-the-board).

```text
rsed board mic --type i2s --clk 4 --ws 5 --din 6 --gain 20 --test
rsed board mic --alert-pin 7 --hold 5 --test-alert
rsed board mic
```

The first command saves the pins of the microphone and listens for 3 seconds. The second one saves the alert pin and switches it on for 2 seconds. The last one prints the saved settings.

```text
Microphone  I2S, clock 4, word select 5, data 6, left channel, gain 20 dB
Alert pin   GPIO 7, high for 5 s
```

For a PDM microphone, use `--type pdm --clk 42 --din 41`. If the L/R pin is connected to 3V3, add `--channel right`.

### Step 5. Listen with the microphone of the board

```text
rsed listen --mic board --on board
```

Press **Ctrl+C** to stop. Use `--on pc` instead of `--on board` if the computer should run the detector. Add `--save alerts` to keep the audio around each alert.

After that you can connect the board to a charger and let it listen alone. To read the alerts that it heard, connect it to the computer without cutting its power and run this command.

```text
rsed board alerts
```

### Step 6. Back up, restore and erase

```text
rsed board backup
rsed board backups
rsed board restore 20261219T140708Z
rsed board erase
```

`rsed board backups` prints the name of each backup. Use the first part of the name in the `restore` command. If you changed the microphone settings after the backup, `restore` stops and tells you to add `--all`. This option also returns the old settings.

Backups are in `RSED/firmware-backups` in your home folder. A backup can contain a Wi-Fi password from the old firmware, so do not put it in Git.

### Step 7. Install an INT8 detector

An INT8 detector needs a board with a bootloader. If your ESP32-S3 N16R8 is blank, run `rsed board install strix_4.0` first.

```text
rsed detectors install demo
rsed detectors convert rsed_demo_tone
rsed board install rsed_demo_tone_int8
```

For your own detector, replace `demo` with the path of the ZIP file and use its ID in the other commands. Add `--audio clip.wav` to the `convert` command, where `clip.wav` is audio like that in the place of use. Add `--audio clip.wav` to the `install` command to choose the audio that the board repeats.

## C. Use the Python API

The module `rsed.board` takes the same steps as the app and the `rsed board` commands. With several boards, replace `"auto"` with the port name.

### Step 1. Install a detector

**This code writes to the board.** `confirm` receives information about the board before the write. Return `False` to stop.

```python
from rsed import board

def ask(state):
	print("Port", state["port"], "· blank:", state["blank"], "· backup:", state["folder"] or "none")
	return input("Write to this board? (y) ") == "y"

info = board.install("strix_4.0", "auto", confirm=ask, progress=print)
print(info["detector"], "runs on", info["serial_port"])
```

```text
Strix 4.0 runs on /dev/ttyACM0
```

If `ask` returns `False`, `board.install` raises `board.Cancelled`.

### Step 2. Send audio to the board

```python
from rsed import board
from rsed.audio import load_audio, to_int16
from rsed.samples import SAMPLES

pcm = to_int16(load_audio(SAMPLES["glass_break"], 32000))
with board.connect() as esp32:
	info = esp32.info()
	windows = esp32.stream(pcm)

for number, window in enumerate(windows):
	for profile, onset, fired in zip(info["sites"], window.onset, window.fired):
		if onset:
			print(number + 2, "s", profile, [name for name, on in zip(info["hazards"], fired) if on])
```

```text
6 s home ['glass_break']
6 s hospital ['glass_break']
```

The board takes 32 kHz mono audio as 16-bit integers. The first window ends at second 2 and the next windows follow every second.

### Step 3. Set up the microphone and read the alerts

```python
from dataclasses import replace

from rsed import board
from rsed.reallife.board_mic import level

with board.connect() as esp32:
	settings = replace(esp32.settings(), source="i2s", clk=4, ws=5, din=6, gain_db=20, alert_pin=7, hold_s=5)
	esp32.apply(settings, save=True)
	print("Peak level:", level(esp32, settings))

print(board.read_alerts(), "new alerts")
```

`level` listens for a few seconds and returns the highest amplitude. 0 means no signal. `board.read_alerts()` writes the alerts to `alerts.csv` in the workspace.

### Step 4. Receive live alerts from the microphone of the board

```python
import time

from rsed import board

with board.connect() as esp32:
	sounds = esp32.info()["hazards"]
	reply = esp32.live(restart=True)
	end = time.monotonic() + 20
	while time.monotonic() < end:
		reply = esp32.live(reply.window + len(reply.windows), reply.block)
		for window in reply.windows:
			if window.onset[0]:
				print([name for name, on in zip(sounds, window.fired[0]) if on])
		time.sleep(0.5)
```

This example listens for 20 seconds. Index `0` is the first profile in `info["sites"]`, which is `home`.

### Step 5. Back up and restore

**The last line writes to the board.**

```python
from rsed import board

board.backup(progress=print)
copies = board.backups()
for copy in copies:
	print(copy.created, copy.name, copy.folder.name)
board.restore(copies[0].folder, everything=True)
```

`copies[0]` is the newest backup. `everything=True` also returns the boot area and the saved settings. `board.erase()` erases the board.

Do not call `install`, `backup`, `restore` or `erase` inside `with board.connect()`, because both need the same port.

## D. Build the firmware with ESP-IDF

Use this way to change the C code. You need Python 3 and [ESP-IDF 6.1](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/get-started/index.html). The project is set up for the ESP32-S3 N16R8.

1. In the root folder of the repository, create the project package.

```bash
python3 rsed_c/host/package_embedded.py
```

2. Extract `exports/rsed-embedded-strix_4.0.zip`.
3. Open an ESP-IDF terminal in the extracted folder and build.

```bash
cd firmware
idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect build
```

4. Flash the board. **This command replaces the firmware and makes no backup.** Run `rsed board backup` first if you need the old firmware.

```bash
idf.py -p /dev/ttyACM0 flash
```

5. Run `rsed board info` to check it.

The [firmware README](../../rsed_c/README.md) describes the other builds, including the speed benchmark and the images inside the app.

## Which tool can do what

| Task | App | Command | Python |
|---|---|---|---|
| See what the board runs | Page 5, **U** | `rsed board info` | `board.info()` |
| Install a detector | Page 2, **F** | `rsed board install ID` | `board.install(...)` |
| Back up | Page 5 | `rsed board backup` | `board.backup()` |
| Restore | Page 5 | `rsed board restore BACKUP` | `board.restore(...)` |
| Erase | Page 5 | `rsed board erase` | `board.erase()` |
| Replay a recording on the board | Page 3, **B** | `rsed real-life board ID` | `esp32.stream(pcm)` |
| Score a folder on the board | Page 4 | `rsed benchmark run FOLDER --board` | Use the command |
| Set up the microphone | Page 6, **Ctrl+B** | `rsed board mic` | `esp32.apply(...)` |
| Listen live | Page 6, **R** | `rsed listen --mic board` | `esp32.live(...)` |
| Read alerts that the board heard alone | Page 6, **Ctrl+E** | `rsed board alerts` | `board.read_alerts()` |
| Convert a model to INT8 | Page 8, **Ctrl+K** | `rsed detectors convert ID` | `rsed.adapters.quantize.convert` |

## Troubleshooting

| You see | What to do |
|---|---|
| `No RSED reply` | The board has no RSED firmware. Install a detector. If you already did, close other programs that use the port |
| The board is not found | Use a USB cable that carries data. Connect it to the native USB port of the chip |
| The connection fails while writing | Hold the **BOOT** button while you connect USB again, then try again |
| The board prints `waiting for download` | Unplug the cable and connect it again without holding **BOOT** |
| RSED refuses the board | The board is not an N16R8, or its flash is encrypted. See [check your board](#check-your-board) |
| `Expected a matching ESP-IDF bootloader and application` | The board has no bootloader. On an N16R8, install a built-in detector first and then the INT8 detector |
| `No signal` in the microphone test | Check 3V3, GND, the GPIO numbers and the left or right channel |
| `Use GPIO 1-18, 21, 38-42, 47 or 48` | Flash, PSRAM, USB or the boot process uses the pin that you chose. Choose another pin |
| The write was interrupted | Hold **BOOT** while you connect the board and install again, or restore a backup |

## What was tested

On 19 December 2026 the commands, the Python examples and the ESP-IDF build on this page ran on one ESP32-S3 N16R8 connected to WSL 2.

- **Microphone on the board:** the I2S and PDM inputs were tested with a signal from the chip itself. No real microphone module was tested.
- **Alert pin:** the level of the pin was measured. No lamp, buzzer or relay was connected.
- **Other chips:** the INT8 images were built for each chip. Only the ESP32-S3 N16R8 ran them.
- **Windows and macOS:** the board commands were not run again for this guide.

RSED misses some sounds and gives some false alarms. Do not use it as the only fire alarm, medical alarm or burglar alarm.
