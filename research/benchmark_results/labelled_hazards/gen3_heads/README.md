# Generation 3 heads: 7 hazards + baby cry + adult crying, 2 s / 3 s context, 4 new AudioSet inputs

Produced by `scripts/gen3_heads.py` on the features of `scripts/gen3_features.py` (protocol in its docstring). Medians over the five hospital-like calibration draws; home = SINS 24 h. Loud = +20/+30 dB, mid = +6/+10 dB (+12 scream), FA = alert episodes of the 8 hazards → with adult crying (9). Test numbers (SINS test, CochlScene Test hospital-like, VTV) are reported, never used to choose.

Test events (loud / mid): home 8 hazards 850 / 981, baby cry 40 / 80, adult crying 36 / 36 (13.6 h of background); hospital-like 8 hazards 264 / 304, baby cry 12 / 28, adult crying 36 / 36 (6.6 h). With a few dozen events per class one event moves a class's recall by several points; false alarm counts are Poisson (about 3.7 expected per 6.5 h at the budget).

**Selection rule (fixed before run 2):** among the trained variants with their own rules, the highest held-out recall mean 9 with CochlScene Val hospital-like FA ≤ 7. Selected: **D3-3s_all**. The frozen-rules table is a diagnostic (same heads, the Strix 2.1 rules and sources), not used to choose.

The same rule inside each direction picks: D0 → D0-2s, D1 → D1-3s_long, D2 → D2-3s_long, D3 → D3-3s_all.
## One variant per direction (same rule inside each direction) next to the baselines

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 72.6% / 32.4% | 3 → 5 | 80.3% / 47.0% | 7 → 7 | 7 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D1-3s_long | 73.3% / 34.6% | 4 → 6 | 78.8% / 46.4% | 4 → 4 | 3 | 85%, 40% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 33% | 6/7 |
| D2-3s_long | 74.8% / 39.7% | 7 → 8 | 82.2% / 49.0% | 10 → 10 | 4 | 60%, 41% / 92%, 54% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-3s_all | 71.8% / 31.5% | 1 → 3 | 78.0% / 46.1% | 7 → 7 | 5 | 85%, 41% / 75%, 46% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 64%, 31% / 53%, 19% | 55% / 67% | 5/7 |

Notes:

* The baselines' heads (Generation 2 / Strix 2.1) were trained on 150,000 random CochlScene Train windows of every user, including this protocol's calibration users, and on mixtures of every user: their hospital-like thresholds are calibrated on audio the heads were trained on, which tilts the hospital-like columns toward them. Home (SINS) is the clean baseline vs Generation 3 comparison.
* Every output is an independent logistic regression on the same inputs; each head's standardisation folds into its weights (W/std, b - (mean/std)·W). Any set of outputs (separately or jointly trained, 2 s or 3 s) ships as one linear layer over [x_t, mean(x_t-1, x_t)] with zero rows for the 2 s columns (checked on D3-3s_long: 430 × 9, max logit difference 1e-5). Joint training only changes which negatives each column sees.
* The frozen-rules diagnostic shows that re-choosing the rules on the hospital-like hold-out costs recall at home (D0-2s 72.6 % own rules vs 75.4 % frozen, D0-3s_long 72.4 % vs 76.9 %, baseline 76.6 %); the remaining head gap is mostly at mid level.
* Weight decay: with the grid extended the hold-out AP picks the new top value (0.1) for most outputs, but D0-2s home recall fell from 74.2 % (run 1, 0.01) to 72.6 %: hold-out AP does not track SINS here.
* pos_weight hits its 200 clamp on every output (negative/positive ratios about 290-1700 with all 517k background windows); the Generation 2 trainer, with 150k background windows, was clamped less.
* The same variant moved by up to about 3 points between run 1 and run 2 (e.g. D3-3s_long home 72.5 % → 75.4 %), so 2-3 point gaps between variants are within training / choice noise.

