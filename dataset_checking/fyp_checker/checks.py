"""The checks. Each function returns one boolean mask per problem, True where the problem is."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .settings import Limits, TimeAxis

Masks = dict[str, np.ndarray]


def find_time_breaks(time: pd.Series, axis: TimeAxis) -> tuple[Masks, np.ndarray]:
    """Rows that do not directly follow the last row with a readable time, and the records lost before each row.

    A row with an unreadable time still takes the place of one record.
    """
    rows = np.arange(len(time))
    previous = previous_readable(time)
    first = previous < 0
    step = time - time.iloc[np.where(first, 0, previous)].set_axis(time.index)
    step = step.mask(first)
    expected = (rows - previous) * axis.interval.to_numpy()

    masks = _to_masks({
        "gap": step > expected + axis.tolerance.to_numpy(),
        "irregular_step": (step > pd.Timedelta(0)) & (step < expected - axis.tolerance.to_numpy()),
        "out_of_order": step < pd.Timedelta(0),
    })
    records = np.nan_to_num((step / axis.interval).to_numpy(dtype=float, na_value=np.nan))
    lost = np.where(masks["gap"], np.rint(records) - (rows - previous), 0)
    return masks, np.maximum(lost, 0).astype(np.int64)


def previous_readable(time: pd.Series) -> np.ndarray:
    """Position of the last row with a readable time before each row, -1 if there is none."""
    positions = np.where(time.notna(), np.arange(len(time)), -1)
    return np.append(-1, np.maximum.accumulate(positions)[:-1])


def find_bad_timestamps(time: pd.Series) -> Masks:
    return _to_masks({
        "invalid_timestamp": time.isna(),
        "duplicate_timestamp": time.notna() & time.duplicated(keep=False),
    })


def find_bad_values(raw: pd.Series, limits: Limits, missing_codes: list, flags: pd.Series | None = None) -> Masks:
    number = _to_number(raw)
    missing = raw.isna() | _is_one_of(raw, number, missing_codes) | _text(raw).eq("").fillna(False)
    infinite = np.isinf(number)
    # Compare in the precision of the column: 0.1 stored on 32 bits is not exactly 0.1.
    lowest, highest = number.dtype.type(limits.min), number.dtype.type(limits.max)
    problems = {
        "missing": missing,
        "not_a_number": number.isna() & ~missing,
        "infinite": infinite & ~missing,
        "impossible_value": ((number < lowest) | (number > highest)) & ~infinite & ~missing,
    }
    if flags is not None:
        problems["rejected_by_flag"] = ~_is_one_of(flags, _to_number(flags), limits.accepted_flags) & ~missing
    return _to_masks(problems)


def _to_number(raw: pd.Series) -> pd.Series:
    if pd.api.types.is_float_dtype(raw) and isinstance(raw.dtype, np.dtype):
        return raw
    if not pd.api.types.is_numeric_dtype(raw):
        raw = _text(raw).astype(object)
    number = pd.to_numeric(raw, errors="coerce")
    return pd.Series(number.to_numpy(dtype=float, na_value=np.nan), index=raw.index)


def _text(raw: pd.Series) -> pd.Series:
    """The cells without the spaces around them. Columns of numbers have no text."""
    if pd.api.types.is_numeric_dtype(raw):
        return pd.Series(pd.NA, index=raw.index, dtype="string")
    return raw.astype("string").str.strip()


def _is_one_of(raw: pd.Series, number: pd.Series, codes: list) -> pd.Series:
    """A code is recognised as a number (-9999, "-9999", -9999.0) and as a text ("?")."""
    numbers = []
    for code in codes:
        try:
            value = float(code)
        except ValueError:
            continue
        if not math.isnan(value):
            numbers.append(number.dtype.type(value))
    texts = [str(code).strip() for code in codes]
    return number.isin(numbers) | _text(raw).isin(texts)


def _to_masks(problems: dict[str, pd.Series]) -> Masks:
    return {name: mask.to_numpy(dtype=bool, na_value=False) for name, mask in problems.items()}
