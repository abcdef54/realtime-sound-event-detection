"""Step 2 "same answers" check: stream the test set through the board and compare.

    PYTHONPATH=src:<dir containing pyserial> .venv-export/bin/python rsed_c/host/parity.py

Needs the serve firmware (idf.py -D RSED_APP=serve) with the deployed int8 models staged
(tyto, strix, in that order) and results/esp32_parity/testset.npz (make_testset.py).
For every test window the board computes the mel image in C and runs both models. Compared with:
  A  PC TFLite Micro (reference kernels) on the board's own int8 input   -> is the model bit-exact?
  B  PC TFLite Micro on the Python mel image                             -> end-to-end C vs Python
  C  FP32 PyTorch (the benchmark's model)                                -> what int8 does to the scores
Writes research/benchmark_results/esp32s3_parity/results.json.
"""
from __future__ import annotations

import argparse
import json
import struct
import time
from pathlib import Path

import numpy as np
import serial
from tflite_micro import runtime

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("tyto", "strix")


class Board:
    def __init__(self, port: str):
        self.s = serial.Serial()
        self.s.port, self.s.baudrate, self.s.timeout = port, 115200, 10
        self.s.dtr = self.s.rts = False
        self.s.open()
        time.sleep(1.0)
        self.s.reset_input_buffer()

    def _expect(self, magic: bytes) -> None:
        got = b""
        while not got.endswith(magic):
            c = self.s.read(1)
            if not c:
                raise TimeoutError(f"no {magic!r} from the board")
            got = (got + c)[-8:]

    def _read(self, n: int) -> bytes:
        b = self.s.read(n)
        if len(b) != n:
            raise TimeoutError(f"short read {len(b)}/{n}")
        return b

    def _u32(self) -> int:
        return struct.unpack("<I", self._read(4))[0]

    def info(self) -> str:
        self.s.write(b"RSRQ" + struct.pack("<III", 1, 0, 0))
        self._expect(b"RSIF")
        return self._read(self._u32()).decode()

    def run(self, pcm: np.ndarray, n_models: int) -> dict:
        self.s.write(b"RSRQ" + struct.pack("<III", 2, len(pcm), 0) + pcm.astype("<i2").tobytes())
        self._expect(b"RSRS")
        status = self._u32()
        if status:
            raise RuntimeError(f"board status {status}")
        n, mel_us, n_mel = self._u32(), self._u32(), self._u32()
        mel = np.frombuffer(self._read(4 * n_mel), "<f4").copy()
        models = []
        for _ in range(n):
            us, nb = self._u32(), self._u32()
            models.append((us, self._read(nb)))
        assert n == n_models
        return {"mel_us": mel_us, "mel": mel, "models": models}

    def mel_profile(self, n_samples: int) -> dict:
        self.s.write(b"RSRQ" + struct.pack("<III", 3, n_samples, 0))
        self._expect(b"RSMP")
        total_us = self._u32()
        stages = struct.unpack("<5Q", self._read(40))
        names = ("window_preemphasis", "fft", "split_power", "mel_filters", "log")
        return {"total_ms": total_us / 1000, **{f"{n}_ms": c / 240e3 for n, c in zip(names, stages)}}


def quantize(x: np.ndarray, scale: float, zp: int) -> np.ndarray:
    """round(x / scale) + zero_point, as TFLite's quantize kernel and the board do. (Adding the zero
    point before rounding, as rsed.export.tflite.TFLiteRunner does, moves rare values that sit
    exactly on a .5 boundary in float32.)"""
    return np.clip(np.round(x / np.float32(scale)) + zp, -128, 127).astype(np.int8)


def sig(x):
    return 1.0 / (1.0 + np.exp(-x.astype(np.float64)))


def hazard_scores(meta: dict, direct: np.ndarray, sup: np.ndarray) -> dict[str, np.ndarray]:
    out = {"direct": direct, "supervised": sup}
    return {k: sig(out[h["output"]][:, h["columns"]]).max(1) for k, h in meta["hazards"].items()}


