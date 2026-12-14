# Glass training candidates for Strix 3.6

At the one-alarm-per-day hospital budget, [the audit](../training_data_audit/results.json)
found 13 timely detections in 44 glass events. The 25 misses grouped as
silent warrant a coverage experiment. That grouping alone cannot establish
why they were missed.

## What to review

1. [DataSED v1](https://zenodo.org/records/15346092) provides expert timings
   in outdoor recordings. Its polyphonic CSV has 120 glass intervals totalling
   409.3 seconds in 17 WAVs (71.55 MB compressed). Four WAVs account for 76
   intervals. Keep recordings together across splits and cap repeats per
   recording. Check actual impacts before cutting training windows because
   61 intervals exceed two seconds. The monophonic table covers the same
   collection. Its extra file S-0026.wav labels 2.16–3.23 s as glass where
   the polyphonic table says voices. Exclude pending review.
2. [FSDKaggle2019](https://zenodo.org/records/3612637) noisy training metadata
   lists Shatter on 300 distinct Flickr URLs (337.67 MB compressed).
   Of these, 201 have only that tag. Sample across both single and multiple
   tags and verify audible breakage and timing before training. Save confirmed
   clinks without breaks as possible negatives. Retain original per-file licenses
   from train_noisy_post_competition.csv.
3. Joining curated Shatter by Freesound ID against [FSD50K](https://zenodo.org/records/4060432)
   dev.csv matches all 75. The two repository fsd50k_glass*_review.csv files
   identify 28 positives and 12 negatives. The other 35 are listed for local
   review. Check existing split assignments and training use before inclusion.

The candidate CSV indexes metadata only. DataSED rows use polyphonic timestamps.
Flickr rows use the noisy training archive. Volume is the ZIP extension,
offset is the local header position in that volume, and compressed_bytes
excludes the header. Parse the header and verify CRC when fetching. Count
each WAV once for transfer estimates. FSD50K rows reference the corresponding
curated Kaggle filename. Audio quality and cross-source duplicates remain
unchecked. Compare each source separately with the frozen baseline recipe
at matched alarm budgets, keeping the real recordings out of training.

Secondary options include 271 dog bark/howl intervals and 129 combined
siren/alarm intervals in DataSED polyphonic labels. Separate mixed classes
before use. Kaggle noisy training has 300 tags each for Bark and Screaming.
Neither vocabulary explicitly labels adult crying.

## Local glass subset

The complete releases are in `data/glass_sources/` with the Zenodo record
JSON files (15346092.json and 3612637.json). From the repository root, run
`.venv/bin/python research/benchmark_results/labelled_hazards/glass_sources/prepare.py`
to verify all archive checksums and rebuild `data/glass_review/`. Rerunning
overwrites generated WAVs and manifest.csv. Keep listening decisions separately.

| Folder | WAVs | Purpose |
|---|---:|---|
| review/datased | 120 | Polyphonic glass intervals from 17 recordings |
| review/train_noisy | 300 | Whole Flickr clips tagged Shatter |
| fsd50k_overlap/train_curated | 75 | Check prior reviews and split assignments by Freesound ID |
| held_out/test | 63 | Kaggle evaluation only |
| conflict/datased | 1 | Disputed S-0026 interval |

The 420 primary candidates span about 80 minutes. Use manifest.csv for
source IDs, labels and time bounds. Listen for physical breakage and mark
the shattering onset before training. Keep verified clinks, dishes and
rattling without breakage as hard negatives. Set uncertain examples aside.
The labels alone do not certify shattering. Keep clips from the same
recording together and check for duplicates across sources before splitting.

Open the existing training listening app with
`.venv/bin/python -m rsed review training --hazard glass_break --source glass-review`.
Visit http://127.0.0.1:8766 and press Space for the whole clip. Keys 1, 2
and 3 mark shattering, a hard negative or drop. Key 4 marks a normal sound (normal).
Optionally describe it in the note before voting. Record any shattering
onset in the note relative to the displayed clip. The app keeps source
times in `src/rsed/metadata/glass_candidates_review.csv` alongside the
verdict and note. The default FSD50K queue and verdicts stay separate.

## Second listening pass and grouped split

Open the existing training app in timing mode at http://127.0.0.1:8769/.
The second pass combines the 286 retained clips and the original 232
FSD50K training clips. The first-pass reviews stay unchanged.

1. Listen to the full clip with Space. Drag on the spectrogram to select
   one sound or type its clip-relative start and end in seconds. R previews
   the selection. Choose the label for this selection with 1–4 and click
   **Thêm đoạn**. Each interval stores its own label. Use the selector
   beside a saved interval to change just its label.
2. Choose 3 to exclude a selected interval. With no intervals or selection,
   3 discards the whole clip. For clips up to five seconds,
   **Chọn cả đoạn** selects the whole clip.
3. Press Enter or click **Lưu và tiếp tục** to save. Existing saved intervals
   have separate play and remove controls. Use the filter to return to them.
   When reviewing misses, keep actual shattering even if Strix stayed silent.
   For false alerts, mark the confusable sound. Displayed model times are
   window ends, never authoritative event boundaries.

Older multi-interval saves contain only the final clip label. The
**Xác nhận nhãn cũ** filter lists these clips first. Existing times and
notes are preserved. Check each label and confirm before export. Single
intervals from older saves inherit their original label automatically.
The version 2 JSON stores each interval as [start, end, label]. The CSV
exports individual labels and omits dropped or unconfirmed intervals.

### Findings before the second pass

The [old data audit](fsd50k_audit.csv) reconstructs glass supervision from
the original training window table with the main head’s overlap rule.
The 2,145 positive windows match the count in the packaged Strix 3.6 glass
head. Of 232 source clips, 77 were subsequently marked negative. Of those,
73 contributed 540 positive windows (25.2% of all glass positives), and
four had no qualifying windows. The other 155 clips contributed 1,605.
Original-level standalone replay of the 77 negatives triggered glass on
27 at home and 23 at hospital settings. Strix saw this source pool during
training. Treat these counts as diagnostics only.

The [inventory](audit_index.csv) keeps each recording on one side of the
split. All original FSD50K clips remain on the training side. Four of the
17 DataSED recordings were chosen by matching the positive and negative
counts to 20% without consulting predictions. For the new Kaggle pool,
a deterministic hash ranks recording IDs within each label. Exact duplicate
mono 32 kHz PCM was checked across all 518 retained clips. This does not
rule out edited copies. The table gives assigned counts before time review.

| Partition | Glass | Hard negative | Normal |
|---|---:|---:|---:|
| Train | 224 | 128 | 109 |
| Validation | 18 | 12 | 27 |

The initial priority queue covers 18 long new positives, three misses in all
ten isolated trials, and 20 repeated false alarms (14 hard negatives and
six normal clips). The last group combines the 19 consistent replay errors
with clips triggering at least eight of ten isolated trials, counting each
clip once. The full pending queue has 227 clips including these 41.
Other reasons include long negatives, individual replay errors and older
training clips needing timing review.

### Rebuild and local files

Run from the repository root after extracting the WAVs. The first command
needs the original cached training window table and FSD50K dev volumes.
The second uses the checked-in replay tables and local media. It creates
the existing app's preview files when absent.

```bash
OMP_NUM_THREADS=1 .venv-export/bin/python research/benchmark_results/labelled_hazards/glass_sources/audit_old.py
OMP_NUM_THREADS=1 .venv/bin/python research/benchmark_results/labelled_hazards/glass_sources/prepare_audit.py
.venv/bin/python -m rsed review training --hazard glass_break --source glass-audit --port 8769
```

Under `results/training_audio_review/` the app keeps local second-pass edits
in `glass_labels/reviews.json` and rebuilds `glass_labels/segments.csv`
after saves. This CSV refers to original-level WAVs and includes clip and
source recording times. Unflagged clips retain the first-pass bounds.
Pending clips and drops are excluded. At launch only 291 unflagged clips
are eligible. Do not report validation performance on this partial export,
since selection depends on Strix errors. The original three normal audio
cutoffs still apply. Use the split assigned to the recording for every crop.

The `glass_confusions/windows.csv` index covers 322 firing windows on 55
hard negatives and 29 normal clips in standalone replay. Each WAV contains
the window's intersection with the reviewed audio, without synthetic padding.
Matching decisions from both profiles share one WAV. These overlapping
windows are diagnostic excerpts, not independent labelled events.
