# Strix 3: dog bark → adult crying relabelling threshold

Produced by `scripts/strix3_dog_bark_relabel.py`. This sets one label rule of Strix 3: when dog bark fires in a window and the adult crying score there is ≥ θ, the window is reported as adult crying. Alerts are unchanged; only the label changes.

Strix 2.1 used θ = 0.9, picked on test data for the Strix 2.1 crying head. Strix 3 has a new crying head (with the 4 int8 AudioSet outputs), so θ is chosen again here on held-out data, with the protocol of the scream → baby cry rule (`strix22/`).

Rule: among the theta of [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99] with <= 2% of the detected held-out dog barks relabelled (home and hospital-like): the largest share of held-out crying events whose dog bark label is removed (mean of home and hospital-like), then the fewest real dog barks relabelled, then the smallest theta. It was measured on the CochlScene user / event-clip hold-out (167 dog bark mixtures from the Generation 2 training set, 214 FSD50K adult crying mixtures). Both heads were refitted without the hold-out:

- the Strix 2.1 head; its held-out scream thresholds equal those of `strix22/`, so it is the same held-out head;
- the Strix 3 crying head; its hold-out AP is 0.519, the stored value.

The dog bark thresholds were recalibrated for the held-out head (home SINS 24 h; hospital-like: median of the five calibration-user draws). A dog bark detection loses its label only when every window where dog bark fires on the event is over θ.

| θ | Real dog barks relabelled adult crying (home / hospital-like) | Crying events whose dog bark label is removed (home / hospital-like) |
|---|---|---|
| 0.5 | 12.2% / 6.9% | 0.0% / 50.0% |
| 0.6 | 4.1% / 1.7% | 0.0% / 50.0% |
| 0.7 | 4.1% / 1.7% | 0.0% / 50.0% |
| 0.8 | 0.0% / 1.7% | 0.0% / 50.0% |
| **0.9** | 0.0% / 0.0% | 0.0% / 50.0% |
| 0.95 | 0.0% / 0.0% | 0.0% / 50.0% |
| 0.99 | 0.0% / 0.0% | 0.0% / 0.0% |

Held-out events where dog bark fired: real dog barks 49 (home) / 58 (hospital-like); crying 0 / 2.

Chosen θ = 0.9.

Why not the first rule. The rule fixed before computing was the one of `strix22/`: smallest theta of [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99] with <= 2% of the detected held-out dog barks relabelled (home and hospital-like). It gave θ = 0.8. That rule assumes that a lower θ corrects more crying, which held for scream → baby cry (the baby cry column fell from 82 % to 32 % between 0.5 and 0.99). Here the crying column is flat from 0.5 to 0.95, so the assumption has no support in the data. 0.8 then only costs more real dog barks than 0.9 for the same measured gain. The rule was changed after this first run (user decision, 2026-12-01); the new rule still uses the hold-out only.

Small counts. One held-out dog bark is 2.0% at home and 1.7% hospital-like, so the rule allows 0 relabelled dog barks at home and 1 hospital-like; neighbouring θ differ by one or two events. Dog bark fired on only 0 / 2 held-out crying events and on 1 / 2 of the 90 crying test events, so the mixtures say almost nothing about the gain. The rule is there for real recordings such as the VTV clip, where a woman crying was reported as a dog bark.

Test mixtures (reported only, not used to choose; final heads, frozen Strix 3 thresholds), at the chosen θ and at the old 0.9:

| Environment | θ | Real dog barks relabelled | Crying events: dog bark label removed | Loud crying with a dog bark label |
|---|---|---|---|---|
| home (SINS test) | 0.9 | 1/215 | 0/1 | 3% → 3% |
| hospital-like (CochlScene Test, median of 5 draws) | 0.9 | 3/70 | 1/2 | 6% → 3% |
