# App pages and keys

[Documentation](../README.md) › Part 6. Reference › Page 1 of 10 · [Tiếng Việt](../../vi/6-reference/1-app-pages-and-keys.md)

This page describes the eight pages, the queue and their keys. For step-by-step guides, read [Part 2](../2-app/1-recordings.md).

## Keys on every page

Press a number from **1** to **8** to open a page.

| Task | Keys |
|---|---|
| Move focus | `Tab`, `Shift+Tab` |
| Find a command or open page help | `?` or `Ctrl+P` for commands, `F1` for help |
| Change language or theme | `G` for language, `L` for theme |
| Open settings, install FFmpeg or check tools and ports | `F2` for settings and extra features, `F3` for diagnostics |
| Review or clear the last 50 task messages | `F4` |
| Copy the focused row or status where supported | `Ctrl+Y` |
| Sort benchmark results | Click a column or press `Z` to cycle through recall, precision, and F1 |
| Stop a run or quit | `Esc` to stop, `Q` to quit |

## Marks in the Doctor results

**Ctrl+R** on page 1 checks the app with temporary files. It never records and never writes to a board.

| Mark | Meaning |
|---|---|
| ✓ | Passed |
| ! | Works, with a measured difference |
| ○ | Not checked, such as the ESP32 when no board is connected |
| ✗ | Failed |

## Keys of each page

### 1 Home

| Key | Action |
|---|---|
| **S** | Run the bundled sample of breaking glass |
| **Shift+S** | Choose another bundled sample |
| **Ctrl+R** | Run Doctor |
| **Ctrl+G** | Reset the demo |
| **F10** | Create or switch workspaces |

### 2 Detectors

| Key | Action |
|---|---|
| **↑**, **↓** | Show the information of a detector |
| **Enter** | Select the detector |
| **I** | Show the scores of each sound |
| **F** | Put the detector on the ESP32 |
| **F5** | Read the list again |
| **F7** | Install a detector package |
| **F8** | Remove an installed package. Old results stay |

A converted detector has one row, for its INT8 copy. The FP32 original stays on the computer, and its row returns while it is the selected detector. The section [The ESP32 column](../4-esp32/2-install-a-detector.md#change-the-detector-on-the-board) explains the marks.

### 3 Recordings

| Key | Action |
|---|---|
| **A** | Add files or a folder |
| **R** | Run on the PC |
| **B** | Run on the PC and then on the ESP32 |
| **Space** | Listen to the recording or to the selected alert |
| **Enter** | Open the alerts of a recording, or the timeline of an alert |
| **N** | Open the timeline |
| **V** | Switch between PC, ESP32 and both results |
| **D** | Show only the alerts that differ |
| **W** | Open the web page to review and label |
| **K** | Open or import saved results |
| **X** | Export the alerts to CSV |
| **F9** | Export an HTML report |
| **J** | Rename, open or remove the recording |
| **Ctrl+U** | Restore the last removed recording |
| **/**, **Z** | Filter and sort the list |

The player opens when you listen to a recording.

| Key in the player | Action |
|---|---|
| **Space** | Pause or continue |
| **←**, **→** | Go back or forward |
| **[**, **]** | Go to the previous or next alert |
| **L** | Repeat |
| **S** | Change the speed |
| **+**, **-** | Change the volume |
| **F** | Play the whole recording |
| **Esc** | Close |

| Key in the timeline | Action |
|---|---|
| **←**, **→** | Select the previous or next alert |
| **+**, **-** | Zoom |
| **P** | Switch the device and the profile |
| **Space** | Play or pause |
| **Shift+←**, **Shift+→** | Move two seconds |
| **,**, **.** | Change the volume |
| **F** | Switch between the excerpt and the whole recording |
| **W** | Open the selected result in the browser |
| **Esc** | Stop and close |

### 4 Benchmark

| Key | Action |
|---|---|
| **Enter** | Run the selected dataset |
| **D** or **Ctrl+D** | Add a folder |
| **Ctrl+T** | Open the demo dataset |
| **Delete** | Remove the folder from the list. Files and scores stay |
| **E** | Score the labeled recordings of page 3 |
| **Shift+E** | Run the bundled samples and score them |
| **P** | Change the profile |
| **C** | Require the correct sound or accept any sound |
| **T** | Change the time limit |
| **I** | Show the scores of each sound |
| **Z** | Sort the scores |
| **H** | Open earlier runs |
| **F11**, **F12** | Import or export total scores |
| **Esc** | Stop. RSED does not save an incomplete score |

### 5 ESP32

| Key or button | Action |
|---|---|
| **O** | Choose the board or the port |
| **U** | Read the detector, the firmware and the memory of the board again |
| **Y** | Run the selected recording on the board |
| **Use board model** | Select the detector that the board runs |
| **Details** | Show the memory, the hashes and the counters |
| **Ctrl+L** | Connect the board to a Wi-Fi network |
| **Ctrl+O** | Choose the MQTT server that gets the alerts of the board |
| **Back up firmware** | Copy the whole flash to the computer |
| **Backups and restore** | Restore, rename, inspect or delete a backup |
| **Erase board** | Clear the whole flash |

### 6 Live mic

| Key | Action |
|---|---|
| **R** | Start |
| **Esc** | Stop and save |
| **X** | Stop and discard the audio |
| **F5** | Read the list of microphones again |
| **Ctrl+N** | Choose the sounds that alert you, the profile and the kind of alert |
| **Ctrl+E** | Open the alert log |
| **Ctrl+B** | Set up the microphone of the ESP32 |

When a built-in detector runs on the ESP32, the PC runs the same audio too. Press **V** on page 3 to compare both results. A custom INT8 detector runs again on the chosen device when you save the recording. If the ESP32 disconnects, the PC continues and the recording keeps its PC result.

### 7 Compare

| Key | Action |
|---|---|
| **A**, **B** | Choose the first and the second run |
| **R** | Compare |
| **S** | Switch between the recordings on page 3 and the saved scores of datasets |
| **N** | Choose the recordings or the dataset to compare |
| **P**, **C**, **T** | Change the profile, the matching of sounds and the time limit |
| **O** | Show which recordings count |
| **I** | Show the scores of each sound |
| **F** | Filter the changes |
| **U** | Review the changes without a verdict |
| **Enter** | Open a change |
| **H** | Open earlier comparisons |
| **X** | Export JSON and CSV |
| **F5** | Find new runs |

### 8 INT8

| Key or button | Action |
|---|---|
| **Enter** or **Ctrl+K** | Convert the selected FP32 detector to INT8 |
| **Enter** on an INT8 row | Open page 4 with this detector |
| **Flash model** | Write the INT8 detector and a short audio clip to the board |
| **Change audio** | Write another audio clip |
| **Update ESP32** | Update older firmware and keep the detector and the audio |
| **Delete** or **F8** | Remove the INT8 copy or both copies |

The conversion reads at most the first 20 seconds, two million source frames and 32 windows of each file. Remove the INT8 copy before you convert again.

### F6 Queue

| Key | Action |
|---|---|
| **P** | Choose PC or PC + ESP32 for new tasks |
| **N** | Choose several recordings from a list |
| **K**, **A** | Add the selected recording or every visible recording |
| **R** | Start, pause or continue |
| **Enter** | Open the result |
| **D** | Show the log |
| **Y** | Try a failed task again |
| **Delete** | Remove a task |
| **C** | Clear the completed tasks |
| **F6** | Go back |

---

**Previous:** [Run your detector on an ESP32](../5-custom-detectors/6-run-on-esp32.md) · **Next:** [Commands and environment variables](2-commands.md)
