# Listen live with a microphone

[Documentation](../README.md) › Part 2. Use the app › Page 5 of 6 · [Tiếng Việt](../../vi/2-app/5-live-listening.md)

Page **6 Live mic** listens with a microphone and alerts you when it hears a sound. This page uses the microphone of the computer. To use a microphone on the board, finish this page and then read [Add a microphone to the board](../4-esp32/3-board-microphone.md).

You need FFmpeg. If page 6 does not find it, [install it with **F2**](../1-get-started/2-installation.md#add-ffmpeg-for-the-microphone-and-sound-playback). On WSL 2, put the folder of the Windows program `ffmpeg.exe` on your PATH to use the microphones of Windows.

## Step 1. Test live with a microphone

Connect a microphone and press **6**.

![Live mic page with three choices and the start button](../../images/en/listen-setup.png)

1. **Listen with** chooses the microphone.
2. **Run on** chooses where the detector runs. Choose **PC**.
3. **Save** chooses the audio to keep. To listen for hours, choose **Only around alerts**.
4. **R** starts listening.
5. **Ctrl+N Alerts** chooses how RSED alerts you.

## Step 2. Choose how RSED alerts you

Press **Ctrl+N**. Skip this step to keep the default settings.

![Alerts dialog with the profile, the sounds and the kinds of alert](../../images/en/listen-alerts.png)

1. The profile that the alerts follow.
2. Press **Space** to turn a sound on or off.
3. Choose an alert sound, a desktop notification, or both.
4. **Try it** plays an example alert.
5. **Save** keeps your choices.

## Step 3. Listen and watch the alerts

Press **R** and make a sound that the detector recognizes. You can play a sample file near the microphone.

![Live mic page while listening, with a new glass alert](../../images/en/listen-running.png)

1. The volume. If it always says **Silent**, check the microphone.
2. The result of the last 2-second window.
3. The latest alerts.
4. Press **Esc** to stop.

## Step 4. Open the alert log

Press **Ctrl+E**.

![Alert log with one glass alert](../../images/en/listen-log.png)

1. Each row is one alert. ✓ means that its audio is saved.
2. Press **Enter** to open the recording of that alert.
3. **Open folder** opens the folder that contains `alerts.csv`.

## Listen for hours

1. On page 6 set **Save** to one of these choices.

| Save | What stays on this computer | Use it for |
|---|---|---|
| **The whole recording** | One WAV recording with its alerts. It takes about 0.5 GB for each hour. | A test of minutes |
| **Only around alerts** | A recording for each alert, from at least 10 seconds before it to 5 seconds after the sound ends, up to 60 seconds. RSED also writes the alert log. | A night or a day |
| **No audio, only the alert log** | The time, sound and profile of each alert | A place where nobody may be recorded |

2. Press Ctrl+N and silence the sounds that you expect, such as your own dog. A silenced sound goes to the log. It does not start a recording.
3. Press R. Turn off sleep mode on the computer. RSED cannot listen while the computer sleeps.
4. Use pages 1 and 3 as usual. You can play a recording or open its timeline while RSED listens. The microphone also hears what you play.
5. Press Esc to stop.

**Alert log** (Ctrl+E) lists every alert and the times when listening started, stopped or lost the microphone. Press Enter to open the recording of an alert. The log is the file `alerts.csv` in the workspace folder. Excel opens it.

If the microphone disconnects, RSED tries to open it again every 5 seconds. If RSED or the terminal closes during a recording, the next start offers to save the audio that is still on disk. Wait one minute before you start RSED again, because a newer file can belong to another open window.

---

**Previous:** [Compare two detectors](4-compare-detectors.md) · **Next:** [Organize workspaces, batches and settings](6-workspaces-and-queue.md)
