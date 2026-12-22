"""Settings of one dataset, read from configs/<name>.yaml."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml


@dataclass(frozen=True)
class TimeAxis:
    column: str
    interval: pd.Timedelta
    tolerance: pd.Timedelta = pd.Timedelta(0)
    format: str | None = None

    def __post_init__(self):
        object.__setattr__(self, "interval", pd.Timedelta(self.interval))
        object.__setattr__(self, "tolerance", pd.Timedelta(self.tolerance))
        if self.interval <= pd.Timedelta(0) or not pd.Timedelta(0) <= self.tolerance < self.interval:
            raise ValueError("time: interval must be positive and tolerance smaller than interval")


@dataclass(frozen=True)
class Limits:
    """Physically possible range of a channel."""

    min: float = -math.inf
    max: float = math.inf

    def __post_init__(self):
        if self.min >= self.max:
            raise ValueError(f"limits: min ({self.min}) must be smaller than max ({self.max})")


@dataclass(frozen=True)
class WindowSize:
    length: int
    stride: int | None = None

    def __post_init__(self):
        if self.stride is None:
            object.__setattr__(self, "stride", self.length)
        if self.length < 1 or self.stride < 1:
            raise ValueError("windows: length and stride must be at least 1")


@dataclass(frozen=True)
class Settings:
    file: str
    time: TimeAxis
    channels: dict[str, Limits]
    windows: WindowSize
    group_column: str | None = None
    missing_codes: list = field(default_factory=list)
    read_options: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.channels:
            raise ValueError("channels: list at least one channel")

    @property
    def columns(self) -> list[str]:
        group = [self.group_column] if self.group_column else []
        return [self.time.column, *group, *self.channels]


def load_settings(path: Path) -> Settings:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw["time"] = TimeAxis(**raw["time"])
    raw["windows"] = WindowSize(**raw["windows"])
    raw["channels"] = {name: Limits(**(limits or {})) for name, limits in raw["channels"].items()}
    return Settings(**raw)
