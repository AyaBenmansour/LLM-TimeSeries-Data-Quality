"""The checks. Each function returns one boolean mask per problem, True where the problem is."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .settings import Limits, TimeAxis

Masks = dict[str, np.ndarray]


def find_time_breaks(time: pd.Series, axis: TimeAxis) -> Masks:
    """Rows that do not directly follow the previous row."""
    step = time.diff()
    return _to_masks({
        "gap": step > axis.interval + axis.tolerance,
        "irregular_step": (step > pd.Timedelta(0)) & (step < axis.interval - axis.tolerance),
        "out_of_order": step < pd.Timedelta(0),
    })


def find_bad_timestamps(time: pd.Series) -> Masks:
    return _to_masks({
        "invalid_timestamp": time.isna(),
        "duplicate_timestamp": time.notna() & time.duplicated(keep=False),
    })


def find_bad_values(raw: pd.Series, limits: Limits, missing_codes: list) -> Masks:
    number = pd.to_numeric(raw, errors="coerce").astype(float)
    missing = raw.isna() | raw.isin(missing_codes) | number.isin(missing_codes)
    infinite = np.isinf(number)
    return _to_masks({
        "missing": missing,
        "not_a_number": number.isna() & ~missing,
        "infinite": infinite & ~missing,
        "impossible_value": ((number < limits.min) | (number > limits.max)) & ~infinite & ~missing,
    })


def _to_masks(problems: dict[str, pd.Series]) -> Masks:
    return {name: mask.to_numpy(dtype=bool) for name, mask in problems.items()}
