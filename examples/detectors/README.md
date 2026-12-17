# Try a detector on the same recording as Strix

[Install RSED Desktop](../../README.md#quick-start), then run the commands in this directory. The examples work from a copy of this directory outside the repository. Keep using the same working directory so all commands see the same recordings.

The [two-second recording](fixtures/tones.wav) contains 500 Hz from 0.25 to 0.50 seconds, then 1,000 Hz from 0.50 to 0.75 seconds. The rest is silent. [Reference intervals](fixtures/expected.json) and [labels](fixtures/labels.json) come from the signal generator.

## Review events without installing a detector

```text
rsed real-life prepare fixtures/tones.wav --store demo --parts 1
rsed real-life import-results tones fixtures/expected.json --store demo
rsed tui --store demo
```

Press **3**, select **tones**, then press **K** and **Enter**. The two markers are at 0.50 and 0.75 seconds, when each measurement ends. Use **W** to open the spectrogram. For your own audio, follow the [result format guide](../../docs/results.md).

## Run a configuration-only model

```text
rsed detectors install peaks_tflite.zip
rsed detectors peaks_tflite --test
rsed real-life run tones --model peaks_tflite --store demo
rsed real-life run tones --model strix_4.0 --store demo
```

The 16 kHz TFLite model detects positive and negative peaks. Expect both classes on this recording. [How the models were built](build_examples.py) also covers the ONNX equivalent. Install the optional ONNX runtime before using `peaks_onnx.zip`.

## Run a custom Python detector

Read [the code](tone_pair/adapter.py) and [manifest](tone_pair/manifest.json) before authorizing execution. The adapter measures two Fourier amplitudes at 8 kHz in 250 ms windows. Its only dependency is NumPy. A dedicated interpreter isolates library versions. **Trusted code runs with your account's permissions.**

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

Press **3**, **K**, then **B** inside Saved runs. Use the arrow keys to move between events and **P** to cycle through runs at a shared marker. The reference and Python results should agree on both markers. Strix reports hazard classes and the waveform model reports peaks. Their different label sets rule out a direct accuracy comparison on these annotations.

Use `rsed detectors tone_pair --revoke` to withdraw permission. `rsed detectors remove tone_pair` and `rsed detectors remove peaks_tflite` remove the installed copies and keep all saved runs.

## Repeat the compatibility checks

Run [verify.py](verify.py) with the Python interpreter from the **desktop** environment. Supply the separate interpreter created above with `--trust-python`. This authorizes the included Python code for this test in a temporary detector store.

```sh
python verify.py --trust-python .tone-env/bin/python
```

On Windows use `python verify.py --trust-python .\.tone-env\Scripts\python.exe`. The script checks discovery, inference, review data, one-to-one interval scoring, optional runtime errors, CSV and removal. It expects two correct matches and no extra alerts from the tone detector. This is a synthetic integration test. It does not estimate real-world accuracy.

To change the example, update the adapter or signal generator and run [build_fixture.py](build_fixture.py) to refresh checksums and reference files. See the [Python developer guide](../../docs/python-adapters.md) for the adapter contract and debugging steps.
