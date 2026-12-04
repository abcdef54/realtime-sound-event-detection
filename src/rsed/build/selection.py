"""Which windows of a rendered dataset part a build reads, declared by whoever reads them (Composite).

Every training set and every site declares, per part, the windows it reads; `extract` runs the feature model on the
union of those windows only (CochlScene Train background: about half of the 547,695 windows), and on nothing that is
already cached.

  AllWindows        every window of the part
  Scenes            the windows of the rows recorded in these scenes (whole rows: the decision rules need them in order)
  BackgroundSample  the fixed N_BACKGROUND windows the heads train on (rsed.build.data.background_sample)
  Union             the windows any of its members selects
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np


class WindowSelection(ABC):
    """A set of windows of a part, as a boolean mask over the part's window table (`data.manifest(part)`)."""

    @abstractmethod
    def mask(self, m: SimpleNamespace) -> np.ndarray:
        """(W,) bool over the windows of the manifest m."""

    def __or__(self, other: "WindowSelection") -> "WindowSelection":
        return union(self, other)


@dataclass(frozen=True)
class AllWindows(WindowSelection):
    def mask(self, m):
        return np.ones(len(m.row), bool)


@dataclass(frozen=True)
class Scenes(WindowSelection):
    scenes: tuple[str, ...]

    def mask(self, m):
        return np.array([r.scene in self.scenes for r in m.rows], bool)[m.row]


@dataclass(frozen=True)
class BackgroundSample(WindowSelection):
    def mask(self, m):
        from .data import background_sample
        out = np.zeros(len(m.row), bool)
        out[background_sample(len(m.row))] = True
        return out


@dataclass(frozen=True)
class Union(WindowSelection):
    members: tuple[WindowSelection, ...]

    def mask(self, m):
        out = np.zeros(len(m.row), bool)
        for s in self.members:
            out |= s.mask(m)
        return out


def union(*selections: WindowSelection) -> WindowSelection:
    """The smallest equivalent selection: AllWindows absorbs everything, scenes merge, duplicates and nesting go."""
    flat: list[WindowSelection] = []
    for s in selections:
        flat.extend(s.members if isinstance(s, Union) else (s,))
    if any(isinstance(s, AllWindows) for s in flat):
        return AllWindows()
    scenes = sorted({c for s in flat if isinstance(s, Scenes) for c in s.scenes})
    rest = list(dict.fromkeys(s for s in flat if not isinstance(s, Scenes)))
    out = ([Scenes(tuple(scenes))] if scenes else []) + rest
    return out[0] if len(out) == 1 else Union(tuple(out))