## Each variant with its own rules and sources (chosen on the hold-out)

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 72.6% / 32.4% | 3 → 5 | 80.3% / 47.0% | 7 → 7 | 7 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D0-3s_all | 70.2% / 31.1% | 1 → 3 | 79.9% / 44.4% | 5 → 5 | 6 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 72% / 75% | 5/7 |
| D0-3s_long | 72.4% / 32.5% | 2 → 4 | 80.3% / 46.4% | 6 → 6 | 5 | 60%, 41% / 92%, 54% | 61%, 25% / 44%, 14% | 65% / 67% | 5/7 |
| D1-2s | 72.8% / 34.6% | 6 → 8 | 79.2% / 45.7% | 4 → 4 | 5 | 90%, 50% / 75%, 46% | 61%, 25% / 44%, 14% | 20% / 33% | 5/7 |
| D1-3s_all | 70.7% / 36.2% | 1 → 3 | 82.6% / 45.7% | 6 → 6 | 1 | 85%, 40% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 8% | 6/7 |
| D1-3s_long | 73.3% / 34.6% | 4 → 6 | 78.8% / 46.4% | 4 → 4 | 3 | 85%, 40% / 83%, 57% | 61%, 25% / 44%, 14% | 20% / 33% | 6/7 |
| D2-2s | 74.9% / 37.0% | 6 → 8 | 83.3% / 50.0% | 12 → 12 | 9 | 60%, 41% / 92%, 54% | 58%, 19% / 33%, 19% | 75% / 75% | 4/7 |
| D2-3s_all | 74.6% / 37.0% | 4 → 5 | 81.8% / 47.7% | 9 → 9 | 3 | 60%, 41% / 92%, 54% | 58%, 11% / 42%, 19% | 68% / 83% | 5/7 |
| D2-3s_long | 74.8% / 39.7% | 7 → 8 | 82.2% / 49.0% | 10 → 10 | 4 | 60%, 41% / 92%, 54% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-2s | 76.6% / 37.9% | 7 → 9 | 82.6% / 52.0% | 6 → 6 | 10 | 90%, 56% / 75%, 46% | 67%, 19% / 31%, 11% | 10% / 8% | 3/7 |
| D3-3s_all | 71.8% / 31.5% | 1 → 3 | 78.0% / 46.1% | 7 → 7 | 5 | 85%, 41% / 75%, 46% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| D3-3s_long | 75.4% / 35.7% | 3 → 5 | 81.8% / 50.3% | 3 → 3 | 7 | 85%, 41% / 75%, 46% | 61%, 19% / 31%, 8% | 10% / 8% | 3/7 |
| D3-2s-no4 | 74.7% / 36.7% | 5 → 8 | 83.0% / 51.3% | 7 → 7 | 7 | 90%, 56% / 75%, 46% | 58%, 22% / 28%, 11% | 10% / 8% | 2/7 |
| D3-3s_all-no4 | 71.2% / 32.4% | 2 → 4 | 78.8% / 46.7% | 7 → 7 | 6 | 80%, 35% / 75%, 50% | 58%, 22% / 28%, 8% | 8% / 0% | 3/7 |
| D3-3s_long-no4 | 73.2% / 34.3% | 4 → 7 | 81.4% / 50.3% | 4 → 4 | 5 | 80%, 35% / 75%, 50% | 58%, 22% / 28%, 8% | 10% / 8% | 5/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 64%, 31% / 53%, 19% | 55% / 67% | 5/7 |

## Diagnostic: the same heads with the frozen Strix 2.1 rules and sources (explosion, fireworks = AudioSet), thresholds recalibrated; baselines repeated for comparison

