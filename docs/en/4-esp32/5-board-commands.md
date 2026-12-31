# Control the board with commands

[Documentation](../README.md) › Part 4. ESP32-S3 › Page 5 of 6 · [Tiếng Việt](../../vi/4-esp32/5-board-commands.md)

The commands find the port. A command asks before it writes. In a script, add `--yes` to skip the question.

## Choose one of several boards

With several boards, a command in a terminal shows a list and asks for a number. This command shows the same list.

```text
rsed board list
```

```text
   Runs            Port            ID
1  Strix 4.0       /dev/ttyACM0    7c:e8:b1:00:00:01
2  not known yet   on Windows      7c:e8:b1:00:00:02
```

To skip the question, add `--port` with the ID or the port. The ID belongs to the board and stays the same when the port changes.

```text
rsed board info --port 7c:e8:b1:00:00:01
```

**In a script, always add `--port`.** A script gets no question. Without `--port` it uses the board that has an open port, and it stops when several boards have one.

In WSL, the list also shows the boards that Windows holds. When you choose one, RSED attaches it to WSL, and Windows programs can no longer use it. If you never shared the board, `rsed board list` prints the command to run once in PowerShell.

## Step 1. Install a detector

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

In a terminal, the last line keeps moving and shows the current step with its time. The longest step reads the whole flash for a backup. It takes about 90 seconds, so it also shows a percentage. Each step of more than a second keeps its time when it ends.

If the board has a program that this computer has no backup of, the command backs it up and then writes. Add `--no-backup` to skip the backup.

## Step 2. See what the board runs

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
Last start  USB
Running for 0 h 0 min
```

## Step 3. Compare the board with the computer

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

To score a whole folder on the board, [prepare the folder `sounds`](../1-get-started/3-first-detection.md#step-6-prepare-a-test-folder) and use this command.

```text
rsed benchmark run sounds --board
```

```text
ESP32  strix_4.0  3 files, 30 s, 1 with labels
  home      4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
  hospital  4 alerts, 480.0 per hour  ·  found 1/1 events  ·  precision 100%
```

On the computer, the `hospital` profile has 5 alerts for the same folder. The spectrum and the network on the board have small rounding differences, so a score very close to the threshold can give another result.

## Step 4. Set up the microphone and the alert pin

Connect the wires as in [Add a microphone to the board](3-board-microphone.md#step-1-connect-a-microphone-to-the-board).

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

## Step 5. Listen with the microphone of the board

```text
rsed listen --mic board --on board
```

Press **Ctrl+C** to stop. Use `--on pc` instead of `--on board` if the computer should run the detector. Add `--save alerts` to keep the audio around each alert.

After that you can connect the board to a charger and let it listen alone. To read the alerts that it heard, connect it to the computer and run this command. The board keeps the alerts without power.

```text
rsed board alerts
```

## Step 6. Connect the board to Wi-Fi

The ESP32-S3 only uses 2.4 GHz networks with WPA2, WPA3 or no password. It cannot use a network that asks for a user name or opens a login page.

```text
rsed board wifi --name "My network"
rsed board wifi
rsed board wifi --forget
```

The first command asks for the password, saves the network and waits for the result. For a network without a password, add `--open`. The second command shows the state. The last one removes the network.

This is the state while the board cannot find its network.

```text
Network           My network
State             Not connected
Network not found. The ESP32 only uses 2.4 GHz.
The board tries again on its own.
```

The board continues to listen while it has no network. The wait between two tries grows from 1 second to 5 minutes. To try at once, run the first command again.

The board never sends the password back to the computer. A firmware backup of the board contains it.

## Step 7. Send the alerts to an MQTT server

You need the Wi-Fi network of step 6 and an MQTT server with TLS. The board also needs the internet, because it reads the time from `pool.ntp.org`. Without the time it cannot check the certificate of the server, so it does not connect.

```text
rsed board mqtt --server mqtt.example.com --user ward-3
rsed board mqtt
rsed board mqtt --forget
```

The first command asks for the password, saves the server and waits for the result. Leave out `--user` if the server has no login. The usual port is 8883. For another one, write `--server mqtt.example.com:8884`. The second command shows the state. The last one removes the server.

If your own authority signed the certificate of the server, add the certificate of that authority.

```text
rsed board mqtt --server 192.168.1.10 --user ward-3 --ca ca.crt
```

This is the state after the connection.

```text
Server            192.168.1.10:8883
State             Connected
User              ward-3
Certificate       Own file
Topic             rsed/0a1b2c3d/alerts
Alerts to send    0
```

To check the way to your program without a sound, send a test message.

```text
rsed board mqtt --test
```

```text
The server confirmed the test message. Look for it in the program that gets the alerts.
```

The command shows the state first. Without a connection, or when the server does not confirm the message, it ends with an error.

The board sends every alert that it hears from now on. Earlier alerts stay on the board for `rsed board alerts`. While the network or the server is away, new alerts wait in flash, also without power. The board sends them in order when the connection returns.

If you save another server, the board sends the waiting alerts to the new one. To drop them, run `rsed board mqtt --forget` before you save the new server.

The server can get an alert twice. [MQTT messages of the ESP32](../6-reference/10-mqtt-messages.md) describes the topics and the fields for the program on your server.

The board stores the password without encryption and never sends it back to the computer. A firmware backup of the board contains it.

## Step 8. Back up, restore and erase

```text
rsed board backup
rsed board backups
rsed board restore 20261219T140708Z
rsed board erase
```

`rsed board backups` prints the name of each backup. Use the first part of the name in the `restore` command. If you changed the microphone settings after the backup, `restore` stops and tells you to add `--all`. This option also returns the old settings.

Backups are in `RSED/firmware-backups` in your home folder. A backup can contain the passwords of the Wi-Fi network and the MQTT server, so do not put it in Git.

To install your own INT8 detector with commands, read [Run your detector on an ESP32](../5-custom-detectors/6-run-on-esp32.md).

---

**Previous:** [Back up, restore or erase the board](4-backup-restore-erase.md) · **Next:** [Control the board from Python](6-board-python.md)
