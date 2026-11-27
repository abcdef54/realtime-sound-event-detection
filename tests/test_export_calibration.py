import numpy as np
import pytest

from rsed.datasets.cochlscene import CochlClip
from rsed.export.calibration import mix_event, pick_background_clips, hazard_test_event_ids


def test_mix_event_hits_requested_snr():
    rng = np.random.default_rng(0)
    bg = rng.normal(0, 0.1, 32000).astype(np.float32)
    ev = rng.normal(0, 1.0, 8000).astype(np.float32)
    out = mix_event(bg, ev, 6.0, np.random.default_rng(1))
    added = out - bg
    nz = np.flatnonzero(added)
    seg = bg[nz[0]:nz[-1] + 1]
    snr = 20 * np.log10(np.sqrt(np.mean(added[nz] ** 2)) / np.sqrt(np.mean(seg ** 2)))
    assert len(nz) == len(ev) and snr == pytest.approx(6.0, abs=0.01)
    assert out.shape == bg.shape


def test_mix_event_cuts_long_event():
    bg = np.ones(100, np.float32)
    assert mix_event(bg, np.ones(500, np.float32), 0.0, np.random.default_rng(0)).shape == (100,)


def test_pick_background_round_robin_distinct_users():
    clips = [CochlClip("Train", s, f"u{s}{i % 3}", "r", i, f"m{s}{i}") for s in ("A", "B") for i in range(6)]
    clips.append(CochlClip("Train", "B", "uA0", "r", 99, "shared-user"))
    picked = pick_background_clips(clips, 6, np.random.default_rng(0))
    assert len({c.user for c in picked}) == 6
    assert {c.scene for c in picked} == {"A", "B"}
    with pytest.raises(ValueError):
        pick_background_clips(clips, 7, np.random.default_rng(0))


def test_hazard_test_event_ids(tmp_path):
    p = tmp_path / "events.csv"
    p.write_text("hazard,source,split,clip_id,ref,start,end,freesound_id,origin\n"
                 "a,esc50,test,x,y,,,111,o\na,fsd50k,tune,x,y,,,222,o\n")
    assert hazard_test_event_ids(p) == {"111"}
