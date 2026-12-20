# Real-time Sound Event Detection

**English** · [Tiếng Việt](docs/vi/README.md)

RSED detects and timestamps sounds on a PC or an ESP32-S3. It recognizes explosions (including fireworks), breaking glass, screams, alarms, baby crying, sirens, dog barking and adult crying or distress.

![RSED Home with an empty workspace](docs/images/en/terminal.png)

- Test recordings, listen with a microphone, and compare detectors in a terminal app.
- Do the same work with the `rsed` commands or from Python.
- Run the same detector on an ESP32-S3 N16R8, with or without the computer.
- Add your own detector.

[Listen to six examples](https://abcdef54.github.io/realtime-sound-event-detection/#reports/2026-12-16#nghe-thu) · [Browse the research journal](https://abcdef54.github.io/realtime-sound-event-detection/) (in Vietnamese)

## Quick start

The detectors are in the repository, and you do not need a GPU. Windows needs other commands, which are on the [installation page](docs/en/1-get-started/2-installation.md). On Ubuntu or WSL 2, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these commands.

```bash
sudo apt install git build-essential
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
rsed detect --sample glass_break
```

Both `home` and `hospital` report one `glass_break` alert at **6.00 s**. Then open the app.

```bash
rsed tui
```

Continue with [Get your first alert](docs/en/1-get-started/3-first-detection.md).

## Documentation

The [documentation](docs/en/README.md) goes from the first installation to your own firmware. Each part has an English and a Vietnamese version.

| Part | What you learn |
|---|---|
| [1. Get started](docs/en/1-get-started/1-introduction.md) | What RSED does, how to install it and how to see the first alert |
| [2. Use the app](docs/en/2-app/1-recordings.md) | Recordings, labels, scores, comparisons and the microphone |
| [3. Commands and Python](docs/en/3-commands-and-python/1-command-line.md) | The same work from a terminal or from your program |
| [4. ESP32-S3](docs/en/4-esp32/1-prepare-the-board.md) | Put a detector on a board and let the board listen alone |
| [5. Custom detectors](docs/en/5-custom-detectors/1-choose-a-way.md) | Train or package your own detector |
| [6. Reference](docs/en/6-reference/1-app-pages-and-keys.md) | Keys, commands, file formats, hardware and [troubleshooting](docs/en/6-reference/9-troubleshooting.md) |
| [7. Development](docs/en/7-development/1-source-structure.md) | The source code, the SDK, the tests and the firmware |
| [8. How RSED works](docs/en/8-how-it-works/1-architecture.md) | The path from sound to alert, the two profiles, the speed and the board without a computer |

## Strix 4.0 results

The default detector is **Strix 4.0**. It applies two sets of alert thresholds to the same audio: Quiet (`home`) for quiet rooms and Hospital (`hospital`) for busy indoor spaces.

The table shows how many of the 355 labeled events in 98 recordings the detector found. **@5s** counts detections within five seconds after the event starts. **@any** has no such limit.

| Profile | Platform | Correct sound @5s | Correct sound @any |
|---|---|---:|---:|
| Quiet | PC | 287/355 (80.85%) | 305/355 (85.92%) |
| Quiet | ESP32-S3 | 284/355 (80.00%) | 303/355 (85.35%) |
| Hospital | PC | 251/355 (70.70%) | 272/355 (76.62%) |
| Hospital | ESP32-S3 | 244/355 (68.73%) | 270/355 (76.06%) |

The Hospital profile has not been tested in a real hospital. The page [Detectors and scores](docs/en/6-reference/7-detectors-and-scores.md) has the method, the other detectors and the speed on the ESP32-S3.

RSED misses some sounds and gives some false alarms. Do not use it as the only fire alarm, medical alarm or burglar alarm.

## License

The code of RSED uses the [MIT License](LICENSE). The [third-party notices](THIRD_PARTY_NOTICES.md) list the parts from other projects and the sources of the sample sounds. The [changelog](CHANGELOG.md) lists the changes of each version.
