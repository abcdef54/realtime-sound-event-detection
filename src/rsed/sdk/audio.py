"""Audio at the adapter boundary. One frame contains one sample per channel."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterator

import numpy as np
from numpy.typing import NDArray


def _positive(value: int, name: str) -> None:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


@dataclass(frozen=True)
class AudioFormat:
    sample_rate: int
    channels: int = 1

    def __post_init__(self) -> None:
        _positive(self.sample_rate, "sample_rate")
        _positive(self.channels, "channels")


@dataclass(frozen=True, eq=False)
class Audio:
    """Borrowed PCM, native int16. Exposes a read-only (frames, channels) view."""
    samples: NDArray[np.int16]
    sample_rate: int

    def __post_init__(self) -> None:
        _positive(self.sample_rate, "sample_rate")
        data = self.samples
        if not isinstance(data, np.ndarray) or data.dtype != np.int16:
            raise TypeError("expected an int16 PCM array")
        if data.ndim not in (1, 2) or not data.size:
            raise ValueError("expected nonempty mono or (frames, channels) audio")
        view = data[:, None] if data.ndim == 1 else data.view()
        view.flags.writeable = False
        object.__setattr__(self, "samples", view)

    @property
    def format(self) -> AudioFormat:
        return AudioFormat(self.sample_rate, self.samples.shape[1])

    @property
    def duration_s(self) -> float:
        return len(self.samples) / self.sample_rate


class TailPolicy(Enum):
    ALIGN_END = "align_end"
    PAD = "pad"
    DROP = "drop"


@dataclass(frozen=True)
class Windowing:
    """Window and hop in frames at the detector rate. Padding is right-hand silence."""
    window_frames: int
    hop_frames: int
    tail: TailPolicy

    def __post_init__(self) -> None:
        _positive(self.window_frames, "window_frames")
        _positive(self.hop_frames, "hop_frames")
        if self.hop_frames > self.window_frames:
            raise ValueError("hop exceeds window")
        if not isinstance(self.tail, TailPolicy):
            raise ValueError("unknown tail policy")

    def starts(self, frames: int) -> Iterator[int]:
        """Complete hops, then at most one final window. Never pad an empty stream."""
        last = self.processed_frames(frames) - self.window_frames
        if last < 0:
            return
        yield from range(0, last + 1, self.hop_frames)
        if last % self.hop_frames:
            yield last

    def processed_frames(self, frames: int, *, final: bool = True) -> int:
        """End of the last model window, including any padding."""
        if type(frames) is not int or frames < 0:
            raise ValueError("expected a nonnegative frame count")
        tail = self.tail if final else TailPolicy.DROP
        if not frames or frames < self.window_frames:
            return self.window_frames if frames and tail != TailPolicy.DROP else 0
        remainder = (frames - self.window_frames) % self.hop_frames
        if tail == TailPolicy.DROP:
            return frames - remainder
        if tail == TailPolicy.PAD and remainder:
            return frames - remainder + self.hop_frames
        return frames
