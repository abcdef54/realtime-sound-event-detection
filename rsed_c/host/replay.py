"""Step 3 check: stream recorded audio through the detect firmware and compare with the PC, decision by decision.

    PYTHONPATH=src:<dir with pyserial + pyloudnorm> .venv-export/bin/python rsed_c/host/replay.py

Needs the detect firmware (idf.py -D RSED_APP=detect -D RSED_DETECTOR=strix_2) with the Strix feature model
staged. Audio: `--stream-rows` SINS home test background clips and `--mix-rows` SINS hazard mixtures, rendered
like the benchmark (8 kHz band limit) and converted to int16. The board gets 1 s chunks (a shorter final chunk
ends a clip) and a reset per clip. The PC runs the Python mel, TFLite Micro (reference kernels) and the Python
decision chain on the same int16 audio. Compares the raw int8 features and every decision, and reports timings.
Writes research/benchmark_results/esp32s3_detector/replay_<detector>.json.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "rsed_c/host"))
sys.path.insert(0, str(ROOT / "rsed_c/tests"))
from parity import Board  # noqa: E402

SR, WIN, HOP = 32000, 64000, 32000
FROZEN = ROOT / "src/rsed/metadata/hazard_models/gen2_int8_site24h.json"
ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}


class Detector(Board):
    def reset(self) -> None:
        self.s.write(b"RSRQ" + struct.pack("<III", 4, 0, 0))
        self._expect(b"RSOK")

    def audio(self, pcm: np.ndarray, n_hazards: int) -> dict | None:
        self.s.write(b"RSRQ" + struct.pack("<III", 5, len(pcm), 0) + pcm.astype("<i2").tobytes())
        self._expect(b"RSDT")
        if not self._u32():
            return None
        mel_us, inv_us, det_us, onset, fired, h = (self._u32() for _ in range(6))
        assert h == n_hazards
        score = np.frombuffer(self._read(4 * h), "<f4").copy()
        nf = self._u32()
        feat = np.frombuffer(self._read(nf), np.int8).copy()
        return {"mel_us": mel_us, "invoke_us": inv_us, "detector_us": det_us, "onset": bool(onset),
                "fired": np.array([(fired >> i) & 1 for i in range(h)], bool), "score": score, "features": feat}


def main() -> None:
    from tflite_micro import runtime

    from check_detector import python_reference
    from rsed.context.alerts import episode_starts
    from rsed.context.windows import tile_starts
    from rsed.hazard_head import LinearHead
    from rsed.hazard_mix import EventAudio, band_limit, render
    from rsed.models.frontend import LogMelFrontend
    import hazard_heads_int8_experiment as E

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/ttyACM0")
    ap.add_argument("--detector", default="Strix 2")
    ap.add_argument("--stream-rows", type=int, default=20)
    ap.add_argument("--mix-rows", type=int, default=200)
    args = ap.parse_args()
    spec = json.loads(FROZEN.read_text())["models"][args.detector]
    name = {"mn02": "tyto", "mn04": "strix"}[spec["backbone"]]
    feat = json.loads((ROOT / spec["feature_model_metadata"]).read_text())
    head = LinearHead.load(FROZEN.parent / spec["head_file"])
    keys = list(spec["hazards"])
    it = runtime.Interpreter.from_bytes((ROOT / spec["feature_model"]).read_bytes(), arena_size=4 << 20)
    q_in = feat["int8"]["input"]
    names = feat["block_order"] + ["direct"]
    out_idx = [feat["int8"]["output_order"].index(n) for n in names]
    fe = LogMelFrontend().eval()
    events = EventAudio({k: str(ROOT / v) for k, v in ROOTS.items()})

    rng = np.random.default_rng(0)
    clips = []
    for part, n in (("sins_8k_test_stream_w2_h1", args.stream_rows), ("sins_8k_test_mix_w2_h1", args.mix_rows)):
        m = E.manifest(part)
        for r in sorted(rng.choice(len(m.rows), n, replace=False)):
            clips.append((part, m.rows[r], np.sort(m.start_s[m.row == r])))

    board = Detector(args.port)
    info = board.info()
    print(info.strip())
    assert f"detector {args.detector}" in info, info
    pc_raw, rows, bd, t0 = [], [], [], time.time()
    for ci, (part, row, starts_cache) in enumerate(clips):
        y, _, _ = render(row, events)
        y = band_limit(y)
        pcm = np.clip(np.round(y * 32768.0), -32768, 32767).astype(np.int16)
        starts = tile_starts(len(pcm), WIN, HOP)
        assert np.allclose(np.array(starts) / SR, starts_cache, atol=1e-4), (row.mix_id, starts[:3], starts_cache[:3])
        # PC: Python mel + TFLite Micro on the same int16 audio
        with torch.inference_mode():
            mel = fe(torch.from_numpy(np.stack([pcm[s:s + WIN] for s in starts]).astype(np.float32) / 32768.0)).numpy()
        for m_ in mel:
            it.set_input((np.clip(np.round(m_ / np.float32(q_in["scale"])) + q_in["zero_point"], -128, 127)
                          .astype(np.int8))[None, ..., None], 0)
            it.invoke()
            pc_raw.append(np.concatenate([it.get_output(k).ravel() for k in out_idx]))
            rows.append(ci)
        # board: reset, then 1 s chunks and a shorter final chunk
        board.reset()
        got = []
        for a in range(0, len(pcm), HOP):
            r = board.audio(pcm[a:a + HOP], len(keys))
            if r is not None:
                got.append(r)
        assert len(got) == len(starts), (row.mix_id, len(got), len(starts))
        bd.extend(got)
        if (ci + 1) % 20 == 0:
            print(f"  {ci + 1}/{len(clips)} clips, {len(bd)} windows, {(time.time() - t0) / 60:.1f} min", flush=True)

    pc_raw, rows = np.stack(pc_raw), np.asarray(rows)
    ref = python_reference(spec, feat, head, pc_raw, rows)
    fired_pc = np.stack([ref[k][3] for k in keys], 1)
    onset_pc = episode_starts(fired_pc.any(1), rows)
    b_feat = np.stack([r["features"] for r in bd]).astype(int)
    b_fired = np.stack([r["fired"] for r in bd])
    b_onset = np.array([r["onset"] for r in bd])
    b_score = np.stack([r["score"] for r in bd])
    feat_diff = np.abs(b_feat - pc_raw.astype(int))
    timing = {k: np.array([r[k] for r in bd]) / 1000 for k in ("mel_us", "invoke_us", "detector_us")}
    total = timing["mel_us"] + timing["invoke_us"] + timing["detector_us"]
    res = {"detector": args.detector, "clips": len(clips), "windows": len(bd),
           "audio_minutes": float(sum(len(c[2]) for c in clips)) / 60,
           "features_windows_not_bit_exact": int(np.count_nonzero(feat_diff.max(1))),
           "features_max_lsb": int(feat_diff.max()),
           "windows_with_different_decision": int(np.count_nonzero((b_fired != fired_pc).any(1))),
           "onsets_board": int(b_onset.sum()), "onsets_pc": int(onset_pc.sum()),
           "onsets_differ": int(np.count_nonzero(b_onset != onset_pc)),
           "score_max_abs_diff": float(max(np.abs(b_score[:, i] - ref[k][0]).max() for i, k in enumerate(keys))),
           "timing_ms": {k: {"median": float(np.median(v)), "max": float(v.max())} for k, v in timing.items()},
           "per_window_total_ms": {"median": float(np.median(total)), "max": float(total.max())}}
    out = ROOT / f"research/benchmark_results/esp32s3_detector/replay_{args.detector.lower().replace(' ', '_')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
