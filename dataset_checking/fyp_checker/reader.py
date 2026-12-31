"""Read the columns named in the settings. The original files are never modified."""
from __future__ import annotations

import os
import shutil
import tempfile
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import numpy as np
import pandas as pd

from .settings import SOURCE_FILE, Settings, TimeAxis

TABLES = (".csv", ".txt", ".tsv", ".dat", ".data")
COMPRESSED = (".gz", ".bz2", ".xz", ".zst")
UTC_OFFSET = r"\d:\d\d.*(?:[zZ]|[+-]\d\d(?::?\d\d)?)$"


class ReadError(ValueError):
    """The data cannot be read with these settings."""


def find_files(folder: Path, settings: Settings) -> list[Path]:
    """The file named in the settings, or every file that matches it when it contains a *."""
    if (folder / settings.file).is_file():
        return [folder / settings.file]
    files = sorted(path for path in folder.glob(settings.file) if path.is_file()) if "*" in settings.file else []
    if not files:
        raise ReadError(f"file not found: {folder / settings.file}")
    return files


def read_table(paths: Path | list[Path], settings: Settings) -> pd.DataFrame:
    """Return the time (parsed), group, channel and flag columns, in the order of the file.

    The index is the row number in the file. When several files make one series, it counts on from file to file.
    """
    paths = [paths] if isinstance(paths, Path) else list(paths)
    folder = os.path.commonpath([path.parent for path in paths])
    tables = [_select(table, name, settings)
              for path in paths for name, table in _read_path(path, path.relative_to(folder).as_posix(), settings)]
    table = tables[0] if len(tables) == 1 else pd.concat(tables, ignore_index=not settings.group_is_file)
    if table.empty:
        raise ReadError("the data have no rows")
    table[settings.time.name] = parse_time(table[settings.time.name], settings.time)
    return table


def parse_time(raw: pd.Series, axis: TimeAxis) -> pd.Series:
    """Turn the times into timestamps; unreadable ones become empty. Times with an offset are given in UTC."""
    if pd.api.types.is_datetime64_any_dtype(raw):
        time = raw
    elif axis.unit:
        number = pd.to_numeric(raw, errors="coerce")
        time = pd.to_datetime(number if axis.numeric_scale == 1 else number * axis.numeric_scale, unit=axis.unit, errors="coerce")
        if pd.api.types.is_float_dtype(number):
            time = time.dt.round("us")  # a float cannot hold nanoseconds
    else:
        if pd.api.types.is_numeric_dtype(raw):
            if axis.format is None:
                raise ReadError(f"the times are numbers, such as {_example(raw)}: set time.unit (s, ms, us or ns) "
                                "or time.format")
            raw = raw.astype("Int64")  # 20200203.0 is 20200203
        time = _parse_text(raw.astype("string").str.strip(), axis)

    if time.dt.tz is not None:
        time = time.dt.tz_convert("UTC")
    unreadable = time.isna() & raw.notna()
    if unreadable.sum() * 2 > raw.notna().sum():
        raise ReadError(f"most times cannot be read, such as {_example(raw[unreadable])}: "
                        "set time.format, for example \"%d/%m/%Y %H:%M\"")
    return time


def _parse_text(text: pd.Series, axis: TimeAxis) -> pd.Series:
    # Without a format, only year-first times are read: 03/02/2020 has two meanings.
    options = {"format": axis.format or "ISO8601", "errors": "coerce"}
    has_offset = text.str.contains(UTC_OFFSET, na=False).astype(bool)
    if not has_offset.any():
        return pd.to_datetime(text, **options)
    # Times with an offset are compared in UTC, because the offset can change inside the file.
    time = pd.to_datetime(text, utc=True, **options)
    if (time.notna() & ~has_offset).any():
        raise ReadError("some times have a UTC offset and others do not, so they cannot be compared")
    return time


def _example(raw: pd.Series) -> str:
    present = raw.dropna()
    return repr(present.iloc[0]) if len(present) else "an empty cell"


def _select(table: pd.DataFrame, name: str, settings: Settings) -> pd.DataFrame:
    """Keep the wanted columns, with the time first."""
    if absent := [column for column in settings.columns if column not in table]:
        raise ReadError(f"{name}: column not found: {', '.join(absent)}")
    if settings.date_column:
        dates = pd.to_datetime(table[settings.date_column], errors="coerce").dt.normalize()
        keep = dates.notna()
        if settings.date_start:
            keep &= dates >= pd.Timestamp(settings.date_start)
        if settings.date_end:
            keep &= dates < pd.Timestamp(settings.date_end)
        if settings.exclude_dates:
            keep &= ~dates.isin(pd.to_datetime(settings.exclude_dates))
        table = table.loc[keep]
    time = table[settings.time.columns]
    if len(settings.time.columns) == 1:
        time = time.iloc[:, 0]
    else:
        first, *others = (time[column].astype("string").str.strip() for column in time)
        time = first.str.cat(others, sep=" ")
    result = table[settings.value_columns].copy()
    result.insert(0, settings.time.name, time)
    if settings.group_is_file:
        result.insert(1, SOURCE_FILE, name)
    return result if settings.group_is_file else result.reset_index(drop=True)


