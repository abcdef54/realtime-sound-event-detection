# Install a detector on the board

[Documentation](../README.md) › Part 4. ESP32-S3 › Page 2 of 6 · [Tiếng Việt](../../vi/4-esp32/2-install-a-detector.md)

Connect the board as described in [Prepare the ESP32-S3](1-prepare-the-board.md). A new or blank ESP32-S3 works too. You do not need ESP-IDF.

Open the app with this command.

```text
rsed tui --lang en
```

In each picture, the numbers in red circles match the numbers in the explanation. The pictures use a simulated board on port `COM8`, so your port and measurements differ.

## Step 1. Check the connection

Press **5** and then **U**.

![ESP32 page when the board has no RSED firmware](../../images/en/esp32-new.png)

1. Page **5 ESP32**.
2. The port in use. **Automatic** means that the app finds the board.
3. **U Check board** reads the board again.
4. **O Edit port** chooses another board or port.
5. The state of the board. A new board, or a board with other firmware, does not reply. This is normal. Continue with step 2.

## Step 2. Choose a detector to install

Press **2**. Move to a row and press **F**.

![Detectors page with the ESP32 column and the button to flash](../../images/en/esp32-choose.png)

1. The detector to install. If you do not know which one to choose, use `strix_4.0`.
2. The **ESP32** column says which detectors the board can run. **Can install** means that the app has the firmware.
3. **F** checks the board and then asks before it writes.

## Step 3. Confirm

The board restarts so that the app can check the chip and the flash. If the board is blank, you see this dialog.

![Confirmation to write the detector to a blank board](../../images/en/esp32-confirm.png)

1. Read what the app will write and the name of the port.
2. Select **Flash model**.

If the board has a program that this computer has no backup of, you see this dialog instead.

![Question to back up the current firmware](../../images/en/esp32-backup.png)

1. **Yes, back up** copies the flash to the computer and then installs. Choose this if you still need the old program.
2. **No backup** installs at once. You cannot get the old program back.

## Step 4. Wait until it finishes

![App writing the firmware with the current step](../../images/en/esp32-writing.png)

1. The current step and the elapsed time. Do not unplug the cable.

![Dialog that says the detector is on the board](../../images/en/esp32-done.png)

1. The app reads the name and the hash of the detector from the board before it reports success. Press **Esc** to close.

## Step 5. See what the board runs

Press **5**.

![ESP32 page when the board runs Strix 4.0](../../images/en/esp32-info.png)

1. The detector, memory, profiles and sounds, as the board itself reports them.
2. **Details** shows or hides the full list.
3. **Back up firmware** copies the whole flash to the computer.
4. **Backups and restore** opens the list of backups. See [Restore old firmware](4-backup-restore-erase.md#restore-old-firmware).
5. **Erase board** erases the whole flash. See [Erase the board](4-backup-restore-erase.md#erase-the-board).

**Ctrl+L** connects the board to [Wi-Fi](5-board-commands.md#step-6-connect-the-board-to-wi-fi). **Ctrl+O** chooses the [MQTT server](5-board-commands.md#step-7-send-the-alerts-to-an-mqtt-server) that gets its alerts.

## Step 6. Compare the board with the computer

Press **3**, select a recording and press **B**. If you have no recording, choose a bundled sample.

![Recordings page where PC and ESP32 alerts match](../../images/en/esp32-compare.png)

1. The recording goes to the board over USB. The board needs no microphone in this step.
2. **B Run PC + ESP32** runs the detector on both.
3. The speed of the board. `167.76/1000 ms` means that the slowest window took about 168 ms, and a new window starts every 1,000 ms. The first window is the slowest one. The later ones take about 116 ms.
4. Each row compares one alert. **Match** means that both sides alerted for the same sound at the same time.

To know whether the board is fast enough, open **Details** on page 5 or look at the result of the run.

- **Within hop** means that the slowest measured step took less time than the distance between two windows.
- For a built-in detector, a step contains the spectrogram, the network and the rules. For an INT8 detector over USB, it contains the network only.
- The time of a whole file also contains the USB transfer and the work of the PC.

Speed says nothing about accuracy. Compare the alerts as well.

## What RSED replaces on the board

- If the board already has the partition table of this version, RSED replaces only the app.
- If the board runs RSED 0.24 or older, RSED also writes the bootloader and the partition table. The settings of the microphone and the alert pin stay.
- If the board runs other firmware, RSED also writes the bootloader and the partition table, and clears the settings of that firmware.

[How a detector gets onto the ESP32](../8-how-it-works/6-flashing.md) explains the tool, the addresses and the checks.

If the connection fails, hold **BOOT** while you connect USB again and then try again.

## Change the detector on the board

Page 2 shows what the board can do with each detector. Highlight a detector and press **F** to put it on the board.

| ESP32 column | Meaning | **F** does |
|---|---|---|
| Running | The connected board runs this exact model. | Nothing, or offers new audio for a custom model. **F updates** means that the app has newer firmware for it |
| Has run | This exact model has loaded on the chip shown. | Installs a built-in detector or flashes the INT8 model |
| Backup | A backup of the connected board contains this model. | Installs the firmware that comes with the app. If the app has none for this board, restores the newest backup |
| INT8 | The custom model is ready to flash. | Starts the steps of [Run your detector on an ESP32](../5-custom-detectors/6-run-on-esp32.md) |
| FP32 | The custom model needs an INT8 copy. | Points to page 8 |
| Can install | Desktop includes firmware for this detector and this board. | Starts [the installation](#step-2-choose-a-detector-to-install) |
| Blocked | The package cannot run on the ESP32, for example because it is an ONNX model. | Shows the reason |
| PC only | No firmware is available for the connected chip, and no backup of this board contains this detector. | Points to the [ESP-IDF build steps](../7-development/6-firmware.md#build-from-the-repository) |

Before every write the app compares the current flash with the backups on this computer. If no backup matches, it asks whether to save one. **Yes, back up** reads the full flash, which takes about 90 seconds on a 16 MB board, and then writes the model. **No backup** writes at once, and you cannot restore the old firmware afterwards. A changed model counts as a new model, so an old **Has run** mark does not carry over.

---

**Previous:** [Prepare the ESP32-S3](1-prepare-the-board.md) · **Next:** [Add a microphone to the board](3-board-microphone.md)
