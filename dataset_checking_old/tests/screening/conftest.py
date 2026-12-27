"""Shared helpers for the unified screening tests (synthetic data; no real dataset needed)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from fyp_checker.context import Dataset, Sensor
from fyp_checker.ingest import _finish, parse_numeric
from fyp_checker.screen import Screener

REPO = Path(__file__).resolve().parents[2]
CONTEXTS = REPO / "configs" / "contexts"
CONFIGS = REPO / "configs" / "screening"
EVENTS = REPO / "configs" / "events" / "event_registry.csv"
from fyp_checker.pipeline import DATA_ROOT as DATA  # noqa: E402


def make_ds(sensors: dict, cadence: float | None = 60.0, key: str = "synthetic") -> Dataset:
    """sensors: name -> kind or (kind, role, group, sample_and_hold_minutes)."""
    out = {}
    for name, spec in sensors.items():
        kind, role, group, sah = (spec, "measurement", None, None) if isinstance(spec, str) else spec
        out[name] = Sensor(name, kind, role, None, None, None, sah, group)
    return Dataset(key, key, "0" * 64, "0" * 64, "x", "x", cadence, "time", None, None, out)


def make_loaded(ds: Dataset, ts, values: dict, groups=None, raw: dict | None = None,
                time_kind: str = "datetime", job: str = "j", roles: dict | None = None):
    """values: channel -> float array; raw: channel -> raw string Series (parsed with parse_numeric)."""
    masks = {}
    vals = dict(values)
    for c, r in (raw or {}).items():
        v, m = parse_numeric(pd.Series(r, dtype=object), markers=("?",), numeric_markers=(-200,))
        vals[c], masks[c] = v, m
    L = _finish(ds, job, ts, vals, masks, groups=groups, time_kind=time_kind)
    if roles:
        L.group_reference_role = roles
    return L


def screen(ds, L, cfg: dict, profile=None, events=None, calib=None):
    scr = Screener(ds, L, cfg, profile, events, calib)
    flags = scr.run()
    return flags, scr


def minutes(n: int, start: str = "2020-01-01") -> pd.Series:
    return pd.Series(pd.date_range(start, periods=n, freq="min"))


def acc_row(scr, channel: str, group: str | None = None) -> dict:
    a = pd.DataFrame(scr.accounting)
    a = a[a["channel"] == channel]
    if group is not None:
        a = a[a["group_id"] == group]
    assert len(a) == 1, a
    return a.iloc[0].to_dict()


@pytest.fixture
def rng():
    return np.random.default_rng(12345)


def needs(path: Path):
    return pytest.mark.skipif(not path.exists(), reason=f"real data not available: {path}")
