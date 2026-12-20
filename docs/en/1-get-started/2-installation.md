# Install RSED

[Documentation](../README.md) › Part 1. Get started › Page 2 of 3 · [Tiếng Việt](../../vi/1-get-started/2-installation.md)

Choose the section for your system. At the end you run a bundled sample to check the installation.

The detectors are part of the repository. You do not need a GPU.

## Windows 10 and 11

1. Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Install [MSYS2](https://www.msys2.org/). Open **MSYS2 UCRT64** and run `pacman -S mingw-w64-ucrt-x86_64-gcc`.
3. To play audio and use a microphone, install [FFmpeg](https://ffmpeg.org/download.html). Add the folder with `ffmpeg.exe`, `ffprobe.exe` and `ffplay.exe` to PATH.
4. Open PowerShell and run these commands.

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
2. On Ubuntu, run `sudo apt install git build-essential ffmpeg`.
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
2. If you have Homebrew, run `brew install uv ffmpeg`.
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

## Open RSED again later

Open a new terminal in the folder `realtime-sound-event-detection` and activate the environment.

| System | Command |
|---|---|
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |
| Linux, WSL 2 and macOS | `source .venv/bin/activate` |

Then run any `rsed` command, such as `rsed tui --lang en` to open the app.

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

Lite and Desktop use C for audio processing and LiteRT for inference, with no PyTorch, TensorFlow or CUDA downloads. For pip, run `python -m pip install '.[desktop]'` in a Python 3.12 environment.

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
