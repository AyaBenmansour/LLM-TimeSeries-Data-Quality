"""Vectorized, deterministic screening primitives.

All functions operate on one *group* (a single continuous recording unit: a file, a simulation run,
a building meter table, an XES stream) that has already been sorted by time. ``boundary[i]`` is
True when row ``i`` must not be connected to row ``i-1`` (group start, recording gap, invalid or
duplicated timestamp). No primitive ever compares values across a boundary.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MAD_TO_SIGMA = 1.4826


def runs(mask: np.ndarray, boundary: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Inclusive (start, end) indices of True runs in a 1-D mask, split at boundaries."""
    mask = np.asarray(mask, dtype=bool)
    n = mask.size
    if n == 0:
        return np.empty(0, int), np.empty(0, int)
    b = np.zeros(n, bool) if boundary is None else np.asarray(boundary, bool)
    prev = np.r_[False, mask[:-1]]
    nxt = np.r_[mask[1:], False]
    nxt_b = np.r_[b[1:], True]
    starts = np.flatnonzero(mask & (~prev | b))
    ends = np.flatnonzero(mask & (~nxt | nxt_b))
    return starts, ends


def expand_runs(n: int, starts: np.ndarray, ends: np.ndarray) -> np.ndarray:
    """Boolean mask covering [start, end] for each run (vectorized via a difference array)."""
    d = np.zeros(n + 1, np.int64)
    np.add.at(d, starts, 1)
    np.add.at(d, ends + 1, -1)
    return np.cumsum(d[:-1]) > 0


def dilate(mask: np.ndarray, margin: int) -> np.ndarray:
    """Extend True regions by ``margin`` rows on both sides (1-D or column-wise 2-D)."""
    if margin <= 0 or not mask.any():
        return mask
    m = np.asarray(mask, bool)
    k = np.ones(2 * margin + 1)
    if m.ndim == 1:
        return np.convolve(m.astype(float), k, mode="same") > 0
    return np.column_stack([np.convolve(m[:, j].astype(float), k, mode="same") > 0 for j in range(m.shape[1])])


def equal_to_previous(x: np.ndarray, boundary: np.ndarray) -> np.ndarray:
    """eq[i] is True when x[i] == x[i-1], both finite, and i is not a boundary (1-D or 2-D)."""
    eq = np.zeros(x.shape, bool)
    if x.shape[0] < 2:
        return eq
    fin = np.isfinite(x)
    same = (x[1:] == x[:-1]) & fin[1:] & fin[:-1]
    if x.ndim == 1:
        eq[1:] = same & ~boundary[1:]
    else:
        eq[1:] = same & ~boundary[1:, None]
    return eq


def persistence_runs(eq: np.ndarray, t: np.ndarray, boundary: np.ndarray, min_points: int,
                     min_duration_s: float) -> tuple[np.ndarray, np.ndarray]:
    """Runs of unchanged values. ``eq`` marks rows equal to their predecessor; a run of eq over
    rows a..b means rows a-1..b are constant (b-a+2 points). Returns covering (start, end)."""
    s, e = runs(eq, boundary)
    if s.size == 0:
        return s, e
    s0 = s - 1
    npts = e - s0 + 1
    dur = t[e] - t[s0]
    ok = (npts >= min_points) & np.isfinite(dur) & (dur >= min_duration_s)
    return s0[ok], e[ok]


def robust_center_scale(x: np.ndarray) -> tuple[float, float]:
    x = x[np.isfinite(x)]
    if x.size == 0:
        return float("nan"), float("nan")
    med = float(np.median(x))
    return med, float(MAD_TO_SIGMA * np.median(np.abs(x - med)))


def within_group_diffs(x: np.ndarray, boundary: np.ndarray) -> np.ndarray:
    """First differences that do not cross boundaries (NaN elsewhere)."""
    d = np.full(x.shape, np.nan)
    if x.shape[0] > 1:
        d[1:] = x[1:] - x[:-1]
        if x.ndim == 1:
            d[1:][boundary[1:]] = np.nan
        else:
            d[1:][boundary[1:]] = np.nan
    return d


def rolling(frame: pd.DataFrame, window: int, how: str, center: bool = True,
            min_periods: int | None = None) -> np.ndarray:
    r = frame.rolling(window, center=center, min_periods=min_periods or max(3, window // 2))
    return getattr(r, how)().to_numpy(dtype=float)


def forward_rolling(frame: pd.DataFrame, window: int, how: str, min_periods: int) -> np.ndarray:
    """Statistic over rows [i, i+window-1] (computed on the reversed frame)."""
    rev = frame.iloc[::-1].reset_index(drop=True)
    out = getattr(rev.rolling(window, min_periods=min_periods), how)().to_numpy(dtype=float)
    return out[::-1]


def backward_rolling(frame: pd.DataFrame, window: int, how: str, min_periods: int) -> np.ndarray:
    """Statistic over rows [i-window, i-1]."""
    out = getattr(frame.rolling(window, min_periods=min_periods), how)().to_numpy(dtype=float)
    shifted = np.full(out.shape, np.nan)
    shifted[1:] = out[:-1]
    return shifted


def local_peaks(score: np.ndarray, threshold: float, separation: int) -> np.ndarray:
    """Column-wise non-maximum suppression: True where score > threshold and score is the
    maximum within +/- separation rows."""
    s = np.where(np.isfinite(score), score, -np.inf)
    frame = pd.DataFrame(s)
    roll_max = frame.rolling(2 * separation + 1, center=True, min_periods=1).max().to_numpy()
    return (s > threshold) & (s >= roll_max)


def isolated_spikes(x: np.ndarray, boundary: np.ndarray, sigma_diff: np.ndarray, k: float,
                    return_ratio: float = 0.5) -> tuple[np.ndarray, np.ndarray]:
    """Single-point excursions: x[i] departs from both neighbours by > k*sigma_diff in the same
    direction, and the neighbours agree with each other (|x[i+1]-x[i-1]| < return_ratio*excursion)."""
    n = x.shape[0]
    mask = np.zeros(x.shape, bool)
    score = np.full(x.shape, np.nan)
    if n < 3:
        return mask, score
    a, b, c = x[:-2], x[1:-1], x[2:]
    up, down = b - a, b - c
    exc = np.minimum(np.abs(up), np.abs(down))
    same_dir = np.sign(up) == np.sign(down)
    back = np.abs(c - a)
    sd = np.where(sigma_diff > 0, sigma_diff, np.nan)
    sc = exc / sd
    ok = same_dir & (sc > k) & (back < return_ratio * exc)
    nb = boundary[1:-1] | boundary[2:]
    if x.ndim == 2:
        nb = nb[:, None]
    ok &= ~nb
    ok &= np.isfinite(a) & np.isfinite(b) & np.isfinite(c)
    mask[1:-1] = ok
    score[1:-1] = np.where(ok, sc, np.nan)
    return mask, score