def diagnose(board: Board, audio, py_mel, metas, tflm, windows) -> None:
    """Board vs PC TFLite Micro on the board's own input, for selected windows only."""
    board.info()
    for i in windows:
        r = board.run(audio[i], len(NAMES))
        mel = r["mel"].reshape(py_mel.shape[1:])
        for j, n in enumerate(NAMES):
            q = metas[n]["int8"]["input"]
            it = tflm[n]
            it.set_input(quantize(mel, q["scale"], q["zero_point"])[None, ..., None], 0)
            it.invoke()
            pc = np.concatenate([it.get_output(k).ravel() for k in range(2)]).astype(int)
            b = np.frombuffer(r["models"][j][1], np.int8).astype(int)
            print(f"window {i} {n}: max {np.abs(b - pc).max()} LSB, {np.count_nonzero(b - pc)} outputs differ")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/ttyACM0")
    ap.add_argument("--testset", type=Path, default=ROOT / "results/esp32_parity/testset.npz")
    ap.add_argument("--out", type=Path, default=ROOT / "research/benchmark_results/esp32s3_parity/results.json")
    ap.add_argument("--windows", type=int, nargs="*", help="only these test-set windows (diagnostics; prints, writes nothing)")
    args = ap.parse_args()

    z = np.load(args.testset)
    audio, py_mel = z["audio"], z["mel"]
    tmeta = json.loads(str(z["meta_json"]))
    metas = {n: json.loads((ROOT / f"rsed_c/deployed/{n}.json").read_text()) for n in NAMES}
    tflm = {n: runtime.Interpreter.from_bytes((ROOT / f"exports/deployed/{n}_w2s_int8.tflite").read_bytes(),
                                              arena_size=4 * 1024 * 1024) for n in NAMES}

    board = Board(args.port)
    if args.windows:
        return diagnose(board, audio, py_mel, metas, tflm, args.windows)
    info = board.info()
    print(info.strip())
    lines = [l.split() for l in info.splitlines()]
    models = [l for l in lines if l[0] == "model"]
    assert [m[2] for m in models] == [f"{n}_w2s_int8" for n in NAMES], models
    outs = {int(m[1]): [l for l in lines if l[0] == "out" and l[1] == m[1]] for m in models}

    N = len(audio)
    board_mel = np.zeros_like(py_mel)
    raw = {n: {"board": [], "tflm_board_in": [], "tflm_py_in": []} for n in NAMES}
    mel_us, inv_us = [], {n: [] for n in NAMES}
    t0 = time.time()
    for i in range(N):
        r = board.run(audio[i], len(NAMES))
        board_mel[i] = r["mel"].reshape(py_mel.shape[1:])
        mel_us.append(r["mel_us"])
        for j, n in enumerate(NAMES):
            us, data = r["models"][j]
            inv_us[n].append(us)
            raw[n]["board"].append(np.frombuffer(data, np.int8).copy())
            q = metas[n]["int8"]["input"]
            for key, mel in (("tflm_board_in", board_mel[i]), ("tflm_py_in", py_mel[i])):
                it = tflm[n]
                it.set_input(quantize(mel, q["scale"], q["zero_point"])[None, ..., None], 0)
                it.invoke()
                raw[n][key].append(np.concatenate([it.get_output(k).ravel() for k in range(len(outs[j]))]))
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{N} windows, {(time.time() - t0) / (i + 1):.2f} s per window", flush=True)

    res_prof = board.mel_profile(audio.shape[1])
    np.savez(ROOT / "results/esp32_parity/raw.npz", board_mel=board_mel,
             **{f"{n}_{k}": np.stack(v) for n in NAMES for k, v in raw[n].items()})
    res = {"mel_profile_on_board": res_prof, "n_windows": N, "n_hazard_windows": sum(1 for m in tmeta if m["hazard"]),
           "n_background_windows": sum(1 for m in tmeta if not m["hazard"]),
           "mel_ms_median": float(np.median(mel_us) / 1000), "mel_ms_max": float(np.max(mel_us) / 1000),
           "mel_board_vs_python_max_abs": float(np.abs(board_mel - py_mel).max()),
           "mel_board_vs_python_mean_abs": float(np.abs(board_mel - py_mel).mean()), "models": {}}
    hazard = np.array([m["hazard"] for m in tmeta])
    ebr = np.array([m["ebr"] if m["ebr"] is not None else np.nan for m in tmeta], float)
    for j, n in enumerate(NAMES):
        meta = metas[n]
        q = meta["int8"]["input"]
        res["models"][n] = m = {"invoke_ms_median": float(np.median(inv_us[n]) / 1000)}
        d_in = quantize(board_mel, q["scale"], q["zero_point"]).astype(int) - quantize(py_mel, q["scale"], q["zero_point"]).astype(int)
        m["input_values_differing"] = int(np.count_nonzero(d_in))
        m["input_values_total"] = int(d_in.size)
        b, a, p = (np.stack(raw[n][k]).astype(int) for k in ("board", "tflm_board_in", "tflm_py_in"))
        m["A_board_vs_pc_same_input_max_lsb"] = int(np.abs(b - a).max())
        m["A_windows_not_bit_exact"] = int(np.count_nonzero(np.abs(b - a).max(1)))
        m["B_board_vs_pc_python_mel_max_lsb"] = int(np.abs(b - p).max())
        m["B_windows_not_bit_exact"] = int(np.count_nonzero(np.abs(b - p).max(1)))
        # dequantise the board outputs and compare hazard scores with FP32
        order = meta["int8"]["output_order"]
        sizes = [int(np.prod(meta["int8"]["outputs"][o]["shape"])) for o in order]
        deq, off = {}, 0
        for o, s in zip(order, sizes):
            oq = meta["int8"]["outputs"][o]
            deq[o] = (b[:, off:off + s] - oq["zero_point"]) * oq["scale"]
            off += s
        s8 = hazard_scores(meta, deq["direct"], deq["supervised"])
        deq_pc, off = {}, 0
        for o, s in zip(order, sizes):
            oq = meta["int8"]["outputs"][o]
            deq_pc[o] = (p[:, off:off + s] - oq["zero_point"]) * oq["scale"]
            off += s
        s8_pc = hazard_scores(meta, deq_pc["direct"], deq_pc["supervised"])
        m["B_hazard_score_max_abs_diff"] = float(max(np.abs(s8[k] - s8_pc[k]).max() for k in s8))
        m["B_hazard_score_mean_abs_diff"] = float(np.mean([np.abs(s8[k] - s8_pc[k]).mean() for k in s8]))
        s32 = hazard_scores(meta, z[f"{n}_direct"], z[f"{n}_supervised"])
        deployed_thr = {k: v[0] for k, v in meta["thresholds_from_config"].items()
                        if meta["head"] == "folded" or k not in meta["supervised_hazards"]}
        per = {}
        for k in meta["hazards"]:
            own = hazard == k
            loud = own & (ebr >= 20)
            row = {"score_mean_abs_diff": float(np.abs(s8[k] - s32[k]).mean()),
                   "score_max_abs_diff": float(np.abs(s8[k] - s32[k]).max()),
                   "score_mean_abs_diff_own_windows": float(np.abs(s8[k] - s32[k])[own].mean()) if own.any() else None}
            if k in deployed_thr:
                t = deployed_thr[k]
                row |= {"threshold": t,
                        "decisions_agree": float(((s8[k] >= t) == (s32[k] >= t)).mean()),
                        "own_loud_windows": int(loud.sum()),
                        "own_loud_hits_fp32": int((s32[k][loud] >= t).sum()), "own_loud_hits_int8": int((s8[k][loud] >= t).sum()),
                        "own_all_hits_fp32": int((s32[k][own] >= t).sum()), "own_all_hits_int8": int((s8[k][own] >= t).sum()),
                        "own_windows": int(own.sum()),
                        "background_over_fp32": int((s32[k][hazard == ""] >= t).sum()),
                        "background_over_int8": int((s8[k][hazard == ""] >= t).sum())}
            per[k] = row
        m["hazards"] = per
        print(f"{n}: invoke {m['invoke_ms_median']:.1f} ms | A max {m['A_board_vs_pc_same_input_max_lsb']} LSB "
              f"({m['A_windows_not_bit_exact']} windows) | B max {m['B_board_vs_pc_python_mel_max_lsb']} LSB "
              f"({m['B_windows_not_bit_exact']} windows) | input values differing {m['input_values_differing']}")
    print("mel stages on board:", {k: round(v, 1) for k, v in res_prof.items()})
    print(f"mel on board: median {res['mel_ms_median']:.1f} ms; board vs Python max {res['mel_board_vs_python_max_abs']:.2e}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=2) + "\n")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
