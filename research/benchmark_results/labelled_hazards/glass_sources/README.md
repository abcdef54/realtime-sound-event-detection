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
