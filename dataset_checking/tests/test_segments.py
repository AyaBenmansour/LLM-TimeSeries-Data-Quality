"""Gaps and segments."""
import numpy as np
import pandas as pd
import pytest

from fyp_checker.checker import check
from fyp_checker.settings import Limits, Settings, TimeAxis, SegmentRule


def make_settings(length=10, channels=None, tolerance="0s", **changes):
    max_gap = changes.pop("max_gap", 0)
    return Settings(file="d.csv", time=TimeAxis("time", "1min", tolerance), channels=channels or {"v": Limits(0, 1000)},
                    segments=SegmentRule(length, max_gap), **changes)


def make_table(rows=100, **columns):
    return pd.DataFrame({"time": pd.date_range("2020-01-01", periods=rows, freq="min"),
                         "v": np.arange(rows, dtype=float), **columns})


def rows_of(table):
    return table[["start_row", "end_row"]].values.tolist()


def test_a_period_is_used_only_once():
    table = pd.concat([make_table(70), make_table(50)], ignore_index=True)
    table.loc[70:, "time"] += pd.Timedelta("50min30s")
    report = check(table, make_settings())
    assert rows_of(report.segments) == [[0, 69], [89, 119]]
    assert report.segments.loc[1, "start"] > report.segments.loc[0, "end"]


def test_parts_in_the_wrong_order_are_both_kept():
    table = make_table()
    table["time"] = [*table["time"][50:], *table["time"][:50]]
    assert rows_of(check(table, make_settings()).segments) == [[0, 49], [50, 99]]


def test_unreadable_time_does_not_hide_a_gap():
    table = make_table(20)
    table.loc[10:, "time"] += pd.Timedelta("1D")
    table.loc[10, "time"] = pd.NaT
    problems = check(table, make_settings(length=5)).problems.set_index("problem")
    assert problems.loc["gap", ["start_row", "end_row", "lost_records"]].tolist() == [9, 11, 1440]


def test_unreadable_time_alone_is_not_a_gap():
    table = make_table(20)
    table.loc[10, "time"] = pd.NaT
    assert check(table, make_settings(length=5)).summary["problems"] == {"invalid_timestamp": 1}


def test_lost_records_are_counted():
    report = check(make_table().drop(index=[50]).reset_index(drop=True), make_settings())
    assert report.summary["lost_records"] == 1
    month = make_table()
    month.loc[50:, "time"] += pd.Timedelta("30D")
    assert check(month, make_settings()).summary["lost_records"] == 30 * 24 * 60


@pytest.mark.parametrize("stored_as", ["empty cells", "lost records", "both"])
@pytest.mark.parametrize("max_gap, segments", [(0, 2), (3, 2), (4, 1)])
def test_small_holes_may_stay_inside(stored_as, max_gap, segments):
    table = make_table()
    hole = {"empty cells": ([42, 43, 44, 45], []), "lost records": ([], [42, 43, 44, 45]),
            "both": ([42, 43], [44, 45])}[stored_as]
    table.loc[hole[0], "v"] = np.nan
    report = check(table.drop(index=hole[1]).reset_index(drop=True), make_settings(max_gap=max_gap))
    assert len(report.segments) == segments
    if segments == 1:
        assert report.segments.loc[0, ["readings", "missing"]].tolist() == [96, 4]
        assert (report.summary["readings_in_segments"], report.summary["missing_in_segments"]) == (96, 4)


def test_unlimited_gap_never_cuts_at_a_hole():
    table = make_table()
    table.loc[20:79, "v"] = np.nan
    assert len(check(table, make_settings(max_gap=59)).segments) == 2
    assert len(check(table, make_settings(max_gap="unlimited")).segments) == 1
    table.loc[90, "v"] = -5  # a wrong value still does
    assert rows_of(check(table, make_settings(length=5, max_gap="unlimited")).segments) == [[0, 89], [91, 99]]


def test_length_counts_real_readings():
    table = make_table(12)
    table.loc[1:10, "v"] = np.nan  # 12 minutes, but only 2 readings
    assert len(check(table, make_settings(length=3, max_gap="unlimited")).segments) == 0
    assert len(check(table, make_settings(length=2, max_gap="unlimited")).segments) == 1


@pytest.mark.parametrize("value", [-5, np.inf, "err"])
def test_a_wrong_value_always_cuts(value):
    table = make_table().astype({"v": object})
    table.loc[50, "v"] = value
    assert rows_of(check(table, make_settings(max_gap=5)).segments) == [[0, 49], [51, 99]]


def test_publisher_flags():
    table = make_table(quality=0)
    table.loc[50, "quality"] = 2
    table.loc[60, ["v", "quality"]] = [np.nan, 9]
    channels = {"v": Limits(0, 1000, flag="quality", accepted_flags=[0, 1])}
    report = check(table, make_settings(channels=channels))
    assert report.summary["problems"] == {"missing": 1, "rejected_by_flag": 1}


def test_channels_together_or_apart():
    table = make_table(empty=np.nan)
    channels = {"v": Limits(0, 1000), "empty": Limits(0, 1)}
    assert check(table, make_settings(channels=channels)).summary["segments"] == 0
    report = check(table, make_settings(channels=channels, channels_together=False))
    assert report.segments["channel"].tolist() == ["v"]
    assert report.summary["problems_by_channel"] == {"empty": {"missing": 100}}


def test_newest_first_gives_a_warning():
    warnings = check(make_table()[::-1].reset_index(drop=True), make_settings()).summary["warnings"]
    assert any("newest first" in text for text in warnings)


def random_table(random, rows=150):
    table = make_table(rows)
    table.loc[random.random(rows) < 0.08, "v"] = np.nan
    table.loc[random.random(rows) < 0.01, "v"] = -1
    table = table[random.random(rows) > 0.05]
    if random.random() < 0.3:  # a step back in time
        at = int(random.integers(20, len(table) - 20))
        table.iloc[at:, 0] -= pd.Timedelta(minutes=int(random.integers(1, 40)), seconds=30)
    if random.random() < 0.3:
        table.iloc[int(random.integers(len(table))), 0] = pd.NaT
    return table.reset_index(drop=True)


@pytest.mark.parametrize("seed", range(150))
def test_rules_hold_on_random_tables(seed):
    """A slow reading of the rules, minute by minute, on tables with every kind of hole."""
    random = np.random.default_rng(seed)
    table = random_table(random)
    max_gap = random.choice([0, 1, 3, 5, 50, "unlimited"]).item()
    max_gap = max_gap if max_gap == "unlimited" else int(max_gap)
    longest = np.inf if max_gap == "unlimited" else max_gap
    report = check(table, make_settings(max_gap=max_gap))
    minute = pd.Timedelta("1min")
    taken = []
    for segment in report.segments.itertuples():
        part = table.loc[segment.start_row:segment.end_row]
        assert (part["time"].diff().iloc[1:] > pd.Timedelta(0)).all()
        assert not (part["v"] < 0).any()
        readings = part.loc[part["v"].notna(), "time"]
        assert readings.iloc[[0, -1]].tolist() == [segment.start, segment.end]
        assert (readings.diff().iloc[1:] / minute <= longest + 1).all()
        assert segment.readings == len(readings) >= 10
        assert segment.missing == round((segment.end - segment.start) / minute) + 1 - len(readings)
        taken.append((segment.start, segment.end))
    taken.sort()
    assert all(end < start for (_, end), (start, _) in zip(taken, taken[1:]))
