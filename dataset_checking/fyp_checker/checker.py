"""Find the problems of a dataset, and the segments and windows that contain none of them."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .checks import Masks, find_bad_timestamps, find_bad_values, find_time_breaks, previous_readable
from .runs import find_runs
from .segments import Series, count_places, count_windows, cut_windows, find_segments
from .settings import Settings

PLACE_COLUMNS = ["start", "end", "start_row", "end_row"]
PROBLEM_COLUMNS = ["group", "channel", "problem", *PLACE_COLUMNS, "rows", "lost_records"]
SEGMENT_COLUMNS = ["segment", "group", "channel", *PLACE_COLUMNS, "readings", "missing"]
WINDOW_COLUMNS = ["window", "segment", "group", "channel", *PLACE_COLUMNS, "missing"]
ALL_CHANNELS = "all"


@dataclass(frozen=True)
class Report:
    problems: pd.DataFrame
    segments: pd.DataFrame
    windows: pd.DataFrame
    summary: dict


def check(table: pd.DataFrame, settings: Settings) -> Report:
    if settings.segments is not None:
        from .regions import check_regions
        return check_regions(table, settings)
    problems, segments, windows = [], [], []
    possible_windows = segment_count = 0
    usable_rows = dict.fromkeys([ALL_CHANNELS, *settings.channels], 0)
    steps_back = 0

    for name, group in _split_groups(table, settings):
        time = group[settings.time.name]
        breaks, lost = find_time_breaks(time, settings.time)
        timestamps = find_bad_timestamps(time)
        values = {channel: find_bad_values(group[channel], limits, settings.missing_codes,
                                           group[limits.flag] if limits.flag else None)
                  for channel, limits in settings.channels.items()}
        problems += _list_problems(name, time, breaks, lost, timestamps, values)
        steps_back += int(breaks["out_of_order"].sum())

        bad_time = _any(timestamps, len(group))
        bad_values = {channel: _any(masks, len(group)) for channel, masks in values.items()}
        bad_values[ALL_CHANNELS] = np.logical_or.reduce(list(bad_values.values()))
        for channel, bad in bad_values.items():
            usable_rows[channel] += int((~bad & ~bad_time).sum())

        for channel in [ALL_CHANNELS] if settings.channels_together else settings.channels:
            chosen = values if channel == ALL_CHANNELS else {channel: values[channel]}
            series = _make_series(time, breaks, lost, bad_time, chosen)
            possible_windows += count_windows(int(series.place[-1]) + 1, settings.windows)
            for first, last in find_segments(series, settings.windows):
                place = {"segment": segment_count, "group": name, "channel": channel}
                missing = series.missing[first:last + 1]
                readings = len(missing) - int(missing.sum())
                length = int(series.place[last] - series.place[first]) + 1
                segments.append(_describe(time, first, last, **place, readings=readings, missing=length - readings))
                windows += [_describe(time, start, end, **place, missing=absent)
                            for start, end, absent in cut_windows(series, first, last, settings.windows)]
                segment_count += 1

    problems = pd.concat(problems, ignore_index=True) if problems else pd.DataFrame(columns=PROBLEM_COLUMNS)
    segments = pd.DataFrame(segments, columns=SEGMENT_COLUMNS)
    windows = pd.DataFrame(windows, columns=WINDOW_COLUMNS)
    windows["window"] = range(len(windows))
    # With a stride longer than a window, cutting the series can give more windows than an uncut one.
    comparable = settings.windows.stride <= settings.windows.length
    summary = {
        "rows": len(table),
        "usable_rows": usable_rows.pop(ALL_CHANNELS),
        "usable_rows_by_channel": usable_rows,
        "lost_records": int(problems["lost_records"].sum()),
        "windows_if_no_problem": possible_windows if comparable else None,
        "windows_kept": len(windows),
        "segments": len(segments),
        "problems": _count(problems),
        "problems_by_channel": {str(channel): _count(part)
                                for channel, part in problems.groupby("channel", sort=False)},
        "warnings": _find_warnings(settings, len(table), len(windows), steps_back),
    }
    return Report(problems, segments, windows, summary)


def _split_groups(table: pd.DataFrame, settings: Settings):
    if settings.group_column is None:
        return [("all", table)]
    return table.groupby(settings.group_column, sort=False, dropna=False)


def _make_series(time: pd.Series, breaks: Masks, lost: np.ndarray, bad_time: np.ndarray,
                 values: dict[str, Masks]) -> Series:
    missing = np.logical_or.reduce([masks["missing"] for masks in values.values()])
    wrong = np.logical_or.reduce([mask for masks in values.values()
                                  for problem, mask in masks.items() if problem != "missing"])
    return Series(time=time.dt.tz_localize(None).to_numpy(),
                  place=count_places(breaks["gap"], lost),
                  cuts=breaks["irregular_step"] | breaks["out_of_order"],
                  rejected=bad_time | wrong,
                  missing=missing)


def _list_problems(group, time: pd.Series, breaks: Masks, lost: np.ndarray, timestamps: Masks,
                   values: dict[str, Masks]) -> list[pd.DataFrame]:
    found = []
    previous = previous_readable(time)
    for problem, mask in breaks.items():
        # A break lies between two rows, so it is reported from the last readable row before it.
        rows = np.flatnonzero(mask)
        found.append(_make_table(time, previous[rows], rows, group=group, channel="time", problem=problem,
                                 rows=1, lost_records=lost[rows]))
    for channel, masks in {"time": timestamps, **values}.items():
        for problem, mask in masks.items():
            runs = np.array(list(find_runs(mask)), dtype=int).reshape(-1, 2)
            found.append(_make_table(time, runs[:, 0], runs[:, 1], group=group, channel=channel, problem=problem,
                                     rows=runs[:, 1] - runs[:, 0] + 1, lost_records=0))
    return [table for table in found if len(table)]


def _make_table(time: pd.Series, first: np.ndarray, last: np.ndarray, **details) -> pd.DataFrame:
    table = pd.DataFrame({"start": time.iloc[first].array, "end": time.iloc[last].array,
                          "start_row": time.index[first], "end_row": time.index[last]})
    return table.assign(**details)[PROBLEM_COLUMNS]


def _describe(time: pd.Series, first: int, last: int, **details) -> dict:
    return {"start": time.iloc[first], "end": time.iloc[last],
            "start_row": time.index[first], "end_row": time.index[last], **details}


def _any(masks: Masks, size: int) -> np.ndarray:
    return np.logical_or.reduce([np.zeros(size, dtype=bool), *masks.values()])


def _count(problems: pd.DataFrame) -> dict[str, int]:
    return {str(name): int(count) for name, count in problems.groupby("problem")["rows"].sum().items()}


def _find_warnings(settings: Settings, rows: int, windows: int, steps_back: int) -> list[str]:
    warnings = []
    if unlimited := [name for name, limits in settings.channels.items() if limits.is_empty]:
        warnings.append(f"no min and no max, so no value is impossible: {', '.join(unlimited)}")
    if steps_back * 2 > rows:
        warnings.append("time goes back at most rows: the file seems sorted newest first, sort it before checking")
    if windows == 0:
        warnings.append("no window is kept: look at problems.csv, and at interval, tolerance and length")
    return warnings
