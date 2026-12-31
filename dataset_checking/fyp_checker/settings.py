"""Settings of one dataset, read from configs/<name>.yaml. A mistake stops the check with a clear message."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, fields
from numbers import Real
from pathlib import Path

import pandas as pd
import yaml

TIME_UNITS = ("s", "ms", "us", "ns")
SOURCE_FILE = "source_file"  # as group_column: every file is its own series
UNLIMITED = "unlimited"      # as max_gap: a hole never cuts


class SettingsError(ValueError):
    """The settings contain a mistake."""


@dataclass(frozen=True)
class TimeAxis:
    column: str | list[str]  # a list when date and time are in separate columns
    interval: pd.Timedelta
    tolerance: pd.Timedelta = pd.Timedelta(0)
    format: str | None = None
    unit: str | None = None  # for times stored as numbers
    numeric_scale: float = 1.0  # e.g. sequence counter * nominal seconds

    def __post_init__(self):
        if not self.column or not all(isinstance(column, str) for column in self.columns):
            raise SettingsError("time: column must be a name, or a list of names")
        _set(self, "interval", _duration("interval", self.interval))
        _set(self, "tolerance", _duration("tolerance", self.tolerance))
        if self.interval <= pd.Timedelta(0) or not pd.Timedelta(0) <= self.tolerance < self.interval:
            raise SettingsError("time: interval must be positive and tolerance smaller than interval")
        if self.unit is not None and self.unit not in TIME_UNITS:
            raise SettingsError(f"time: unit must be one of {', '.join(TIME_UNITS)}")
        if self.unit is not None and self.format is not None:
            raise SettingsError("time: give either unit or format, not both")
        if not isinstance(self.numeric_scale, Real) or isinstance(self.numeric_scale, bool) or not math.isfinite(self.numeric_scale) or self.numeric_scale <= 0 or (self.numeric_scale != 1 and self.unit is None):
            raise SettingsError("time: numeric_scale must be positive and requires unit")
        if self.format == "mixed":
            raise SettingsError("time: format 'mixed' guesses the order of day and month, write the real format")

    @property
    def columns(self) -> list[str]:
        return [self.column] if isinstance(self.column, str) else list(self.column)

    @property
    def name(self) -> str:
        """Name of the time column in the table given by the reader."""
        return " ".join(self.columns)


@dataclass(frozen=True)
class Limits:
    """What is accepted in a channel: the physically possible range and, if any, the publisher's flags."""

    min: float | None = None
    max: float | None = None
    flag: str | None = None
    accepted_flags: list | None = None
    missing_codes: list = field(default_factory=list)
    ambiguous_codes: list = field(default_factory=list)
    constraint_source: str | None = None

    def __post_init__(self):
        _set(self, "min", -math.inf if self.min is None else _number("min", self.min))
        _set(self, "max", math.inf if self.max is None else _number("max", self.max))
        if self.min > self.max:
            raise SettingsError(f"channels: min ({self.min}) must not be above max ({self.max})")
        _set(self, "accepted_flags", _codes("accepted_flags", self.accepted_flags))
        for name in ("missing_codes", "ambiguous_codes"):
            _set(self, name, _codes(name, getattr(self, name)))
        if self.constraint_source is not None and (not isinstance(self.constraint_source, str) or not self.constraint_source.strip()):
            raise SettingsError("channels: constraint_source must be a non-empty source description")
        if (self.flag is None) != (not self.accepted_flags):
            raise SettingsError("channels: flag and accepted_flags must be given together")

    @property
    def is_empty(self) -> bool:
        return math.isinf(self.min) and math.isinf(self.max)


@dataclass(frozen=True)
class SegmentRule:
    min_length: int     # smallest number of real readings in a segment
    max_gap: float = 0  # longest hole, in readings, that may stay inside

    def __post_init__(self):
