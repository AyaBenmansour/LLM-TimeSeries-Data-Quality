"""Settings, reading and command line. Each test writes a small file and checks it like a user would."""
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest

from fyp_checker.__main__ import main
from fyp_checker.checker import check
from fyp_checker.reader import ReadError, find_files, read_table
from fyp_checker.settings import SettingsError, load_settings

TIMES = pd.date_range("2020-01-01", periods=100, freq="min")
SETTINGS = """
file: data.csv
time: {column: time, interval: 1min}
channels: {v: {min: 0, max: 1000}}
segments: {min_length: 10}
"""


@pytest.fixture
def run(tmp_path):
    """Check a CSV text (or the files already written) with SETTINGS, where some lines are replaced."""
    def run(text=None, **changes):
        lines = dict(line.split(": ", 1) for line in SETTINGS.strip().splitlines()) | changes
        (tmp_path / "s.yaml").write_text("\n".join(f"{key}: {value}" for key, value in lines.items()))
        if text is not None:
            (tmp_path / "data.csv").write_text(text, encoding="utf-8")
        settings = load_settings(tmp_path / "s.yaml")
        table = read_table(find_files(tmp_path, settings), settings)
        return table, check(table, settings)
    return run


def rows_of(report):
    return report.segments[["start_row", "end_row"]].values.tolist()


def csv(times, values, sep=",", header="time,v"):
    return "\n".join([header.replace(",", sep), *(f"{time}{sep}{value}" for time, value in zip(times, values))])


# Times

def test_day_and_month_are_never_guessed(run):
    days = pd.date_range("2020-02-03", periods=100).strftime("%d/%m/%Y")
    with pytest.raises(ReadError, match="time.format"):
        run(csv(days, range(100)), time="{column: time, interval: 1d}")
    table, report = run(csv(days, range(100)), time='{column: time, interval: 1d, format: "%d/%m/%Y"}')
    assert table["time"].iloc[0] == pd.Timestamp("2020-02-03")
    assert report.summary["problems"] == {}


def test_mixed_format_is_refused(run):
    with pytest.raises(SettingsError, match="guesses"):
        run(csv(TIMES, range(100)), time="{column: time, interval: 1min, format: mixed}")


def test_fractions_of_a_second_are_read(run):
    times = [str(time) for time in TIMES]
    times[3] += ".250"
    table, report = run(csv(times, range(100)), time="{column: time, interval: 1min, tolerance: 1s}")
    assert table["time"].iloc[3] == pd.Timestamp("2020-01-01 00:03:00.250")
    assert rows_of(report) == [[0, 99]]


@pytest.mark.parametrize("interval", ["60", "'60'", "1:00:00", "abc"])
def test_interval_needs_a_unit(run, interval):
    with pytest.raises(SettingsError, match="interval"):
        run(csv(TIMES, range(100)), time=f"{{column: time, interval: {interval}}}")


@pytest.mark.parametrize("unit, factor", [("s", 1), ("ms", 1_000), ("us", 1_000_000)])
def test_times_stored_as_numbers(run, unit, factor):
    numbers = [(1577836800 + 60 * row) * factor for row in range(100)]
    with pytest.raises(ReadError, match="time.unit"):
        run(csv(numbers, range(100)))
    table, report = run(csv(numbers, range(100)), time=f"{{column: time, interval: 1min, unit: {unit}}}")
    assert table["time"].iloc[0] == pd.Timestamp("2020-01-01")
    assert rows_of(report) == [[0, 99]]


def test_fractional_unix_seconds_stay_regular(run):
    numbers = [f"{1577836800 + row / 10:.1f}" for row in range(100)]
    _, report = run(csv(numbers, range(100)), time="{column: time, interval: 100ms, unit: s}")
    assert report.summary["problems"] == {}


def test_numbers_with_a_format(run):
    days = pd.date_range("2020-02-03", periods=100).strftime("%Y%m%d")
    table, _ = run(csv(days, range(100)), time='{column: time, interval: 1d, format: "%Y%m%d"}')
    assert table["time"].iloc[0] == pd.Timestamp("2020-02-03")


def test_offset_that_changes_is_converted_to_utc(run):
    times = pd.date_range("2020-03-29 00:30", periods=100, freq="min", tz="UTC").tz_convert("Europe/Berlin")
    texts = [time.isoformat(" ") for time in times]
    assert {text[-6:] for text in texts} == {"+01:00", "+02:00"}
    table, report = run(csv(texts, range(100)))
    assert table["time"].iloc[0] == pd.Timestamp("2020-03-29 00:30", tz="UTC")
    assert report.summary["problems"] == {}


def test_times_with_and_without_offset_are_not_mixed(run):
    texts = [f"{time}+01:00" if row < 50 else str(time) for row, time in enumerate(TIMES)]
    with pytest.raises(ReadError, match="offset"):
        run(csv(texts, range(100)))


