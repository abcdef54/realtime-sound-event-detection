# Organize workspaces, batches and settings

[Documentation](../README.md) › Part 2. Use the app › Page 6 of 6 · [Tiếng Việt](../../vi/2-app/6-workspaces-and-queue.md)

Use this page when you have more than one project or many recordings.

## Keep projects in separate workspaces

A workspace is a folder with its own recordings, labels, results, reports and settings file `project.json`. The first one is `~/RSED/Default`.

Press **F10** to create or switch workspaces. You can also select the name of the workspace at the top of the window.

![List of workspaces](../../images/en/workspace.png)

1. The open workspace. Select it to open this list.
2. Create a workspace, or open a folder that already is one.
3. The workspaces that you used before. Press **Enter** to switch.

On a narrow window, use **F10** or the button on page 1.

You can do the same with commands. Use the name of a workspace or an absolute path.

```sh
rsed workspace create "Test room"
rsed workspace list
rsed workspace use Default
rsed workspace current
```

To keep an experiment apart without a switch, open the app with `rsed tui --store demo`. The [environment variables](../6-reference/2-commands.md#environment-variables) `RSED_HOME` and `RSED_WORKSPACE` change the folder of all workspaces and the workspace of one session.

## Run many recordings in the queue

1. On page 2, select the detector.
2. Press **F6** to open the queue.
3. Press **P** to choose **PC** or **PC + ESP32** for the new tasks.
4. Press **N** to choose recordings from a list.
5. Press **R** to start. Press it again to pause or continue.

![List of recordings for the queue](../../images/en/queue-recordings.png)

1. Press **Space** to select a recording.
2. Press **/** to find recordings by name. **A** then selects every recording that the list shows.
3. Press **Enter** to add them to the queue.

Two keys are faster in common cases. **K** adds the recording that is selected on page 3. **A** adds every recording in the list of page 3, after its filter.

You can open a finished result with **Enter** while other tasks run. If a task fails, press **D** to read its log and **Y** to try it again.

The queue survives an interruption. Open the same workspace, press **F6** and then **R**. RSED repeats the step that stopped and uses the saved PC result if it exists. The queue is the file `recordings/.queue.json`. If you clear finished tasks, the recordings and the results stay.

## Change the settings

Press **F2** to change the default detector, the language and the other settings. To return to the original settings, choose **Restore defaults** and then **Save**. The language also applies to the command help, such as `rsed --help`.

| System | Folder of the settings |
|---|---|
| Windows | `%APPDATA%\rsed` |
| Linux and WSL 2 | `$XDG_CONFIG_HOME/rsed`, usually `~/.config/rsed` |

Options in the command, such as `--lang en`, replace the saved settings for one session. Press **F4** to see the last 50 messages of the workspace. They can contain file names and error details.

---

**Previous:** [Listen live with a microphone](5-live-listening.md) · **Next:** [Use the commands](../3-commands-and-python/1-command-line.md)
