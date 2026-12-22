"""Find the problems of a dataset and cut windows that contain none of them."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .checks import Masks, find_bad_timestamps, find_bad_values, find_time_breaks
from .runs import find_runs
from .settings import Settings, WindowSize

PROBLEM_COLUMNS = ["group", "channel", "problem", "start", "end", "start_row", "end_row", "rows"]
WINDOW_COLUMNS = ["window", "group", "start", "end", "start_row", "end_row"]


@dataclass(frozen=True)
class Report:
    problems: pd.DataFrame
    windows: pd.DataFrame
    summary: dict


def check(table: pd.DataFrame, settings: Settings) -> Report:
    problems, windows = [], []
    usable_rows = possible_windows = 0

    for name, group in _split_groups(table, settings):
        time = group[settings.time.column]
        breaks = find_time_breaks(time, settings.time)
        timestamps = find_bad_timestamps(time)
        values = {channel: find_bad_values(group[channel], limits, settings.missing_codes)
                  for channel, limits in settings.channels.items()}

        problems += _list_problems(name, time, breaks, timestamps, values)

        usable = ~_any([timestamps, *values.values()], len(group))
        spans = _cut_windows(usable, _any([breaks], len(group)), settings.windows)
        windows += [_describe(time, first, last, group=name) for first, last in spans]

        usable_rows += int(usable.sum())
        possible_windows += _count_windows(len(group), settings.windows)

    problems = pd.DataFrame(problems, columns=PROBLEM_COLUMNS)
    windows = pd.DataFrame(windows, columns=WINDOW_COLUMNS)
    windows["window"] = range(len(windows))
    summary = {
        "rows": len(table),
        "usable_rows": usable_rows,
        "windows_without_any_problem": possible_windows,
        "windows_kept": len(windows),
        "problems": {name: int(count) for name, count in problems.groupby("problem")["rows"].sum().items()},
    }
    return Report(problems, windows, summary)


def _split_groups(table: pd.DataFrame, settings: Settings):
    if settings.group_column is None:
        return [("all", table)]
    return table.groupby(settings.group_column, sort=False, dropna=False)


def _list_problems(group, time: pd.Series, breaks: Masks, timestamps: Masks, values: dict[str, Masks]) -> list[dict]:
    found = []
    for problem, mask in breaks.items():
        # A break lies between two rows, so it is reported from the row before it.
        found += [_describe(time, row - 1, row, group=group, channel="time", problem=problem, rows=1)
                  for row in np.flatnonzero(mask).tolist()]
    for channel, masks in {"time": timestamps, **values}.items():
        for problem, mask in masks.items():
            found += [_describe(time, first, last, group=group, channel=channel, problem=problem,
                                rows=last - first + 1)
                      for first, last in find_runs(mask)]
    return found


def _describe(time: pd.Series, first: int, last: int, **details) -> dict:
    return {"start": time.iloc[first], "end": time.iloc[last],
            "start_row": time.index[first], "end_row": time.index[last], **details}


def _any(masks: list[Masks], size: int) -> np.ndarray:
    result = np.zeros(size, dtype=bool)
    for problems in masks:
        for mask in problems.values():
            result |= mask
    return result


def _cut_windows(usable: np.ndarray, breaks: np.ndarray, size: WindowSize) -> list[tuple[int, int]]:
    return [(start, start + size.length - 1)
            for first, last in find_runs(usable, breaks)
            for start in range(first, last - size.length + 2, size.stride)]


def _count_windows(rows: int, size: WindowSize) -> int:
    return max(0, (rows - size.length) // size.stride + 1)
