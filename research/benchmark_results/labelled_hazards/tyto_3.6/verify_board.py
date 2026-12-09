"""Verify Tyto 3.6 on the ESP32-S3 using fixed labelled PCM excerpts."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from rsed.audio import tile_starts
from rsed.detector import Detector, bundle_path
from rsed.reallife.board import check_board
from rsed.reallife.evaluate import labelled_events
from rsed.recordings import RecordingStore, SR, write_json
from rsed.runtime.board import DetectBoard
from rsed.runtime.tflm import TFLMFeatureModel, TFLiteRefFeatureModel


def excerpts(store, det):
    """Use up to three distinct recordings per hazard, in slug order."""
    counts = dict.fromkeys(det.keys, 0)
    for slug in store.slugs():
        labels = store.labels_of(slug)
        if labels is None:
            continue
        events = labelled_events(labels, {"label_map": det.spec.label_map()})
        eligible = [event for event in events if counts[event["hazard"]] < 3]
        if eligible:
            event = min(eligible, key=lambda event: (counts[event["hazard"]], event["start"]))
            pcm = store.pcm(slug)
            end = min(len(pcm), (int(event["start"]) + 9) * SR)
            start = max(0, end - 10 * SR)
            if end - start >= 2 * SR:
                counts[event["hazard"]] += 1
                yield slug, event["hazard"], pcm[start:end]


def stats(us):
    return {name: float(value / 1000) for name, value in
            zip(("median", "p95", "max"), np.percentile(us, (50, 95, 100)), strict=True)}


def verify(port):
    det = Detector.load(bundle_path("tyto_3.6"))
    model = det.bundle / det.spec.feature_model
    micro = TFLMFeatureModel(model, det.layout)
    host = TFLiteRefFeatureModel(model, det.layout)
    store = RecordingStore.named()
    board = DetectBoard(port)
    try:
        info = check_board(board, det)
        times, examples = [], []
        totals = {site: dict(c_vs_python_fired=0, c_vs_python_primary=0, c_vs_python_onsets=0,
                             board_vs_pc_fired=0, board_vs_pc_onsets=0) for site in det.spec.sites}
        for slug, hazard, pcm in excerpts(store, det):
            windows = board.stream(pcm)
            starts = tile_starts(len(pcm), 2 * SR, SR)
            assert len(windows) == len(starts), slug
            raw = np.stack([w.features for w in windows])
            # Check the model on the exact board input of one streamed window per excerpt.
            index = len(windows) // 2
            start = starts[index]
            q = board.mel_input(pcm[start:start + 2 * SR]).reshape(1, 128, 200, 1)
            ref = micro._invoke(q)
            expected = np.concatenate([ref[i].ravel() for i in (*micro.main_idx, *micro.extra_idx)])
            np.testing.assert_array_equal(raw[index], expected, err_msg=slug)

            n_main = det.layout.n_main
            features = det.features(raw[:, :n_main], raw[:, n_main:])
            main, extra = host.stream(pcm, starts, 2 * SR)
            pc = det.features(main, extra)
            for i, site in enumerate(det.spec.sites):
                fired = np.stack([w.fired[i] for w in windows])
                primary = np.stack([w.primary[i] for w in windows])
                onset = np.array([w.onset[i] for w in windows])
                same_features, pc_result = det.run(features, site), det.run(pc, site)
                values = totals[site]
                values["c_vs_python_fired"] += int((fired != same_features.fired).sum())
                values["c_vs_python_primary"] += int((primary != same_features.primary).sum())
                values["c_vs_python_onsets"] += int((onset != same_features.onset).sum())
                values["board_vs_pc_fired"] += int((fired != pc_result.fired).sum())
                values["board_vs_pc_onsets"] += int((onset != pc_result.onset).sum())
            examples.append({"recording": slug, "hazard": hazard, "windows": len(windows)})
            times.extend((w.mel_us, w.invoke_us, w.detector_us) for w in windows)
            print(f"{hazard}: {len(windows)} windows", flush=True)
        assert {e["hazard"] for e in examples} == set(det.keys)
        timings = np.asarray(times)
        total = timings.sum(axis=1)
        report = dict(info=info, excerpts=examples, windows=len(timings), exact_model_checks=len(examples),
                      timing_ms={**{k: stats(timings[:, i]) for i, k in enumerate(("mel", "invoke", "decision"))},
                                 "total": stats(total)}, decisions=totals)
        return report
    finally:
        board.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="/dev/ttyACM0")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.port)
    write_json(args.out, result)
    if result["timing_ms"]["total"]["max"] >= 1000:
        raise SystemExit("the measured processing exceeded the 1 s hop")
    if any(n for counts in result["decisions"].values() for k, n in counts.items() if k.startswith("c_vs_python")):
        raise SystemExit("board decisions differ from Python on the same features")
