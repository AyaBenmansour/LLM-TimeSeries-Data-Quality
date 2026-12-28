import numpy as np
import pandas as pd
import pytest

from fyp_checker.checker import check
from fyp_checker.reader import read_table
from fyp_checker.settings import Limits, Settings, TimeAxis, SegmentRule


def make_settings(length=4, **changes):
    options = dict(file="data.csv", time=TimeAxis("time", "1h"), channels={"power": Limits(0, 100)},
                   segments=SegmentRule(length))
    return Settings(**{**options, **changes})


def make_table(rows=12, **changes):
    table = pd.DataFrame({"time": pd.date_range("2026-01-01", periods=rows, freq="h"),
                          "power": np.arange(rows, dtype=float)})
    return table.assign(**changes)


def problems_of(report):
    return report.summary["problems"]


def segment_rows(report):
    return list(zip(report.segments["start_row"], report.segments["end_row"]))


def test_clean_data_has_no_problem():
    report = check(make_table(), make_settings())
    assert problems_of(report) == {}
    assert segment_rows(report) == [(0, 11)]


@pytest.mark.parametrize("value, problem", [
    (-1, "impossible_value"), (101, "impossible_value"), (np.nan, "missing"), (-9999, "missing"),
    (np.inf, "infinite"), ("abc", "not_a_number"), ("?", "missing"),
])
def test_bad_value_is_reported_and_never_in_a_segment(value, problem):
    table = make_table().astype({"power": object})
    table.loc[5, "power"] = value
    report = check(table, make_settings(missing_codes=[-9999, "?"]))
    assert problems_of(report) == {problem: 1}
    assert report.problems.loc[0, ["start_row", "end_row"]].tolist() == [5, 5]
    assert segment_rows(report) == [(0, 4), (6, 11)]


def test_limits_are_accepted_values():
    table = make_table()
    table.loc[[2, 3], "power"] = [0, 100]
    assert problems_of(check(table, make_settings())) == {}


def test_no_segment_crosses_a_gap():
    report = check(make_table().drop(index=[5]).reset_index(drop=True), make_settings())
    assert problems_of(report) == {"gap": 1}
    assert segment_rows(report) == [(0, 4), (5, 10)]


def test_duplicate_timestamps_are_excluded():
    table = make_table()
    table.loc[5, "time"] = table.loc[4, "time"]
    report = check(table, make_settings())
    assert problems_of(report)["duplicate_timestamp"] == 2
    assert segment_rows(report) == [(0, 3), (6, 11)]


def test_invalid_timestamp_is_excluded():
    table = make_table()
    table.loc[5, "time"] = pd.NaT
    report = check(table, make_settings())
    assert problems_of(report) == {"invalid_timestamp": 1}
    assert segment_rows(report) == [(0, 4), (6, 11)]


def test_no_segment_crosses_a_step_back_in_time():
    table = make_table()
    table["time"] = [*table["time"][6:], *table["time"][:6]]
    report = check(table, make_settings())
    assert problems_of(report) == {"out_of_order": 1}
    assert segment_rows(report) == [(0, 5), (6, 11)]


def test_tolerance_accepts_small_irregularities():
    table = make_table()
    table.loc[5, "time"] += pd.Timedelta("2min")
    assert problems_of(check(table, make_settings())) == {"gap": 1, "irregular_step": 1}
    tolerant = make_settings(time=TimeAxis("time", "1h", tolerance="5min"))
    assert problems_of(check(table, tolerant)) == {}


def test_groups_are_checked_separately():
    table = pd.concat([make_table(5).assign(node="a"), make_table(5).assign(node="b")])
    table = table.sort_values("time", kind="stable", ignore_index=True)
    report = check(table, make_settings(group_column="node"))
    assert problems_of(report) == {}
    assert report.segments["group"].tolist() == ["a", "b"]


def test_a_problem_in_one_channel_excludes_the_row():
    table = make_table(wind=1.0)
    table.loc[5, "wind"] = -3
    report = check(table, make_settings(channels={"power": Limits(0, 100), "wind": Limits(min=0)}))
    assert segment_rows(report) == [(0, 4), (6, 11)]


@pytest.mark.parametrize("suffix", [".csv", ".parquet", ".nc"])
def test_reader_gives_the_same_table_for_every_format(tmp_path, suffix):
    if suffix == ".nc":
        pytest.importorskip("xarray")
        pytest.importorskip("netCDF4")
    path = tmp_path / f"data{suffix}"
    table = make_table(unused=1)
    if suffix == ".csv":
        table.to_csv(path, index=False)
    elif suffix == ".parquet":
        table.to_parquet(path)
    else:
        table.set_index("time").to_xarray().to_netcdf(path)
    result = read_table(path, make_settings())
    pd.testing.assert_frame_equal(result, make_table(), check_dtype=False)


def test_reader_accepts_decimal_commas(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("time;power\n01/02/2026 00:00;1,5\n01/02/2026 01:00;?\n", encoding="utf-8")
    settings = make_settings(time=TimeAxis("time", "1h", format="%d/%m/%Y %H:%M"), missing_codes=["?"],
                             read_options={"sep": ";", "decimal": ","})
    table = read_table(path, settings)
    assert table["time"].iloc[0] == pd.Timestamp("2026-02-01")
    assert problems_of(check(table, settings)) == {"missing": 1}


def test_wrong_settings_are_refused():
    with pytest.raises(ValueError):
        Limits(5, 1)
    with pytest.raises(ValueError):
        TimeAxis("time", "1h", tolerance="2h")
