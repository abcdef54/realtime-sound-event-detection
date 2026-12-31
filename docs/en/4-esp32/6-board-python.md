# Control the board from Python

[Documentation](../README.md) › Part 4. ESP32-S3 › Page 6 of 6 · [Tiếng Việt](../../vi/4-esp32/6-board-python.md)

The module `rsed.board` takes the same steps as the app and the `rsed board` commands. With several boards, replace `"auto"` with the port name or with the ID from `rsed board list`.

## Step 1. Install a detector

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

## Step 2. Send audio to the board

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

## Step 3. Set up the microphone and read the alerts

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

## Step 4. Receive live alerts from the microphone of the board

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

## Step 5. Connect the board to Wi-Fi and an MQTT server

**This code saves the settings on the board.** `getpass` asks for each password, so it does not appear in the code.

```python
import time
from getpass import getpass

from rsed import board

with board.connect() as esp32:
	esp32.join_wifi("My network", getpass("Wi-Fi password: "))
	esp32.use_mqtt("mqtt.example.com", 8883, "ward-3", getpass("MQTT password: "))
	end = time.monotonic() + 60
	while (now := esp32.mqtt()).state in ("waiting", "connecting") and time.monotonic() < end:
		time.sleep(0.5)

print(now.state, now.problem, f"rsed/{now.device}/alerts", now.unsent)
```

```text
connected  rsed/0a1b2c3d/alerts 0
```

If the connection fails, `state` is `retrying` and `problem` is `address`, `certificate`, `login` or `lost`. `unsent` counts the alerts that the server does not have. For a certificate of your own authority, add `ca="ca.crt"`. `esp32.forget_mqtt()` and `esp32.forget_wifi()` remove the settings.

This code sends a test message and waits for the server. The result is `confirmed`, `failed`, or empty when the board has no connection.

```python
from rsed import board
from rsed.reallife.board_mqtt import send_test

with board.connect() as esp32:
	print(send_test(esp32).test)
```

## Step 6. Back up and restore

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

---

**Previous:** [Control the board with commands](5-board-commands.md) · **Next:** [Choose how to create a detector](../5-custom-detectors/1-choose-a-way.md)
