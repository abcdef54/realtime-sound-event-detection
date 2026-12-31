# Add a microphone to the board

[Documentation](../README.md) › Part 4. ESP32-S3 › Page 3 of 6 · [Tiếng Việt](../../vi/4-esp32/3-board-microphone.md)

The board must run a [built-in detector](2-install-a-detector.md). The page [Supported microphones and boards](../6-reference/8-hardware.md) lists the parts that work.

If the **ESP32** column on page 2 shows **F updates**, the board has older firmware. Press **F** on that row before you continue.

## Step 1. Connect a microphone to the board

Use a digital I2S or PDM microphone module, such as INMP441. Analog modules such as MAX4466 or KY-037 do not work.

Disconnect the power of the board and then connect the wires. This table is a suggestion. You can use other GPIOs, because the app lets you enter the numbers.

| Pin of an I2S microphone | Connect to | Pin of a PDM microphone | Connect to |
|---|---|---|---|
| VDD | 3V3 | VDD | 3V3 |
| GND | GND | GND | GND |
| SCK or BCLK | GPIO 4 | CLK | GPIO 42 |
| WS or LRCL | GPIO 5 | DAT | GPIO 41 |
| SD or DOUT | GPIO 6 | | |
| L/R | GND | | |

If your board has a microphone, use the pin numbers from its circuit diagram. On an ESP32-S3 you can use GPIO 1 to 18, 21, 38 to 42, 47 and 48. On an original ESP32 you can use GPIO 4, 5, 13, 14, 18, 19, 21 to 23, 25 to 27, 32 and 33, and also 34 to 36 and 39 for the data pin.

To switch on a lamp or a buzzer when the board alerts, connect one more GPIO, such as GPIO 7. Connect an LED through a resistor. For a buzzer or a relay, use a transistor or a driver module.

## Step 2. Enter the pins of the microphone

Connect the board again. Press **6**.

![Live mic page after choosing the ESP32 microphone for the first time](../../images/en/esp32-mic-select.png)

1. Under **Listen with**, choose **ESP32 microphone**.
2. The app says that the pins are not set.
3. Press **Ctrl+B** to open the settings.

![ESP32 microphone dialog with the type, the GPIO pins and the test result](../../images/en/esp32-mic-pins.png)

1. Choose the type of microphone.
2. Enter the GPIO of each wire. The next two fields are the word select pin and the data pin.
3. Enter the alert GPIO if you connected a lamp or a buzzer.
4. Select **Test microphone** and clap near the microphone.
5. The result of the test. If it says that there is no signal, check the wires, the GPIO numbers and the channel.
6. Select **Save**. The board keeps these settings without power.

## Step 3. Listen with the microphone of the board

![Live mic page with the ESP32 microphone and the detector on the ESP32](../../images/en/esp32-mic-listen.png)

1. **Listen with** is **ESP32 microphone**.
2. **Run on** is **ESP32**. Choose **PC** if the computer should run the detector.
3. Press **R** to start and **Esc** to stop.
4. The number of alerts that the board heard without the computer.
5. **Ctrl+E Alert log** opens the list of alerts.

## Step 4. Let the board listen without a computer

1. Finish step 2 and listen once in step 3. The board remembers the profile and the sounds that you chose.
2. Connect the board to a USB charger. It starts to listen when it has power. The alert pin goes high when the board alerts.
3. To read the alerts, connect the board to the computer. Then open page 6, press **Ctrl+E** and select **Read from ESP32**.

![Alert log with the button Read from ESP32](../../images/en/esp32-mic-log.png)

1. **Read from ESP32** moves the alerts from the board to the log on the computer.

The board keeps about 8,000 alerts in flash, also without power. It keeps no audio.

To get the alerts without a computer next to the board, [send them to an MQTT server](5-board-commands.md#step-7-send-the-alerts-to-an-mqtt-server).

The board has no clock of its own. To know when each alert happened, [connect it to Wi-Fi](5-board-commands.md#step-6-connect-the-board-to-wi-fi). Without Wi-Fi, a power cut makes the times of the earlier alerts unknown. The log then shows when the computer read them, with the note "heard earlier, time unknown".

[How the board works alone](../8-how-it-works/5-board-alone.md) explains what the board does after you unplug it.

## Adjust the gain and test the lamp

In the dialog of step 2, select **Test microphone** and clap. Change the gain until a loud clap reaches about -10 dBFS. Select **Test alert** to switch on the alert GPIO for 2 seconds.

## Solve microphone problems

| Problem | Check |
|---|---|
| **No signal** | The GPIO numbers, 3V3 and GND. Set **Channel** to the side that the L/R pin selects |
| **The ESP32 cannot start its microphone** | Another GPIO. The first choice can be in use on your board |
| **Too quiet** or **Too loud** | The gain, and the distance to the sound |
| **Lost audio** in the details on page 5 | Report it. The detectors are fast enough to read every second |

**Backups.** Saved settings are part of the flash. After you change them, the next **F** asks for a new backup. If you restore an older backup, the app asks before it returns the whole flash, and the settings go back too.

---

**Previous:** [Install a detector on the board](2-install-a-detector.md) · **Next:** [Back up, restore or erase the board](4-backup-restore-erase.md)
