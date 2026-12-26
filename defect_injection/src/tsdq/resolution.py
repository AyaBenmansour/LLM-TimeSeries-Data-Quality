"""Store injected values the way the sensor stores its own.

A corrupted value with more decimals than the sensor writes, or between two levels
the sensor can output, can be found without looking at the signal. `detect_grid`
learns the storage from clean values and `quantize` applies it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MAX_DECIMALS = 9


@dataclass(frozen=True)
class Grid:
    """decimals: written decimals, or None. levels: complete ladder of output levels, or None."""

    step: float
    decimals: int | None
    levels: np.ndarray | None
    float32: bool

    def describe(self) -> dict:
        kind = "levels" if self.levels is not None else "decimals" if self.decimals is not None else "float32"
        return {"kind": kind, "step": self.step or None, "decimals": self.decimals}


def _written(y, decimals, float32):
    if decimals is not None:
        return np.round(y, decimals)
    return y.astype(np.float32).astype(float) if float32 else y


def detect_grid(values) -> Grid | None:
    """Return the storage of a clean series, or None when no rounding is visible.

    Levels are used when readings repeat (four or more per level on average) and the
    levels are clearly further apart than the last written digit. Levels that never
    occurred between two observed ones are filled in with the typical step.
    """
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return None
    decimals = next((d for d in range(MAX_DECIMALS + 1) if np.array_equal(np.round(x, d), x)), None)
    # Single-precision values that went through a text file differ in the last digit.
    float32 = decimals is None and np.mean(x.astype(np.float32).astype(float) == x) >= .5
    levels = np.unique(x)
    unit = 10.**-decimals if decimals is not None else 0.
    gaps = np.diff(levels)
    twins = 4 * np.spacing(np.abs(levels[1:]).astype(np.float32)).astype(float) if float32 else 0.
    apart = gaps > twins
    if apart.any() and len(x) >= 4 * (1 + apart.sum()):
        step = float(np.median(gaps[apart]))
        if step > 3 * unit * (1 + 1e-9) and step > 0:
            missing = np.maximum(1, np.round(gaps / step)).astype(int)
            position = np.r_[0, np.cumsum(missing)]
            ladder = np.interp(np.arange(position[-1] + 1), position, levels)
            ladder = _written(ladder, decimals, float32)
            ladder[position] = levels
            return Grid(step, decimals, ladder, float32)
    if decimals is None and not float32:
        return None
    return Grid(unit, decimals, None, float32)


def quantize(values, grid: Grid | None, *, clean=None) -> np.ndarray:
    """Nearest storable value. Entries equal to `clean` stay exactly as recorded."""
    y = np.asarray(values, dtype=float)
    if grid is None:
        return y
    stored = y
    if grid.levels is not None:
        ladder = grid.levels
        right = np.clip(np.searchsorted(ladder, y), 1, len(ladder) - 1)
        inside = np.where(y - ladder[right - 1] <= ladder[right] - y, ladder[right - 1], ladder[right])
        edge = np.where(y > ladder[-1], ladder[-1], ladder[0])
        beyond = edge + np.round((y - edge) / grid.step) * grid.step
        stored = np.where((y > ladder[-1]) | (y < ladder[0]), beyond, inside)
        stored = np.where(np.isnan(y), np.nan, stored)
    stored = _written(stored, grid.decimals, grid.float32)
    return stored if clean is None else np.where(y == clean, y, stored)
