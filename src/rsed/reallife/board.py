"""A prepared recording streamed through the detector firmware on the board, as the board would hear it.

The int16 audio the PC model heard (pcm.npy) goes to the board in 1 s chunks, one stream per recording. The board's
decisions at every site are written as model_<bundle>_board.json (a source of the review app and of the evaluation),
with a comparison against the PC at each stage:
  features   the board's int8 feature-model outputs vs the PC's (the board computes its spectrum with other code, which
             can move an int8 model input by one step)
  detector   the board's decisions vs rsed.detector on the board's own features (the C detector on the board)
  decisions  the board's decisions vs the PC run of the recording
"""
from __future__ import annotations

from contextlib import closing
from time import perf_counter

import numpy as np

from ..audio import tile_starts
from ..adapters import BuiltinDetector
from ..detector import Decisions, Detector
from ..runtime.board import DetectBoard
from ..recordings.results import version_native
from ..recordings import SR, RecordingStore, model_document, write_json
from .run import features as pc_features


class WrongFirmware(RuntimeError):
    """The board runs another detector, or another revision of this one."""


def board_model(model: str) -> str:
    return f"{model}_board"


def check_board(board: DetectBoard, det: Detector) -> dict:
    """The board runs this detector with its own feature model (else a comparison would mean nothing)."""
    info = board.info()
    from ..detector.spec import SPEC_FILE, sha256
    want = {"bundle_sha256": sha256(det.bundle / SPEC_FILE), "feature_model_sha256": det.spec.files_sha256[det.spec.feature_model]}
    bad = {k: (info.get(k), v) for k, v in want.items() if info.get(k) != v}
    if bad or info.get("model_ok") != "1" or info.get("model_sha256") != want["feature_model_sha256"]:
        raise WrongFirmware(f"the board does not run {det.spec.name} with its feature model: {bad or info}")
    if info["hazards"] != det.keys or info["sites"] != list(det.spec.sites):
        raise WrongFirmware(f"hazards / sites differ: {info['hazards']} {info['sites']}")
    return info


class LiveBoard:
    """Send a microphone in the same whole hops as a file replay, so that both give the same decisions.

    The firmware decides after every request. A shorter chunk ends its clip."""

    def __init__(self, det: Detector, board: DetectBoard):
        self.det, self.board = det, board
        self.info = check_board(board, det)
        self.hop = int(det.spec.hop_seconds * SR)
        self.reset()

    def reset(self) -> None:
        self.board.reset()
        self.buffer = np.empty(0, np.int16)
        self.samples = self.dropped = 0
        self.windows = []
        self.busy_s = 0.0

    def forget(self, keep: int) -> None:
        """Bound the memory of a session without an end. `dropped` windows came before the first one in `windows`."""
        extra = max(0, len(self.windows) - keep)
        del self.windows[:extra]
        self.dropped += extra

    def _send(self, pcm):
        start = perf_counter()
        window = self.board.audio(pcm)
        self.busy_s += perf_counter() - start
        if window is not None:
            self.windows.append(window)
        return [] if window is None else [window]

    def push(self, pcm) -> list:
        self.samples += len(pcm)
        self.buffer = np.concatenate((self.buffer, pcm))
        new = []
        while len(self.buffer) >= self.hop:
            new += self._send(self.buffer[:self.hop])
            self.buffer = self.buffer[self.hop:]
        return new

    def finish(self) -> None:
        """Send the tail like a file replay, which pads a clip shorter than one window."""
        missing = int(self.det.spec.window_seconds * SR) - self.samples
        self.buffer = np.pad(self.buffer, (0, max(0, missing)))
        for start in range(0, len(self.buffer), self.hop):
            self._send(self.buffer[start:start + self.hop])

    def save(self, store: RecordingStore, slug: str, model: str) -> dict:
        doc, feats, by_site = board_document(self.windows, self.samples, self.det, slug, self.info, self.busy_s * 1000)
        return save_board(store, slug, self.det, model, doc, feats, by_site)


def stream_document(pcm, det, board, slug, info, progress=None):
    """Run verified firmware without creating a recording or a PC feature cache."""
    samples = len(pcm)
    if not samples:
        raise ValueError(f"{slug}: empty audio file")
    # Only file replay knows this is the end of the audio. Complete the first
    # window like the PC frontend, leaving later partial hops to the firmware.
    win = int(det.spec.window_seconds * SR)
    if len(pcm) < win:
        pcm = np.pad(pcm, (0, win - len(pcm)))
    start = perf_counter()
    got = board.stream(pcm, int(det.spec.hop_seconds * SR), progress=progress)
    return board_document(got, samples, det, slug, info, (perf_counter() - start) * 1000)


