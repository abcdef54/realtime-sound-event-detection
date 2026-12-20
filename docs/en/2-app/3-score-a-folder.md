# Score a folder of audio

[Documentation](../README.md) › Part 2. Use the app › Page 3 of 6 · [Tiếng Việt](../../vi/2-app/3-score-a-folder.md)

Page **4 Benchmark** runs a detector on every file in a folder. With [label files](../6-reference/3-label-files.md) it also calculates how many events the detector found and how many alerts were correct. This guide uses the folder `sounds` from [Get your first alert](../1-get-started/3-first-detection.md#step-6-prepare-a-test-folder).

## Step 1. Choose a folder to score

Use this step when you have many files. To get recall, precision and F1, at least one file needs a [JSON label file](../6-reference/3-label-files.md). Without labels the app only shows the number of alerts and the speed. The app runs the whole folder and does not copy the audio to **Recordings**. Press **4** and then **D**.

![Dialog to choose an audio folder](../../images/en/add-folder.png)

1. Paste the path of the folder and press **Enter**.
2. Check which folder is open.
3. Select **Use this folder**.

## Step 2. Choose the detector to score

Select the row of the folder and press **Enter**.

![List of detectors for the benchmark](../../images/en/score-detector.png)

1. Select a detector and press **Enter**.

## Step 3. Run on the PC

![Confirmation with the number of labeled files and the Run on PC button](../../images/en/score-run.png)

1. The number of labeled files. The app calculates scores from these files only.
2. Select **Run on PC**.

## Step 4. Read the scores

![Score table of the sounds folder](../../images/en/score-table.png)

1. The dataset that you ran.
2. **Ctrl+D** adds another folder.
3. The scores of this run. See [how to read the scores](#read-the-scores-correctly).
4. Total duration, number of alerts, speed and number of labeled files.

The app saves each run. Press **H** to see old runs. There, **Run another detector** scores the same folder again. The page [where RSED saves your files](../6-reference/4-saved-files.md) lists every file.

## Read the scores correctly

| Number | Question that it answers | Better when |
|---|---|---|
| Recall | How many of the labeled events did the detector find? | High |
| Precision | How many of the alerts on labeled files are correct? | High |
| F1 | How well balanced are recall and precision? | High |
| Alerts per hour | How often does the app alert in one hour, including correct alerts? | Low on background audio |

- A short test does not show the accuracy. The example above has 4 alerts in 30 seconds because each file contains a sound that needs an alert. So 480 alerts per hour is not a false alarm rate.
- To measure false alarms, use many hours of background audio from the place where the device will be.
- Compare two detectors on the same folder with the same labels.

The scores of Strix 4.0 on a large dataset are on the page [Detectors and scores](../6-reference/7-detectors-and-scores.md#strix-40-results).

## Choose how alerts match events

The scores depend on two choices. Press **C** and **T** on page 4 to change them.

| Choice | Meaning |
|---|---|
| Class-aware | The alert must name the correct sound. This is the default |
| Class-agnostic | An alert with any sound counts |
| @any | An alert at any time during the event counts. This is the default |
| @5s | The alert must come within 5 seconds after the event starts |

- Press **I** to see the scores of each sound.
- An alert with several sounds counts once for each sound. RSED checks each one against the labels.
- Precision also uses your judgments of alerts from the web page when they exist.
- A dash means that there is no data for this number.

## Audio that RSED reads

RSED reads WAV, FLAC, MP3, Ogg, Opus and AIFF files in the folder and in its subfolders. For the CochlScene dataset, read [Use CochlScene](../6-reference/3-label-files.md#use-cochlscene).

## Score the recordings on page 3

Press **E** on page 4 to score the recordings that you added and labeled. In an empty workspace, **E** runs the three bundled samples and scores them. If the workspace contains only samples, press **Shift+E** to run all three.

## Share scores without audio

1. Press **F12** to save the scores in `benchmarks/exports/`.
2. On the other computer or in the other workspace, press **F11** and open the file.
3. After you import two files, press **S** on page 7 to compare them.

You can also use these commands.

```sh
rsed benchmark export --model strix_4.0 --out scores.json
rsed benchmark import scores.json
rsed benchmark list
rsed real-life compare --imported --list-runs
```

The file contains the detector, the device, the total scores, the speed and a hash of the audio and the labels. It does not contain audio, recording names, paths, notes or single labels. RSED compares two files only when the recordings, the labels and the scoring rules are the same.

## Run the folder on the ESP32

1. Connect a board that runs the detector, as described in [Install a detector on the board](../4-esp32/2-install-a-detector.md).
2. In the last dialog before the run, select **Check ESP32**. RSED reads the firmware.
3. Select **Run on ESP32**. The button is active only when the board runs the chosen detector.

RSED sends the audio over USB and never flashes the board in this step. If you changed the board or its firmware, select **Check ESP32 again**. Test a small folder before you run a large one.

---

**Previous:** [Review alerts and share a report](2-review-and-report.md) · **Next:** [Compare two detectors](4-compare-detectors.md)
