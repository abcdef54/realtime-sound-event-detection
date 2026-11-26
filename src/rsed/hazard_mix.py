"""Hazard events mixed into background audio, rendered on the fly, with the tagger logits cached.

Three stages:
  1. manifest  (`build_mixtures`, `build_streams`): plain rows, no audio. Every random choice of a row
     comes from a hash of (condition, split, hazard, clip, repeat), so enabling or disabling a hazard
     never changes the other rows.
  2. rendering (`render_mixture`, `render_stream`): done in DataLoader workers; the FSD50K split ZIPs
     are opened lazily per worker process.
  3. logits    (`extract`): every window's 527 AudioSet logits (float16), cached as .npz keyed by the
     manifest, tagger and window/hop, so optional classes and context can be re-scored without rerunning.

Conditions (background source x bandwidth). `8k` = the whole mixture goes 32 kHz -> 16 kHz -> 32 kHz,
i.e. what a 16 kHz microphone delivers; SINS is 16 kHz audio and therefore only exists as `sins_8k`.
Rows depend on the background source only: asc_full and asc_8k are the SAME mixtures (rendered once, the
8k version band-limited from it), so the bandwidth effect is measured on paired examples.
    asc_full   TUT ASC 2016 (tune: dev, test: eval), full band
    asc_8k     the same, band-limited
    sins_8k    SINS Node 1 (tune / test days of datasets.sins.SPLIT_DAYS), band-limited
Mixtures: `MIX_SECONDS` of background + (for event rows) one event, trimmed of leading/trailing silence
and cropped to its highest-energy `MAX_EVENT_SECONDS`, placed at a random onset and scaled to an
event-to-background ratio (EBR, dB: event RMS over background RMS on the event span). Background-only rows
(as many as event rows) give clip-level accuracy / precision / F1. Streams = whole background files
(ASC clips, SINS minutes) for false alarms per hour; thresholds are chosen on tune streams only.
"""
from __future__ import annotations

import hashlib
import io
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
import torch
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm

from .audio import load_audio
from .context.windows import tile_starts
from .hazard_data import HazardEvent

SR = 32000
MIX_SECONDS = 10.0
MAX_EVENT_SECONDS = 4.0
EBRS = (-6.0, 0.0, 6.0)
CONDITIONS = {"asc_full": ("asc", "full"), "asc_8k": ("asc", "8k"), "sins_8k": ("sins", "8k")}
TRIM_DB = 35.0  # frames more than this below the loudest frame count as silence when trimming


# ---------------------------------------------------------------------------- manifest rows
@dataclass(frozen=True)
class Background:
    key: str
    path: str
    scene: str
    seconds: float
    errors: tuple[tuple[float, float], ...] = ()


@dataclass(frozen=True)
class MixRow:
    mix_id: str
    split: str
    condition: str
    bandwidth: str
    bg_key: str
    bg_path: str
    bg_offset: float
    scene: str
    hazard: str = ""  # "" = background only
    event_source: str = ""
    event_clip: str = ""
    event_ref: str = ""
    event_start: float | None = None
    event_end: float | None = None
    onset_u: float = 0.0  # onset = 0.5 s + onset_u * (free room), resolved at rendering
    ebr: float | None = None


def _rng(*parts) -> np.random.Generator:
    return np.random.default_rng(int(hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16], 16))


def asc_backgrounds(root: str | Path, split: str) -> list[Background]:
    from .datasets.tut_asc2016 import CLIP_SECONDS, TUTASC2016Dataset
    clips = TUTASC2016Dataset(root).load("dev" if split == "tune" else "eval")
    return [Background(c.key, str(c.path), c.scene, CLIP_SECONDS, tuple(c.errors)) for c in clips]


def sins_backgrounds(root: str | Path, split: str, stride: int) -> list[Background]:
    from .datasets.sins import FILE_SECONDS, list_files
    return [Background(f.key, str(f.path), "home", FILE_SECONDS) for f in list_files(root, split, stride)]


def _offset(bg: Background, rng: np.random.Generator) -> float:
    room = max(bg.seconds - MIX_SECONDS, 0.0)
    for _ in range(20):  # avoid annotated recording errors when possible
        off = float(rng.uniform(0, room))
        if not any(a < off + MIX_SECONDS and b > off for a, b in bg.errors):
            return off
    return off


