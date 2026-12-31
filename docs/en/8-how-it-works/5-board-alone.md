# How the board works alone

[Documentation](../README.md) › Part 8. How RSED works › Page 5 of 7 · [Tiếng Việt](../../vi/8-how-it-works/5-board-alone.md)

With a built-in detector and a microphone, an ESP32 board needs no computer, no Wi-Fi and no internet. This page shows the complete path from flashing to unplugging, and what the board does after that.

## From flashing to unplugging

Each step links to the page with the pictures.

1. [Prepare the board](../4-esp32/1-prepare-the-board.md) and connect it to the computer.
2. [Install a built-in detector](../4-esp32/2-install-a-detector.md), for example Strix 4.0. The firmware and the model now stay in flash.
3. Cut the power and [wire the microphone](../4-esp32/3-board-microphone.md#step-1-connect-a-microphone-to-the-board). Add a lamp or a buzzer module to the alert pin if you want one.
4. Connect the board again and [save the microphone settings](../4-esp32/3-board-microphone.md#step-2-enter-the-pins-of-the-microphone).
5. [Listen once from the app](../4-esp32/3-board-microphone.md#step-3-listen-with-the-microphone-of-the-board) with the profile and the sounds that you want. The board remembers this choice.
6. Unplug the board from the computer and connect it to a USB charger. It listens as soon as it has power.

A custom INT8 detector cannot use the microphone of the board. Without a computer, it repeats the clip that is stored in flash.

## What happens after power-on

```mermaid
flowchart TB
	A["Power on"] --> B["Check the model file"]
	B --> C{"Microphone<br/>settings saved?"}
	C -- No --> D["Wait for a computer"]
	C -- Yes --> E["Record all the time"]
	E --> F["Every second: analyze<br/>the last 2 seconds"]
	F --> G{"Alert?"}
	G -- No --> F
	G -- Yes --> H["Switch on the alert pin<br/>Write the alert to flash"]
	H --> F
```

1. The board checks the model in flash and keeps the result. The app reads it when you connect the board.
2. It reads the microphone settings from flash. Without saved settings, it waits for a computer.
3. A separate task records audio at 32 kHz into a buffer, so the analysis never interrupts the recording. The buffer holds 41 seconds in PSRAM, or 1.3 seconds on a board without PSRAM.
4. Every second, the board has a result for the last 2 seconds, with [the same steps as the computer](1-architecture.md). [The RSED engine](7-engine.md) does a part of this work every 10 ms, while the audio arrives. On an ESP32-S3, the work takes about 0.12 seconds of each second.
5. When one of the three rules is true, the board switches on the alert pin and then writes the alert to flash.
6. If you [chose an MQTT server](../4-esp32/5-board-commands.md#step-7-send-the-alerts-to-an-mqtt-server), a separate task sends the alert from flash. The analysis does not wait for the network.

## What the alert pin does

The pin changes its level when a sound alerts. It stays on for the time that you set, from 1 to 60 seconds, after the last window with an alert. The default is 5 seconds. You also choose whether the pin is high or low during an alert.

A sound that you silenced does not move the pin. The board still writes it to the alert log.

## How long an alert takes

| Part | Time |
|---|---|
| The sound must reach the end of a window | Up to 1 second |
| The calculation after the last sound of the window, on an ESP32-S3 | About 0.06 seconds |
| The rule needs more windows, for example 2 of 3 | 0 to 3 seconds for most sounds |
| The way from flash to an MQTT server on the local network | 0.3 to 0.8 seconds in 12 tests |

On the 98 real recordings, the board found half of the detected events within 1.5 seconds in the Quiet profile and within 1.7 seconds in the Hospital profile. These times use the position in the audio and leave out the calculation.

## What the board remembers

| Data | Where | After a power cut |
|---|---|---|
| Detector, microphone settings, profile, silenced sounds, Wi-Fi network, MQTT server | Flash | Still there |
| About 8,000 alerts: time, sound and profile | Flash | Still there |
| Audio | PSRAM, 41 seconds. Without PSRAM, 1.3 seconds in internal RAM | Lost. The board never stores audio |

The board writes each alert as soon as it hears it, with a checksum. A power cut can only lose the alert that the board is writing at that moment. When the area is full, new alerts replace the oldest ones. The board deletes an alert from the list of the computer only after the computer has it.

An MQTT server has its own list, so both get every alert. The board marks an alert as sent after the server confirms it. These marks use the same area, so it holds about 4,000 alerts when the board sends each one alone.

The board has no clock of its own. With Wi-Fi, it gets the time from the internet. Without Wi-Fi, it counts the seconds since power-on, and the computer turns them into a date. A power cut stops this count, so the time of the earlier alerts is then unknown.

If the same sound comes back within 10 seconds, the board counts it as the same alert.

To read the alerts, connect the board to the computer. [The microphone guide](../4-esp32/3-board-microphone.md#step-4-let-the-board-listen-without-a-computer) shows how.

## What happens when the firmware hangs

A watchdog in the chip checks the firmware. If the analysis, the alerts or the microphone makes no progress for 10 seconds, the watchdog restarts the board. The board then reads its settings from flash and listens again. You do not have to unplug it.

The alerts stay in flash. To see why the board started last, open the details on page **5** or run `rsed board info`.

## When a computer is connected

The board sends data over USB only when the computer asks for it, so an idle or missing computer never stops it. When the app sends a recording to the board, the board stops using its microphone. It listens again 10 seconds after the last request.

## What was tested

The microphone input was tested with a signal that the chip itself generated, and the alert pin was measured. Nobody has run the board with a real microphone module, a lamp or a charger for a long time yet. Test your setup for a day before you depend on it. The [hardware page](../6-reference/8-hardware.md) lists every tested part.

RSED misses some sounds and gives some false alarms. Do not use it as the only fire alarm, medical alarm or burglar alarm.

---

**Previous:** [How RSED became fast enough for the ESP32](4-speed.md) · **Next:** [How a detector gets onto the ESP32](6-flashing.md)
