# Train a small model

[Documentation](../README.md) › Part 5. Custom detectors › Page 2 of 6 · [Tiếng Việt](../../vi/5-custom-detectors/2-train-a-model.md)

This way uses [`train_waveform.py`](../../../examples/detectors/train_waveform.py). The script reads a folder of labeled audio, trains a small network with TensorFlow and writes a ZIP package.

To try the other parts of this guide before you train, use the package [`examples/detectors/beeps.zip`](../../../examples/detectors/beeps.zip) and go to [install the package](5-install-and-use.md#install-and-check-the-package).

## Step 1. Install the training tools

Use Linux or WSL 2. This command also downloads TensorFlow and PyTorch, so it needs a few GB of disk space.

```bash
uv sync --locked --python 3.12 --extra desktop --extra export
source .venv/bin/activate
```

## Step 2. Prepare the data

Create the practice dataset. The script writes 40 files to `beeps/train` and 12 files to `beeps/test`. Each file is 4 seconds long. It has the label `low_beep`, the label `high_beep`, or only noise.

```bash
python examples/detectors/make_beeps.py
```

For your own data, follow the page [Label files](../6-reference/3-label-files.md) and these points.

- Keep the training folder and the test folder apart. Put all clips from one recording in the same folder.
- Name each `hazard` after your sound. Each different name becomes a label of the model.
- Add many `{"events": []}` files with background audio from the place of use. Without them the model gives many false alarms.

## Step 3. Train

```bash
python examples/detectors/train_waveform.py beeps/train --id beeps --out beeps.zip
```

```text
224 training windows, 56 check windows
high_beep: found 4/4, false 0/52
low_beep: found 8/8, false 0/48
Saved beeps.zip  106 kB
```

The script keeps one fifth of the files to check the result. For each label, `found` counts the windows with the sound that the model found. `false` counts the false alarms.

TensorFlow also prints some warnings about CUDA. You can ignore them.

| Option | Meaning |
|---|---|
| `--id` | ID of the detector in RSED. Use lowercase letters, digits, `_`, `-` and `.` |
| `--epochs` | Number of training passes. Default 40 |
| `--threshold` | Alert threshold from 0 to 1. Default 0.5. Raise it to get fewer false alarms |

The model uses 1-second windows at 16 kHz. To change the network, edit the function `network` in the script. It is a starting point, not an optimized model. Continue with [install the package](5-install-and-use.md#install-and-check-the-package).

---

**Previous:** [Choose how to create a detector](1-choose-a-way.md) · **Next:** [Package an existing model](3-package-a-model.md)
