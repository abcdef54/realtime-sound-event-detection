# Adult crying with selected AudioSet logits

The study uses the released Strix 3.6 detector and its 29 INT8 AudioSet outputs. It replaces only the adult-cry score and its two thresholds. All arms keep the MN04 backbone, the two-window head context, the shipped k-of-n and evidence rules, the early alerts on other classes, and the dog's 0.99 relabelling threshold. The hazard is the existing adult-cry class, which includes the labelled crying and distress sounds. The study uses the existing taxonomy.

| Arm | Inputs to the adult-cry head |
|---|---|
| Released | The shipped head on 29 logits and 192 pooled block values |
| Refit 29 | The same inputs with a freshly fitted head |
| +2 | Refit 29 inputs plus Speech (0) and Laughter (16) |
| +4 | +2 inputs plus Hiccup (59) and Screaming (14) |

All refitted heads use the same positive and negative windows, fixed weight decay 0.01, and the same training seed. They use the adult-cry training recipe with reviewed FSD50K Dev crying, laughter mixtures, other hazard mixtures, and hospital-like CochlScene Train background. All arms also get the same seeded sample of 128 predominant speech clips from FSD50K Dev Train, selected by corpus labels and unanimous predominant-speech votes. The candidate clips have speech and voice labels only and exclude the crying review. Positive clips retain their original labels and audio, including speech if present. The existing development split excludes held-out clips and background users from the refits.

## Evaluation

The calibration operating point matches the four arms on the default SINS or CochlScene Train calibration streams. The diagnostic operating points match retrospectively on SINS Test, reviewed CochlScene Val, and CochlScene Test background. Each match uses the highest common pair of total and adult-cry alert counts that fits within the released counts. Adult-cry alert counts include alerts relabelled from dog barking. Threshold candidates are ranked by recall and delay on crying mixtures from the five held-out FSD50K Dev event clips. The published control is shown at its original thresholds and also as a retuned comparator. Each match records the achieved budget and reports how it transfers to the other background streams.

The 98 real recordings and their 353 event labels are opened after thresholds have been selected. They use the project's class-aware matching and a five-second deadline. SINS Test mixtures and CochlScene Test mixtures report all available classes. Adult crying also has a fixed FSD50K Eval supplement of 90 mixtures on each site, covering the same 18 source clips at five levels with different backgrounds. CochlScene Test background episodes are counts of alerts on unreviewed audio.

## Results

**The new logits did not improve real adult-cry recall over the matched 29-logit refit.** At the SINS Test match, the refit detected 54/63 adult-cry events in five seconds. The +2 and +4 heads detected 53 and 52. At the CochlScene Test match, the retuned released head detected 36/63, the refit detected 31, and both extensions detected 29. The result supports retaining the 29-logit feature set for this task. The refit is a separate candidate for the home profile.

### Real and mixed events at matched background budgets

The counts in the budget column are total episodes / adult-cry episodes. Entries for the released head use the same matching procedure as the refits. Adult-cry mixtures report the separate 90-event supplement for each site.

| Background match | Budget | Head | Adult-cry real | All real | Adult-cry mixtures | All standard mixtures |
|---|---:|---|---:|---:|---:|---:|
| SINS Test | 7 / 2 | Released | 43/63 | 279/353 | 28/90 | 1188/2275 |
| SINS Test | 7 / 2 | Refit 29 | 54/63 | 290/353 | 30/90 | 1190/2275 |
| SINS Test | 7 / 2 | +2 | 53/63 | 289/353 | 30/90 | 1190/2275 |
| SINS Test | 7 / 2 | +4 | 52/63 | 288/353 | 32/90 | 1192/2275 |
| CochlScene Val reviewed | 8 / 0 | Released | 35/63 | 237/353 | 26/90 | 1395/2185 |
| CochlScene Val reviewed | 8 / 0 | Refit 29 | 45/63 | 246/353 | 35/90 | 1392/2185 |
| CochlScene Val reviewed | 8 / 0 | +2 | 45/63 | 246/353 | 35/90 | 1392/2185 |
| CochlScene Val reviewed | 8 / 0 | +4 | 43/63 | 244/353 | 34/90 | 1392/2185 |
| CochlScene Test | 10 / 0 | Released | 36/63 | 238/353 | 29/90 | 1395/2185 |
| CochlScene Test | 10 / 0 | Refit 29 | 31/63 | 230/353 | 24/90 | 1392/2185 |
| CochlScene Test | 10 / 0 | +2 | 29/63 | 228/353 | 21/90 | 1392/2185 |
| CochlScene Test | 10 / 0 | +4 | 29/63 | 228/353 | 22/90 | 1392/2185 |