<<<<<<< HEAD
        if self.stride is None:
            _set(self, "stride", self.length)
        for name, smallest in {"length": 1, "stride": 1, "max_gap": 0}.items():
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or value < smallest:
                raise SettingsError(f"windows: {name} must be a whole number, at least {smallest}")
        _set(self, "max_missing_share", _number("max_missing_share", self.max_missing_share))
        if not 0 <= self.max_missing_share <= 1:
            raise SettingsError("windows: max_missing_share must be between 0 and 1")
=======
        if self.max_gap == UNLIMITED:
            _set(self, "max_gap", math.inf)
        if not _is_whole(self.min_length, smallest=1):
            raise SettingsError("segments: min_length must be a whole number, at least 1")
        if self.max_gap != math.inf and not _is_whole(self.max_gap, smallest=0):
            raise SettingsError(f"segments: max_gap must be a whole number, at least 0, or {UNLIMITED}")
>>>>>>> 339ce64416ce749f449c274f65fca893fea4297b


@dataclass(frozen=True)
class SegmentPolicy:
    """Gap threshold in nominal slots; independent of any later evaluation window."""
    max_gap: int | None = None
    min_observations: int = 1
    split_irregular: bool = False

    def __post_init__(self):
        for name, minimum in (("max_gap", 0), ("min_observations", 1)):
            value = getattr(self, name)
            if name == "max_gap" and value is None:
                continue
            if type(value) is not int or value < minimum:
                raise SettingsError(f"segments: {name} must be an integer >= {minimum}")
        if type(self.split_irregular) is not bool:
            raise SettingsError("segments: split_irregular must be true or false")


@dataclass(frozen=True)
class Settings:
    file: str
    time: TimeAxis
    channels: dict[str, Limits]
<<<<<<< HEAD
    windows: WindowSize | None = None
=======
    segments: SegmentRule
>>>>>>> 339ce64416ce749f449c274f65fca893fea4297b
    member: str | None = None
    group_column: str | None = None
    channels_together: bool | None = None
    segments: SegmentPolicy | None = None
    date_column: str | None = None
    date_start: str | None = None
    date_end: str | None = None
    exclude_dates: list = field(default_factory=list)
    missing_codes: list = field(default_factory=list)
    read_options: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.channels:
            raise SettingsError("channels: list at least one channel")
        if self.windows is None and self.segments is None:
            _set(self, "segments", SegmentPolicy())
        if self.windows is not None and self.segments is not None:
            raise SettingsError("choose segments, or legacy windows preview, not both")
        if self.channels_together is None:
            _set(self, "channels_together", self.windows is not None)
        if (self.date_start or self.date_end or self.exclude_dates) and not self.date_column:
            raise SettingsError("date filters require date_column")
        if not isinstance(self.channels_together, bool):
            raise SettingsError("channels_together must be true or false")
        _set(self, "missing_codes", _codes("missing_codes", self.missing_codes))
        _set(self, "read_options", self.read_options or {})
        used = [*self.time.columns, *([self.group_column] if self.group_column else [])]
        if repeated := set(used) & set(self.channels):
            raise SettingsError(f"channels: {', '.join(sorted(repeated))} is already the time or the group")

    @property
    def group_is_file(self) -> bool:
        return self.group_column == SOURCE_FILE

    @property
    def value_columns(self) -> list[str]:
        """The group, channel and flag columns, without the time."""
        group = [self.group_column] if self.group_column and not self.group_is_file else []
        flags = [limits.flag for limits in self.channels.values() if limits.flag]
        return list(dict.fromkeys([*group, *self.channels, *flags]))

    @property
    def columns(self) -> list[str]:
        """Every column to read from the file."""
        return list(dict.fromkeys([*self.time.columns, *self.value_columns, *([self.date_column] if self.date_column else [])]))


def load_settings(path: Path) -> Settings:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return _build(raw)
    except FileNotFoundError:
        names = sorted(file.stem for file in path.parent.glob("*.yaml") if not file.stem.startswith("_"))
        raise SettingsError(f"no settings file {path.name}. Available: {', '.join(names) or 'none'}") from None
    except yaml.YAMLError as error:
        raise SettingsError(f"{path.name}: this is not valid YAML. {error}") from None
    except SettingsError as error:
        raise SettingsError(f"{path.name}: {error}") from None


