"""The C detector (gcc on the laptop) against rsed.detector on the same int8 features: every decision, both sites.

    .venv/bin/python rsed_c/tests/check_detector.py [strix_4.0 strix_3.5 tyto_3.5 bubo_3.5]

Streams: every prepared real-life recording (results/real_life) and the dataset streams of the evaluation (SINS
test background and mixtures, the adult crying test mixtures, CochlScene Val hospital-like), one stream per row.
Reports per bundle, site and data the windows whose primary / fired decisions or onsets differ, and for each such
decision its distance to the threshold: a difference that only appears within float32 rounding of a threshold is
summation order (the C head sums in another order than BLAS), not logic.
"""
from __future__ import annotations

import sys

import numpy as np

from rsed.build import data
from rsed.build.recipe import RECIPES
from rsed.detector import Detector, bundle_path
from rsed.detector.features import FeatureLayout
from rsed.recordings import RecordingStore
from rsed.runtime.cdetector import build_cli, run

PARTS = ("sins_8k_test_stream_w2_h1", "sins_8k_test_mix_w2_h1", "sins_test", "cochl_full_val_stream_w2_h1")


def streams(bundle: str):
    """(name, main int8, extra int8, row) of the real-life corpus (one stream per recording) and the dataset parts."""
    store = RecordingStore.named("real_life")
    mains, extras, rows = [], [], []
    for i, slug in enumerate(store.slugs()):
        f = store.features_file(slug, bundle)
        if f.exists():
            with np.load(f) as z:
                mains.append(z["main"])
                extras.append(z["extra"])
                rows.append(np.full(len(z["main"]), i))
    if mains:
        yield "real life", np.vstack(mains), np.vstack(extras), np.concatenate(rows)
    # Release-only bundles have real recordings but no build-recipe dataset cache.
    if bundle not in RECIPES:
        return
    r = RECIPES.get(bundle)
    for part in PARTS:
        f = r.window_features / f"feat_{part}.npz"
        if not f.exists():
            continue
        cache = data.FeatureCache(r.features_key, FeatureLayout.load(r.feature_metadata), r.window_features)
        p = cache.part(part)
        with np.load(f) as z:
            yield part, z[r.features_key], z["cry4"], p.hw.row


def margins(det: Detector, site: str, d, c, s, row, keys) -> list[str]:
    """Distance to the threshold of every differing decision."""
    out = []
    for w, j in zip(*np.nonzero(d.fired != c.fired[s])):
        k = keys[j]
        t, u = det.site(site).thresholds[k]
        rule = det.spec.rule(k)
        fb = rule.fallback.score(d.scores[:, j], row, d.primary[:, j])
        out.append(f"window {w} {k}: score {d.scores[w, j]:.9g} (C {c.scores[s][w, j]:.9g}) vs {t:.9g}; fallback {fb[w]:.9g} vs {u:.9g}")
    return out


def main() -> None:
    ok = True
    for bundle in sys.argv[1:] or ["strix_4.0", "strix_3.5", "tyto_3.5", "bubo_3.5"]:
        det = Detector.load(bundle_path(bundle))
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            exe = build_cli(bundle, Path(tmp))
            for name, main, extra, row in streams(bundle):
                c = run(bundle, main, extra, row, exe)
                f = det.features(main, extra, row)
                for s, site in enumerate(c.sites):
                    d = det.run(f, site)
                    n_fired = int((d.fired != c.fired[s]).sum())
                    n_prim = int((d.primary != c.primary[s]).sum())
                    n_on = int((d.onset != c.onset[s]).sum())
                    diff = float(np.abs(d.scores - c.scores[s]).max())
                    ok &= n_fired == n_prim == n_on == 0
                    print(f"{bundle:10s} {site:9s} {name:34s} {len(row):8d} windows: decisions differ {n_fired} (primary "
                          f"{n_prim}), onsets {n_on}; max |score diff| {diff:.2e}", flush=True)
                    for m in margins(det, site, d, c, s, row, det.keys)[:10]:
                        print("    " + m)
    print("C and Python decide every window alike" if ok else "DIFFERENCES (see the margins above)")


if __name__ == "__main__":
    main()