| Variant | Home 8 loud / mid | Home FA 8→9 | Hospital 8 loud / mid | Hospital FA 8→9 | Val FA | Baby cry home / hosp (loud, mid) | Adult crying home / hosp (loud, mid) | Scream on baby (home / hosp) | VTV crying |
|---|---|---|---|---|---|---|---|---|---|
| D0-2s | 75.4% / 33.9% | 3 → 5 | 78.4% / 47.0% | 6 → 6 | 7 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 70% / 75% | 5/7 |
| D0-3s_all | 70.2% / 30.5% | 0 → 2 | 80.3% / 44.4% | 9 → 9 | 6 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 70% / 75% | 6/7 |
| D0-3s_long | 76.9% / 35.3% | 3 → 5 | 78.0% / 46.1% | 7 → 7 | 5 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 70% / 75% | 6/7 |
| D1-2s | 71.4% / 32.3% | 3 → 5 | 77.7% / 45.4% | 5 → 5 | 4 | 92%, 51% / 75%, 50% | 61%, 25% / 44%, 14% | 15% / 33% | 5/7 |
| D1-3s_all | 72.8% / 36.6% | 2 → 4 | 79.2% / 45.1% | 6 → 6 | 4 | 90%, 48% / 75%, 54% | 61%, 25% / 44%, 14% | 18% / 8% | 6/7 |
| D1-3s_long | 72.0% / 33.3% | 3 → 5 | 78.0% / 46.4% | 4 → 4 | 5 | 90%, 48% / 75%, 54% | 61%, 25% / 44%, 14% | 15% / 33% | 6/7 |
| D2-2s | 76.8% / 37.5% | 6 → 8 | 79.5% / 47.4% | 11 → 11 | 7 | 57%, 31% / 92%, 43% | 58%, 19% / 33%, 19% | 75% / 75% | 4/7 |
| D2-3s_all | 72.4% / 33.1% | 2 → 3 | 79.9% / 43.1% | 10 → 10 | 3 | 57%, 31% / 92%, 43% | 58%, 11% / 42%, 19% | 68% / 83% | 5/7 |
| D2-3s_long | 76.4% / 37.6% | 6 → 7 | 79.5% / 47.0% | 10 → 10 | 4 | 57%, 31% / 92%, 43% | 58%, 11% / 44%, 22% | 75% / 75% | 5/7 |
| D3-2s | 75.9% / 36.7% | 4 → 8 | 78.4% / 49.3% | 4 → 4 | 7 | 92%, 60% / 75%, 50% | 69%, 25% / 36%, 11% | 10% / 8% | 4/7 |
| D3-3s_all | 73.8% / 31.3% | 1 → 3 | 75.8% / 43.8% | 7 → 7 | 8 | 90%, 49% / 67%, 43% | 61%, 19% / 31%, 8% | 8% / 0% | 3/7 |
| D3-3s_long | 76.8% / 35.7% | 4 → 6 | 77.7% / 48.0% | 3 → 3 | 6 | 90%, 49% / 67%, 43% | 61%, 19% / 31%, 8% | 10% / 8% | 3/7 |
| D3-2s-no4 | 74.4% / 36.3% | 4 → 8 | 78.0% / 48.4% | 5 → 5 | 5 | 92%, 57% / 75%, 50% | 58%, 22% / 28%, 11% | 10% / 8% | 3/7 |
| D3-3s_all-no4 | 73.2% / 32.4% | 1 → 3 | 76.1% / 43.1% | 7 → 7 | 8 | 90%, 42% / 67%, 43% | 56%, 25% / 25%, 8% | 8% / 0% | 2/7 |
| D3-3s_long-no4 | 74.9% / 34.9% | 4 → 6 | 76.9% / 47.4% | 4 → 4 | 5 | 90%, 42% / 67%, 43% | 56%, 25% / 25%, 8% | 10% / 8% | 2/7 |
| baseline-Strix 2.1 | 76.6% / 37.5% | 3 → 5 | 80.7% / 49.0% | 9 → 9 | 8 | 57%, 31% / 92%, 43% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 61%, 25% / 44%, 14% | 55% / 67% | 5/7 |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 78.2% / 40.8% | 4 → 6 | 80.3% / 51.0% | 7 → 7 | 8 | 92%, 71% / 83%, 64% | 64%, 31% / 53%, 19% | 55% / 67% | 5/7 |

## Per-hazard loud recall (home / hospital), own rules

| Variant | explosion | glass_break | scream | alarm | baby_cry | siren | fireworks | dog_bark |
|---|---|---|---|---|---|---|---|---|
| D0-2s | 100% / 100% | 51% / 83% | 79% / 69% | 56% / 100% | 60% / 92% | 78% / 85% | 68% / 63% | 96% / 100% |
| D0-3s_all | 25% / 100% | 46% / 72% | 85% / 67% | 59% / 100% | 60% / 92% | 76% / 89% | 60% / 76% | 96% / 98% |
| D0-3s_long | 100% / 100% | 51% / 83% | 79% / 69% | 59% / 100% | 60% / 92% | 74% / 89% | 68% / 63% | 96% / 98% |
| D1-2s | 100% / 100% | 39% / 78% | 85% / 76% | 62% / 100% | 90% / 75% | 82% / 89% | 67% / 57% | 94% / 100% |
| D1-3s_all | 75% / 75% | 41% / 83% | 82% / 73% | 71% / 86% | 85% / 83% | 81% / 89% | 58% / 76% | 93% / 98% |
| D1-3s_long | 100% / 100% | 39% / 78% | 85% / 76% | 85% / 86% | 85% / 83% | 81% / 89% | 67% / 57% | 93% / 98% |
| D2-2s | 100% / 100% | 50% / 82% | 86% / 80% | 71% / 100% | 60% / 92% | 81% / 89% | 69% / 67% | 95% / 100% |
| D2-3s_all | 100% / 100% | 61% / 78% | 79% / 76% | 59% / 100% | 60% / 92% | 85% / 85% | 64% / 73% | 94% / 95% |
| D2-3s_long | 100% / 100% | 50% / 82% | 86% / 80% | 59% / 100% | 60% / 92% | 85% / 85% | 69% / 67% | 94% / 95% |
| D3-2s | 100% / 100% | 58% / 80% | 81% / 76% | 74% / 100% | 90% / 75% | 87% / 81% | 62% / 80% | 94% / 95% |
| D3-3s_all | 67% / 75% | 61% / 78% | 66% / 69% | 65% / 100% | 85% / 75% | 88% / 78% | 58% / 73% | 91% / 93% |
| D3-3s_long | 100% / 100% | 58% / 80% | 81% / 76% | 65% / 100% | 85% / 75% | 88% / 78% | 62% / 80% | 91% / 93% |
| D3-2s-no4 | 100% / 100% | 54% / 80% | 78% / 75% | 71% / 100% | 90% / 75% | 85% / 89% | 61% / 78% | 95% / 98% |
| D3-3s_all-no4 | 67% / 75% | 63% / 78% | 66% / 71% | 62% / 100% | 80% / 75% | 86% / 78% | 55% / 73% | 91% / 95% |
| D3-3s_long-no4 | 100% / 100% | 54% / 80% | 78% / 75% | 62% / 100% | 80% / 75% | 86% / 78% | 61% / 78% | 91% / 95% |
| baseline-Strix 2.1 | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 57% / 92% | 83% / 93% | 72% / 67% | 85% / 84% |
| baseline-Strix 2.1 + baby head | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 92% / 83% | 83% / 93% | 72% / 67% | 85% / 84% |
| baseline-Strix 2.1 + baby head + 4-logit crying head | 100% / 100% | 61% / 83% | 88% / 76% | 74% / 100% | 92% / 83% | 83% / 93% | 72% / 67% | 85% / 84% |

