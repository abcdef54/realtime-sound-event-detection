# Combining Hospital B, normal negatives and N1

**Keep B and N1 as the reference for the next disjoint experiment.** Adding labelled ordinary audio
to the other hazard heads reduced timely detections from 229 to 227 at budget 2. The combined version
triggered on one fewer ordinary clip. Both produced five episodes on the screened background.

The [follow-up study](restored.md) restores the original training counts with additional real backgrounds.

## Matched Hospital comparison

All rows use the same 98 recordings and 355 events, a five-second deadline, the same calibration draw
and disjoint recording users. Budget 1 or 2 sets the calibration count for each learned class over
23.85 hours. The system totals were 8 and 15 respectively. All remaining columns use budget 2.
Background counts exclude known hazards and uncertain clips. The original 6.475 h protocol, which
keeps uncertain clips, gives one more episode in each row.

| Glass | Normal negatives on other heads | N1 | Real at 1 | Real at 2 | Glass /44 | Background | Ordinary /26 | Glass confusers /110 |
|---|---|---|---:|---:|---:|---:|---:|---:|
| B | No | No | 212 | 221 | 14 | 5 | 1 | 8 |
| B | No | Yes | 224 | 229 | 15 | 5 | 2 | 9 |
| B | Yes | No | 200 | 206 | 14 | 5 | 1 | 8 |
| **B** | **Yes** | **Yes** | **213** | **227** | **15** | **5** | **1** | **9** |
| B refit with normal negatives | Yes | No | 196 | 203 | 11 | 7 | 1 | 9 |
| B refit with normal negatives | Yes | Yes | 211 | 223 | 11 | 7 | 1 | 9 |
| N_all refit | Yes | No | 198 | 204 | 12 | 5 | 1 | 12 |
| N_all refit | Yes | Yes | 212 | 224 | 12 | 5 | 1 | 12 |

- Adding N1 to B with normal negatives on the other heads gained 21 events and lost none after
  recalibration. This included eight adult cries, seven screams, five baby cries and one glass break.
  The paired gain was 5.92 points (95% interval +3.04 to +9.97).
- Holding N1 and B fixed, adding normal negatives gained seven events and lost nine. Scream detections
  fell by two, adult cries by two and baby cries rose by two. The difference was −0.56 points
  (−3.21 to +1.89). At budget 1 the same comparison lost 11 net events.
- The [results](combined.json) record shifts, calibration counts, per-class outcomes, isolated trials
  and paired comparisons with 10,000 draws over 54 source groups. Training used one seed. Adding
  examples also changes minibatch order.

## Historical replay

The [old N_all](separate.md) scored 247/355 and the [previous N1](gain.md) scored 242/355 at budget 2.
Keeping the old N_all non-glass weights and replacing glass with B gave 246 without N1 and 245 with N1.
The latter produced four screened background episodes and nine glass confuser alerts. Those historical
heads used training backgrounds shared with calibration. The original sample included 21,283 calibration
windows. The new split also changes mixture backgrounds and reduces shared-head training from 219,921
to 111,297 windows with the same normal additions. The score gap cannot be attributed to overlap alone.

The [quiet benchmark](quiet_transfer.md#hospital-candidates-with-the-original-n_all-heads)
compares these three variants with Strix 3.7 Quiet on SINS.

## Training and reproduction

- Keep [B on 13 scenes](hospital.md), seed 0, and the [gain-augmented N1](gain.md) fixed. Refit the
  shared, baby and adult heads with the Strix 3.6 features, context and weight decay. The shared head
  supplies scream, alarm, siren and dog bark. Explosion stays fixed. Add 1,502 negative windows from
  109 original-level ordinary training intervals to each refit in the normal arms. Only the N_all
  glass comparison also adds 720 reviewed positive windows.
- Reuse the 4,488 disjoint mixtures and render 1,380 baby and 1,202 laughter mixtures with new
  backgrounds. The 215 CochlScene training users are separate from 159 calibration and 118 Val users.
  Adult crying keeps its four-scene background stream and internal hold-out for standardization.
  CochlScene Test stays untouched. The [eight fitted heads](combined_heads/) are pre-calibration.
- Run after the [Hospital extraction](hospital.md#reproduction) and [gain study](gain.md#reproduction)
  with the local 355-event labels. Generated files go to `results/glass_retrain/combined/` and the
  extra rendered features to `results/glass_retrain/hospital/`.

```bash
study=research/benchmark_results/labelled_hazards/glass_retrain
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RSED_INT8_DELEGATE=build/host-int8/librsed_int8.so .venv-export/bin/python "$study/combined_mix.py"
.venv/bin/python "$study/fit_combined.py"
.venv/bin/python "$study/combined.py"
diff -u "$study/combined.json" results/glass_retrain/combined/combined.json
```
