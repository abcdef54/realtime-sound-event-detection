# Get your first alert

[Documentation](../README.md) › Part 1. Get started › Page 3 of 3 · [Tiếng Việt](../../vi/1-get-started/3-first-detection.md)

In this tutorial you open the app, run a detector on a bundled recording of breaking glass, and see why it gave an alert. You do not need a microphone or an ESP32. [Install RSED](2-installation.md) first.

## Open the app

Open the app with this command.

```text
rsed tui --lang en
```

In each picture, the numbers in red circles match the numbers in the explanation. The pictures use a simulated microphone. You can press the key shown on a button or click it.

## Step 1. Look at the home page

![Home page with the page bar, the Run sample button and the Doctor button](../../images/en/home.png)

1. The eight pages of the app. Press **1** to **8** to switch.
2. **S Run sample** runs the detector on the glass sample.
3. **Ctrl+R Doctor** tests the main functions of the app.
4. The last line always shows the keys for the current page.

## Step 2. Check the app

Press **Ctrl+R** and wait a few seconds.

![Doctor results with a check mark on each line](../../images/en/doctor.png)

1. The first line says whether RSED works. Below it, ✓ means passed and ✗ means failed. ○ means that RSED could not check this part, for example because no board is connected. ! means that the board works but some alerts start at another time than on the PC.
2. Press **Esc** to close.

## Step 3. Choose a detector

Press **2**. Move to a row with the arrow keys and press **Enter**.

![Detectors page with the eight built-in detectors](../../images/en/detectors.png)

1. Page **2 Detectors**.
2. ● marks the active detector. The default is `strix_4.0`.
3. This part lists the sounds that the detector recognizes.

## Step 4. Run the bundled sample

Press **1** and then **S**. When it finishes, press **3** to open **Recordings**.

![Recordings page after the glass sample ran](../../images/en/sample-result.png)

1. The selected recording. ✓ in the **PC** column means that it has a result.
2. **R Run on PC** runs the detector on the selected recording.
3. Each row is one alert with its time, profile and sound. For this sample you see **Glass break** at 6.00s.

## Step 5. See why the detector alerted

Press **Enter** to move to the alert table and then press **N**.

![Timeline of a glass alert](../../images/en/timeline.png)

1. The waveform of the recording and the position of the alert.
2. The profile and the detector that alerted.
3. Press **Space** to play this part of the audio.

The middle of the dialog shows the score of each 2-second window and the threshold. Press **Esc** to close.

## Step 6. Prepare a test folder

The next pages use a folder named `sounds` with the three bundled samples. Do exactly this to get the same results as those pages.

1. In the root folder of the repository, create the folder and copy the samples.

Linux and WSL 2:

```bash
mkdir sounds
cp src/rsed/resources/samples/*.mp3 sounds/
```

Windows PowerShell:

```powershell
mkdir sounds
copy src\rsed\resources\samples\*.mp3 sounds
```

2. Create the file `sounds/glass_break.json` with this content. `start` and `end` are in seconds.

```json
{"events": [{"hazard": "glass_break", "start": 4.5, "end": 7}]}
```

To test your own audio, add files to this folder. To score a file, create a JSON label file with the same name beside it, like `glass_break.json` and `glass_break.mp3`.

- `hazard` is the ID of the sound.
- `start` and `end` are the seconds where the sound starts and ends, from the beginning of the file.
- For a file with no sound that needs an alert, write `{"events": []}`.

The page [Label files](../6-reference/3-label-files.md) has every rule, four ways to create label files and a table of errors.

You can use the labels `explosion`, `glass_break`, `scream`, `alarm`, `baby_cry`, `siren`, `dog_bark` and `adult_cry`. A file without labels also runs, but it only gives the number of alerts.

## What to do next

- To run your own audio, read [Work with recordings](../2-app/1-recordings.md).
- To get a score for the folder `sounds`, read [Score a folder of audio](../2-app/3-score-a-folder.md).
- To put the detector on a board, read [Prepare the ESP32-S3](../4-esp32/1-prepare-the-board.md).

---

**Previous:** [Install RSED](2-installation.md) · **Next:** [Work with recordings](../2-app/1-recordings.md)
