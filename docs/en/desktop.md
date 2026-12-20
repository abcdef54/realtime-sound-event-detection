# RSED Desktop guide

[Tiếng Việt](../vi/desktop.md) · [Detector packages](detector-packages.md) · [Comparison rules](comparing-detectors.md)

## Install

Install Git, [uv](https://docs.astral.sh/uv/getting-started/installation/) and a C compiler. Install FFmpeg with `ffprobe` and `ffplay` for video, microphone and playback. Download the source code.

```sh
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
```

**Windows x64**. Install MSYS2 and run `pacman -S mingw-w64-ucrt-x86_64-gcc` in UCRT64. Use PowerShell in the checkout.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\rsed.exe tui --lang en
```

Add `--reinstall-package rsed` to the sync command after a code change. Device Manager lists COM ports. Allow desktop microphone access in Windows settings if needed.

**Ubuntu or WSL 2**. Install prerequisites with `sudo apt install build-essential ffmpeg`. Check `/dev/serial/by-id/`. On Ubuntu, a port owned by `dialout` may require `sudo usermod -aG dialout "$USER"` and a new login. For WSL, [forward the board from Windows](../../rsed_c/README.md#forward-usb-to-wsl-2). Drive E is usually `/mnt/e`.

**macOS**. This platform has not been tested here. Install Command Line Tools with `xcode-select --install`. If using Homebrew, run `brew install uv ffmpeg`. Check `/dev/cu.usbmodem*` and grant Terminal microphone permission. You may need Fn for the function keys. Desktop requires a compatible LiteRT wheel.

On Linux, WSL or macOS, run

```sh
uv sync --locked --python 3.12 --extra desktop
./.venv/bin/rsed tui --lang en
```

## First run

1. Select **Doctor** on Home. Follow the current step out of 15 and the elapsed time. It exercises Desktop with temporary packages, audio and results. Read ✓ as passed, ! as a measured difference, ○ as unverified and ✗ as an error. Doctor enumerates microphone inputs and checks for a player. It never records or flashes. It tests a connected board with the current firmware.
2. Press **2**, **F7**, **Install demo · FP32**, then Enter. The demo computes correlation with a 440 Hz tone in 100 ms windows. Its `alarm` label only exercises the interface.
3. Press **4**, **Ctrl+T**, pick `rsed_demo_tone` and select **Run on PC**. Expect one hit and F1 of 100% on the two synthetic seconds. This does not measure real-world accuracy.
4. On **8**, select the float detector and press Enter. Choose **Demo tone**. Read the calibration error and close the dialog. Press **Enter** on the INT8 row to open page 4. Run the demo on PC with the new detector.
5. Press **H** on **4** and select a run and **Compare**. Check A and B. Press **R**. To compare devices, use the same model and folder twice with the required firmware.
6. On Home, **Reset demo** clears demo folder runs and comparisons between those runs in this workspace. Optionally remove the two managed packages across workspaces. Recordings, labels, exports and results on personal folders remain.

## Pages and controls

Press **F1** for the current page, **?** to search commands, **G** for language, **L** for theme and **Q** to quit.

| Page | Workflow |
|---|---|
| **1 Home** | F10 creates or switches projects. F2 sets preferences, F3 lists dependencies, F4 opens history. S saves a PC glass-break run. Shift+S picks another sample. Ctrl+R runs Doctor and Ctrl+G resets demos. |
| **2 Detectors** | F7 installs a trusted ZIP or folder containing manifest.json. ↑↓ previews, Enter selects, I shows per-class scores, F5 refreshes and F8 uninstalls a copy. A converted model has one row, for its INT8 copy. The ESP32 column describes format eligibility. Check blocked models on 8. |
| **3 Recordings** | A imports media or whole folders. / filters and Z sorts. J manages a recording. Confirm Remove to move it to `recordings/.removed`. Ctrl+U restores the last removal. Sources and labels remain. R runs PC. B also runs the matching built-in or flashed INT8 model on ESP32. V changes views and D shows differences including durations. Space plays, Enter inspects, N opens the timeline, W opens web labeling, K opens saved results, X exports CSV and F9 exports HTML with optional audio. |
| **4 Benchmark** | Select a dataset with ↑↓ and Enter. Ctrl+T opens the two demo files. D scans a folder recursively and saves its path in this workspace. Delete removes the selected path after confirmation. Files and scores stay intact. Choose the device after checking the count. Esc stops, H opens history, E scores labeled recordings or runs compatible samples in an empty library. P sets profile, C class matching, T deadline and I per-sound details. F12 exports the selected folder result or local device scores. F11 imports aggregates. |
| **5 ESP32** | Connect native USB. O chooses a port and U reads the firmware, hashes, profiles, inference cores and memory. For detect, run R on 3 before Y here or press B for both. For INT8 select Use board model if needed, then Y to run the recording directly on ESP32. Details opens diagnostics. |
| **6 Live mic** | Select a built-in or INT8 detector. **Listen with** chooses the microphone and F5 refreshes the list. The list also has [the ESP32 microphone](#use-a-microphone-on-the-esp32). **Run on** chooses the PC or the ESP32. The ESP32 must already run the selected model. It receives a PC microphone over USB. Press R. See [which microphones and boards work](hardware.md). A built-in detector on the ESP32 also runs on the PC, so press V on 3 to compare both results. An INT8 recording runs again on the chosen device when you save it. If the ESP32 disconnects, the PC continues and the recording keeps its PC result. **Save** chooses what stays on disk. See [Listen for hours](#listen-for-hours). Strix needs two seconds before its first decision. Recording continues across pages. Esc stops and saves. X on 6 discards. **Alerts** (Ctrl+N) selects the sounds that alert you, the profile they follow, and the way they reach you: a sound, a desktop notification or both. A banner also shows on every page. Use it during a recording to silence one sound. Saved results keep every sound. |
| **7 Compare** | The PC computes B minus A. Device labels show where inference ran. A and B choose runs. S switches to aggregates when at least two exist. R compares. Only missing PC predictions can be generated here with confirmation. O shows coverage, I classes, F filters, U pending reviews, Enter details, H history and X exports. |
| **8 INT8** | Install a trusted package with F7 on page 2. On page 8 select the TFLite FP32 model and press Enter or Ctrl+K. The status bar shows the current step out of five and elapsed time. Use a representative WAV. Conversion reads up to the first 20 seconds, two million source frames and 32 windows per file. It installs a new `_int8` package, which replaces the FP32 row on pages 2 and 8. The FP32 original stays on this computer. Choose it on page 4 to compare scores on independent recordings. Its row returns while it is the selected model. Then verify the INT8 copy on hardware. Delete or F8 removes the INT8 copy or both. Remove the copy before you convert again. |
| **F6 Queue** | Filter on 3 first. P sets a target for new tasks. K adds one and A adds all visible clips. R starts, pauses or resumes. Y retries, D shows logs and Enter opens results. Delete removes a task, C clears completed rows and F6 goes back. |

### What the ESP32 column means

| ESP32 column on page 2 | Meaning |
|---|---|
| Can install | RSED has firmware for this built-in detector. Press **F** to flash it |
| FP32 | You can try to convert this TFLite package on page 8. The conversion can still fail |
| INT8 | The format check passed. Flash it once on page 8 to run it alone and test it over USB |
| Blocked | Page 8 gives the reason, such as an unsupported operator, a different tensor shape or an ONNX model |

### Limits of page 8

Page 8 accepts a mono TFLite waveform package in the `NT` or `NTC` layout, with one input and one score output of fixed size. [embedded.py](../../src/rsed/adapters/embedded.py) lists the supported operators. The limits are 8 MiB for the source model, 2 MiB for the INT8 graph and 2 MiB for tensor memory. For an ONNX model, a Python detector or a blocked graph, export TFLite again from your training code with supported operators. You cannot convert a model by changing its file extension.

### Why a board with Strix does not accept an INT8 model

The INT8 conversion creates a copy on the PC. The firmware is the program that runs on the board. The Strix 4.0 firmware only runs its own built-in model. To replace Strix with a custom model, use **Flash model** on page 8. Keep a backup of Strix if you want to restore it.

- To test the INT8 copy now, select its row on page 8, press **Enter** and run the demo dataset on the **PC**.
- To test a board that runs Strix 4.0, choose a dataset and `strix_4.0` on page 4. Check the ESP32 and select **Run on ESP32**.
- To measure a custom model, select the INT8 copy that the board runs. After you change the board or its firmware, press **U** on page 5. RSED never replaces firmware without asking.

## Use commands instead of the app

These commands take the same steps as the pages. Run each one with `--help` for its options.

| Page | Command |
|---|---|
| 2, install a detector on the ESP32 | `rsed board install strix_4.0` |
| 4, score a folder | `rsed benchmark run FOLDER`, with `--board` for the ESP32 |
| 5, check, save, return or clear the firmware | `rsed board info`, `backup`, `backups`, `restore` and `erase` |
| 6, listen | `rsed listen`, with `--mic board` for the ESP32 microphone |
| 6, set up the ESP32 microphone | `rsed board mic` |
| 6, read the alerts stored on the ESP32 | `rsed board alerts` |
| 8, convert to INT8 | `rsed detectors convert ID` |

In Python, the module [`rsed.board`](../../src/rsed/board.py) takes the same steps on the ESP32.

## Listen for hours

1. On page 6 set **Save** to one of these choices.

| Save | What stays on this computer | Use it for |
|---|---|---|
| **The whole recording** | One WAV recording with its alerts. It takes about 0.5 GB for each hour. | A test of minutes |
| **Only around alerts** | A recording for each alert, from at least 10 seconds before it to 5 seconds after the sound ends, up to 60 seconds. RSED also writes the alert log. | A night or a day |
| **No audio, only the alert log** | The time, sound and profile of each alert | A place where nobody may be recorded |

2. Press Ctrl+N and silence the sounds that you expect, such as your own dog. A silenced sound goes to the log. It does not start a recording.
3. Press R. Turn off sleep mode on the computer. RSED cannot listen while the computer sleeps.
4. Use pages 1 and 3 as usual. You can play a recording or open its timeline while RSED listens. The microphone also hears what you play.
5. Press Esc to stop.

**Alert log** (Ctrl+E) lists every alert and the times when listening started, stopped or lost the microphone. Press Enter to open the recording of an alert. The log is the file `alerts.csv` in the workspace folder. Excel opens it.

If the microphone disconnects, RSED tries to open it again every 5 seconds. If RSED or the terminal closes during a recording, the next start offers to save the audio that is still on disk. Wait one minute before you start RSED again, because a newer file can belong to another open window.

## Use a microphone on the ESP32

The board can listen with its own I2S or PDM microphone, with or without the computer. It needs an ESP32-S3 N16R8 and a built-in detector. Check your parts on [the support page](hardware.md#microphones-on-the-esp32) first.

1. On page 2 select a built-in detector and press **F**. If the ESP32 column shows **F updates**, the board runs firmware from before this feature. Press **F** to update it.
2. Disconnect the power. Wire the microphone. These are the pins that the app suggests. You can choose others.

| I2S microphone | ESP32-S3 | PDM microphone | ESP32-S3 |
|---|---|---|---|
| VDD | 3V3 | VDD | 3V3 |
| GND | GND | GND | GND |
| SCK or BCLK | GPIO 4 | CLK | GPIO 42 |
| WS or LRCL | GPIO 5 | DAT | GPIO 41 |
| SD or DOUT | GPIO 6 | SEL, if present | GND |
| L/R | GND | | |

3. Connect the native USB port. On page 6 set **Listen with** to **ESP32 microphone** and press **Ctrl+B**.
4. Choose the type and enter the GPIO numbers. Select **Test microphone** and clap. Change the gain until a loud clap reaches about -10 dBFS.
5. Optional. Enter an **Alert GPIO** for an LED, an active buzzer module or a relay module. Select **Test alert** to switch it on for 2 seconds.
6. Select **Save**. The board keeps these settings without power.
7. Set **Run on** to **ESP32** to use the decisions of the board, or to **PC** to use only its microphone. Press **R**.

**Without the computer.** After step 6 the board listens whenever it has power. It uses the profile and the silenced sounds of the last session on page 6. It keeps the last 256 alerts until the power goes off or the board restarts. To read them, connect the board without a power cut and select **Read from ESP32** in the alert log (Ctrl+E). If the board stayed on USB while RSED was closed, its power was never cut.

**Backups.** Saved settings are part of the flash. After you change them, the next **F** asks for a new backup. If you restore an older backup, the app asks before it returns the whole flash, and the settings go back too.

| Problem | Check |
|---|---|
| **No signal** | The GPIO numbers, 3V3 and GND. Set **Channel** to the side that the L/R pin selects |
| **The ESP32 cannot start its microphone** | Another GPIO. The first choice can be in use on your board |
| **Too quiet** or **Too loud** | The gain, and the distance to the sound |
| **Lost audio** in the details on page 5 | Report it. The detectors are fast enough to read every second |

## Read device results

Choose a small folder before testing a large drive. Pair `clip.wav` with `clip.json` containing `{"events":[{"hazard":"alarm","start":0.1,"end":0.9}]}`. A reviewed negative file uses `{"events":[]}`. Omit JSON for unlabeled audio. Only labeled audio supports accuracy claims. Recall measures the fraction of labeled events found. Precision measures the fraction of judged alerts that were correct. F1 combines them.

**Within hop** means the slowest measured step fit the time between windows. For detect this includes mel, model and rules. For INT8 over USB it measures the model alone. File time also includes USB transfers and host-side operations. Check raw INT8 differences and accuracy separately. PC-only scores cannot establish board performance.

**Check ESP32** on page 4 reads the firmware. Strix 4.0 runs its built-in detector. Choose strix_4.0 to test that board. To test a custom INT8 copy, select **Run on PC** or flash it once on page 8 and choose **Run on ESP32**. After changing boards or firmware, select **Check ESP32 again**. The app enables **Run on ESP32** for compatible firmware. This USB benchmark does not flash the board.

**INT8** means static checks passed. The Waveform v1 app runs one trusted TFLite graph from PSRAM with a 2 MiB model limit and a 2 MiB arena. It accepts fixed-shape mono NT or NTC inputs and a single output of class scores. See the [supported operators](../../src/rsed/adapters/embedded.py). Unsupported formats such as ONNX need a separate export from the training framework. The PC prepares audio, checks raw outputs and groups alerts. Strix uses a separate firmware image. See [build and recovery instructions](../../rsed_c/README.md#waveform-v1).

## Switch the model on the ESP32

Page 2 shows what the board can do with each detector. Highlight a detector and press **F** to put it on the board.

| ESP32 column | Meaning | **F** does |
|---|---|---|
| Running | The connected board runs this exact model. | Nothing, or offers new audio for a custom model. **F updates** means that the app has newer firmware for it |
| Has run | This exact model has loaded on the chip shown. | Installs a built-in detector or flashes the INT8 model |
| Backup | A backup of the connected board contains this model. | Installs the firmware that comes with the app. If the app has none for this board, restores the newest backup |
| INT8 | The custom model is ready to flash. | Starts the steps in the next section |
| FP32 | The custom model needs an INT8 copy. | Points to page 8 |
| Can install | Desktop includes firmware for this detector on the ESP32-S3 N16R8. | Starts [the installation](#install-a-built-in-detector) |
| PC only | No firmware is available for the connected chip, and no backup of this board contains this detector. | Points to the [ESP-IDF build steps](../../rsed_c/README.md#regenerate-the-reference-build) |

Before every write the app compares the current flash with the backups on this computer. If no backup matches, it asks whether to save one. **Yes, back up** reads the full flash, which takes about 90 seconds on a 16 MB board, and then writes the model. **No backup** writes at once, and you cannot restore the old firmware afterwards. A changed model counts as a new model, so an old **Has run** mark does not carry over.

### Install a built-in detector

Desktop includes firmware for every built-in detector on the **ESP32-S3 N16R8** (16 MB flash, 8 MB octal PSRAM). It works on a new or blank board too. You do not need ESP-IDF. The app refuses every other board before it writes.

1. Connect the native USB port. Close other serial monitors. If page 5 finds no RSED reply, continue with the next step.
2. On page 2 highlight a detector such as **strix_4.0** and press **F**. The board restarts. The app checks the chip, flash size and PSRAM, then looks for a backup of the current flash.
3. Read what the app will replace. If the board can already start ESP-IDF apps and has room, only the app changes. Otherwise the app also writes the bootloader and partition table, and clears settings saved by the previous firmware.
4. If the app asks about a backup, choose **Yes, back up** or **No backup**. Otherwise select **Flash model**. Wait for **Model flashed to ESP32**. The app reads the detector's bundle hash from the board before it reports success.

If the connection fails, hold **BOOT** while you reconnect USB, then try again. If the app says that esptool is missing, run the command it shows. The `desktop` extra already includes esptool.

### Erase the board

**Erase board** on page 5 clears the entire flash, including the bootloader and saved settings. Use it to start again from a blank board. Deleting a backup only changes this computer.

1. On page 5 select **Erase board**. The app looks for a backup of the current flash.
2. If no backup matches, choose **Yes, back up** or **No backup**.
3. Confirm **Erase board**. The app erases the flash and checks that every byte is empty.

A blank ESP32-S3 N16R8 accepts [a built-in detector](#install-a-built-in-detector) from page 2. Flash a custom INT8 model after that, because it needs a bootloader. This app has no bootloader for other boards. Keep a backup before you erase one.

## Flash a standalone model

Use **Flash model** on page 8 to run a trusted INT8 waveform classifier on a repeating audio clip. The board reads both the graph and PCM from flash at boot. It normalizes and quantizes each window, runs inference and checks class thresholds. It needs power only after deployment. When connected, the same model accepts USB audio for pages 3–6 and F6, then resumes the clip. Page 7 compares the saved results. This firmware cannot use a microphone on the board. For older offline-only firmware, choose **Update ESP32** once to keep the model and audio. If already installed, press Enter on the INT8 row for page 4 or use **Change audio**.

1. Install Desktop, which includes esptool and the app images. Close other serial clients. On page 5 press **O** to pick a port for a USB-to-UART adapter or multiple boards. On WSL attach the device to Linux first.
2. On page 5 select **Back up firmware** for a separate snapshot. The board restarts. Keep the entire backup directory private. It can contain sensitive data. The default is ~/RSED/firmware-backups, or firmware-backups under RSED_HOME. If an identical copy exists, RSED reuses it instead of saving another 16 MB.
3. Install a package on page 2 with **F7**. On page 8 convert FP32 if needed. Select the INT8 row and press **Flash model**. Choose **Demo audio** for one second of 440 Hz followed by one second of silence. Or select a short WAV that you can store on the board.
4. Check the model and port. Press **Esc** to cancel before writing. Flashing replaces the running app. Keep power and USB connected throughout the write to avoid interrupting boot.
5. Confirm **Flash model**. If the current firmware has no backup, choose **Yes, back up** or **No backup** instead. RSED verifies the written sectors and the model hash. It reads two counters on one connection. Wait for **Model flashed to ESP32** before disconnecting. Power the board independently to replay the clip. Reconnect and press **U** on page 5 to read the counters.
6. To return to the prior firmware, select **Backups and restore** on page 5. Pick a backup by model name and local time, then press **Enter**. Backups of the connected board come first and are marked **This board**. With a USB adapter, check the MAC instead. The same list renames, inspects and deletes copies. Deleting a copy does not change the ESP32. Check the port, model and date before confirming. Any backup of the board works, even after you flashed several other models. RSED writes only the application region, then verifies the entire flash. If the bootloader, partition table or saved settings changed since the backup, RSED stops and asks before it restores everything. Press **U** for RSED firmware. Other firmware may have its own status tool. If boot fails, follow the board vendor's download-mode procedure and restore over the correct serial port.

**Windows** counts inference windows. **Above threshold** counts windows where at least one class reached its threshold. One event can span multiple windows. Neither value measures model accuracy.

Hardware testing covered an ESP32-S3 N16R8 with 16 MiB flash, 8 MiB octal PSRAM, a 15 MiB factory partition and native USB Serial/JTAG. Additional builds cover ESP32, S2, generic S3, C2, C3, C5, C6, C61, H2 and P4. Those builds need testing on their respective boards. Generic builds use internal RAM. The octal S3 build reserves up to 2 MiB for tensors. Audio is limited to four million source frames and 2,097,152 resampled samples. The model and PCM must fit in the app slot.

Deployment requires a compatible ESP-IDF bootloader and existing app, a checksummed partition table at 0x8000 and a factory slot or first OTA slot with empty OTA metadata. The tool refuses protected devices, active OTA histories or ambiguous layouts. A blank ESP32-S3 N16R8 needs [a built-in detector](#install-a-built-in-detector) first. Restore stops if flash outside the application has changed, then asks before it returns the whole flash to the backup. Keep the snapshot for recovery.

## Appendix for developers who use Waveform v1

Skip this part if you already use **Flash model** on page 8. The commands below replace the current program with a test app that only runs while a PC is connected.

Waveform v1 runs a custom model from the PSRAM of an ESP32-S3 N16R8. The PC still prepares the audio, compares the INT8 output, joins events and saves scores. In each run the app checks the firmware type, sends the model over USB and compares the SHA-256 digest. The Strix firmware does not accept models over USB. USB tests do not write to the flash.

**Replacing the app on the board stops the current firmware.** Prefer a separate test board. Follow these steps only after you confirm a 15 MiB factory partition at `0x10000`, 16 MiB of unencrypted flash and a backup that you can restore. Stop if your setup differs. Close the RSED app and every serial monitor before you write. Keep the power connected while you write.

1. Open an ESP-IDF 6.1 terminal. On Windows, use ESP-IDF PowerShell. On Linux or macOS, source `export.sh` from the installation. Build from the root folder of the repository.

```sh
cd rsed_c/firmware
idf.py -B build_wave -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_wave/sdkconfig -D RSED_APP=waveform build
```

2. Create a private folder outside the Git repository and copy `build_wave/rsed_fw.bin` to it. Open that folder in the terminal. Replace `PORT` with the real port. Use a new file name for each backup. Verify the backup before you continue.

```sh
esptool --chip esp32s3 -p PORT flash-id
esptool --chip esp32s3 -p PORT read-flash 0 0x1000000 original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

3. Print the partition table with the ESP-IDF tool. In this project the table is in the sector at 0x8000. This command only reads the backup.

```sh
python -c "import os,sys,subprocess; from pathlib import Path; p=Path('partitions-copy.bin'); p.open('xb').write(Path('original.bin').read_bytes()[32768:36864]); subprocess.run([sys.executable,Path(os.environ['IDF_PATH'])/'components/partition_table/gen_esp32part.py',p],check=True)"
```

After you confirm the board and this layout, write only the app image.

```sh
esptool --chip esp32s3 -p PORT write-flash 0x10000 rsed_fw.bin
```

4. Open RSED again, press **5 → U** and check for **RSED Waveform v1**. On page **4**, select the INT8 model and **Run on ESP32**. Read the time, the number of outputs that differ from the PC and the tensor memory. Run the same set on the PC. To use Strix again, close RSED and restore the original app with the next step.

5. Create a file with only the sectors that the test image wrote. The Python command works in both kinds of terminal. `original.bin` must come from this board and this test. Use the same `rsed_fw.bin` that you flashed.

```sh
python -c "from pathlib import Path as P; b=P('original.bin').read_bytes(); n=(P('rsed_fw.bin').stat().st_size+4095)//4096*4096; assert len(b)==16777216 and 0<n<=15728640; P('app-original.bin').open('xb').write(b[65536:65536+n])"
esptool --chip esp32s3 -p PORT write-flash 0x10000 app-original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

6. Press **5 → U** to check the original name and hash. If the verification fails, keep the backup. Check the port, the identity of the board, the partitions and the log before you do anything else.