def _read_path(path: Path, name: str, settings: Settings) -> list[tuple[str, pd.DataFrame]]:
    """One table, or several when the path is a ZIP and `member` matches several files."""
    if path.suffix.lower() != ".zip":
        return [(name, _read_file(path, settings))]
    with ZipFile(path) as archive, tempfile.TemporaryDirectory() as folder:
        result = []
        for i, member in enumerate(_find_members(path, archive, settings.member)):
            # Avoid long nested Windows paths and never extract archive-controlled paths.
            target = Path(folder) / (str(i) + "".join(PurePosixPath(member).suffixes))
            with archive.open(member) as source, target.open("wb") as destination:
                shutil.copyfileobj(source, destination)
            result.append((f"{name}/{member}", _read_file(target, settings)))
        return result


def _find_members(path: Path, archive: ZipFile, wanted: str | None) -> list[str]:
    members = [name for name in archive.namelist()
               if not name.endswith("/") and not name.startswith("__MACOSX/")]
    if wanted is not None:
        members = sorted(name for name in members if name == wanted or fnmatchcase(name, wanted))
        if not members:
            raise ReadError(f"{path.name}: no file inside matches member {wanted!r}")
    elif len(members) != 1:
        raise ReadError(f"{path.name} holds {len(members)} files, set member to choose one, "
                        f"such as {', '.join(members[:3])}")
    return members


def _read_file(path: Path, settings: Settings) -> pd.DataFrame:
    suffixes = [suffix.lower() for suffix in PurePosixPath(path.name).suffixes]
    kind = suffixes[-1] if suffixes else ""
    if kind in COMPRESSED and len(suffixes) > 1:
        kind = suffixes[-2]
    if kind == ".parquet":
        return _read_parquet(path, settings)
    if kind == ".nc":
        return _read_netcdf(path, settings)
    if kind in TABLES:
        return _read_csv(path, settings)
    raise ReadError(f"{path.name}: cannot read this type of file. Accepted: "
                    f"{', '.join([*TABLES, '.parquet', '.nc'])}, also inside a .zip")


def _read_parquet(path: Path, settings: Settings) -> pd.DataFrame:
    import pyarrow.parquet as parquet

    stored = set(parquet.read_schema(path).names)
    table = pd.read_parquet(path, columns=[name for name in settings.columns if name in stored],
                            **settings.read_options)
    if isinstance(table.index, pd.DatetimeIndex) and table.index.name is None:
        table.index.name = settings.time.name
    if any(name in settings.columns and name not in table for name in table.index.names):
        table = table.reset_index()
    return table


def _read_csv(path: Path, settings: Settings) -> pd.DataFrame:
    options = {"low_memory": False, **settings.read_options}
    if len(settings.time.columns) > 1:  # keep dates and times as they are written, to join them
        options["dtype"] = dict.fromkeys(settings.time.columns, str) | dict(options.get("dtype") or {})
    wanted = set(settings.columns)
    table = pd.read_csv(path, usecols=lambda column: column in wanted, **options)
    for channel in settings.channels:
        if channel in table and not pd.api.types.is_numeric_dtype(table[channel]):
            table[channel] = _read_numbers(table[channel], options.get("decimal", "."), options.get("thousands"))
    return table


def _read_numbers(raw: pd.Series, decimal: str, thousands: str | None) -> pd.Series:
    """pandas leaves a whole column as text when one cell is not a number: read the other cells."""
    text = raw.astype("string").str.strip()
    if thousands:
        text = text.str.replace(thousands, "", regex=False)
    number = pd.to_numeric(text.str.replace(decimal, ".", regex=False), errors="coerce")
    number = pd.Series(number.to_numpy(dtype=float, na_value=np.nan), index=raw.index)
    return raw.astype(object).where(number.isna(), number)


def _read_netcdf(path: Path, settings: Settings) -> pd.DataFrame:
    import xarray as xr

    with xr.open_dataset(path, **settings.read_options) as data:
        names = [name for name in settings.columns if name in data.data_vars]
        table = data[names].to_dataframe()
        return table.reset_index([name for name in table.index.names if name not in table])