def _build(raw) -> Settings:
    if isinstance(raw, dict) and "windows" in raw:
        raise SettingsError("this checker does not cut windows, replace 'windows' by "
                            "'segments: {min_length: 300, max_gap: 0}' with your own numbers")
    raw = dict(_section("the file", raw, Settings))
    raw["time"] = TimeAxis(**_section("time", raw["time"], TimeAxis))
<<<<<<< HEAD
    if "windows" in raw:
        raw["windows"] = WindowSize(**_section("windows", raw["windows"], WindowSize))
    if "segments" in raw:
        raw["segments"] = SegmentPolicy(**_section("segments", raw["segments"], SegmentPolicy))
=======
    raw["segments"] = SegmentRule(**_section("segments", raw["segments"], SegmentRule))
>>>>>>> 339ce64416ce749f449c274f65fca893fea4297b
    channels = raw["channels"]
    if isinstance(channels, list):  # only names: channels without limits
        channels = dict.fromkeys(channels)
    if not isinstance(channels, dict):
        raise SettingsError("channels must be a list of names, or names with their limits")
    raw["channels"] = {str(name): Limits(**_section(f"channel {name}", limits or {}, Limits))
                       for name, limits in channels.items()}
    return Settings(**raw)


def _section(name: str, values, kind: type) -> dict:
    """Refuse a misspelled or a forgotten setting."""
    if not isinstance(values, dict):
        raise SettingsError(f"{name}: expected 'setting: value' lines")
    known = {item.name for item in fields(kind)}
    if unknown := [str(key) for key in values if key not in known]:
        raise SettingsError(f"{name}: unknown setting {', '.join(unknown)}. Known: {', '.join(sorted(known))}")
<<<<<<< HEAD
    required = {"Settings": ["file", "time", "channels"], "TimeAxis": ["column", "interval"],
                "WindowSize": ["length"]}.get(kind.__name__, [])
=======
    required = {"Settings": ["file", "time", "channels", "segments"], "TimeAxis": ["column", "interval"],
                "SegmentRule": ["min_length"]}.get(kind.__name__, [])
>>>>>>> 339ce64416ce749f449c274f65fca893fea4297b
    if absent := [key for key in required if values.get(key) is None]:
        raise SettingsError(f"{name}: {', '.join(absent)} is missing")
    # An empty value ("format:" or "format: null") means the default.
    return {key: value for key, value in values.items() if value is not None}


def _duration(name: str, value) -> pd.Timedelta:
    if isinstance(value, pd.Timedelta):
        return value
    text = str(value).strip()
    if text.replace(".", "", 1).isdigit() and float(text) != 0:
        raise SettingsError(f"time: {name} ({text}) needs a unit, such as 30s, 1min or 1h "
                            "(a time such as 1:00:00 must be written in quotes)")
    try:
        duration = pd.Timedelta(f"{text[:-1]}D" if text.endswith("d") else value)
    except (ValueError, TypeError):
        duration = pd.NaT
    if duration is pd.NaT:
        raise SettingsError(f"time: cannot read {name} ({text}), write for example 30s, 1min or 1h")
    return duration


def _number(name: str, value) -> float:
    try:
        if isinstance(value, bool):
            raise ValueError
        number = float(value)
    except (TypeError, ValueError):
        number = math.nan
    if math.isnan(number):
        raise SettingsError(f"{name} must be a number, not {value!r}")
    return number


def _is_whole(value, smallest: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= smallest


def _codes(name: str, value) -> list:
    codes = [] if value is None else list(value) if isinstance(value, (list, tuple, set)) else [value]
    for code in codes:
        # YAML reads no, off, yes and on as true or false.
        if isinstance(code, bool) or not isinstance(code, (str, Real)):
            raise SettingsError(f"{name}: write {code!r} in quotes if it is a text")
    return codes


def _set(instance, name: str, value) -> None:
    object.__setattr__(instance, name, value)