def test_date_and_time_in_two_columns(run):
    text = "\n".join(["day time v", *(f"{time:%Y-%m-%d %H:%M:%S} {row}" for row, time in enumerate(TIMES))])
    table, report = run(text, time="{column: [day, time], interval: 1min}", read_options='{sep: " "}')
    assert table["day time"].tolist() == TIMES.tolist()
    assert rows_of(report) == [[0, 99]]


# Values

@pytest.mark.parametrize("codes", ["-9999", "[-9999]", '["-9999"]', '"-9999"', '["-9999.0", "?"]'])
def test_missing_code_as_number_or_text(run, codes):
    values = [5] * 100
    values[50] = -9999
    _, report = run(csv(TIMES, values), channels="[v]", missing_codes=codes)
    assert report.summary["problems"] == {"missing": 1}


def test_missing_code_with_spaces_and_blank_cells(run):
    values = [" 5"] * 100
    values[20], values[50] = "  ", " ? "
    _, report = run(csv(TIMES, values), missing_codes='["?"]')
    assert report.summary["problems"] == {"missing": 2}


def test_no_missing_code(run):
    _, report = run(csv(TIMES, range(100)), missing_codes="null")
    assert report.summary["problems"] == {}


def test_yaml_no_is_not_a_code(run):
    with pytest.raises(SettingsError, match="quotes"):
        run(csv(TIMES, range(100)), missing_codes="[no]")


def test_one_text_cell_does_not_spoil_the_column(run):
    values = [f"1.{100 + row},5" for row in range(100)]
    values[4] = "err"
    table, report = run(csv(TIMES, values, sep=";"), channels="[v]",
                        read_options='{sep: ";", decimal: ",", thousands: "."}')
    assert report.summary["problems"] == {"not_a_number": 1}
    assert table["v"].iloc[0] == 1100.5


def test_32_bit_columns_use_their_own_precision(tmp_path, run):
    values = np.full(100, 0.1, dtype="float32")
    values[50] = -999.9
    pd.DataFrame({"time": TIMES, "v": values}).to_parquet(tmp_path / "d.parquet")
    _, report = run(file="d.parquet", channels="{v: {max: 0.1}}", missing_codes="[-999.9]")
    assert report.summary["problems"] == {"missing": 1}


@pytest.mark.parametrize("limits, warned", [("{min: null, max: null}", True), ("{min: 0, max: null}", False)])
def test_empty_limits_mean_no_limit(run, limits, warned):
    _, report = run(csv(TIMES, range(100)), channels=f"{{v: {limits}}}")
    assert report.summary["problems"] == {}
    assert any("no min and no max" in text for text in report.summary["warnings"]) == warned


def test_only_one_possible_value(run):
    _, report = run(csv(TIMES, [0] * 99 + [1]), channels="{v: {min: 0, max: 0}}")
    assert report.summary["problems"] == {"impossible_value": 1}


# Mistakes in the settings

@pytest.mark.parametrize("change, message", [
    ({"segments": "{min_lenght: 10}"}, "min_lenght"),
    ({"segments": "null"}, "segments is missing"),
    ({"segments": "{min_length: 10, max_gap: -1}"}, "max_gap"),
    ({"segments": "{min_length: 10, max_gap: many}"}, "unlimited"),
    ({"segments": "{min_length: 2.5}"}, "min_length"),
    ({"windows": "{length: 10}"}, "does not cut windows"),
    ({"segments": "{min_observations: 0}"}, "min_observations"),
    ({"segments": "{min_observations: 10, max_gap: -1}"}, "max_gap"),
    ({"segments": "{min_length: 10, min_observations: 10}"}, "min_observations"),
    ({"channels": "{v: {min: 5, max: 1}}"}, "min"),
    ({"channels": "{v: {min: low}}"}, "min must be a number"),
    ({"channels": "{v: {flag: f}}"}, "accepted_flags"),
    ({"channels": "[time]"}, "already the time"),
    ({"tiem": "1"}, "tiem"),
])
def test_mistake_names_the_file_and_the_setting(run, change, message):
    with pytest.raises(SettingsError, match=message) as error:
        run(csv(TIMES, range(100)), **change)
    assert "s.yaml" in str(error.value)


# Files

def test_parquet_with_the_time_as_index(tmp_path, run):
    for name in ("time", None):
        pd.DataFrame({"v": range(100)}, index=pd.DatetimeIndex(TIMES, name=name)).to_parquet(tmp_path / "d.parquet")
        table, _ = run(file="d.parquet")
        assert table["time"].tolist() == TIMES.tolist()


