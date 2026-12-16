"""Replay the journal samples on Strix 4.0. Run from the repository root after flashing detect."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

from rsed.audio import load_audio, to_int16
from rsed.detector import Detector, bundle_path
from rsed.reallife.board import check_board
from rsed.runtime.board import DetectBoard

REPORTS = Path("research/model_timeline/web-reports")
SR = 32000


def summarize(rows):
    # Each row is one window. Sum before computing percentiles.
    stages = dict(zip(("mel", "quantize_and_invoke", "detector"), zip(*rows)))
    stages["total"] = [sum(row) for row in rows]
    return {name: {"median": median(times), "p95": sorted(times)[math.ceil(.95 * len(times)) - 1],
                   "max": max(times)} for name, times in stages.items()}


def measure(board, det):
    info = check_board(board, det)
    print(info, flush=True)
    clips = {}
    outputs = hashlib.sha256()
    for date in ("2026-11-30", "2026-12-16"):
        for path in sorted((REPORTS / date / "audio").glob("*.mp3")):
            pcm = to_int16(load_audio(path, SR))
            if len(pcm) % SR or len(pcm) < 3 * SR:
                raise ValueError(f"Expected whole seconds and a streaming window in {path}")
            windows = board.stream(pcm)
            if len(windows) != len(pcm) // SR - 1:
                raise RuntimeError(f"Incomplete stream for {path}")
            raw = np.stack([w.features for w in windows])
            n = det.layout.n_main
            features = det.features(raw[:, :n], raw[:, n:])
            for i, site in enumerate(info["sites"]):
                ref = det.run(features, site)
                for key in ("primary", "fired", "onset"):
                    actual = np.stack([getattr(w, key)[i] for w in windows])
                    np.testing.assert_array_equal(actual, getattr(ref, key), err_msg=f"{path} {site} {key}")
            for w in windows:
                for array in (w.features, w.score, w.primary, w.fired, w.onset):
                    outputs.update(array.tobytes())
            clips[str(path.relative_to(REPORTS))] = {
                "pcm_sha256": hashlib.sha256(pcm.tobytes()).hexdigest(),
                "timings_us": [[w.mel_us, w.invoke_us, w.detector_us] for w in windows],
            }
            print(path.name, len(windows), flush=True)
    if len(clips) != 31:
        raise RuntimeError(f"Expected 31 journal samples, got {len(clips)}")
    after = check_board(board, det)
    rows = [clip["timings_us"] for clip in clips.values()]
    return {"start": info, "end": after, "outputs_sha256": outputs.hexdigest(),
            "windows": sum(map(len, rows)), "first_us": summarize([r[0] for r in rows]),
            "stream_us": summarize([w for r in rows for w in r[1:]]), "clips": clips}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--port", default="/dev/ttyACM0")
    args = parser.parse_args()
    detector = Detector.load(bundle_path("strix_4.0"))
    device = DetectBoard(args.port)
    try:
        result = measure(device, detector)
    finally:
        device.close()
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["stream_us"])