def build_mixtures(events: list[HazardEvent], backgrounds: list[Background], split: str, source: str,
                   ebrs=EBRS, repeats_tune: int = 1) -> list[MixRow]:
    """Test: every event at every EBR. Tune: every event `repeats_tune` times at an EBR drawn from `ebrs`.
    Plus the same number of background-only rows."""
    condition, bandwidth = source, ""  # rows are shared by every bandwidth of a source
    rows = []
    for e in (e for e in events if e.split == split):
        reps = [(k, ebr) for k, ebr in enumerate(ebrs)] if split == "test" else [
            (k, float(_rng(condition, split, e.hazard, e.source, e.clip_id, k, "ebr").choice(ebrs)))
            for k in range(repeats_tune)]
        for k, ebr in reps:
            rng = _rng(condition, split, e.hazard, e.source, e.clip_id, k)
            bg = backgrounds[int(rng.integers(len(backgrounds)))]
            rows.append(MixRow(f"{condition}/{split}/{e.hazard}/{e.source}/{e.clip_id}/{k}", split, condition, bandwidth,
                               bg.key, bg.path, _offset(bg, rng), bg.scene, e.hazard, e.source, e.clip_id, e.ref,
                               e.start, e.end, float(rng.random()), ebr))
    for k in range(len(rows)):
        rng = _rng(condition, split, "background-only", k)
        bg = backgrounds[int(rng.integers(len(backgrounds)))]
        rows.append(MixRow(f"{condition}/{split}/bg/{k}", split, condition, bandwidth, bg.key, bg.path,
                           _offset(bg, rng), bg.scene))
    return rows


def build_streams(backgrounds: list[Background], split: str, source: str) -> list[MixRow]:
    """Whole background files (bg_offset = -1: the full file is scored) for false alarms per hour."""
    condition, bandwidth = source, ""
    return [MixRow(f"{condition}/{split}/stream/{bg.key}", split, condition, bandwidth, bg.key, bg.path, -1.0,
                   bg.scene) for bg in backgrounds]


# ---------------------------------------------------------------------------- audio
class EventAudio:
    """Loads event clips at SR; FSD50K members come from the split ZIPs, opened lazily (per process)."""

    def __init__(self, roots: dict[str, str]):
        self.roots = {k: Path(v) for k, v in roots.items()}
        self._zips: dict[str, object] = {}

    def _zip(self, split: str):
        if split not in self._zips:
            import sys
            sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "anomaly_datasets"))
            from split_zip import SplitZip, VolumeReader
            stem = self.roots["fsd50k"] / "downloads" / f"FSD50K.{split}_audio"
            n = len(list(stem.parent.glob(f"{stem.name}.z[0-9][0-9]")))
            vols = [Path(f"{stem}.z{i:02d}") for i in range(1, n + 1)] + [Path(f"{stem}.zip")]
            self._zips[split] = SplitZip(VolumeReader(vols))
        return self._zips[split]

    def load(self, source: str, ref: str) -> np.ndarray:
        if source == "fsd50k":
            split = "dev" if ref.startswith("FSD50K.dev_audio/") else "eval"
            data, sr = sf.read(io.BytesIO(self._zip(split).read(ref)), dtype="float32", always_2d=True)
            y = data.mean(axis=1)
            return soxr.resample(y, sr, SR, quality="HQ").astype(np.float32) if sr != SR else y
        return load_audio(self.roots[source] / ref, SR)


def prepare_event(y: np.ndarray, start: float | None = None, end: float | None = None,
                  max_seconds: float = MAX_EVENT_SECONDS) -> np.ndarray:
    """Cut the reviewed segment, trim leading/trailing silence, crop to the loudest `max_seconds`."""
    if start is not None or end is not None:
        y = y[int((start or 0) * SR): None if end is None else int(end * SR)]
    frame, hop = int(0.02 * SR), int(0.01 * SR)
    if len(y) > frame:
        n = 1 + (len(y) - frame) // hop
        e = np.array([np.mean(y[i * hop:i * hop + frame] ** 2) for i in range(n)]) + 1e-12
        db = 10 * np.log10(e / e.max())
        act = np.flatnonzero(db > -TRIM_DB)
        y = y[max(act[0] * hop - hop, 0): min(act[-1] * hop + frame + hop, len(y))]
    m = int(max_seconds * SR)
    if len(y) > m:
        c = np.concatenate([[0.0], np.cumsum(y.astype(np.float64) ** 2)])
        s = int(np.argmax(c[m:] - c[:-m]))
        y = y[s:s + m]
    return np.ascontiguousarray(y, dtype=np.float32)


