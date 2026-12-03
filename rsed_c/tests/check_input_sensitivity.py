"""How much one input step moves the int8 feature model: why board and PC features can differ.

    PYTHONPATH=src:<dir with pyloudnorm> .venv-export/bin/python rsed_c/tests/check_input_sensitivity.py [strix_3.2 ...]

For windows of the prepared real-life recordings, raises one random int8 model input (a quantised mel value) by one
step and runs the bundle's feature model (TFLite Micro reference kernels, as the PC pipeline). Reports how many of the
outputs change and by how many steps, and how far the hazard scores move (one window, home site). The board's C mel
differs from the PC mel by one step in a few of the 25,600 input values of some windows (FFT and math-library rounding
on the Xtensa core), so this is the size of the board-vs-PC differences to expect.
"""
from __future__ import annotations

import sys

import numpy as np
import torch

from rsed.audio import tile_starts
from rsed.detector import Detector, bundle_names, bundle_path
from rsed.reallife import RecordingStore
from rsed.runtime.tflm import TFLMFeatureModel


def main() -> None:
    store = RecordingStore.named("real_life")
    rng = np.random.default_rng(0)
    slugs = list(rng.choice(store.slugs(), 8, replace=False))
    for bundle in sys.argv[1:] or bundle_names():
        det = Detector.load(bundle_path(bundle))
        m = TFLMFeatureModel(det.bundle / det.spec.feature_model, det.layout)
        s, zp = np.float32(det.layout.input_scale), det.layout.input_zero_point

        def run(x):
            m.interp.set_input(x.reshape(1, 128, 200, 1), 0)
            m.interp.invoke()
            return np.concatenate([m.interp.get_output(k).ravel() for k in m.main_idx + m.extra_idx]).astype(int)
        changed, steps, dscore = [], [], []
        n_main = len(det.layout.main_scale)
        def score(o):
            return det.scores(det.features(o[None, :n_main].astype(np.int8), o[None, n_main:].astype(np.int8)), "home")[0]
        for slug in slugs:
            pcm = store.pcm(slug)
            for st in rng.choice(tile_starts(len(pcm), 64000, 32000), 5):
                with torch.inference_mode():
                    mel = m.frontend(torch.from_numpy(pcm[st:st + 64000].astype(np.float32) / 32768.0)[None]).numpy()[0]
                x = np.clip(np.round(mel / s) + zp, -128, 127).astype(np.int8)
                ref = run(x)
                for _ in range(4):
                    y = x.copy()
                    i, j = rng.integers(128), rng.integers(200)
                    y[i, j] = np.int8(min(127, int(y[i, j]) + 1))
                    o = run(y)
                    changed.append(int((o != ref).sum()))
                    steps.append(int(np.abs(o - ref).max()))
                    dscore.append(np.abs(score(o) - score(ref)))
        changed, steps, dscore = np.array(changed), np.array(steps), np.stack(dscore)
        print(f"{bundle}: one input +1 step, {len(changed)} trials: outputs changed median {np.median(changed):.0f} of "
              f"{len(ref)} (none in {int((changed == 0).sum())} trials), largest change median {np.median(steps):.0f} "
              f"steps, max {steps.max()}")
        print("  hazard score change, median / 95th percentile / max: " + ", ".join(
            f"{k} {np.median(dscore[:, i]):.3f} / {np.percentile(dscore[:, i], 95):.3f} / {dscore[:, i].max():.3f}"
            for i, k in enumerate(det.keys)))


if __name__ == "__main__":
    main()
