"""Replay the pretrained glass models on the project's PCM and window tables."""

from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import subprocess

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.fft import rfft
import soxr

from rsed.build import data
from rsed.build.splits import HOSPITAL_SCENES, held_row, is_calibration_user, user_of
from rsed.hazards.mixtures import EVENT_ROOTS, SR, EventAudio, band_limit, render
from rsed.recordings import RecordingStore, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PARTS = (*data.SINS_PARTS.values(), data.TRAIN_STREAM, data.VAL_STREAM, data.TRAIN_MIX)


def use_row(part, row):
    if part == data.TRAIN_STREAM:
        return row.scene in HOSPITAL_SCENES and is_calibration_user(user_of(row))
    if part == data.VAL_STREAM:
        return row.scene in HOSPITAL_SCENES
    if part == data.TRAIN_MIX:
        return bool(row.hazard) and held_row(row)
    return True


def resample(pcm, rate):
    return soxr.resample(pcm, SR, rate, quality="HQ")


def max_in_windows(values, native_starts, native_length, starts):
    # Each decision uses native windows contained in the current 2 s project window.
    first = np.searchsorted(native_starts, starts - 1e-8)
    last = np.searchsorted(native_starts + native_length, starts + 2.0 + 1e-8, side="right")
    assert np.all(last > first)
    return np.array([np.max(values[a:b]) for a, b in zip(first, last, strict=True)], np.float32)


class LiteModel:
    def __init__(self, path, output, batched=False, before_softmax=False):
        from ai_edge_litert.interpreter import Interpreter, OpResolverType

        self.model = Interpreter(model_path=str(path), num_threads=1,
                                 experimental_preserve_all_tensors=before_softmax, experimental_op_resolver_type=(
            OpResolverType.AUTO if batched else OpResolverType.BUILTIN_WITHOUT_DEFAULT_DELEGATES))
        self.model.allocate_tensors()
        self.input = self.model.get_input_details()[0]
        self.output = self.model.get_output_details()[0]
        self.column = output
        self.batched = batched
        self.before_softmax = before_softmax
        if before_softmax:
            op = self.model._get_ops_details()[-1]
            assert op["op_name"] == "SOFTMAX"
            self.output = next(t for t in self.model.get_tensor_details() if t["index"] == op["inputs"][0])

    def __call__(self, patches):
        if self.batched:
            # Keep one batch shape for all clips and avoid reallocating the delegate for short clips.
            size = 64
            shape = (size, *patches.shape[1:])
            if tuple(self.model.get_input_details()[0]["shape"]) != shape:
                self.model.resize_tensor_input(self.input["index"], shape)
                self.model.allocate_tensors()
            buffer = np.zeros(shape, np.float32)
            values = []
            for i in range(0, len(patches), size):
                x = patches[i:i + size]
                buffer[:len(x)] = x
                self.model.set_tensor(self.input["index"], buffer)
                self.model.invoke()
                values.extend(self.model.get_tensor(self.output["index"])[:len(x), self.column])
            return np.asarray(values, np.float32)
        scale, zero = self.output["quantization"]
        values = []
        for x in patches:
            self.model.set_tensor(self.input["index"], x[None])
            self.model.invoke()
            output = self.model.get_tensor(self.output["index"])[0]
            if self.before_softmax:
                logits = (output.astype(np.float64) - zero) * scale
                exponentials = np.exp(logits - logits.max())
                values.append(exponentials[self.column] / exponentials.sum())
            else:
                values.append((int(output[self.column]) - zero) * scale)
        return np.asarray(values, np.float32)


class Nxp:
    def __init__(self, path, before_softmax=False):
        self.model = LiteModel(path, output=0, before_softmax=before_softmax)

    def __call__(self, pcm, starts):
        x = resample(pcm, 16000)
        frames = sliding_window_view(x, 512)[::320]
        values = abs(rfft(frames, axis=1))[:, :256]
        values[:, 0] = 0
        peaks = values.reshape(len(values), 64, 4).max(axis=-1)
        maximum = peaks.max(axis=1, keepdims=True)
        scaled = np.divide(peaks * 256, maximum, out=np.zeros_like(peaks), where=maximum > 0)
        q = (np.minimum(scaled, 255) - 128).astype(np.int8)
        patches = sliding_window_view(q, 49, axis=0)[::25].transpose(0, 2, 1)[..., None]
        scores = self.model(patches)
        return max_in_windows(scores, np.arange(len(scores)) * 0.5, 1.0, starts)


def mel_filters(bands):
    mel = lambda hz: 2595 * np.log10(1 + hz / 700)
    edges = 700 * (10 ** (np.linspace(mel(600), mel(24000), bands + 2) / 2595) - 1)
    f = np.fft.rfftfreq(512, 1 / 48000)
    lo = (f[:, None] - edges[:-2]) / (edges[1:-1] - edges[:-2])
    hi = (edges[2:] - f[:, None]) / (edges[2:] - edges[1:-1])
    return np.maximum(0, np.minimum(lo, hi)).astype(np.float32)


