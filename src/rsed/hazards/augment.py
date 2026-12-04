"""Augmentations of a mixture: what changes between the training clips and a real room, microphone and household.

A row's augmentation is a spec drawn when the row is built (`draw`, from the row's hashed random generator) and stored
in MixRow.aug as compact JSON, so the rendering is a pure function of the row and a window's content key covers it.
Rendering (`rsed.hazards.mixtures.render`) applies the spec in the order of the physical chain:

  pitch    the event is resampled by +-0.5..2 semitones (a speed change: pitch and length together). Only for hazards
           whose real sounds vary in pitch more than the clips do (PITCH_HAZARDS) and their look-alike negatives.
  rir      the event is convolved with a room impulse response from a bank (RIR_ROOT/<bank>/*.wav), its reverberant
           tail rescaled so that the direct-to-reverberant ratio is `drr_db`: low DRR sounds far away. The event's
           loudness (EBR) is measured after the room, as heard; its label ends at most LABEL_TAIL_S after the dry event.
  overlay  speech or music (FSD50K dev clips without any hazard-like label) over the whole mixture, `db` above the
           background's loudness; `tv`: band-passed like a small television loudspeaker. FSD50K has no television or
           radio label: "TV" is this approximation, not recorded television audio.
  mic      the whole mixture through a microphone response: a high-pass, an optional low-pass, two peaking bands, and
           sometimes the 16 kHz band limit of rsed.hazards.mixtures.band_limit.

Kinds (one per augmented row, so each augmentation can be ablated by leaving its rows out of training): remix (no
augmentation: the control for "more mixtures"), pitch, rir, overlay, mic, and all (each of the four drawn with
probability ALL_P).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soxr

SR = 32000
KINDS = ("remix", "pitch", "rir", "overlay", "mic", "all")
PITCH_HAZARDS = frozenset({"glass_break", "scream", "dog_bark"})
ALL_P = 0.6
RIR_ROOT = Path("data/rir")
DIRECT_S = 0.0025  # the direct sound: up to 2.5 ms after the impulse response's peak
LABEL_TAIL_S = 0.1  # the label of a reverberant event ends at most this long after the dry event
DRR_DB = (-6.0, 10.0)
OVERLAY_DB = (-5.0, 10.0)  # overlay loudness above the background's
OVERLAY_FLOOR = -40.0  # LUFS: an overlay stretch measured quieter counts as this loud (its hiss is not raised)
TV_BAND = (150.0, 7000.0)


@dataclass(frozen=True)
class Pools:
    """What the specs draw from: RIR file ids ("<bank>/<name>") and overlay clips (EventAudio refs, "fsd50k:<ref>")."""
    rirs: tuple[str, ...]
    overlays: tuple[str, ...]


def draw(kind: str, rng: np.random.Generator, pools: Pools, *, event: bool, pitch_ok: bool) -> str:
    """The spec of one augmented row ("" for remix). `event`: the row has an event; `pitch_ok`: its event may be
    pitch-shifted. Every number is drawn even when unused, so a spec does not shift the draws of another."""
    if kind not in KINDS:
        raise ValueError(f"unknown augmentation kind {kind}")
    on = {k: kind == k or (kind == "all" and rng.random() < ALL_P) for k in ("pitch", "rir", "overlay", "mic")}
    semis = float(rng.choice([-1, 1]) * rng.uniform(0.5, 2.0))
    rir, drr = (pools.rirs[int(rng.integers(len(pools.rirs)))] if pools.rirs else ""), float(rng.uniform(*DRR_DB))
    ov, ov_u = (pools.overlays[int(rng.integers(len(pools.overlays)))] if pools.overlays else ""), float(rng.random())
    ov_db, tv = float(rng.uniform(*OVERLAY_DB)), bool(rng.random() < 0.5)
    hp, lp = float(np.exp(rng.uniform(np.log(40.0), np.log(250.0)))), float(rng.uniform(5000.0, 15000.0))
    lp_on, bw16k = bool(rng.random() < 0.5), bool(rng.random() < 0.25)
    peaks = [[float(np.exp(rng.uniform(np.log(300.0), np.log(8000.0)))), float(rng.uniform(-6.0, 6.0)),
              float(rng.uniform(0.7, 2.0))] for _ in range(2)]
    spec: dict = {"kind": kind}
    if on["pitch"] and event and pitch_ok:
        spec["pitch"] = round(semis, 3)
    if on["rir"] and event:
        if not rir:
            raise ValueError("no room impulse responses to draw from")
        spec["rir"] = {"id": rir, "drr_db": round(drr, 2)}
    if on["overlay"]:
        if not ov:
            raise ValueError("no overlay clips to draw from")
        spec["overlay"] = {"ref": ov, "u": round(ov_u, 4), "db": round(ov_db, 2), "tv": tv}
    if on["mic"]:
        spec["mic"] = {"hp": round(hp, 1), "lp": round(lp, 1) if lp_on else None, "bw16k": bw16k,
                       "peaks": [[round(f, 1), round(g, 2), round(q, 3)] for f, g, q in peaks]}
    return "" if kind == "remix" else json.dumps(spec, sort_keys=True, separators=(",", ":"))


def parse(aug: str) -> dict:
    return json.loads(aug) if aug else {}


# ---------------------------------------------------------------------------- the operations
def pitch_shift(y: np.ndarray, semitones: float) -> np.ndarray:
    """Resampling by 2**(semitones/12): played at SR, pitch and speed change together."""
    f = 2.0 ** (semitones / 12.0)
    return soxr.resample(y, SR, SR / f, quality="HQ").astype(np.float32)


_RIRS: dict[str, np.ndarray] = {}


def load_rir(rid: str, root: Path | None = None) -> np.ndarray:
    """A bank's impulse response at SR, mono (first channel), cut to start 1 ms before its peak, peak 1."""
    if rid not in _RIRS:
        import soundfile as sf
        h, sr = sf.read((root or RIR_ROOT) / f"{rid}.wav", dtype="float32", always_2d=True)
        h = h[:, 0]
        if sr != SR:
            h = soxr.resample(h, sr, SR, quality="HQ").astype(np.float32)
        p = int(np.argmax(np.abs(h)))
        h = h[max(p - int(0.001 * SR), 0):]
        _RIRS[rid] = (h / np.abs(h).max()).astype(np.float32)
    return _RIRS[rid]


