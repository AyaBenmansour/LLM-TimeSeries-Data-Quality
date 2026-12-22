"""Turn a boolean mask into runs of consecutive rows."""
from __future__ import annotations

from collections.abc import Iterator

import numpy as np


def find_runs(mask: np.ndarray, breaks: np.ndarray | None = None) -> Iterator[tuple[int, int]]:
    """Yield (first, last) for each run of True. A run also stops before every True in ``breaks``."""
    if breaks is None:
        breaks = np.zeros(len(mask), dtype=bool)
    follows_previous = np.zeros(len(mask), dtype=bool)
    follows_previous[1:] = mask[1:] & mask[:-1] & ~breaks[1:]
    continues = np.append(follows_previous[1:], False)

    first = np.flatnonzero(mask & ~follows_previous)
    last = np.flatnonzero(mask & ~continues)
    yield from zip(first.tolist(), last.tolist())