class Infineon:
    def __init__(self, path, bands=20):
        self.model = LiteModel(path, output=1, batched=True)
        self.hann = np.hanning(512).astype(np.float32)
        self.mel = np.ascontiguousarray(mel_filters(bands)[:, :20])

    def __call__(self, pcm, starts):
        x = resample(pcm, 48000)
        frames = sliding_window_view(x, 512)[::160]
        mel = abs(rfft(frames * self.hann, axis=1)) @ self.mel
        logmel = np.log(np.maximum(mel, 0.000316227766016))
        patches = sliding_window_view(logmel, 60, axis=0)[::30].transpose(0, 2, 1)
        scores = self.model(patches)
        return max_in_windows(scores, np.arange(len(scores)) / 10, (59 * 160 + 512) / 48000, starts)


class EdgeImpulse:
    def __init__(self, path):
        self.proc = subprocess.Popen(["node", str(HERE / "edge_impulse.cjs"), str(path)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.meta = json.loads(self.proc.stdout.readline())

    def __call__(self, pcm, starts):
        rate = round(self.meta["frequency"])
        size = self.meta["inputSize"]
        x = resample(pcm, rate) * 32768
        stride = rate // 2
        windows = np.ascontiguousarray(sliding_window_view(x, size)[::stride], dtype="<f4")
        self.proc.stdin.write(windows.tobytes())
        self.proc.stdin.flush()
        out = self.proc.stdout.read(4 * len(windows))
        assert len(out) == 4 * len(windows)
        scores = np.frombuffer(out, "<f4")
        return max_in_windows(scores, np.arange(len(scores)) * stride / rate, size / rate, starts)


MODELS = {"nxp": Nxp, "edge_impulse": EdgeImpulse, "infineon": Infineon,
          "infineon_crop20": lambda path: Infineon(path, bands=30),
          "nxp_before_softmax": lambda path: Nxp(path, before_softmax=True)}


def init(name, model_path):
    global classifier, events
    classifier = MODELS[name](model_path)
    events = EventAudio(EVENT_ROOTS)


def score_row(job):
    row, starts, eight_k = job
    if isinstance(row, Path):
        pcm = np.load(row).astype(np.float32) / 32768
    else:
        pcm, _, _ = render(row, events)
        if eight_k:
            pcm = band_limit(pcm)
    # Some real recordings include a padded last window.
    end = round((starts[-1] + 2) * SR)
    if len(pcm) < end:
        pcm = np.pad(pcm, (0, end - len(pcm)))
    return classifier(pcm, starts)


def jobs_of(part):
    m = data.manifest(part)
    bounds = np.searchsorted(m.row, np.arange(len(m.rows) + 1))
    eight_k = m.meta.get("bandwidth") == "8k"
    jobs = [(r, m.start_s[a:b].astype(np.float64), eight_k)
            for r, a, b in zip(m.rows, bounds[:-1], bounds[1:], strict=True) if b > a and use_row(part, r)]
    return jobs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", choices=MODELS)
    parser.add_argument("model_file", type=Path)
    parser.add_argument("--out", type=Path, default=Path("results/pretrained_glass"))
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--parts", nargs="+", choices=[*PARTS, "real"], default=[*PARTS, "real"])
    args = parser.parse_args()
    store = replace(RecordingStore.named(), labels=ROOT / "research/real_life_labels")
    slugs = [s for s in store.slugs() if (store.labels / f"{s}.json").is_file()]
    out = args.out / args.model
    out.mkdir(parents=True, exist_ok=True)
    model_file = args.model_file.resolve()
    artifact = model_file.with_suffix(".wasm") if args.model == "edge_impulse" else model_file
    model_sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
    source_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with mp.get_context("fork").Pool(args.workers, initializer=init, initargs=(args.model, model_file)) as pool:
        for part in args.parts:
            dest = out / f"{part}.npz"
            if dest.exists():
                with np.load(dest) as prev:
                    if (str(prev["sha256"]), str(prev["source_sha256"])) == (model_sha, source_sha):
                        print(f"{part}: cached", flush=True)
                        continue
            jobs = ([(store.path(s) / "pcm.npy", np.asarray(store.window_starts(s, 2, 1)), False)
                     for s in slugs] if part == "real" else jobs_of(part))
            print(f"{part}: {len(jobs)} recordings", flush=True)
            results = []
            for i, score in enumerate(pool.imap(score_row, jobs, chunksize=12), start=1):
                results.append(score)
                if i % 2500 == 0:
                    print(f"{part}: {i}/{len(jobs)}", flush=True)
            tmp = dest.with_suffix(".tmp.npz")
            np.savez(tmp, scores=np.concatenate(results), lengths=np.array([len(r) for r in results]),
                     sha256=model_sha, source_sha256=source_sha, slugs=slugs if part == "real" else [])
            tmp.replace(dest)
            print(f"{part}: done", flush=True)
    write_json(out / "model.json", {"sha256": model_sha, "bytes": artifact.stat().st_size})


if __name__ == "__main__":
    main()
