"""Read the columns named in the settings. The original file is never modified."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .settings import Settings


def read_table(path: Path, settings: Settings) -> pd.DataFrame:
    """Return the time (parsed), group and channel columns, in the order of the file."""
    if path.suffix == ".parquet":
        table = pd.read_parquet(path, columns=settings.columns, **settings.read_options)
    elif path.suffix == ".nc":
        table = _read_netcdf(path, settings)
    else:
        table = _read_csv(path, settings)

    time = settings.time
    table[time.column] = pd.to_datetime(table[time.column], format=time.format, errors="coerce")
    return table[settings.columns]


def _read_csv(path: Path, settings: Settings) -> pd.DataFrame:
    table = pd.read_csv(path, usecols=settings.columns, low_memory=False, **settings.read_options)
    if settings.read_options.get("decimal") == ",":
        # pandas leaves "1,5" as text when another cell of the same column is not a number.
        for channel in settings.channels:
            if not pd.api.types.is_numeric_dtype(table[channel]):
                table[channel] = table[channel].str.replace(",", ".", regex=False)
    return table


def _read_netcdf(path: Path, settings: Settings) -> pd.DataFrame:
    import xarray as xr

    with xr.open_dataset(path, **settings.read_options) as data:
        return data[list(settings.channels)].to_dataframe().reset_index()