def band_limit(y: np.ndarray) -> np.ndarray:
    """What a 16 kHz microphone delivers, back at SR."""
    return soxr.resample(soxr.resample(y, SR, 16000, quality="HQ"), 16000, SR, quality="HQ")[:len(y)].astype(np.float32)


def _rms(x: np.ndarray) -> float:
    return float(np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-9)


def load_segment(path: str, offset: float, seconds: float) -> np.ndarray:
    """Decode and resample only [offset, offset + seconds] of a file (mono, SR)."""
    sr = sf.info(path).samplerate
    data, sr = sf.read(path, start=int(offset * sr), frames=int(round(seconds * sr)), dtype="float32", always_2d=True)
    y = data.mean(axis=1)
    return (soxr.resample(y, sr, SR, quality="HQ") if sr != SR else y).astype(np.float32)


def render(row: MixRow, events: EventAudio) -> tuple[np.ndarray, float, float]:
    """Full-band rendering -> (waveform at SR, event onset s, event offset s); onset/offset are NaN without
    an event. Band limiting is applied afterwards (`band_limit`), so every bandwidth shares this rendering."""
    onset = offset = float("nan")
    if row.bg_offset < 0:  # stream: the whole file
        bg = load_audio(row.bg_path, SR)
    else:
        n = int(MIX_SECONDS * SR)
        bg = load_segment(row.bg_path, row.bg_offset, MIX_SECONDS)[:n]
        bg = np.pad(bg, (0, n - len(bg))) if len(bg) < n else bg
        if row.hazard:
            ev = prepare_event(events.load(row.event_source, row.event_ref), row.event_start, row.event_end)
            ev = ev[:n - SR]
            room = n - len(ev) - SR  # 0.5 s margin each side
            o = int(0.5 * SR + row.onset_u * max(room, 0))
            span = bg[o:o + len(ev)]
            gain = 10 ** (row.ebr / 20) * _rms(span) / _rms(ev)
            bg = bg.copy()
            bg[o:o + len(ev)] += gain * ev
            onset, offset = o / SR, (o + len(ev)) / SR
            peak = float(np.abs(bg).max())
            if peak > 0.99:
                bg = bg * (0.99 / peak)
    return np.ascontiguousarray(bg, dtype=np.float32), onset, offset


class _RowDataset(Dataset):
    def __init__(self, rows: list[MixRow], roots: dict[str, str], bandwidths=("full",)):
        self.rows, self.roots, self.events, self.bandwidths = rows, roots, None, tuple(bandwidths)

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        if self.events is None:  # created inside the worker process
            self.events = EventAudio(self.roots)
        try:
            y, on, off = render(self.rows[i], self.events)
            # torch tensors travel to the main process through shared memory (numpy arrays would be pickled)
            return i, {bw: torch.from_numpy(band_limit(y) if bw == "8k" else y) for bw in self.bandwidths}, on, off, ""
        except Exception as e:  # noqa: BLE001  reported, not fatal
            z = np.zeros(int(MIX_SECONDS * SR), np.float32)
            return i, {bw: torch.from_numpy(z) for bw in self.bandwidths}, float("nan"), float("nan"), repr(e)


def _collate(batch):
    return batch


