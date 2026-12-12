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
