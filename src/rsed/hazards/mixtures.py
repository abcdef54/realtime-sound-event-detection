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
Rows depend on the background source only: the full-band and 8k versions of a source are the SAME mixtures
(rendered once, the 8k version band-limited from it), so the bandwidth effect is measured on paired examples.
    cochl_full CochlScene (tune: Train, val: Val; Test is the project's final test set), full band
    cochl_8k   the same, band-limited
    sins_8k    SINS Node 1 (tune / test days of datasets.sins.SPLIT_DAYS), band-limited
Mixtures: `MIX_SECONDS` of background + (for event rows) one event, trimmed of leading/trailing silence
and cropped to its highest-energy `MAX_EVENT_SECONDS` (impulsive hazards) or
`MAX_EVENT_SECONDS_CONTINUOUS` (continuous hazards), placed at a random onset and scaled to an
event-to-background ratio (EBR, dB: event RMS over background RMS on the event span). Background-only rows
(as many as event rows) give clip-level accuracy / precision / F1. Streams = whole background files
(CochlScene clips, SINS minutes) for false alarms per hour; thresholds are chosen on tune streams only.
"""
from __future__ import annotations

import hashlib
import io
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
import torch
from torch.utils.data import DataLoader, Dataset
from tqdm import tqdm

from ..audio import load_audio, tile_starts
from .events import HazardEvent

SR = 32000
MIX_SECONDS = 10.0
MAX_EVENT_SECONDS = 4.0  # impulsive hazards
MAX_EVENT_SECONDS_CONTINUOUS = 8.0  # continuous hazards (alarms, sirens... last long; N-shots rules need it)
RENDER_VERSION = 4  # bump when the rendering changes: caches built by another version are refused
# 3 (2026-11-27): DC offset removed from backgrounds and events (SINS files sit at +0.52 DC, which made the
#   event-to-background ratio and every SINS mixture wrong: events ended 25-50 dB above the real background)
# 4 (2026-11-27): event-to-background ratio in perceived loudness (BS.1770 K-weighting): loudest 0.4 s of the
#   event against the gated loudness of the background segment, instead of plain RMS over the event span
EVENT_ROOTS = {"fsd50k": "data/fsd50k", "esc50": "data/ESC-50-master", "aob": "data/aob"}  # event clip datasets
CONDITIONS = {"sins_8k": ("sins", "8k"), "cochl_full": ("cochl", "full"), "cochl_8k": ("cochl", "8k")}
COCHL_PREFIX = "cochlscene:"  # background path "cochlscene:<root of the split ZIP volumes>::<member>"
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
    aug: str = ""  # augmentation spec (rsed.hazards.augment, compact JSON); "" = none


def row_dict(r: MixRow) -> dict:
    """The row as stored and hashed: `aug` only when set, so rows without augmentation keep the dicts (and so the
    manifest hashes and window content keys) they had before augmentation existed."""
    d = asdict(r)
    if not d["aug"]:
        del d["aug"]
    return d


def _rng(*parts) -> np.random.Generator:
    return np.random.default_rng(int(hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:16], 16))


def sins_backgrounds(root: str | Path, split: str, stride: int, first_hours: float | None = None) -> list[Background]:
    from ..datasets.sins import FILE_SECONDS, list_files
    return [Background(f.key, str(f.path), "home", FILE_SECONDS) for f in list_files(root, split, stride, first_hours)]


def cochl_backgrounds(root: str | Path, split: str, group: str = "all") -> list[Background]:
    """CochlScene clips (10 s) read from the split ZIPs: tune -> Train, val -> Val, test -> Test (final test set).
    group: "all" (13 scenes) or a scene group of datasets.cochlscene.GROUPS, e.g. "hospital_approx"."""
    from ..datasets import cochlscene
    scenes = cochlscene.SCENES if group == "all" else cochlscene.GROUPS[group]
    sp = {"tune": "Train", "val": "Val", "test": "Test"}[split]
    clips = cochlscene.list_clips(root, splits=(sp,), scenes=scenes)
    return [Background(f"cochl/{sp}/{Path(c.member).stem}", f"{COCHL_PREFIX}{root}::{c.member}", c.scene, 10.0)
            for c in clips]


_COCHL_READERS: dict[str, object] = {}


def _read_background(path: str, offset: float = 0.0, seconds: float | None = None) -> np.ndarray:
    """Background audio at SR: a whole file (seconds=None) or [offset, offset + seconds]."""
    if path.startswith(COCHL_PREFIX):
        from types import SimpleNamespace
        from ..datasets.cochlscene import CochlAudio
        root, member = path[len(COCHL_PREFIX):].split("::", 1)
        reader = _COCHL_READERS.setdefault(root, CochlAudio(root))  # one ZIP handle per process
        y = reader.read(SimpleNamespace(member=member), SR)
        if seconds is None:
            return y
        a = int(round(max(offset, 0.0) * SR))
        return y[a:a + int(round(seconds * SR))]
    if seconds is None:
        return load_audio(path, SR)
    return load_segment(path, offset, seconds)


def _offset(bg: Background, rng: np.random.Generator) -> float:
    room = max(bg.seconds - MIX_SECONDS, 0.0)
    for _ in range(20):  # avoid annotated recording errors when possible
        off = float(rng.uniform(0, room))
        if not any(a < off + MIX_SECONDS and b > off for a, b in bg.errors):
            return off
    return off


def build_mixtures(events: list[HazardEvent], backgrounds: list[Background], split: str, source: str,
                   ebrs=None, repeats_tune: int = 1) -> list[MixRow]:
    """Test: every event at every EBR. Tune: every event `repeats_tune` times at an EBR drawn from `ebrs`.
    Plus the same number of background-only rows. `ebrs=None`: each hazard's own levels (Hazard.ebrs)."""
    from .classes import by_key, canonical_key
    condition, bandwidth = source, ""  # rows are shared by every bandwidth of a source
    rows = []
    hz = by_key()
    for e in (e for e in events if e.split == split):
        levels = ebrs if ebrs is not None else hz[canonical_key(e.hazard)].ebrs
        reps = [(k, float(ebr)) for k, ebr in enumerate(levels)] if split == "test" else [
            (k, float(_rng(condition, split, e.hazard, e.source, e.clip_id, k, "ebr").choice(levels)))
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
            from ..datasets.zipvolumes import SplitZip, VolumeReader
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


def event_bounds(y: np.ndarray, start: float | None = None, end: float | None = None,
                 max_seconds: float = MAX_EVENT_SECONDS) -> tuple[int, int]:
    """[a, b) samples of y that prepare_event keeps: the reviewed segment, leading / trailing silence trimmed, cropped
    to the loudest `max_seconds`."""
    o = int((start or 0) * SR) if start is not None or end is not None else 0
    z = y[o: None if end is None else int(end * SR)] if start is not None or end is not None else y
    frame, hop = int(0.02 * SR), int(0.01 * SR)
    a1, b1 = 0, len(z)
    if len(z) > frame:
        n = 1 + (len(z) - frame) // hop
        e = np.array([np.mean(z[i * hop:i * hop + frame] ** 2) for i in range(n)]) + 1e-12
        act = np.flatnonzero(10 * np.log10(e / e.max()) > -TRIM_DB)
        a1, b1 = max(act[0] * hop - hop, 0), min(act[-1] * hop + frame + hop, len(z))
    m = int(max_seconds * SR)
    s = 0
    if b1 - a1 > m:
        c = np.concatenate([[0.0], np.cumsum(z[a1:b1].astype(np.float64) ** 2)])
        s = int(np.argmax(c[m:] - c[:-m]))
    a = o + a1 + s
    return a, a + min(b1 - a1, m)


def prepare_event(y: np.ndarray, start: float | None = None, end: float | None = None,
                  max_seconds: float = MAX_EVENT_SECONDS) -> np.ndarray:
    """Cut the reviewed segment, trim leading/trailing silence, crop to the loudest `max_seconds`."""
    a, b = event_bounds(y, start, end, max_seconds)
    return np.ascontiguousarray(y[a:b], dtype=np.float32)


def band_limit(y: np.ndarray) -> np.ndarray:
    """What a 16 kHz microphone delivers, back at SR."""
    return soxr.resample(soxr.resample(y, SR, 16000, quality="HQ"), 16000, SR, quality="HQ")[:len(y)].astype(np.float32)


_METERS: dict[int, object] = {}
LOUDNESS_FLOOR = -70.0  # LUFS; BS.1770 absolute gate (digital silence would be -inf)


def _k_weighted(y: np.ndarray, sr: int = SR) -> np.ndarray:
    import pyloudnorm as pyln
    m = _METERS.setdefault(sr, pyln.Meter(sr))
    z = y.astype(np.float64)
    for f in m._filters.values():  # BS.1770 pre-filter (high shelf) and RLB high pass: the "K" weighting
        z = f.apply_filter(z)
    return z


def event_loudness(y: np.ndarray, block: float = 0.4, hop: float = 0.1) -> float:
    """Loudness of the loudest 0.4 s of an event (BS.1770 momentary loudness, LUFS). A 0.2 s crash and a 4 s
    siren are compared at their peak, not on an average that a short sound's silence or tail pulls down."""
    z = _k_weighted(y)
    b, h = int(block * SR), int(hop * SR)
    if len(z) < b:
        z = np.pad(z, (0, b - len(z)))
    c = np.concatenate([[0.0], np.cumsum(z ** 2)])
    ms = (c[b::h] - c[:-b:h][:len(c[b::h])]) / b
    return max(LOUDNESS_FLOOR, -0.691 + 10 * np.log10(float(ms.max()) + 1e-20))


def background_loudness(y: np.ndarray) -> float:
    """Gated integrated loudness of a background (BS.1770, LUFS): how loud the place sounds to a listener;
    low-frequency hum and fan rumble count far less than in a plain RMS."""
    import pyloudnorm as pyln
    m = _METERS.setdefault(SR, pyln.Meter(SR))
    v = m.integrated_loudness(y.astype(np.float64)) if len(y) >= int(0.4 * SR) else -np.inf
    return max(LOUDNESS_FLOOR, float(v))


def load_segment(path: str, offset: float, seconds: float) -> np.ndarray:
    """Decode and resample only [offset, offset + seconds] of a file (mono, SR)."""
    sr = sf.info(path).samplerate
    data, sr = sf.read(path, start=int(offset * sr), frames=int(round(seconds * sr)), dtype="float32", always_2d=True)
    y = data.mean(axis=1)
    return (soxr.resample(y, sr, SR, quality="HQ") if sr != SR else y).astype(np.float32)


# Event tags that are not hazards (hard negatives) and the hazard they are rendered like (duration cap)
RENDER_AS = {"laughter": "adult_cry", "glass_like": "glass_break"}


def event_cap(hazard: str) -> float:
    """The longest stretch of an event of this hazard (or negative tag) that a mixture keeps."""
    from .classes import by_key, canonical_key
    h = by_key()[canonical_key(RENDER_AS.get(hazard, hazard))]
    return MAX_EVENT_SECONDS_CONTINUOUS if h.kind == "continuous" else MAX_EVENT_SECONDS


def render(row: MixRow, events: EventAudio, *, limit_peak: bool = True) -> tuple[np.ndarray, float, float]:
    """Full-band rendering -> (waveform at SR, event onset s, event offset s); onset/offset are NaN without
    an event. Band limiting is applied afterwards (`band_limit`), so every bandwidth shares this rendering."""
    onset = offset = float("nan")
    if row.bg_offset < 0:  # stream: the whole file
        bg = _read_background(row.bg_path)
        bg = bg - bg.mean()  # SINS files carry a +0.52 DC offset; a microphone front-end removes DC
    else:
        n = int(MIX_SECONDS * SR)
        bg = _read_background(row.bg_path, row.bg_offset, MIX_SECONDS)[:n]
        bg = bg - bg.mean()  # before padding and before the level of the background is measured
        bg = np.pad(bg, (0, n - len(bg))) if len(bg) < n else bg
        if row.aug:
            return _render_augmented(row, events, bg, limit_peak)
        if row.hazard:
            cap = event_cap(row.hazard)
            ev = prepare_event(events.load(row.event_source, row.event_ref), row.event_start, row.event_end, cap)
            ev = ev[:n - SR]
            ev = ev - ev.mean()
            room = n - len(ev) - SR  # 0.5 s margin each side
            o = int(0.5 * SR + row.onset_u * max(room, 0))
            # loudness as heard (K-weighted): the event's loudest 0.4 s against the whole background segment
            gain = 10 ** ((row.ebr - (event_loudness(ev) - background_loudness(bg))) / 20)
            bg = bg.copy()
            bg[o:o + len(ev)] += gain * ev
            onset, offset = o / SR, (o + len(ev)) / SR
            peak = float(np.abs(bg).max())
            if limit_peak and peak > 0.99:
                bg = bg * (0.99 / peak)
    return np.ascontiguousarray(bg, dtype=np.float32), onset, offset


def _render_augmented(row: MixRow, events: "EventAudio", bg: np.ndarray, limit_peak: bool
                      ) -> tuple[np.ndarray, float, float]:
    """`render` of a row with an augmentation spec (rsed.hazards.augment), in the order of the physical chain:
    the event (pitch, room) placed at its EBR over the background, the overlay at its level above the background,
    then the microphone over everything."""
    from . import augment as A
    from .classes import by_key, canonical_key
    spec, n, onset, offset = A.parse(row.aug), len(bg), float("nan"), float("nan")
    bg_loud = background_loudness(bg)
    out = bg.copy()
    if row.hazard:
        cap = event_cap(row.hazard)
        ev = prepare_event(events.load(row.event_source, row.event_ref), row.event_start, row.event_end, cap)
        if "pitch" in spec:
            ev = A.pitch_shift(ev, spec["pitch"])
        dry = min(len(ev), n - SR)
        if "rir" in spec:
            ev = A.reverberate(ev, A.set_drr(A.load_rir(spec["rir"]["id"]), spec["rir"]["drr_db"]))
        ev = ev[:n - SR]
        ev = ev - ev.mean()
        room = n - dry - SR  # placed by its dry length, so the tail does not move the onset
        o = int(0.5 * SR + row.onset_u * max(room, 0))
        ev = ev[:n - o]
        gain = 10 ** ((row.ebr - (event_loudness(ev) - bg_loud)) / 20)
        out[o:o + len(ev)] += gain * ev
        onset, offset = o / SR, (o + min(len(ev), dry + int(A.LABEL_TAIL_S * SR))) / SR
    if "overlay" in spec:
        ov = spec["overlay"]
        src, ref = ov["ref"].split(":", 1)
        y = A.overlay_signal(events.load(src, ref), n, ov["u"], ov["tv"])
        out += 10 ** ((ov["db"] - (max(background_loudness(y), A.OVERLAY_FLOOR) - bg_loud)) / 20) * y
    if "mic" in spec:
        out = A.microphone(out, spec["mic"])
    peak = float(np.abs(out).max())
    if limit_peak and peak > 0.99:
        out = out * (0.99 / peak)
    return np.ascontiguousarray(out, dtype=np.float32), onset, offset


class _RowDataset(Dataset):
    """Renders a row (and its bandwidth versions) in a worker.
    Item: (i, {bw: waveform tensor}, onset, offset, error, n_samples)."""

    def __init__(self, rows: list[MixRow], roots: dict[str, str], bandwidths=("full",), limit_peak: bool = True):
        self.limit_peak = limit_peak
        self.rows, self.roots, self.events, self.bandwidths = rows, roots, None, tuple(bandwidths)

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        if self.events is None:  # created inside the worker process
            self.events = EventAudio(self.roots)
        err = ""
        try:
            y, on, off = render(self.rows[i], self.events, limit_peak=self.limit_peak)
        except Exception as e:  # noqa: BLE001  reported, not fatal
            y, on, off, err = np.zeros(int(MIX_SECONDS * SR), np.float32), float("nan"), float("nan"), repr(e)
        # torch tensors travel to the main process through shared memory (numpy arrays would be pickled)
        audio = {bw: torch.from_numpy(band_limit(y) if bw == "8k" else y) for bw in self.bandwidths}
        return i, audio, on, off, err, len(y)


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
    extra: dict = field(default_factory=dict)  # optional (W, D) float16 per-window features, e.g. blocks, clf1

    def select_rows(self, keep: np.ndarray) -> "HazardWindows":
        """Only the rows where `keep` is True (with their windows, extra features included), reindexed."""
        import dataclasses
        keep = np.asarray(keep, bool)
        if keep.all():
            return self
        new = -np.ones(len(keep), dtype=np.int64)
        new[keep] = np.arange(int(keep.sum()))
        w = keep[self.row]
        return dataclasses.replace(self, logits=self.logits[w], row=new[self.row[w]], start_s=self.start_s[w],
                                   onset=self.onset[keep], offset=self.offset[keep],
                                   rows=[r for r, k in zip(self.rows, keep) if k],
                                   extra={k: v[w] for k, v in self.extra.items()})

    def save(self, path: str | Path) -> Path:
        """Uncompressed .npz: compressing ~100 MB of float16 logits single-threaded cost minutes per run."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.stem + ".tmp.npz")
        np.savez(tmp, logits=self.logits, row=self.row, start_s=self.start_s, onset=self.onset,
                 offset=self.offset, rows_json=np.array(json.dumps([row_dict(r) for r in self.rows])),
                 meta_json=np.array(json.dumps(self.meta)), **{f"x_{k}": v for k, v in self.extra.items()})
        tmp.replace(path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "HazardWindows":
        with np.load(path, allow_pickle=False) as z:
            rows = [MixRow(**r) for r in json.loads(str(z["rows_json"]))]
            extra = {k[2:]: z[k] for k in z.files if k.startswith("x_")}
            return cls(z["logits"], z["row"], z["start_s"], z["onset"], z["offset"], rows, json.loads(str(z["meta_json"])),
                       extra)

    def probs(self, classes) -> np.ndarray:
        """(W,) max sigmoid over AudioSet `classes`."""
        return 1.0 / (1.0 + np.exp(-self.logits[:, list(classes)].astype(np.float32).max(1)))


def manifest_hash(rows: list[MixRow]) -> str:
    return hashlib.sha256(json.dumps([row_dict(r) for r in rows]).encode()).hexdigest()


def _cut_windows(y: torch.Tensor, win: int, hop: int, n_windows: int) -> torch.Tensor:
    """(n_windows, win) windows of one rendered row, cut on the device with the starts of tile_starts."""
    if len(y) < win:
        y = torch.nn.functional.pad(y, (0, win - len(y)))
    w = y.unfold(0, win, hop)
    if n_windows > w.shape[0]:  # tile_starts adds one window ending exactly at the end
        w = torch.cat([w, y[-win:].unsqueeze(0)])
    return w


def _tag(tagger, x: torch.Tensor, max_windows: int, embeddings: bool) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """float16 logits of the windows x, in chunks of max_windows, and with `embeddings` the backbone's blocks / clf1."""
    chunks = range(0, len(x), max_windows)
    if not embeddings:
        out = torch.cat([tagger.logits(x[k:k + max_windows]) for k in chunks])
        return out.float().cpu().numpy().astype(np.float16), {}
    parts = [tagger.features(x[k:k + max_windows]) for k in chunks]
    emb = {k: torch.cat([p[k] for p in parts]).float().cpu().numpy().astype(np.float16) for k in ("blocks", "clf1")}
    return torch.cat([p["logits"] for p in parts]).float().cpu().numpy().astype(np.float16), emb


@torch.inference_mode()
def extract(taggers: list, rows: list[MixRow], roots: dict[str, str], *, bandwidths=("full",),
            window_seconds: float = 1.0, hop_seconds: float = 0.5,
            batch_size: int = 8, max_windows: int = 256, num_workers: int = 8, progress: bool = True,
            extra_meta: dict | None = None, embeddings: bool = False, limit_peak: bool = True) -> dict[tuple[str, str], HazardWindows]:
    """Render every row once, derive each bandwidth from it and run the fp32 `taggers` (GPU) on every window
    -> {(tagger name, bandwidth): HazardWindows}. With `embeddings` the taggers' backbone embeddings (blocks, clf1)
    are stored too (HazardWindows.extra, float16)."""
    win, hop = int(window_seconds * SR), int(hop_seconds * SR)
    ds = _RowDataset(rows, roots, bandwidths, limit_peak=limit_peak)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=num_workers, collate_fn=_collate)
    logits = {(t.name, bw): [] for t in taggers for bw in bandwidths}
    emb = {(t.name, bw): {"blocks": [], "clf1": []} for t in taggers for bw in bandwidths} if embeddings else {}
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
        for i, audio, on, off, err, n in batch:
            onset[i], offset[i] = on, off
            if err:
                errors[rows[i].mix_id] = err
            st = tile_starts(max(n, win), win, hop)
            for bw, y in audio.items():
                wins[bw].append(_cut_windows(y.to(device, non_blocking=True), win, hop, len(st)))
            row_idx += [i] * len(st)
            starts += [s / SR for s in st]
        for bw in bandwidths:
            x = torch.cat(wins[bw])
            for t in taggers:
                out, parts = _tag(t, x, max_windows, embeddings)
                logits[(t.name, bw)].append(out)
                for k, v in parts.items():
                    emb[(t.name, bw)][k].append(v)
    seconds = round(time.time() - t0, 1)
    common = {"window_seconds": window_seconds, "hop_seconds": hop_seconds, "manifest_sha256": manifest_hash(rows),
              "render_version": RENDER_VERSION, "n_rows": len(rows), "errors": errors, "extract_seconds": seconds,
              "limit_peak": limit_peak, "rendered_with": f"{names} {'/'.join(bandwidths)}", **(extra_meta or {})}
    tag_meta = {t.name: {"tagger": t.name, "checkpoint_sha256": t.checkpoint_sha256, "precision": t.precision_tag}
                for t in taggers}
    out = {}
    for (name, bw), parts in logits.items():
        extra = {k: np.concatenate(v) for k, v in emb.get((name, bw), {}).items()}
        out[(name, bw)] = HazardWindows(np.concatenate(parts), np.asarray(row_idx, np.int32),
                                        np.asarray(starts, np.float32), onset, offset, rows,
                                        {**tag_meta[name], "bandwidth": bw, "embeddings": sorted(extra), **common},
                                        extra)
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
            "window_seconds": window_seconds, "hop_seconds": hop_seconds, "bandwidth": bandwidth,
            "render_version": RENDER_VERSION}
    # Older production caches predate the optional experimental peak policy.
    meta.setdefault("limit_peak", True)
    want["limit_peak"] = True
    diff = {k: (meta.get(k), v) for k, v in want.items() if meta.get(k) != v}
    if diff:
        raise SystemExit(f"{path} was built from different settings {diff}; use --overwrite")
    return True


__all__ = ["CONDITIONS", "RENDER_AS", "RENDER_VERSION", "Background", "EventAudio", "HazardWindows", "MixRow",
           "band_limit", "event_cap", "row_dict", "build_mixtures", "build_streams", "cache_matches", "cochl_backgrounds", "event_bounds", "extract",
           "load_segment", "prepare_event", "render", "sins_backgrounds"]
