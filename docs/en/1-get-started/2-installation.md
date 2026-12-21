# Install RSED

[Documentation](../README.md) › Part 1. Get started › Page 2 of 3 · [Tiếng Việt](../../vi/1-get-started/2-installation.md)

Choose the section for your system. At the end you run a bundled sample to check the installation.

The detectors are part of the repository. You do not need a GPU.

## Windows 10 and 11

1. Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Install [MSYS2](https://www.msys2.org/). Open **MSYS2 UCRT64** and run `pacman -S mingw-w64-ucrt-x86_64-gcc`.
3. Open PowerShell and run these commands.

```powershell
$env:Path = "C:\msys64\ucrt64\bin;$env:Path"
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop --no-editable
.\.venv\Scripts\Activate.ps1
```

The option `--no-editable` lets the folder name contain Vietnamese letters. If PowerShell blocks `Activate.ps1`, skip that line. Type `.\.venv\Scripts\rsed.exe` instead of `rsed` in every command below.

## Linux and WSL 2

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. On Ubuntu, run `sudo apt install git build-essential`.
3. Run these commands.

```bash
git clone --depth 1 https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
uv sync --locked --python 3.12 --extra desktop
source .venv/bin/activate
```

## macOS

RSED was not tested on a Mac. The app needs a LiteRT package for your processor. If `uv` finds none, use Windows or Linux.

1. Run `xcode-select --install` to install the C compiler.
2. If you have Homebrew, run `brew install uv`.
3. Run the commands of the section [Linux and WSL 2](#linux-and-wsl-2).
4. Open **Privacy & Security → Microphone** and allow the terminal to use the microphone.

Hold **Fn** if the keys **F1** to **F12** do not reach the app.

## Check the installation

Run the detector on the bundled 10-second sample of breaking glass.

```text
rsed detect --sample glass_break
```

You should see one glass alert at 6 seconds for each profile. The time and the memory on the first line differ between computers.

```text
181.6 ms  ·  RTF 0.018  ·  RSS 50.7 MiB
Strix 4.0 (int8)  10.00 s
home  1 alert(s)
  6.00 s  glass_break
hospital  1 alert(s)
  6.00 s  glass_break
```

`home` is for a quiet place. `hospital` is for a crowded place. Both profiles use the same network and have different alert thresholds. RTF is the processing time divided by the length of the audio. An RTF below 1 means that the computer is faster than real time.

## Add FFmpeg for the microphone and sound playback

FFmpeg is optional. RSED works without it, except for the features in the second column.

| Without FFmpeg | Only with FFmpeg |
|---|---|
| Detect sounds in WAV, FLAC, MP3 and OGG files | Listen with a microphone of the computer |
| Score folders and compare detectors | Play sound in the app and hear the alert sound |
| Review and label on the web page, with sound | Add video, M4A and AAC files |
| Install detectors on the ESP32 and use its microphone | Show a video next to a recording on the web page |

On Windows and Linux, the app installs it.

1. Open the app with `rsed tui` and press **F2**.
2. Go to **Extra features** at the end of the list.
3. Select **Install FFmpeg**, then **Install**.

![Settings with the button Install FFmpeg](../../images/en/extra-features.png)

1. What FFmpeg adds.
2. Whether this computer has it.
3. The button that installs it. After the installation, the same place has the button **Uninstall FFmpeg**.

RSED downloads between 50 and 90 MB from [FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds), checks the SHA-256 and puts the programs in `~/RSED/tools/ffmpeg`. On Linux they take about 500 MB. These builds use the GPL licence. The Python environment does not change.

If FFmpeg is already on your PATH, the app finds it and shows no button. You can also install it yourself with `sudo apt install ffmpeg` on Ubuntu or `brew install ffmpeg` on macOS. The app has no download for macOS.

The copy that the app installs on Linux records through PulseAudio or PipeWire, which Ubuntu has. If your system has only ALSA, install FFmpeg from your distribution.

On WSL 2, the app installs the Linux programs, which cannot use the microphones of Windows. For those, put the folder of the Windows program `ffmpeg.exe` on your PATH.

## Open RSED again later

Open a new terminal in the folder `realtime-sound-event-detection` and activate the environment.

| System | Command |
|---|---|
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Linux, WSL 2 and macOS | `source .venv/bin/activate` |

Then run any `rsed` command, such as `rsed tui --lang en` to open the app. To save the language for the app and the command help, run `rsed language en` or `rsed language vi` once.

## Update RSED

Close RSED. Run `git pull` in the folder `realtime-sound-event-detection`. Then run the command for your system.

| System | Command |
|---|---|
| Windows | `uv sync --locked --python 3.12 --extra desktop --no-editable --reinstall-package rsed` |
| Linux, WSL 2 and macOS | `uv sync --locked --python 3.12 --extra desktop` |

Your recordings and results are in another folder, so an update does not change them.

## Choose another installation profile

Most people need only the profile `desktop`, which the commands above install.

Replace `desktop` with one profile below. Add `--branch <tag>` to the clone command to select a specific release. Older versions may have different setup instructions.

| Profile | Use |
|---|---|
| `desktop` | CPU detection, terminal dashboard, mic, web review and USB |
| `lite` | CPU recording analysis from the CLI |
| `research` | CPU training and evaluation |
| `cuda` | Linux research with an NVIDIA GPU and compatible driver |
| `export` | CPU model export with TensorFlow |
| `full` | Desktop, research, export and tests on CPU |

Lite and Desktop use C for audio processing and LiteRT for inference, with no PyTorch, TensorFlow or CUDA downloads. For pip, run `python -m pip install '.[desktop]'` in a Python 3.12 environment. RSED supports Python 3.10 to 3.14.

## Download a smaller copy

For Lite or Desktop, replace the clone step with these commands. Both include the sample recordings.

```sh
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/abcdef54/realtime-sound-event-detection.git
cd realtime-sound-event-detection
git sparse-checkout set src/rsed rsed_c/core
```

Continue from the `uv sync` step for your OS. Use `git sparse-checkout disable` to restore the full source tree.

---

**Previous:** [What RSED does](1-introduction.md) · **Next:** [Get your first alert](3-first-detection.md)
