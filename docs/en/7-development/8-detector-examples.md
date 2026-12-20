# Detector examples

[Documentation](../README.md) › Part 7. Development › Page 8 of 10 · [Tiếng Việt](../../vi/7-development/8-detector-examples.md)

Use the supplied audio to check where alerts appear on the timeline. You can import the reference events alone or run any of the detectors below.

## Prepare the recording once

Install [RSED Desktop](../1-get-started/2-installation.md). Run all commands from `examples/detectors` or a standalone copy of that directory. Use the same working directory throughout so the commands share `results/demo`. If `rsed` is outside your PATH, use the absolute path to the executable in the Desktop environment.

```text
rsed real-life prepare fixtures/tones.wav --store demo --parts 1
```

The [recording](../../../examples/detectors/fixtures/tones.wav) contains two consecutive tones. The rest of the recording is silent. The generator provides [event labels](../../../examples/detectors/fixtures/labels.json) and [reference predictions](../../../examples/detectors/fixtures/expected.json). The alert marker falls at the end of each measurement.

| Tone | Interval | Alert |
|---|---|---|
| 500 Hz | 0.25–0.50 s | 0.50 s |
| 1,000 Hz | 0.50–0.75 s | 0.75 s |

## Review events without installing a detector

```text
rsed real-life import-results tones fixtures/expected.json --store demo
rsed tui --store demo
```

Press **3**, select **tones**, then press **K** and **Enter**. Check the two markers against the table. Press **W** for the spectrogram. Quit the dashboard before continuing in the same terminal.

For other recordings, see the [result format](../6-reference/5-result-files.md). From a standalone copy, use the [online guides](https://github.com/abcdef54/realtime-sound-event-detection/tree/main/docs).

## Run TFLite and Strix

The TFLite example measures peaks in the waveform. Strix identifies sound categories. Both commands use the recording prepared above.

```text
rsed detectors install peaks_tflite.zip
rsed detectors peaks_tflite --test
rsed real-life run tones --model peaks_tflite --store demo
rsed real-life run tones --model strix_4.0 --store demo
```

The 16 kHz TFLite model detects positive and negative peaks. Expect both classes on this recording. [How the models were built](../../../examples/detectors/build_examples.py) also covers the ONNX equivalent. Install the optional ONNX runtime before using `peaks_onnx.zip`.

## Run a custom Python detector

Read [the code](../../../examples/detectors/tone_pair/adapter.py) and [manifest](../../../examples/detectors/tone_pair/manifest.json) before authorizing execution. The adapter measures two Fourier amplitudes at 8 kHz in 250 ms windows. Its only dependency is NumPy. A dedicated interpreter isolates library versions. **Trusted code runs with your account's permissions.**

```text
rsed detectors validate tone_pair
rsed detectors install tone_pair
```

On Linux or WSL use the following commands.

```sh
python3 -m venv .tone-env
.tone-env/bin/python -m pip install "numpy>=1.24"
rsed detectors tone_pair --trust-python .tone-env/bin/python
```

On Windows use PowerShell.

```powershell
py -3.12 -m venv .tone-env
.\.tone-env\Scripts\python.exe -m pip install "numpy>=1.24"
rsed detectors tone_pair --trust-python .\.tone-env\Scripts\python.exe
```

Now run these commands on either platform.

```text
rsed detectors tone_pair --test --json
rsed real-life run tones --model tone_pair --store demo
rsed tui --store demo --model tone_pair
```

Press **3**, **K**, then **B** inside Saved runs. Use the arrow keys to move between events and **P** to cycle through runs at a shared marker. If you imported the reference, its two markers should coincide with the Python results. Strix reports hazard classes and the waveform model reports peaks. Their different label sets rule out a direct accuracy comparison on these annotations.

## Train a small detector

`make_beeps.py` writes a labeled practice folder. [`train_waveform.py`](../../../examples/detectors/train_waveform.py) trains a small TFLite model on a labeled folder and writes a detector package. It needs the `desktop` and `export` extras on Linux or WSL.

```text
python make_beeps.py
python train_waveform.py beeps/train --id beeps --out my_beeps.zip
```

`beeps.zip` is the result of these two commands.

## Clean up

Use `rsed detectors tone_pair --revoke` to withdraw permission. `rsed detectors remove tone_pair` and `rsed detectors remove peaks_tflite` remove the installed copies and keep all saved runs.

## Repeat the compatibility checks

Keep the Python environment from the previous example. Run [verify.py](../../../examples/detectors/verify.py) with the Python interpreter from the **desktop** environment. Supply the separate interpreter created above with `--trust-python`. This authorizes the included Python code for this test in a temporary detector store.

```sh
python verify.py --trust-python .tone-env/bin/python
```

On Windows use `python verify.py --trust-python .\.tone-env\Scripts\python.exe`. The script checks discovery, inference, review data, one-to-one interval scoring, optional runtime errors, CSV and removal. It expects two correct matches and no extra alerts from the tone detector. This is a synthetic integration test. It does not estimate real-world accuracy.

To change the example, update the adapter or signal generator and run [build_fixture.py](../../../examples/detectors/build_fixture.py) to refresh checksums and reference files. See the [Python developer guide](3-python-adapters.md) for the adapter contract and debugging steps.

---

**Previous:** [Test firmware Waveform v1](7-waveform-firmware.md) · **Next:** [Faster INT8 models on x86](9-int8-on-x86.md)
