"""Cut a series into segments without problems, then the segments into windows.

Places are counted in records: a lost record and an empty cell both take one place. So a window always covers
the same duration, and a hole has the same size however it is stored.
"""
from __future__ import annotations

from bisect import bisect_right, insort
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from .runs import find_runs
from .settings import WindowSize


@dataclass(frozen=True)
class Series:
    """One series, for one channel or for all channels together. Every array has one item per row."""

    time: np.ndarray
    place: np.ndarray     # place of the row, counting the records lost before it
    cuts: np.ndarray      # a segment always stops before these rows
    rejected: np.ndarray  # a segment never contains these rows
    missing: np.ndarray   # these rows are holes


def count_places(gaps: np.ndarray, lost: np.ndarray) -> np.ndarray:
    # A gap shorter than one record is still a hole.
    return np.cumsum(1 + np.where(gaps, np.maximum(lost, 1), 0)) - 1


def find_segments(series: Series, size: WindowSize) -> list[tuple[int, int]]:
    """First and last row of each piece that is at least one window long. It starts and ends with a reading."""
    segments, used = [], []
    for first, last in _find_pieces(series, size):
        for start, end in _remove_used(series, size, first, last, used):
            insort(used, (series.time[start], series.time[end]))
            segments.append((start, end))
    return segments


def cut_windows(series: Series, first: int, last: int, size: WindowSize) -> Iterator[tuple[int, int, int]]:
    """First row, last row and number of missing readings of each window of a segment."""
    place = series.place[first:last + 1]
    readings = np.append(0, np.cumsum(~series.missing[first:last + 1]))
    starts = np.arange(place[0], place[-1] - size.length + 2, size.stride)
    begin = np.searchsorted(place, starts)
    stop = np.searchsorted(place, starts + size.length)
    missing = size.length - (readings[stop] - readings[begin])
    kept = missing <= size.max_missing_share * size.length + 1e-9
    yield from zip((first + begin[kept]).tolist(), (first + stop[kept] - 1).tolist(), missing[kept].tolist())


def count_windows(records: int, size: WindowSize) -> int:
    return max(0, (records - size.length) // size.stride + 1)


def _find_pieces(series: Series, size: WindowSize) -> Iterator[tuple[int, int]]:
    rows = np.flatnonzero(~(series.rejected | series.missing))
    if len(rows) == 0:
        return
    hole = np.diff(series.place[rows]) - 1
    cuts = np.cumsum(series.cuts)
    rejected = np.cumsum(series.rejected)
    stops = (hole > size.max_gap) | (np.diff(cuts[rows]) > 0) | (np.diff(rejected[rows]) > 0)
    for first, last in find_runs(np.ones(len(rows), dtype=bool), np.append(False, stops)):
        first, last = int(rows[first]), int(rows[last])
        if series.place[last] - series.place[first] + 1 >= size.length:
            yield first, last


def _remove_used(series: Series, size: WindowSize, first: int, last: int, used: list) -> Iterator[tuple[int, int]]:
    """After a step back in time, leave out the periods that an earlier segment already covers."""
    time = series.time[first:last + 1]
    free = np.ones(len(time), dtype=bool)
    # The used periods never overlap, so only the one that starts just before can still cover this segment.
    earliest = max(bisect_right(used, time[0], key=lambda period: period[0]) - 1, 0)
    for start, end in used[earliest:]:
        if start > time[-1]:
            break
        free &= (time < start) | (time > end)
    if free.all():
        yield first, last
        return
    rest = Series(time, series.place[first:last + 1], series.cuts[first:last + 1],
                  rejected=~free, missing=series.missing[first:last + 1])
    for start, end in _find_pieces(rest, size):
        yield first + start, first + end
