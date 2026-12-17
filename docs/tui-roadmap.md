> **Current plan** · [Development roadmap](#6-development-roadmap) · [Third-party detectors](#third-party-detectors)
>
> P0–P3.2 have shipped. P3.3–P3.8 prepare RSED for external detectors before P4 compares them. Sections 1–5 and 7 preserve the original product review.

Honestly, I think RSED is at an interesting stage. It already has more functionality than I would expect from a research project's terminal application. The bilingual interface, mouse support, live microphone, hardware comparison and interactive benchmarks are all solid foundations.

However, **it still feels like a tool built by researchers for researchers.** A successful product should also make someone who knows nothing about machine learning feel comfortable using it within a minute.

I ran the current TUI, tried the bundled sample and reviewed the implementation. Here is my honest assessment.

## 1. Where I think we stand

These are my subjective ratings, not measured usability scores.

| Category | Rating | Criticism |
|---|---:|---|
| Functionality | 8.5/10 | Impressive capabilities for a terminal application |
| Visual identity | 8/10 | Distinctive, recognizable, consistent |
| Keyboard and mouse support | 8/10 | Good foundation, some inconsistent interactions |
| Ease of use | 6.5/10 | Still requires knowledge of the project |
| Discoverability | 6/10 | Some excellent features are difficult to discover |
| Result interpretation | 5.5/10 | Shows results but leaves much of the interpretation to the user |
| Error handling | 6/10 | Needs better recovery and troubleshooting |
| Personalization | 3/10 | Very little persistence between sessions |
| Everyday usability | 6/10 | Repetitive workflows require too many manual steps |
| Professional polish | 7/10 | Getting there |

The biggest opportunity is improving the experience **after someone runs detection**.

---

# 2. My biggest criticisms

## 2.1. The application doesn't tell me what actually happened

I ran the included glass-break sample. This is what the current application displayed.

```text
PC   /   2 alerts

Time     Profile       PC
6.00s    Quiet         Glass break
6.00s    Hospital      Glass break
```

As a new user, I immediately have questions.

- Did glass break twice?
- Are there two models running?
- Which result should I trust?
- Can I listen to that moment?
- Why did the model trigger?

In reality, the same sound triggered both profiles.

I would prefer something like this.

```text
 Detection complete                              10.0 s analyzed

  1 detected event     2 profile alerts     1 sound type

  0s              5s                         10s
  ──────────────────────────◆───────────────────
                            Glass break

  TIME       SOUND          QUIET       HOSPITAL
  00:06.0    Glass break    Detected    Detected

  Space  Listen    Enter  Inspect    W  Spectrogram
```

Users could expand an event to inspect the individual profile alerts. Grouping would be a presentation feature, preserving the original detection results.

**This would be one of my highest priorities.**

## 2.2. An audio application that cannot play audio directly

This is probably the most obvious missing feature.

Currently, users have to open the web interface to listen to recordings through the application.

I would introduce a built-in audio player.

```text
 ▶  Glass break                         00:06.2 / 00:10.0

 ─────────────────────────●───────────────────

 Space  Pause    ← →  Seek    [ ]  Previous / Next event
 L  Loop event   +/-  Volume
```

The exact shortcuts would be assigned to avoid existing conflicts.

Features I would want:

- Play and pause recordings.
- Jump directly to a detected event.
- Automatically include a few seconds before and after an alert.
- Loop a particular event.
- Playback speed adjustment.
- Listen to the original audio without inference.
- Open the spectrogram at the selected timestamp.

I also discovered that the current web review always opens the first part of the recording, regardless of which alert is selected. That should be fixed.

## 2.3. The home page is too focused on research

The current home page prominently displays:

- MN04
- 221 features
- Window duration
- Published recall
- Number of detectors

These are useful details, but someone opening RSED to analyze a recording probably cares more about getting started.

I would redesign Home around the user's most likely intentions.

```text
  ♫  RSED                                      Strix 4.0

  What would you like to do?

  [ A  Analyze a file ]   [ M  Listen live ]   [ S  Try demo ]


  RECENT ACTIVITY
  ─────────────────────────────────────────────────────────
  meeting_room.wav       3 events       2 minutes ago
  hallway.mp4            No events      Yesterday
  mic_20261216.wav       8 events       Yesterday

  SYSTEM
  ─────────────────────────────────────────────────────────
  ✓ PC detector ready         ✓ Microphone available
  ○ ESP32 disconnected        ✓ Video support available

  Strix 4.0     8 sound types     Quiet + Hospital
```

Keep the owl mascot. Keep the benchmark chart accessible. Give recent activity and common actions more prominence.

I would also make the Home page adapt to first-time and returning users.

## 2.4. The application forgets my preferences

I consider this a basic requirement for a professional application.

RSED should remember:

- Language
- Theme
- Selected detector
- Preferred environment
- Last microphone
- ESP32 serial port
- Last recording directory
- Benchmark preferences
- Playback volume

I would add a dedicated Settings dialog, accessible through the command menu and a keyboard shortcut.

Preferences should be stored locally, with an option to restore defaults. Explicit command-line arguments should always take precedence.

## 2.5. Importing files is unnecessarily technical

Currently, users paste a path.

That works well for developers, but we can do considerably better.

I would support:

- A built-in terminal file browser.
- Directory navigation with mouse and keyboard.
- Recent folders.
- Multiple file selection.
- Importing an entire directory.
- Dragging files into the terminal where supported.
- Intelligent handling of duplicate filenames.

```text
  Add recordings

  ~/Downloads/Audio
  ──────────────────────────────────────────────
  ↑  Parent directory

  □  Hospital recordings/                 Folder
  ☑  alarm.wav                            12.3 MB
  ☑  hallway.mp4                          82.1 MB

  2 files selected

  Space  Select    Enter  Add files    Esc  Cancel
```

Keep the path input available for experienced users.

## 2.6. The application doesn't communicate enough during long operations

We have experienced this ourselves with ESP32 benchmarks.

A percentage alone is insufficient when a task can take tens of minutes.

I want something like this.

```text
  Running on ESP32-S3                     38 / 98 recordings

  ███████████████░░░░░░░░░░░░░░░░░░░░░░░  38.8%

  Current       hospital_corridor_038.wav
  Elapsed       12m 41s
  Remaining     ~19m 55s
  Completed     37
  Failed        0

  Esc  Stop     D  Show details
```

Additionally:

- Continue completed work after interruption.
- Retry failed recordings individually.
- Keep a task history.
- Allow browsing completed results while another task runs.
- Provide an expandable diagnostic log.

---

# 3. Features that could make RSED genuinely special

These are the features I am most excited about. They could give people a reason to recommend RSED.

## 3.1. Interactive detection timeline

Imagine opening a 30-minute recording and immediately seeing where interesting sounds occurred.

```text
  hospital_corridor.wav                         30:00

             00:00       10:00       20:00       30:00
  Audio      ▂▃▅▂▁▂▃▅▇▃▂▁▁▃▅▂▂▁▃▆▇▂▁▁▂▃▅▂▁▂▂▁
  Glass      ─────────◆────────────────────────
  Alarm      ───◆──────────────────◆──────────
  Baby cry   ──────────────◆◆◆────────────────
  Scream     ────────────────────────────◆────

  Selected   08:23.4   Glass break

  ← →  Navigate     +/-  Zoom     Space  Listen
```

Clicking the timeline would select an event. Users could zoom, listen and inspect detections.

This is achievable with terminal graphics and Unicode characters. It would also give RSED a distinctive visual identity.

## 3.2. Why did the detector trigger?

An **Alert Inspector**.

Press Enter on a detection to understand the decision.

An illustrative example with hypothetical scores:

```text
  GLASS BREAK                              00:06.0

  Detector       Strix 4.0
  Window         00:04.0 – 00:06.0
  Source         PC

  Glass score    ████████████████░░░░   0.82
  Threshold      ────────────│────────   0.60

  Quiet          ✓ Triggered
  Hospital       ✓ Triggered

  Previous windows
  00:04          ▂                     0.12
  00:05          ▅                     0.34
  00:06          ████████████████      0.82

  Space  Listen     W  Spectrogram
```

The actual inspector should show whichever scores, thresholds and temporal rules contributed to that specific detector's decision.

We should avoid calling raw model scores confidence percentages unless they are genuinely calibrated probabilities.

This would be extremely valuable for debugging false alarms and understanding model behavior.

## 3.3. Model comparison — my favorite research feature

Currently, we can compare PC and ESP32 results. I want to compare different detector versions directly.

For example:

```text
  Compare detectors
  Strix 3.8  →  Strix 4.0

  Hospital  ·  Class-aware  ·  @5s  ·  PC

                         3.8        4.0       CHANGE
  Recall               69.58%     70.70%      +1.13 pp
  Precision            75.39%     75.58%      +0.19 pp
  F1                   72.37%     73.06%      +0.69 pp
  Events detected      247/355    251/355       +4
```

These numbers come from our existing benchmark archives. Changes are calculated before rounding.

Then allow users to explore:

- Events newly detected.
- Events previously detected but now missed.
- False positives introduced or eliminated.
- Earlier and later detections.
- Improvements by sound class.
- Runtime and memory differences.

Select a changed event and listen to it.

This is particularly important because we have repeatedly asked ourselves **whether a new model is actually better than the previous one**.

The application should be able to answer that question directly.

Comparisons should clearly identify different evaluation sets and only calculate event-level differences when compatible data is available.

## 3.4. What did I miss? — a review assistant

Imagine finishing an experiment with 98 recordings.

Instead of manually searching through them, RSED could generate a review queue.

```text
  Review queue

  12   Missed labeled events
   8   Alerts requiring judgment
   4   PC / ESP32 disagreements
   3   Changes from previous model

  [ Start review ]
```

Then:

```text
  Review  3 / 12                           Glass break

  Model detected    Alarm
  Expected          Glass break

  Space  Listen again
  1      Correct detection
  2      Wrong sound type
  3      False alarm
  N      Skip
```

This would integrate with our existing labeling and review infrastructure.

Over time, RSED could become the tool we use to systematically identify weaknesses and improve future models.

## 3.5. Live monitoring mode

The current Live Mic tab is good for testing and recording.

I would introduce a dedicated monitoring experience for extended use.

```text
  ● LISTENING                              02:34:17

  Strix 4.0          Quiet          PC

  Input    ▂▃▂▅▇▅▃▂▁▂▃▅▇▃▂▁▂▃▅▂▁▂▃▅▃▂▁▂
           -32 dBFS

  CURRENT STATE
  No active alerts

  TODAY
  14 events     3 sound types     2h 34m monitored

  RECENT EVENTS
  14:32:08    Glass break
  14:21:37    Alarm
  13:57:12    Baby cry
```

The most useful addition would be **event-only recording**.

Users could choose:

- Monitor without saving audio.
- Save the entire recording.
- Save only audio surrounding detected events.
- Save event metadata only.

For example, retain five seconds before an alert and ten seconds afterward using a rolling audio buffer.

This would significantly reduce storage requirements and improve privacy for long monitoring sessions.

I would also add an explicit indication of whether audio is being stored, input interruptions, processing delays and dropped audio.

## 3.6. A shareable analysis report

After analyzing a recording, users should be able to generate a self-contained HTML report.

It could include:

- Interactive audio playback.
- Detection timeline.
- Spectrogram.
- Detected sound types.
- Detector and environment information.
- PC and ESP32 comparison.
- Optional embedded audio.

This would make it easy for someone to share results with a colleague, supervisor or research team without requiring them to install RSED.

Audio inclusion should require an explicit choice.

---

# 4. Small details that make software feel professional

These individually seem insignificant. Collectively, they make a substantial difference.

| Improvement | Why it matters |
|---|---|
| Context-sensitive shortcuts | Only advertise actions that are currently usable |
| Disabled buttons with explanations | Users understand why an action is unavailable |
| Persistent notifications history | Errors don't disappear before users can read them |
| Friendly empty states | Explain what to do when there are no recordings |
| Automatic serial port discovery | Avoid manually entering `/dev/ttyACM0` or `COM3` |
| Dependency diagnostics | Identify missing FFmpeg, compiler or runtime components |
| Copy selected information | Easily copy timestamps, paths, results and errors |
| Open containing folder | Find recordings and exports immediately |
| Rename and remove recordings | Manage the library without leaving the application |
| Confirmation and undo | Prevent accidental data loss |
| Sortable tables | Sort recordings and benchmarks by relevant columns |
| Human-readable durations | Display `1h 23m 15s` instead of `4995.0s` |
| Contextual help | Explain recall, precision, F1, profiles and thresholds |
| About dialog | Show application, detector and firmware versions |
| Consistent navigation | Preserve selection and scroll position when switching tabs |

One specific example I noticed during testing is that the footer still advertises `V Switch view` when only PC results exist, even though switching requires both PC and ESP32 results.

Another is that the benchmark table contains results evaluated on different numbers of events, including 353 and 355. That distinction deserves more visual emphasis.

These are exactly the kinds of details I would address.

---

# 5. What I would avoid

I would resist the temptation to add:

- Excessive animations.
- Complicated startup screens.
- More permanent tabs for every new feature.
- Unnecessary account creation.
- Mandatory cloud connectivity.
- An embedded chatbot simply because AI is fashionable.
- Too many colors, icons and decorations.
- Exposing every internal model parameter on the main screen.

The existing owl, waveform logo, Paper and Graphite themes are worth keeping.

RSED should remain fast, lightweight, local-first and completely keyboard accessible.

---

# 6. Development roadmap

RSED should let people bring a detector trained on their own data, run it locally and use the same recording, analysis and evaluation tools as Strix. Strix remains the flagship detector and the first implementation of the shared API.

Phase numbers describe implementation order. Release versions after P3 will be assigned as the work ships.

| Phase | Status | Focus | Effort |
|---|---|---|---|
| P0 | 0.7.0 | Professional polish, settings, persistence, contextual controls, diagnostics | Medium |
| P1 | 0.8.0 | Audio playback, file browser, recording management, alert navigation | Medium |
| P2 | 0.9.0 | Interactive timeline, grouped events, alert inspector | Large |
| P3 | 0.10.0 | Batch processing, task queue, progress, retry and resume | Large |
| P3.1 | 0.11.0 | [Architecture audit and detector API](detector-api.md) | Medium |
| P3.2 | 0.12.0 | [Versioned results and external prediction import](results.md) | Large |
| P3.3 | Next | Strix and existing bundles behind the shared API | Large |
| P3.4 | Planned | External detector discovery, installation and removal | Medium |
| P3.5 | Planned | ONNX and generic TFLite adapters | Large |
| P3.6 | Planned | Dynamic classes, environments and feature availability | Large |
| P3.7 | Planned | Detector SDK, validation tools and developer guide | Large |
| P3.8 | Planned | Third-party examples and compatibility tests | Medium |
| P4 | Planned | Model comparison, regression analysis and review queue | Large |
| P5 | Planned | Interactive report generation and sharing | Medium |
| P6 | Planned | Continuous monitoring, event-only recording and monitoring statistics | Large |
| P7 | 1.0 target | Stabilization, installation experience, accessibility and cross-platform testing | Large |

OTA and automatic site calibration remain on a separate engineering roadmap.

## Third-party detectors

**Goal for P3.8** — A developer can install a detector built outside this repository, select it in the TUI, run it on a recording, inspect and play its events, and evaluate them against compatible labels. They can do this without editing RSED or rebuilding the application.

### Starting point

RSED already discovers [bundled detectors](../src/rsed/detector/__init__.py), validates [versioned specifications and file hashes](../src/rsed/detector/spec.py) and supports [registered scoring strategies](../src/rsed/detector/sources.py). A detector can use different training data and still fit that pipeline.

The limiting assumptions are in the runtime and its callers. [File inference](../src/rsed/reallife/run.py) and [live capture](../src/rsed/reallife/live.py) expect the existing int8 features. The [result writer](../src/rsed/recordings/document.py) assumes Strix-style rules and thresholds. Parts of the TUI assume Quiet and Hospital. An independent model might accept raw 16 kHz audio and return just event times and labels.

### Architecture

```text
CLI · TUI · Web review
          │
Recordings · Microphone · Queue · Evaluation · Reports
          │
Detector API and versioned results
          │
Registry → Adapter factory
          ├── Existing RSED bundles
          ├── ONNX
          ├── TFLite
          └── Trusted custom adapter (for example, PyTorch)
```

An **adapter** translates between a model's own inputs and outputs and the RSED API. The registry lists installed detectors from metadata. The factory loads the selected adapter on demand. Application services receive a detector through the shared interface so they can run the same workflow with any compatible implementation.

### Milestones and acceptance criteria

#### P3.1 — Define the detector API

Completed in 0.11.0. See the [working example, audit and regression checks](detector-api.md). The CLI and TUI still use the existing runtime until P3.3.

- Audit assumptions in discovery, preprocessing, inference, live capture, caching, saved results and board replay. Capture baseline outputs for the shipped detectors before refactoring.
- Define typed Python protocols and data classes for identity, audio input, prediction and cleanup. Specify sample rate, channels, window and hop sizes, time units, padding, stream reset and cancellation.
- Keep streaming, window scores, decision evidence, calibration and embedded execution optional. A minimal detector that returns timed events should pass the core tests without implementing any of them.

#### P3.2 — Standardize saved results

- Version the result format. Record detector ID, version and fingerprint, recording identity, time base, class definitions, environment, runtime, hardware and event intervals. Allow optional scores, window data, rule evidence and performance measurements. Preserve the meaning of each score.
- Read existing results without rewriting them. Support importing predictions produced elsewhere, even when the detector is unavailable.
- **Verify** that old Strix results and imported events both open on the same timeline, seek to the correct audio and export to CSV. Reject invalid timestamps and unknown class references with useful errors.

#### P3.3 — Move built-in detectors behind the API

- Put the current feature extraction, heads and decision rules in the first adapter. Route file, live and batch inference through the new interface. Keep firmware compatibility checks for ESP32 replay.
- **Verify** unchanged scores, decisions, event onsets and benchmark metrics against the P3.1 baseline on the same inputs and runtime. Include short clips, multi-label events, both Strix profiles and the 98-recording benchmark. Compare board results with their own baseline.

#### P3.4 — Install and manage external detectors

- Discover user-installed packages separately from the built-in bundles. Define a versioned manifest for detector identity, API compatibility, runtime, artifacts, checksums, audio format, labels, preprocessing, outputs and capabilities.
- Validate archives before extraction. Reject unsafe paths, incompatible versions, corrupt files and conflicting IDs. Listing and installing a package must never execute bundled code or install dependencies silently.
- **Verify** that a detector appears in the CLI and TUI after installation, survives a restart and can be removed without deleting saved results or changing built-in detectors.

#### P3.5 — Support ONNX and TFLite

- Provide configuration-only adapters for documented input and output layouts. Describe tensor shapes, resampling, normalization, quantization, class order and conversion from model output to events. Load runtime dependencies only when needed.
- **Verify** one ONNX model and one TFLite model against their independent reference predictions. Explain unsupported layouts and missing dependencies before a batch starts.

#### P3.6 — Adapt the application to each detector

Use the same capability checks for buttons, shortcuts, commands and queue jobs. Explain unavailable actions in English and Vietnamese. Include a detector with one custom environment and classes outside the built-in hazard list.

| Feature | Required data or capability |
|---|---|
| Recording inference and batch processing | Core prediction API |
| Timeline, playback, spectrogram and CSV | Timed events, with source audio for playback and spectrograms |
| Recall, precision and F1 | Compatible ground truth, class mapping and the judgments required by the chosen metric |
| Live microphone | Streaming support with defined state and latency |
| Score charts and alert inspector | Window scores and any decision evidence the adapter actually provides |
| Environment calibration | Detector-defined profiles and calibration support |
| ESP32 execution and comparison | Compatible embedded implementation, matching firmware and verified hardware limits |

#### P3.7 — Publish the developer SDK and validator

- Document the minimum adapter, optional interfaces, package layout, API version policy and debugging workflow. Require explicit trust before running third-party code and isolate plugin dependencies from the application. Dependency isolation alone does not sandbox code.
- Provide reusable tests for audio formats, label order, finite scores, timestamps, short clips, stream resets and consistency between streaming and file inference where supported. Separate static package checks from execution tests. Measure latency, memory and real-time factor during execution tests.
- A developer should be able to follow the guide in a clean environment. The commands below are **proposed** and will be implemented across P3.4–P3.7.

```bash
rsed detectors validate ./my_detector
rsed detectors install ./my_detector.zip
rsed detectors
rsed tui --model my_detector
```

#### P3.8 — Prove compatibility outside the repository

- Ship a configuration-only example and a custom Python adapter with a different architecture, sample rate and label set. Include small fixtures, expected results and a guide for importing predictions without a model.
- Test installation, discovery, inference, review, evaluation and removal on Windows, Linux and WSL. Confirm that a missing or broken optional runtime leaves built-in detectors usable.
- **Ready for P4** when Strix and an independently packaged detector can run on the same recording, retain distinct results and display comparable events without detector-specific UI code. P4 must identify differences in label coverage, evaluation settings and recording sets before presenting a metric delta.

# 7. What would make people recommend RSED?

I think the strongest selling point would be the ability to do this:

> Download RSED, open a recording, detect interesting sounds, listen to individual events, understand why they triggered, compare two models, verify the same recording on an ESP32 and export an interactive report. Everything runs locally.

That is a compelling product.

**If I could choose only three improvements to implement next, I would choose:**

1. **Built-in audio playback with event navigation.**
2. **Interactive detection timeline with an alert inspector.**
3. **Persistent settings and professional workflow improvements.**

And if I could choose one feature that would make RSED particularly valuable to us as researchers, it would be **interactive model comparison with playable regressions and improvements**.

I would happily spend more development time on these before adding another detector architecture. We already have an impressive detection engine. The application now deserves the same level of engineering attention.
