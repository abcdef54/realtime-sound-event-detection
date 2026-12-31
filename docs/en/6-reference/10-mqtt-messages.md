# MQTT messages of the ESP32

[Documentation](../README.md) › Part 6. Reference › Page 10 of 10 · [Tiếng Việt](../../vi/6-reference/10-mqtt-messages.md)

This page describes what an ESP32-S3 with a built-in detector sends to an MQTT server. To connect a board, read [Send the alerts to an MQTT server](../4-esp32/5-board-commands.md#step-7-send-the-alerts-to-an-mqtt-server).

## Connection

| Property | Value |
|---|---|
| Protocol | MQTT 3.1.1 over TLS. The board does not connect without TLS |
| Port | 8883, or the port that you choose |
| Login | None, or a user name and a password. The board has no client certificate |
| Certificate of the server | From a public authority, or from your own authority whose certificate you save on the board. The board checks the name and the dates |
| Client ID | `rsed-<device>` |
| Keep alive | 30 seconds |
| Direction | The board only publishes. It does not subscribe to a topic |

`<device>` is a random code of 8 characters, such as `0a1b2c3d`. The board creates it when you save its first server. It is not the MAC address. `rsed board mqtt` shows it in the line `Topic`. The code stays the same until you erase the board.

## Topics

| Topic | Content | QoS | Retained |
|---|---|---|---|
| `rsed/<device>/alerts` | One alert | 1 | No |
| `rsed/<device>/status` | State of the board | 0, and 1 for the message of the server about a lost board | Yes |

The user of the board needs the right to publish to both topics.

**Test this right once.** An MQTT 3.1.1 server can confirm a message that its access rules refuse. The board then counts the alert as sent. Subscribe to `rsed/<device>/alerts` with another program. Then run `rsed board mqtt --test` or press **Send test** in the app. The [test message](#test-message) must arrive in your program.

## Alert

```json
{"id":"0a1b2c3d-5e6f7a8b-127","device":"0a1b2c3d","time":"2026-12-31T01:15:42Z","sounds":["glass_break"],"silenced":[],"profile":"hospital","detector":"Strix 4.0","uptime_s":86412}
```

| Field | Meaning |
|---|---|
| `id` | Device, power-on and number of the alert. It stays the same when the board sends the alert again |
| `device` | Code of the board |
| `time` | When the board heard the sound, in UTC. `null` when a power cut happened before the board knew the time |
| `sounds` | Every sound that started this alert |
| `silenced` | The sounds in `sounds` that the user silenced. They do not move the alert pin |
| `profile` | Profile that the board uses, such as `home` or `hospital` |
| `detector` | Name of the detector |
| `uptime_s` | Seconds between power-on and the alert |

An alert is complete in one message. The board sends no message when the sound ends.

## Test message

A test uses the topic of the alerts. It has the same fields, an empty `sounds`, and the field `test`. Real alerts do not have this field. The board does not keep a test in its alert log.

```json
{"id":"0a1b2c3d-5e6f7a8b-test1","device":"0a1b2c3d","time":"2026-12-31T03:38:51Z","sounds":[],"silenced":[],"profile":"home","detector":"Strix 4.0","uptime_s":18,"test":true}
```

## Status

```json
{"online":true,"device":"0a1b2c3d","time":"2026-12-31T02:01:33Z","uptime_s":85,"last_start":"power","detector":"Strix 4.0","profile":"home","microphone":"i2s","alert_log":"ok","unsent":0,"lost":0,"wifi_dbm":-54}
```

The board publishes this message after it connects and then every 60 seconds.

| Field | Meaning |
|---|---|
| `online` | `true` from the board. `false` when the connection ended |
| `time` | When the board sent the message, in UTC |
| `uptime_s` | Seconds since power-on |
| `last_start` | Cause of the last start: `power`, `usb`, `watchdog`, `crash`, `voltage`, `software` or `other` |
| `microphone` | `i2s`, `pdm`, `none` or `error` |
| `alert_log` | `ok`, or `error` when the board cannot store alerts |
| `unsent` | Alerts that still wait in flash |
| `lost` | Unsent alerts since power-on that newer ones replaced |
| `wifi_dbm` | Strength of the Wi-Fi signal |

When the board disappears, the server publishes this shorter message about 45 seconds later.

```json
{"online":false,"device":"0a1b2c3d"}
```

## Rules for your program

- **Ignore an `id` that you already have.** The board sends an alert again when the connection ends before the confirmation arrives.
- **Accept `null` in `time`.** Use the arrival time as the latest possible time.
- **Raise no alarm for a message with `test`.** Show it as a test.
- **Treat a status as old after 3 minutes.** The server keeps the last status. `online` is `true` until the server notices the loss.
- **Accept new fields.** A later version can add some.
- **Use a persistent session with QoS 1.** The server keeps no alerts for a subscriber without one.

---

**Previous:** [Troubleshooting](9-troubleshooting.md) · **Next:** [Source code structure](../7-development/1-source-structure.md)