def set_drr(h: np.ndarray, drr_db: float) -> np.ndarray:
    """The impulse response with its tail (after DIRECT_S past the peak) scaled to the given direct-to-reverberant
    energy ratio; one without a tail is returned unchanged."""
    p = int(np.argmax(np.abs(h)))
    cut = p + int(DIRECT_S * SR)
    direct, tail = float(np.sum(h[:cut] ** 2)), float(np.sum(h[cut:] ** 2))
    if tail <= 0.0 or direct <= 0.0:
        return h
    g = np.sqrt(direct / tail * 10 ** (-drr_db / 10))
    out = h.copy()
    out[cut:] *= g
    return out


def reverberate(y: np.ndarray, h: np.ndarray) -> np.ndarray:
    """y in the room: full convolution (the tail continues past the dry end), at the dry event's direct-path level."""
    from scipy.signal import fftconvolve
    p = int(np.argmax(np.abs(h)))
    return (fftconvolve(y, h)[p:] / max(abs(float(h[p])), 1e-9)).astype(np.float32)


def _sos_peak(f: float, gain_db: float, q: float) -> np.ndarray:
    """RBJ cookbook peaking equaliser as one second-order section."""
    a, w = 10 ** (gain_db / 40), 2 * np.pi * f / SR
    alpha = np.sin(w) / (2 * q)
    b = [1 + alpha * a, -2 * np.cos(w), 1 - alpha * a]
    d = [1 + alpha / a, -2 * np.cos(w), 1 - alpha / a]
    return np.array([[*(np.array(b) / d[0]), 1.0, d[1] / d[0], d[2] / d[0]]])


def microphone(y: np.ndarray, m: dict) -> np.ndarray:
    from scipy.signal import butter, sosfilt

    from .mixtures import band_limit
    sos = [butter(2, m["hp"], "highpass", fs=SR, output="sos")]
    if m.get("lp"):
        sos.append(butter(4, m["lp"], "lowpass", fs=SR, output="sos"))
    sos += [_sos_peak(*p) for p in m["peaks"]]
    out = sosfilt(np.concatenate(sos), y.astype(np.float64)).astype(np.float32)
    return band_limit(out) if m.get("bw16k") else out


def television(y: np.ndarray) -> np.ndarray:
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, TV_BAND, "bandpass", fs=SR, output="sos"), y.astype(np.float64)).astype(np.float32)


def overlay_signal(y: np.ndarray, n: int, u: float, tv: bool) -> np.ndarray:
    """n samples of the overlay clip: from u of its free room when longer, repeated when shorter."""
    y = y - y.mean()
    if len(y) >= n:
        a = int(u * (len(y) - n))
        y = y[a:a + n]
    else:
        y = np.resize(y, n) if len(y) else np.zeros(n, np.float32)
    return television(y) if tv else y.astype(np.float32)


__all__ = ["KINDS", "PITCH_HAZARDS", "Pools", "draw", "load_rir", "microphone", "overlay_signal", "parse",
           "pitch_shift", "reverberate", "set_drr"]