## Selection numbers (no test data)

Hold-out average precision of the head outputs (CochlScene user / event-clip hold-out, head refitted without it); held-out recall = recall of the held-out mixtures (all levels, 0 to +30 dB) at the thresholds of the five calibration draws (held-out head), with the rule chosen on it (own) or the frozen Strix 2.1 rules; CochlScene Val hospital-like false alarms (9 hazards). AP mean 7 = the 7 hazards every variant trains, on the variant's own hold-out windows (D1-D3 add their crying mixtures' hold-out as extra negatives), so it compares contexts within a direction, not directions; the held-out recall uses the same mixtures, thresholds and calibration windows in every variant. Where a variant has no head for baby cry (AudioSet output 23) or adult crying (the frozen Strix 2.1 crying head, trained on every crying clip, so its held-out recall is optimistic) the AP column is empty. Baselines use their frozen rules and were trained on the hold-out, so they have no held-out numbers.

| Variant | AP mean 7 | AP baby cry | AP adult crying | Held-out recall mean 9 (own rules) | baby cry | adult crying | Held-out recall mean 9 (frozen rules) | Val FA own / frozen |
|---|---|---|---|---|---|---|---|---|
| D0-2s | 0.516 |  |  | 0.495 | 0.337 | 0.458 | 0.435 | 7 / 7 |
| D0-3s_all | 0.547 |  |  | 0.484 | 0.337 | 0.458 | 0.434 | 6 / 6 |
| D0-3s_long | 0.526 |  |  | 0.480 | 0.337 | 0.458 | 0.418 | 5 / 5 |
| D1-2s | 0.484 | 0.710 |  | 0.497 | 0.394 | 0.458 | 0.472 | 5 / 4 |
| D1-3s_all | 0.537 | 0.734 |  | 0.488 | 0.501 | 0.458 | 0.465 | 1 / 4 |
| D1-3s_long | 0.516 | 0.734 |  | 0.515 | 0.503 | 0.458 | 0.487 | 3 / 5 |
| D2-2s | 0.509 |  | 0.425 | 0.527 | 0.337 | 0.388 | 0.414 | 9 / 7 |
| D2-3s_all | 0.521 |  | 0.434 | 0.477 | 0.337 | 0.425 | 0.434 | 3 / 3 |
| D2-3s_long | 0.515 |  | 0.434 | 0.500 | 0.337 | 0.425 | 0.440 | 4 / 4 |
| D3-2s | 0.468 | 0.612 | 0.324 | 0.502 | 0.432 | 0.463 | 0.419 | 10 / 7 |
| **D3-3s_all** | 0.491 | 0.659 | 0.331 | 0.516 | 0.500 | 0.477 | 0.468 | 5 / 8 |
| D3-3s_long | 0.479 | 0.660 | 0.330 | 0.501 | 0.502 | 0.474 | 0.470 | 7 / 6 |
| D3-2s-no4 | 0.469 | 0.617 | 0.292 | 0.482 | 0.429 | 0.341 | 0.420 | 7 / 5 |
| D3-3s_all-no4 | 0.486 | 0.660 | 0.286 | 0.514 | 0.476 | 0.472 | 0.476 | 6 / 8 |
| D3-3s_long-no4 | 0.474 | 0.660 | 0.286 | 0.499 | 0.476 | 0.467 | 0.475 | 5 / 5 |
| baseline-Strix 2.1 |  |  |  |  |  |  |  | 8 |
| baseline-Strix 2.1 + baby head |  |  |  |  |  |  |  | 8 |
| baseline-Strix 2.1 + baby head + 4-logit crying head |  |  |  |  |  |  |  | 8 |

Weight decay grid [0.0, 0.0001, 0.001, 0.01, 0.03, 0.1]; per output choices, positives and pos_weight (clamped at 200) are in results.json and heads/<variant>.npz (meta).
