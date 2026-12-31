"""Canonical source-order clock periods shared by screening and preparation."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .checks import _to_number
from .runs import find_runs


def same_observations(raw):
    number = _to_number(raw)
    if number.notna().all():
        return number.nunique() == 1
    return raw.astype("string").str.strip().nunique(dropna=False) == 1


def clock_periods(time):
    """Yield period number, original row positions, duplicate-group starts and ends.

    Unreadable times separate periods. A backwards step always starts a new
    period; equal coordinates are resolved only *inside* the same period.
    """
    good = time.notna().to_numpy()
    backwards = (time.diff() < pd.Timedelta(0)).to_numpy(dtype=bool)
    for period,(first,last) in enumerate(find_runs(good,backwards)):
        rows = np.arange(first,last+1)
        starts = np.r_[0,np.flatnonzero(time.iloc[rows].diff().iloc[1:].ne(pd.Timedelta(0)).to_numpy())+1]
        ends = np.r_[starts[1:],len(rows)]
        yield period,rows,starts,ends


def nominal_gaps(time, interval, tolerance=pd.Timedelta(0)):
    """Estimated absent slots, never invent a slot for a short irregular step."""
    interval=pd.Timedelta(interval)
    step=(time.diff()/interval).to_numpy(dtype=float,na_value=np.nan)
    tol=pd.Timedelta(tolerance)/interval
    lost=np.where(step>1+tol,np.maximum(np.rint(np.nan_to_num(step))-1,0),0).astype(np.int64)
    irregular=(np.abs(step-1)>tol)&(lost==0)
    return lost,irregular


def conflicting_duplicates(values, status, rows, starts, ends):
    """Return canonical row positions whose repeated measurements disagree."""
    conflict=[]
    for k in np.flatnonzero(ends-starts>1):
        rr=rows[starts[k]:ends[k]]
        same=same_observations(values.iloc[rr])
        if status is not None:
            same &= same_observations(status.iloc[rr])
        if not same:
            conflict.append(k)
    return np.asarray(conflict,dtype=int)
