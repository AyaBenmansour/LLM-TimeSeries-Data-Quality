"""Missing completely at random, at random (MAR) and not at random (MNAR).

The mechanism decides where gaps start inside the scheduled interval; the pattern
decides what each gap looks like. For MCAR, MAR and soft MNAR the start probability is

    p_i = 1 / (1 + exp(-(b0 + b1 z_i)))

with b1 = 0 for MCAR, z the standardised causing sensor for MAR, and z the distance of
the value itself above its limit, in units of S, for soft MNAR. b0 is tuned so that the
missing share meets its target. With one uniform draw u_i per reading, reading i starts
a gap when logit(u_i) - b1 z_i < b0. Raising b0 therefore adds readings in the order of
that score, and stopping at the target gives the tuned b0 directly.

Under the MNAR limit rule, every value beyond the sensor limit is lost.
"""

from __future__ import annotations

from numbers import Integral, Real

import numpy as np

from .config import MECHANISMS, map_severity
from .core import Candidate, Context, Phase, Reject, check
from .value_checks import longest_run


COMMON = {"representation", "target_fraction", "pattern", "block_length", "max_fraction"}
FIELDS = {"mcar": COMMON,
          "mar": COMMON | {"cause_channel", "cause_side", "slope", "min_cause_levels", "max_cause_correlation"},
          "mnar": COMMON | {"rule", "side", "limit_source", "slope"}}


def _bounds(raw):
    if isinstance(raw, dict) and "choices" in raw:
        return list(raw["choices"])
    return [map_severity(0, raw), map_severity(1, raw)]


def validate_mechanism_params(key: str, p: dict) -> None:
    if set(p) != FIELDS[key]:
        raise ValueError(f"Unexpected or missing {key} parameters: {sorted(set(p) ^ FIELDS[key])}")
    menus = {"representation": ("nan", "drop_records"), "pattern": ("block", "isolated"),
             "cause_side": ("high", "low"), "rule": ("limit", "soft"), "side": ("upper", "lower"),
             "limit_source": ("quantile", "hardware")}
    for field in p.keys() & menus.keys():
        if p[field] not in menus[field]:
            raise ValueError(f"{key}.{field} must be one of {menus[field]}")
    def real(v): return isinstance(v, Real) and not isinstance(v, bool) and np.isfinite(v)
    if not all(real(v) and 0 < v < 1 for v in [*_bounds(p["target_fraction"]), p["max_fraction"]]):
        raise ValueError(f"{key}.target_fraction and max_fraction must lie strictly between zero and one")
    if not all(real(v) and v >= 2 for v in _bounds(p["block_length"])):
        raise ValueError(f"{key}.block_length must be at least 2")
    if "slope" in p and not all(real(v) and v > 0 for v in _bounds(p["slope"])):
        raise ValueError(f"{key}.slope must be positive")
    if key == "mar":
        if not isinstance(p["cause_channel"], str) or not p["cause_channel"]:
            raise ValueError("mar.cause_channel must name the sensor that causes the gaps")
        levels = p["min_cause_levels"]
        if not isinstance(levels, Integral) or isinstance(levels, bool) or levels < 2:
            raise ValueError("mar.min_cause_levels must be an integer of at least 2")
        if not real(p["max_cause_correlation"]) or not 0 < p["max_cause_correlation"] <= 1:
            raise ValueError("mar.max_cause_correlation must lie in (0, 1]")


def _draw(c: Context, z: np.ndarray, slope: float, target: float, length: int):
    """Add gap starts in the order of their score until the missing share meets the target."""
    n = len(c.idx)
    wanted = target * n
    u = c.rng.uniform(np.finfo(float).tiny, 1, n)
    score = np.log(u) - np.log1p(-u) - slope * z
    mask = np.zeros(n, dtype=bool)
    starts, b0 = [], -np.inf
    for i in np.argsort(score, kind="stable"):
        if length == 1:
            if mask[max(0, i - 1):i + 2].any():
                continue
        elif mask[i]:
            continue
        added = int((~mask[i:i + length]).sum())
        before = int(mask.sum())
        if starts and abs(before - wanted) <= abs(before + added - wanted):
            break
        mask[i:i + length] = True
        starts.append(int(i))
        b0 = float(score[i])
        if mask.sum() >= wanted:
            break
    probability = 1 / (1 + np.exp(-(b0 + slope * z)))
    return mask, starts, {"b0": b0, "b1": slope, "mean_start_probability": float(probability.mean())}


