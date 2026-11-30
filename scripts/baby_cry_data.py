"""Training mixtures of baby crying for a baby_cry head (until now baby cry had no training events).

Events: the baby / child cries found by ear among FSD50K Crying_and_sobbing (metadata/fsd50k_crying_review.csv,
label baby_cry). The dev clips train; hazard_data drops any whose Freesound ID also occurs in a test source
(ESC-50 crying_baby is a test source of the benchmark). hazards.py is not changed, so the benchmark's own baby cry
test mixtures (ESC-50) stay as they are and remain the test. Mixed on CochlScene Train (all scenes) like the adult
crying training part, REPEATS per clip at baby cry's levels; int8 features as adult_cry_head extract.

    PYTHONPATH=src .venv/bin/python scripts/baby_cry_data.py mix
    PYTHONPATH=src:<pyloudnorm> .venv-export/bin/python scripts/baby_cry_data.py extract
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import adult_cry_head as A  # noqa: E402

PART = "baby_train"
REPEATS = 20
A.PARTS[PART] = ("cochl", "tune", "all", False)


def mix() -> None:
    from rsed.hazard_data import select_events
    from rsed.hazard_mix import build_mixtures, cochl_backgrounds
    from rsed.hazards import by_key
    hz = replace(by_key()["baby_cry"], fsd50k_review=("baby_cry",))
    events, dropped = select_events(hazards=(hz,))
    tune = [e for e in events if e.split == "tune"]
    print(f"baby cry events: {len(tune)} tune (FSD50K review), test sources {sum(e.split == 'test' for e in events)}; dropped {dropped}")
    rows = [r for r in build_mixtures(tune, cochl_backgrounds(A.COCHL_ROOT, "tune", "all"), "tune", "cochl",
                                      repeats_tune=REPEATS) if r.hazard]
    (A.OUT / f"{PART}_rows.json").write_text(json.dumps([asdict(r) for r in rows]) + "\n")
    print(f"{PART}: {len(rows)} mixtures over {len({r.event_clip for r in rows})} clips")


if __name__ == "__main__":
    import os
    os.chdir(ROOT)
    mix() if sys.argv[1] == "mix" else A.extract([PART], 8)
