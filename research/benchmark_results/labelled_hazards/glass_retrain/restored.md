# Restoring Hospital training counts on separate recording users

**B + N1 reached 240/355 timely detections (67.61%) after expanding the shared and baby heads.**
Keeping the four-scene adult head gave the highest observed recall in this comparison. Restoring
the adult head's training count as well gave 236/355 and one fewer ordinary clip with an alert.
The shipped detector is unchanged.

## Matched replay

Each row uses [B trained on 13 scenes](hospital.md) and [N1 with gain augmentation](gain.md).
The [previous comparison](combined.md) supplies the small controls. Partial expands the shared
and baby heads. Full also expands the adult head. The normal rows add 1,502 ordinary windows
from 109 labelled intervals as negatives for those three heads. The base rows omit this addition.

Timely detections use a five-second deadline on the same 355 events from 98 recordings.
Budgets 1 and 2 set the calibration episode count per learned class over 23.85 hours.
The last three columns use budget 2.

| Training | Timely at 1 | Timely at 2 | Adult cries /64 | Screened background episodes | Ordinary clips with alerts /26 |
|---|---:|---:|---:|---:|---:|
| Base, small | 224 | 229 | 35 | 5 | 2 |
| **Base, partial** | **234** | **240** | **38** | 5 | 2 |
| Base, full | 232 | 236 | 34 | 5 | 1 |
| Normal, small | 213 | 227 | 33 | 5 | 1 |
| Normal, partial | 223 | 236 | 36 | 5 | 1 |
| Normal, full | 222 | 228 | 28 | 5 | 1 |

- At budget 2, partial expansion gained 15 events and lost four for base. Baby cries rose from
  39 to 50 and adult cries from 35 to 38. Screams fell from 29 to 27 and dog barks from 45 to 44.
  The net gain was 3.10 percentage points (paired 95% interval −0.26 to +8.40). For normal the
  change was +2.54 points (+0.27 to +5.81). These intervals resample 54 source groups 10,000 times.
- Expanding the adult head cost four net detections for base and eight for normal, all in adult
  crying. This step changes both scene mix and sample count. The data cannot isolate their effects.
- Each row had six background episodes on the original 6.475 h protocol and five after screening.
  Glass stayed at 15/44 with nine alerts on 110 confuser trials. On the real recordings the automatic
  count of episodes marked `bad` rose from 49 to 57 for base partial and 56 for base full.
  This separate measure depends on event annotation coverage.
- Without N1 the budget 2 counts for small, partial and full were 221, 226 and 231 for base,
  and 206, 232 and 227 for normal. The [results](restored.json) include all arms, per-class counts,
  calibration offsets, paired comparisons and training metadata. The historical 242 and 247 scores
  used heads with [overlapping calibration backgrounds](combined.md#historical-replay).

## Training and reproduction

The full CochlScene Train cache has 277,596 windows from eligible users. The split keeps 215
training users separate from 159 calibration and 118 Val users. CochlScene Test stays untouched.
The code verifies manifest identity and matches all 215 feature columns on the existing background
windows. New draws use seed 3617 without replacement within each pool, excluding known hazard clips,
7,070 mixture backgrounds and 751 N1 background clips. The original event mixtures stay fixed.

| Head | Existing background | Added background | Total base training | Total normal training |
|---|---:|---:|---:|---:|
| Shared | 75,828 | 108,624 | 218,419 | 219,921 |
| Baby cry | 75,828 | 108,624 | 230,593 | 232,095 |
| Adult cry | 85,437 | 118,170 | 254,646 | 256,148 |

Shared and baby use the same additional windows from 13 scenes. Adult already uses all eligible
windows from Cafe, CrowdedIndoor, Elevator and Restaurant. Its expansion adds 13,130 whole clips
from the other nine scenes to preserve temporal context. Adult totals include the internal hold-out
used in the final refit. Training uses seed 0. Changing sample count also changes minibatch order.

The [six fitted heads](restored_heads/) precede calibration. For the best row use `base_main` and
`base_baby_cry` from that directory and `base_adult_cry` from [the small controls](combined_heads/).
The replay loads the fixed B and N1 and recalibrates each configuration.

Run after the [combined study](combined.md#training-and-reproduction) with the same local labels,
`results/gen3/feat_cochl_full_tune_stream_w2_h1.npz` and `exports/features/strix_w2s_int8_cry4.json`.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH="src:$study"
.venv/bin/python "$study/fit_combined.py" --restore
.venv/bin/python "$study/restored.py"
diff -u "$study/restored.json" results/glass_retrain/restored/restored.json
```