The CochlScene Val gain for Refit 29 transfers to **16 total / 6 adult-cry episodes** on CochlScene Test. The +2 and +4 heads transfer to **17 / 7** and **14 / 4**, respectively. The retuned released head at the Val match transfers to **10 / 0**.

### Real events by hazard

Each cell gives the five-second hits in the order **released, refit 29, +2, +4**. The denominators are shared by the four arms.

| Hazard | Events | SINS Test match | CochlScene Test match |
|---|---:|---|---|
| Explosion | 66 | 58, 58, 58, 58 | 46, 46, 46, 46 |
| Glass break | 44 | 23, 23, 23, 23 | 14, 14, 14, 14 |
| Scream | 50 | 37, 37, 37, 37 | 36, 34, 34, 34 |
| Alarm | 6 | 5, 5, 5, 5 | 5, 5, 5, 5 |
| Baby cry | 56 | 50, 50, 50, 50 | 41, 41, 41, 41 |
| Siren | 16 | 15, 15, 15, 15 | 15, 15, 15, 15 |
| Dog bark | 52 | 48, 48, 48, 48 | 45, 44, 44, 44 |
| Adult cry | 63 | 43, 54, 53, 52 | 36, 31, 29, 29 |

At the CochlScene Test match the scream and dog-bark recall changes appear after the detector applies its label-pair matching and dog-bark relabelling. In the standard mixtures, scream remains **366/455** in all four arms and dog bark moves from **260/405 to 257/405** in every refit. On SINS Test, the corresponding mixture counts are **329/455** for scream and **229/405** for dog bark in all four arms.

### Adult-cry mixtures by level

Counts are five-second hits. Each cell lists **0 dB / +6 and +10 dB / +20 and +30 dB** with **18 / 36 / 36 events**.

| Head | SINS Test match | CochlScene Test match |
|---|---|---|
| Released | 2 / 7 / 19 | 1 / 9 / 19 |
| Refit 29 | 2 / 9 / 19 | 1 / 8 / 15 |
| +2 | 2 / 9 / 19 | 1 / 6 / 14 |
| +4 | 2 / 10 / 20 | 1 / 6 / 15 |

### Transfer from calibration

At the home calibration match of **13 total / 2 adult-cry episodes**, all three refits reached **48/63** on real crying against **39/63** for the released head, or **+14.29 percentage points** on the class. The released, Refit 29, and +2 heads each produced **7 / 2** on SINS Test. The +4 head produced **6 / 1**. Refit 29 raised full real recall from **274/353 to 283/353**.

At the hospital calibration match of **15 / 2**, the retuned released head, Refit 29, +2, and +4 scored **36, 31, 32, and 29 out of 63**. Their CochlScene Test episode pairs were **10 / 0, 10 / 0, 11 / 1, and 11 / 1**. At the original shipping thresholds, the released detector scored **33/63** with **8 / 0** on reviewed Val and **10 / 0** on Test. Refit 29 produced the same observed counts on those two streams with **31/63**.

The home gain from the refit measures the combined training changes, including the speech negatives and the development split. These runs do not isolate the effect of either change. The released head remains the stronger hospital comparator on Test. The test confirms the released 3.6 per-class metrics at its original thresholds.

## Reproduction

Use the repository data root, the project export Python environment, and the [527-logit INT8 feature caches](../strix_full_audioset/README.md). The study reads the existing SINS and CochlScene crying mixture manifests under `results/adult_cry`.

```bash
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
python research/benchmark_results/labelled_hazards/strix_adult_cry_logits/study.py
```

Candidate weights and the locked threshold choices are written under `results/strix_adult_cry_logits`. [Full results](results.json) include thresholds, class counts, timing, and the five mixture levels.