def test_zip_with_several_files(tmp_path, run):
    with ZipFile(tmp_path / "d.zip", "w") as archive:
        archive.writestr("a/readme.txt", "text")
        for name in ("run_1", "run_2"):
            archive.writestr(f"a/{name}.csv", csv(TIMES, range(100)))
    with pytest.raises(ReadError, match="set member"):
        run(file="d.zip")
    assert run(file="d.zip", member="a/run_2.csv")[1].summary["rows"] == 100
    _, report = run(file="d.zip", member='"*/run_*.csv"', group_column="source_file")
    assert report.segments["group"].tolist() == ["d.zip/a/run_1.csv", "d.zip/a/run_2.csv"]
    assert report.segments["start_row"].tolist() == [0, 0]


def test_several_files_as_one_series(tmp_path, run):
    (tmp_path / "part_1.csv").write_text(csv(TIMES[:50], range(50)))
    (tmp_path / "part_2.csv").write_text(csv(TIMES[50:], range(50, 100)))
    _, report = run(file="part_*.csv")
    assert report.segments[["start_row", "end_row"]].values.tolist() == [[0, 99]]


def test_same_file_name_in_two_folders(tmp_path, run):
    for name in ("a", "b"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "data.csv").write_text(csv(TIMES, range(100)))
    _, report = run(file="'*/data.csv'", group_column="source_file")
    assert report.segments["group"].tolist() == ["a/data.csv", "b/data.csv"]


@pytest.mark.parametrize("change, message", [
    ({"file": "absent.csv"}, "file not found"), ({"channels": "[w]"}, "column not found: w"),
])
def test_missing_file_or_column(run, change, message):
    with pytest.raises(ReadError, match=message):
        run(csv(TIMES, range(100)), **change)


def test_excel_is_refused_clearly(tmp_path, run):
    (tmp_path / "d.xlsx").write_bytes(b"x")
    with pytest.raises(ReadError, match="type of file"):
        run(file="d.xlsx")


# Command line

def test_command_line(tmp_path, capsys):
    configs = tmp_path / "configs"
    configs.mkdir()
    (configs / "good.yaml").write_text(SETTINGS)
    (configs / "bad.yaml").write_text(SETTINGS.replace("min_length", "min_lenght"))
    (configs / "short.yaml").write_text(SETTINGS.replace("min_length: 10", "min_length: 500"))
    (tmp_path / "data.csv").write_text(csv(TIMES, range(100)))
    folders = ["--data", str(tmp_path), "--configs", str(configs), "--results", str(tmp_path / "results")]

    assert main(["bad", "absent", "good", *folders]) == 1  # the good one is still checked
    assert "Failed: bad, absent" in capsys.readouterr().out
    assert main(["good", "short", *folders]) == 0
    assert "WARNING: no segment is found" in capsys.readouterr().out

    results = tmp_path / "results" / "good"
    assert {path.name for path in results.iterdir()} == {"problems.csv", "segments.csv", "summary.json"}
    made_from = json.loads((results / "summary.json").read_text())["made_from"]
    assert len(made_from["files"]["data.csv"]) == 64
    assert made_from["settings"]["segments"] == {"min_length": 10}


# Settings files of the project

CONFIGS = Path(__file__).resolve().parents[1] / "configs"


@pytest.mark.parametrize("path", sorted(CONFIGS.rglob("*.yaml")), ids=lambda path: path.stem)
def test_every_settings_file_is_valid(path):
    load_settings(path)


def test_examples_read_files_with_the_same_layout(tmp_path):
    rows = range(400)
    intel = tmp_path / "intel/data/raw"
    snow = tmp_path / "sensorscope/data/raw"
    batch = tmp_path / "batch_distillation_plant/data"
    for folder in (intel, snow, batch):
        folder.mkdir(parents=True)
    times = pd.date_range("2004-03-01", periods=400, freq="30s")
    for node in (1, 2):
        (intel / f"Node{node}.txt").write_text(
            "\n".join(f"{time:%Y-%m-%d %H:%M:%S.123} {row} {node} 20.5 40 100 2.7" for row, time in zip(rows, times)))
    (snow / "stbernard-meteo-10.txt").write_text(
        "\n".join(f"10 2007 9 1 0 0 0 {1188604800 + 120 * row} {-1.0 if row == 390 else 3.5} 1 1 1 1 1 1 1 1"
                  for row in rows))
    with ZipFile(batch / "01_a.zip", "w") as archive:
        for point in (1, 9):
            archive.writestr(f"x/operating_point_00{point}/train_normal_1.csv",
                             csv([f"{time:%H:%M:%S}" for time in pd.date_range("10:00", periods=400, freq="s")],
                                 [80] * 400, header="Time,T702"))
    folders = ["--configs", str(CONFIGS / "examples"), "--data", str(tmp_path), "--results", str(tmp_path / "results")]
    assert main(["intel", "sensorscope", "batch_distillation", *folders]) == 0
    counts = {name: len(pd.read_csv(tmp_path / "results" / name / "segments.csv"))
              for name in ("intel", "sensorscope", "batch_distillation")}
    assert counts == {"intel": 8, "sensorscope": 1, "batch_distillation": 1}
