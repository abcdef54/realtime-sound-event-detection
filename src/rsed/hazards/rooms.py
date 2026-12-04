"""Simulated room impulse responses (pyroomacoustics, image source model) for the rooms of a hospital and a home:
`rsed build rooms` writes a bank under rsed.hazards.augment.RIR_ROOT/<bank>/<room type>/<nnn>.wav (32 kHz) and
rooms.csv (dimensions, target and measured RT60, source-microphone distance).

Room types (dimensions in m, reverberation time RT60 in s) are guesses at typical rooms, not measurements:
  ward      patient room: hard floor and walls, little furniture
  corridor  hospital corridor: long, narrow
  hall      canteen, lobby, waiting room
  bedroom   home room with soft furnishing
  bathroom  small tiled room
Air absorption is on, so a far source loses its high frequencies as in a real room. Inverse Sabine misses the
reverberation of non-diffuse rooms (a corridor came out at 3.7 s for 1.2 s asked), so the wall absorption is corrected
until the RT60 measured on the impulse response is within RT60_TOLERANCE of the target; a room that does not converge
is left out. Every choice is drawn from a generator seeded with the room's index, so a bank is the same when rebuilt.
"""
from __future__ import annotations

import csv
import zlib
from pathlib import Path

import numpy as np

SR = 32000
ROOM_TYPES = {  # (length, width, height) ranges, RT60 range
    "ward": (((5.0, 8.0), (4.0, 7.0), (2.7, 3.2)), (0.4, 0.9)),
    "corridor": (((12.0, 30.0), (2.0, 3.0), (2.6, 3.2)), (0.7, 1.5)),
    "hall": (((10.0, 20.0), (8.0, 15.0), (3.0, 5.0)), (0.8, 1.6)),
    "bedroom": (((3.0, 6.0), (3.0, 5.0), (2.4, 2.8)), (0.25, 0.6)),
    "bathroom": (((1.8, 4.0), (1.5, 3.0), (2.3, 2.7)), (0.5, 1.1)),
}
RT60_TOLERANCE = 0.15
MAX_ORDER = 40  # image sources up to this order; a room that needs more is simulated hybrid (3 orders + ray tracing)
MIN_DISTANCE = 0.75  # m, source to microphone


def simulate(dim, rt60: float, src, mic, seed: int) -> tuple[np.ndarray, float] | None:
    """(impulse response at SR, measured RT60) of a shoebox room, or None when its RT60 cannot be matched."""
    import pyroomacoustics as pra
    e_abs, order = pra.inverse_sabine(rt60, dim)
    hybrid = order > MAX_ORDER  # the image sources would stop before the tail: ray tracing for the tail
    for _ in range(8):
        np.random.seed(seed)  # the randomised image sources draw from numpy's global generator
        room = pra.ShoeBox(dim, fs=SR, materials=pra.Material(float(e_abs)), max_order=3 if hybrid else order,
                           air_absorption=True, use_rand_ism=True, ray_tracing=hybrid)
        if hybrid:
            room.set_ray_tracing(receiver_radius=0.5, n_rays=10000, energy_thres=1e-5)
        room.add_source(src)
        room.add_microphone(mic)
        try:
            room.compute_rir()
        except ValueError as e:  # pyroomacoustics finds no visible image source for some draws
            print(f"room {[round(x, 2) for x in dim]}, RT60 {rt60:.2f} s: {e}", flush=True)
            return None
        h = np.asarray(room.rir[0][0], np.float64)
        measured = float(pra.experimental.measure_rt60(h, fs=SR))
        if abs(measured / rt60 - 1) <= RT60_TOLERANCE:
            return h.astype(np.float32), measured
        e_abs = min(0.99, e_abs * (measured / rt60) ** 0.8)
    return None


def _point(rng, dim, z) -> list[float]:
    return [float(rng.uniform(0.4, dim[0] - 0.4)), float(rng.uniform(0.4, dim[1] - 0.4)), float(rng.uniform(*z))]


def build(out: Path, per_type: int = 80) -> int:
    """Writes `per_type` rooms of every type to `out` (a bank folder); returns the number written."""
    import soundfile as sf
    out.mkdir(parents=True, exist_ok=True)
    records = []
    for t, (sizes, rts) in ROOM_TYPES.items():
        (out / t).mkdir(exist_ok=True)
        for i in range(per_type):
            seed = zlib.crc32(f"{t}/{i}".encode())
            rng = np.random.default_rng(seed)
            dim = [float(rng.uniform(*s)) for s in sizes]
            rt60 = float(rng.uniform(*rts))
            for _ in range(20):  # a source (0.3-1.8 m high) and a microphone (1-2.5 m high) far enough apart
                src, mic = _point(rng, dim, (0.3, 1.8)), _point(rng, dim, (1.0, 2.5))
                if np.linalg.norm(np.subtract(src, mic)) >= MIN_DISTANCE:
                    break
            res = simulate(dim, rt60, src, mic, seed)
            if res is None:
                print(f"{t}/{i:03d}: RT60 {rt60:.2f} s not matched, left out", flush=True)
                continue
            h, measured = res
            sf.write(out / t / f"{i:03d}.wav", h / np.abs(h).max(), SR, subtype="FLOAT")
            records.append({"rir": f"{t}/{i:03d}", "type": t, "length_m": f"{dim[0]:.2f}",
                            "width_m": f"{dim[1]:.2f}", "height_m": f"{dim[2]:.2f}", "rt60_target_s": f"{rt60:.3f}",
                            "rt60_measured_s": f"{measured:.3f}",
                            "distance_m": f"{np.linalg.norm(np.subtract(src, mic)):.2f}"})
    with open(out / "rooms.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(records[0]))
        w.writeheader()
        w.writerows(records)
    return len(records)


__all__ = ["ROOM_TYPES", "build", "simulate"]