def board_document(got, samples, det, slug, info, replay_ms):
    """The result document of every window that the board decided for one recording."""
    duration = samples / SR
    win, hop = int(det.spec.window_seconds * SR), int(det.spec.hop_seconds * SR)
    starts = [i / SR for i in tile_starts(samples, win, hop)]
    if len(got) != len(starts):
        raise RuntimeError(f"{slug}: {len(got)} board windows, {len(starts)} expected")
    sites = list(det.spec.sites)
    feats = np.stack([w.features for w in got])
    by_site = {s: Decisions(det.keys, np.stack([w.score[i] for w in got]), np.stack([w.primary[i] for w in got]),
                            np.stack([w.fired[i] for w in got]), np.array([w.onset[i] for w in got]))
               for i, s in enumerate(sites)}
    doc = model_document(det, starts, by_site, "board")
    t = {k: np.array([getattr(w, k) for w in got]) / 1000 for k in ("mel_us", "invoke_us", "detector_us")}
    doc["board"] = {"ms_median": {k[:-3]: float(np.median(v)) for k, v in t.items()},
                    "ms_max": {k[:-3]: float(v.max()) for k, v in t.items()}}
    info = info or {}
    with closing(BuiltinDetector(det)) as adapter:
        version_native(doc, adapter.info, slug, duration, runtime="RSED engine" if "audio_piece" in info else "TFLite Micro",
                       hardware="ESP32" if info.get("chip") == "esp32" else "ESP32-S3")
    total = sum(t.values())
    doc["performance"].update(usb_replay_ms=replay_ms, elapsed_ms=replay_ms,
                              max_step_ms=float(total.max()), hop_ms=1000 * hop / SR,
                              real_time_factor=replay_ms / (1000 * duration))
    for key, field in (("arena", "tensor_arena_bytes"), ("internal_free", "internal_free_bytes"),
                       ("psram_free", "psram_free_bytes")):
        if str(info.get(key, "")).isdecimal():
            doc["performance"][field] = int(info[key])
    return doc, feats, by_site


def run_board(store: RecordingStore, slug: str, det: Detector, model: str, board: DetectBoard, *, progress=None, info=None) -> dict:
    return save_board(store, slug, det, model, *stream_document(store.pcm(slug), det, board, slug, info, progress))


def save_board(store, slug, det, model, doc, feats, by_site) -> dict:
    """Compare the board with the cached PC features of the recording, then write its result."""
    n_main = det.layout.n_main
    sites = list(det.spec.sites)
    # comparisons
    pc_main, pc_extra = pc_features(store, slug, det, model, extract=False)
    with closing(BuiltinDetector(det)) as adapter:
        board_outputs = adapter.decisions(feats[:, :n_main], feats[:, n_main:])
        pc_outputs = adapter.decisions(pc_main, pc_extra)
    pc_raw = np.hstack([pc_main, pc_extra])
    cmp = {"windows": len(feats), "features_windows_differ": int((feats != pc_raw).any(1).sum()),
           "features_values_differ": int((feats != pc_raw).sum()), "features_max_step": int(np.abs(feats.astype(int) - pc_raw).max())}
    for s in sites:
        on_board_feats, on_pc = board_outputs[s], pc_outputs[s]
        b = by_site[s]
        cmp[s] = {"detector_fired_differ": int((b.fired != on_board_feats.fired).sum()),
                  "detector_onsets_differ": int((b.onset != on_board_feats.onset).sum()),
                  "vs_pc_fired_differ": int((b.fired != on_pc.fired).sum()),
                  "vs_pc_onsets_differ": int((b.onset != on_pc.onset).sum()),
                  "vs_pc_max_score_diff": float(np.abs(b.scores - on_pc.scores).max())}
    doc["board"]["comparison"] = cmp
    write_json(store.model_file(slug, board_model(model)), doc, indent=None)
    return doc


def replay_summary(docs: dict[str, dict], det: Detector, info: dict) -> dict:
    """Totals over the recordings of a replay (run_board documents): windows, feature and decision differences,
    timing, and the board's INFO (without its hazard and site lists)."""
    cmp = [d["board"]["comparison"] for d in docs.values()]
    total = {"recordings": len(docs), "windows": sum(c["windows"] for c in cmp),
             "features_windows_differ": sum(c["features_windows_differ"] for c in cmp),
             "features_values_differ": sum(c["features_values_differ"] for c in cmp),
             "features_max_step": max(c["features_max_step"] for c in cmp)}
    for s in det.spec.sites:
        total[s] = {k: sum(c[s][k] for c in cmp) for k in cmp[0][s] if k != "vs_pc_max_score_diff"}
        total[s]["vs_pc_max_score_diff"] = max(c[s]["vs_pc_max_score_diff"] for c in cmp)
    stages = ("mel", "invoke", "detector")
    total["ms_median"] = {k: float(np.median([d["board"]["ms_median"][k] for d in docs.values()])) for k in stages}
    total["ms_max"] = {k: max(d["board"]["ms_max"][k] for d in docs.values()) for k in stages}
    total["board"] = {k: v for k, v in info.items() if k not in ("hazards", "sites")}
    return total