def _limit(c: Context, target: float) -> float:
    upper = c.p["side"] == "upper"
    if c.p["limit_source"] == "hardware":
        limit = c.meta.get("upper_limit" if upper else "lower_limit")
        if limit is None or not np.isfinite(limit):
            raise Reject("hardware_limit_unavailable", side=c.p["side"])
        return float(limit)
    if not len(c.stats.values):
        raise Reject("limit_requires_reference_values")
    return float(np.quantile(c.stats.values, 1 - target if upper else target, method=c.stats.quantile_method))


def transform_mechanism(c: Context) -> Candidate:
    p, x, n = c.p, c.x[c.idx], len(c.idx)
    checks = [check("existing_measurements", np.isfinite(x).all())]
    target = float(map_severity(c.severity, p["target_fraction"]))
    length = 1 if p["pattern"] == "isolated" else int(np.floor(map_severity(c.severity, p["block_length"]) + .5))
    params = {"representation": p["representation"], "mechanism": c.key, "pattern": p["pattern"],
              "target_fraction": target}
    metrics = {}
    if c.key == "mnar":
        sign = 1 if p["side"] == "upper" else -1
        limit = _limit(c, target)
        beyond = sign * (x - limit) > 0
        params.update(rule=p["rule"], side=p["side"], limit=limit, limit_source=p["limit_source"])
    if c.key == "mnar" and p["rule"] == "limit":
        mask = beyond
        params["pattern"] = "beyond_limit"
        checks.append(check("values_beyond_limit", mask.any(), limit=limit))
    else:
        slope, z = 0., np.zeros(n)
        if c.key == "mar":
            cause = c.cause
            if cause is None or not np.isfinite(cause).all():
                raise Reject("cause_not_observed", channel=p["cause_channel"])
            checks.append(check("cause_varies", len(np.unique(cause)) >= p["min_cause_levels"],
                                levels=int(len(np.unique(cause))), required=p["min_cause_levels"]))
            r = 0. if np.ptp(x) == 0 else float(abs(np.corrcoef(cause, x)[0, 1]))
            checks.append(check("cause_does_not_follow_target", r <= p["max_cause_correlation"],
                                absolute_correlation=r, maximum=p["max_cause_correlation"]))
            z = (cause - cause.mean()) / cause.std() * (1 if p["cause_side"] == "high" else -1)
            slope = float(map_severity(c.severity, p["slope"]))
            params.update(cause_channel=p["cause_channel"], cause_side=p["cause_side"])
        elif c.key == "mnar":
            if not np.isfinite(c.stats.scale) or c.stats.scale <= 0:
                raise Reject("unavailable_positive_scale", scale_source=c.stats.source)
            z = sign * (x - limit) / c.stats.scale
            slope = float(map_severity(c.severity, p["slope"]))
        mask, starts, fitted = _draw(c, z, slope, target, length)
        params.update(fitted, block_length=length)
        metrics["gap_starts"] = len(starts)
        if slope:
            # A chance draw may point the wrong way, and its label would then be false.
            shift = float(z[starts].mean() - np.delete(z, starts).mean()) if len(starts) < n else 0.
            checks.append(check("starts_follow_the_cause", shift > 0, mean_shift=shift))
            metrics["mean_shift_of_cause_at_starts"] = shift
    share = float(mask.mean())
    checks.append(check("enough_values_left", share <= p["max_fraction"], missing_fraction=share,
                        maximum=p["max_fraction"]))
    if c.key == "mnar":
        metrics["share_of_missing_beyond_limit"] = float(beyond[mask].mean())
    gaps = int(np.sum(np.diff(np.r_[0, mask.astype(int)]) == 1))
    metrics.update(pattern=params["pattern"], missing_count=int(mask.sum()), interval_missing_fraction=share,
                   gap_count=gaps, longest_gap_samples=longest_run(mask),
                   channel_missing_fraction=float(mask.sum() / len(c.x)))
    phase = Phase(c.family, c.subtype, c.idx.copy(), missing=p["representation"], mask=mask, metrics=metrics)
    return Candidate([phase], params, checks)


__all__ = ["MECHANISMS", "transform_mechanism", "validate_mechanism_params"]