# ---------------------------------------------------------------------------- logits
@dataclass
class HazardWindows:
    logits: np.ndarray  # (W, 527) float16
    row: np.ndarray  # (W,) index into rows
    start_s: np.ndarray  # (W,) float32
    onset: np.ndarray  # (N,) event onset per row (NaN: no event)
    offset: np.ndarray  # (N,)
    rows: list[MixRow]
    meta: dict

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.stem + ".tmp.npz")
        np.savez_compressed(tmp, logits=self.logits, row=self.row, start_s=self.start_s, onset=self.onset,
                            offset=self.offset, rows_json=np.array(json.dumps([asdict(r) for r in self.rows])),
                            meta_json=np.array(json.dumps(self.meta)))
        tmp.replace(path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "HazardWindows":
        with np.load(path, allow_pickle=False) as z:
            rows = [MixRow(**r) for r in json.loads(str(z["rows_json"]))]
            return cls(z["logits"], z["row"], z["start_s"], z["onset"], z["offset"], rows, json.loads(str(z["meta_json"])))

    def probs(self, classes) -> np.ndarray:
        """(W,) max sigmoid over AudioSet `classes`."""
        return 1.0 / (1.0 + np.exp(-self.logits[:, list(classes)].astype(np.float32).max(1)))


def manifest_hash(rows: list[MixRow]) -> str:
    return hashlib.sha256(json.dumps([asdict(r) for r in rows]).encode()).hexdigest()


@torch.inference_mode()
def extract(taggers: list, rows: list[MixRow], roots: dict[str, str], *, bandwidths=("full",),
            window_seconds: float = 1.0, hop_seconds: float = 0.5, batch_size: int = 16, max_windows: int = 256,
            num_workers: int = 2, progress: bool = True, extra_meta: dict | None = None
            ) -> dict[tuple[str, str], HazardWindows]:
    """Render every row once, derive each bandwidth from it and run all `taggers` on every window
    -> {(tagger name, bandwidth): HazardWindows}."""
    win, hop = int(window_seconds * SR), int(hop_seconds * SR)
    loader = DataLoader(_RowDataset(rows, roots, bandwidths), batch_size=batch_size, shuffle=False,
                        num_workers=num_workers, collate_fn=_collate, persistent_workers=False)
    logits = {(t.name, bw): [] for t in taggers for bw in bandwidths}
    row_idx, starts = [], []
    onset = np.full(len(rows), np.nan, np.float32)
    offset = np.full(len(rows), np.nan, np.float32)
    errors: dict[str, str] = {}
    t0 = time.time()
    names = "+".join(t.name for t in taggers)
    device = taggers[0].device
    for batch in tqdm(loader, desc=f"hazard windows [{names} {'/'.join(bandwidths)}]", disable=not progress,
                      unit="batch"):
        wins = {bw: [] for bw in bandwidths}
        owners, ss = [], []
        for i, ys, on, off, err in batch:
            onset[i], offset[i] = on, off
            if err:
                errors[rows[i].mix_id] = err
            n = len(next(iter(ys.values())))
            st = tile_starts(n, win, hop)
            for bw, y in ys.items():  # windows are cut on the GPU (same starts as tile_starts)
                y = y.to(device, non_blocking=True)
                if len(y) < win:
                    y = torch.nn.functional.pad(y, (0, win - len(y)))
                w = y.unfold(0, win, hop)
                if len(st) > w.shape[0]:  # tile_starts adds one window ending exactly at the end
                    w = torch.cat([w, y[-win:].unsqueeze(0)])
                wins[bw].append(w)
            owners += [i] * len(st)
            ss += [s / SR for s in st]
        for bw in bandwidths:
            x = torch.cat(wins[bw])
            for t in taggers:
                out = torch.cat([t.logits(x[k:k + max_windows]) for k in range(0, len(x), max_windows)])
                logits[(t.name, bw)].append(out.float().cpu().numpy().astype(np.float16))
        row_idx += owners
        starts += ss
    seconds = round(time.time() - t0, 1)
    out = {}
    for t in taggers:
        for bw in bandwidths:
            meta = {"tagger": t.name, "checkpoint_sha256": t.checkpoint_sha256, "precision": t.precision_tag,
                    "bandwidth": bw, "window_seconds": window_seconds, "hop_seconds": hop_seconds,
                    "manifest_sha256": manifest_hash(rows), "n_rows": len(rows), "errors": errors,
                    "extract_seconds": seconds, "rendered_with": f"{names} {'/'.join(bandwidths)}", **(extra_meta or {})}
            out[(t.name, bw)] = HazardWindows(np.concatenate(logits[(t.name, bw)]), np.asarray(row_idx, np.int32),
                                              np.asarray(starts, np.float32), onset, offset, rows, meta)
    return out


def cache_matches(path: str | Path, tagger_name: str, checkpoint_sha256: str, rows: list[MixRow],
                  window_seconds: float, hop_seconds: float, bandwidth: str) -> bool | None:
    """True: cache is valid; None: no cache; raises if a cache exists with other settings."""
    path = Path(path)
    if not path.exists():
        return None
    with np.load(path, allow_pickle=False) as z:
        meta = json.loads(str(z["meta_json"]))
    want = {"tagger": tagger_name, "checkpoint_sha256": checkpoint_sha256, "manifest_sha256": manifest_hash(rows),
            "window_seconds": window_seconds, "hop_seconds": hop_seconds, "bandwidth": bandwidth}
    diff = {k: (meta.get(k), v) for k, v in want.items() if meta.get(k) != v}
    if diff:
        raise SystemExit(f"{path} was built from different settings {diff}; use --overwrite")
    return True


__all__ = ["CONDITIONS", "Background", "EventAudio", "HazardWindows", "MixRow", "asc_backgrounds", "band_limit",
           "build_mixtures", "build_streams", "cache_matches", "extract", "load_segment", "prepare_event", "render",
           "sins_backgrounds"]


# ---------------------------------------------------------------------------- int8 (LiteRT, CPU)
def int8_model_path(name: str, window_seconds: float, export_dir: str | Path = "exports") -> Path:
    return Path(export_dir) / f"{name}_w{window_seconds:g}s_audioset_int8.tflite"


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class _Int8RowDataset(_RowDataset):
    """Renders a row and runs the exported int8 AudioSet models on it inside the worker (CPU), exactly as the
    device would: PyTorch log-mel front-end in float32, input quantised by the model's scale/zero point,
    int8 inference, dequantised logits. Returns {(model, bandwidth): (W, 527) float16 logits}."""

    def __init__(self, rows, roots, bandwidths, models: dict[str, str], window_seconds: float, hop_seconds: float):
        super().__init__(rows, roots, bandwidths)
        self.models, self.win, self.hop = models, int(window_seconds * SR), int(hop_seconds * SR)
        self.runners = self.frontend = None

    def _setup(self):
        from .config import MODEL_SPECS
        from .models.frontend import LogMelFrontend
        from .runtime.litert import LiteRTRunner
        torch.set_num_threads(1)
        self.runners = {n: LiteRTRunner(p, num_threads=1) for n, p in self.models.items()}
        self.frontend = LogMelFrontend(MODEL_SPECS[next(iter(self.models))].frontend).eval()

    def __getitem__(self, i):
        if self.runners is None:
            self._setup()
        i, ys, on, off, err = super().__getitem__(i)
        out = {}
        with torch.inference_mode():
            for bw, y in ys.items():
                y = y if len(y) >= self.win else torch.nn.functional.pad(y, (0, self.win - len(y)))
                st = tile_starts(len(y), self.win, self.hop)
                mel = self.frontend(torch.stack([y[s:s + self.win] for s in st])).numpy()
                for name, r in self.runners.items():
                    out[(name, bw)] = np.stack([r(m)["logits"] for m in mel]).astype(np.float16)
        return i, out, on, off, err, len(next(iter(ys.values())))


def extract_int8(models: dict[str, str], rows: list[MixRow], roots: dict[str, str], *, bandwidths=("full",),
                 window_seconds: float = 1.0, hop_seconds: float = 0.5, batch_size: int = 4, num_workers: int = 8,
                 progress: bool = True, extra_meta: dict | None = None) -> dict[tuple[str, str], HazardWindows]:
    """{model name: .tflite path} -> {(f"{name}-int8", bandwidth): HazardWindows} (inference in the workers)."""
    win, hop = int(window_seconds * SR), int(hop_seconds * SR)
    loader = DataLoader(_Int8RowDataset(rows, roots, bandwidths, models, window_seconds, hop_seconds),
                        batch_size=batch_size, shuffle=False, num_workers=num_workers, collate_fn=_collate)
    logits = {(n, bw): [] for n in models for bw in bandwidths}
    row_idx, starts = [], []
    onset = np.full(len(rows), np.nan, np.float32)
    offset = np.full(len(rows), np.nan, np.float32)
    errors: dict[str, str] = {}
    t0 = time.time()
    for batch in tqdm(loader, desc=f"hazard windows [int8 {'+'.join(models)}]", disable=not progress, unit="batch"):
        for i, out, on, off, err, n in batch:
            onset[i], offset[i] = on, off
            if err:
                errors[rows[i].mix_id] = err
            st = tile_starts(max(n, win), win, hop)
            for key, lg in out.items():
                logits[key].append(lg)
            row_idx += [i] * len(st)
            starts += [s / SR for s in st]
    seconds = round(time.time() - t0, 1)
    res = {}
    for name, path in models.items():
        for bw in bandwidths:
            meta = {"tagger": f"{name}-int8", "checkpoint_sha256": file_sha256(path), "precision": "int8-litert",
                    "tflite": str(path), "bandwidth": bw, "window_seconds": window_seconds, "hop_seconds": hop_seconds,
                    "manifest_sha256": manifest_hash(rows), "n_rows": len(rows), "errors": errors,
                    "extract_seconds": seconds, **(extra_meta or {})}
            res[(f"{name}-int8", bw)] = HazardWindows(np.concatenate(logits[(name, bw)]), np.asarray(row_idx, np.int32),
                                                      np.asarray(starts, np.float32), onset, offset, rows, meta)
    return res
