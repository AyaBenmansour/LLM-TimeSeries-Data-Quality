"""Mechanism-aware artificial missingness, inspired by TSGap's pattern catalog.

Artificial masks are distinct from native gaps. Pointwise/decay can use a fixed
count or calibrated Bernoulli probabilities; blocks use mechanism-dependent
start scores, and dependent Markov chains use mechanism-dependent onset hazards,
never relocated masks.
"""
from __future__ import annotations

from numbers import Integral, Real

import numpy as np

from .config import MECHANISMS, map_severity
from .core import Candidate, Context, Phase, Reject, check
from .value_checks import longest_run


PATTERNS = ("pointwise", "isolated", "block", "monotone", "decay", "markov", "gilbert_elliott")
RATE_MODES = ("auto", "exact_count", "expected_rate")
COMMON = {"representation", "target_fraction", "pattern", "block_length", "block_length_range",
          "block_density", "decay_rate", "decay_center", "persist", "bad_loss", "good_loss", "max_fraction",
          "rate_mode", "rate_tolerance"}
FIELDS = {
    "mcar": COMMON,
    "mar": COMMON | {"cause_channel", "cause_channels", "cause_weights", "cause_sides",
                     "cause_side", "slope", "base_rate", "min_cause_levels", "max_cause_correlation"},
    "mnar": COMMON | {"rule", "side", "limit_source", "slope"},
}


def _bounds(raw):
    if isinstance(raw, dict) and "choices" in raw:
        return list(raw["choices"])
    return [map_severity(0, raw), map_severity(1, raw)]


def _real(v):
    return isinstance(v, Real) and not isinstance(v, bool) and np.isfinite(v)


def driver_names(p):
    single, multi = p["cause_channel"], p["cause_channels"]
    if multi is None:
        names = [single]
    elif single is None:
        names = multi
    else:
        raise ValueError("specify cause_channel or cause_channels, not both")
    if (not isinstance(names, (list, tuple)) or not names
            or any(not isinstance(n, str) or not n for n in names)
            or len(set(names)) != len(names)):
        raise ValueError("MAR requires distinct named cause_channel or cause_channels")
    return list(names)


def _rate_mode(key, p):
    """Resolve rate policy while rejecting combinations that would mislabel a process."""
    requested = p["rate_mode"]
    if key == "mnar" and p["rule"] == "limit":
        if requested != "auto":
            raise ValueError("legacy limit MNAR determines its rate from the threshold; use rate_mode: auto")
        return "threshold"
    pattern = p["pattern"]
    if requested == "auto":
        return "expected_rate" if pattern in {"markov", "gilbert_elliott"} else "exact_count"
    if requested == "exact_count" and pattern in {"markov", "gilbert_elliott"}:
        raise ValueError(f"{pattern} requires expected_rate; an exact count would condition or alter the state process")
    if requested == "expected_rate" and pattern in {"isolated", "block", "monotone"}:
        raise ValueError(f"{pattern} uses a fixed budget; choose exact_count or auto")
    return requested


def validate_mechanism_params(key: str, p: dict) -> None:
    if set(p) != FIELDS[key]:
        raise ValueError(f"Unexpected or missing {key} parameters: {sorted(set(p) ^ FIELDS[key])}")
    menus = {"representation": ("nan", "drop_records"), "pattern": PATTERNS, "rate_mode": RATE_MODES,
             "cause_side": ("high", "low"), "rule": ("limit", "soft"),
             "side": ("upper", "lower", "extreme"), "limit_source": ("quantile", "hardware")}
    for field in p.keys() & menus.keys():
        if p[field] not in menus[field]:
            raise ValueError(f"{key}.{field} must be one of {menus[field]}")
    if not _real(p["max_fraction"]) or not 0 < p["max_fraction"] < 1:
        raise ValueError(f"{key}.max_fraction must be in (0, 1)")
    if not all(_real(v) and 0 < v <= p["max_fraction"] for v in _bounds(p["target_fraction"])):
        raise ValueError(f"{key}.target_fraction must be positive and <= max_fraction")
    if not all(_real(v) and v >= 2 for v in _bounds(p["block_length"])):
        raise ValueError(f"{key}.block_length must be at least 2")
    bounds = p["block_length_range"]
    if bounds is not None and (not isinstance(bounds, (list, tuple)) or len(bounds) != 2
            or not all(isinstance(v, Integral) and not isinstance(v, bool) and v >= 2 for v in bounds)
            or bounds[0] > bounds[1]):
        raise ValueError("block_length_range must be two ordered integers >= 2")
    for name in ("block_density", "decay_center", "good_loss"):
        if not _real(p[name]) or not 0 <= p[name] <= 1:
            raise ValueError(f"{name} must be in [0, 1]")
    if not _real(p["decay_rate"]) or p["decay_rate"] <= 0:
        raise ValueError("decay_rate must be positive")
    if not _real(p["persist"]) or not 0 <= p["persist"] < 1:
        raise ValueError("persist must be in [0, 1)")
    if not _real(p["bad_loss"]) or not p["good_loss"] < p["bad_loss"] <= 1:
        raise ValueError("require 0 <= good_loss < bad_loss <= 1")
    if key != "mcar" and p["pattern"] in {"monotone", "gilbert_elliott"}:
        raise ValueError(f"{p['pattern']} is value-independent; use MCAR or a mechanism-aware pattern")
    if "slope" in p and not all(_real(v) and v > 0 for v in _bounds(p["slope"])):
        raise ValueError(f"{key}.slope must be positive")
    if key == "mar":
        names = driver_names(p)
        weights = p["cause_weights"]
        if weights is not None and (not isinstance(weights, (tuple, list)) or len(weights) != len(names)
                or not all(_real(v) and v > 0 for v in weights)):
            raise ValueError("cause_weights must contain one positive finite weight per driver")
        sides = p["cause_sides"]
        if sides is not None and (not isinstance(sides, (list, tuple)) or len(sides) != len(names)
                or any(s not in {"high", "low"} for s in sides)):
            raise ValueError("cause_sides must contain high/low for each driver")
        levels = p["min_cause_levels"]
        if not isinstance(levels, Integral) or isinstance(levels, bool) or levels < 2:
            raise ValueError("mar.min_cause_levels must be an integer of at least 2")
        if not _real(p["max_cause_correlation"]) or not 0 <= p["max_cause_correlation"] <= 1:
            raise ValueError("mar.max_cause_correlation must lie in [0, 1]")
        if not _real(p["base_rate"]) or not 0 <= p["base_rate"] < 1:
            raise ValueError("mar.base_rate must lie in [0, 1)")
    if key == "mnar" and p["rule"] == "limit" and p["side"] == "extreme":
        raise ValueError("legacy limit MNAR requires upper or lower; use soft for both extremes")
    resolved = _rate_mode(key, p)
    tolerance = p["rate_tolerance"]
    if tolerance is not None:
        if not _real(tolerance) or not 0 <= tolerance <= 1:
            raise ValueError("rate_tolerance must be an absolute fraction in [0, 1]")
        if resolved != "expected_rate":
            raise ValueError("rate_tolerance applies only to expected_rate (exact_count already controls the count)")


def _sigmoid(v):
    return 1 / (1 + np.exp(-np.clip(v, -700, 700)))


def _standardize(v, eligible):
    out = np.zeros(len(v), dtype=float)
    clean = v[eligible]
    spread = clean.std()
    if not np.isfinite(spread) or spread <= 0:
        raise Reject("constant_mechanism_signal")
    out[eligible] = (clean - clean.mean()) / spread
    return out


def _score_order(c, score, eligible):
    # A logistic latent draw: larger score makes an eligible position earlier.
    u = c.rng.uniform(np.finfo(float).tiny, 1, len(score))
    rank = np.log(u) - np.log1p(-u) - score
    order = np.argsort(rank, kind="stable")
    return order[eligible[order]]


def _budget_draw(c, score, eligible, triggerable, wanted, pattern, length):
    """Fixed artificial budget; preserve score-dependent starts, not relocated blocks."""
    mask = np.zeros(len(score), dtype=bool)
    starts = []
    p = c.p
    order = _score_order(c, score, triggerable)
    block_count = int(np.floor(wanted * p["block_density"] + .5)) if pattern == "block" else 0
    remaining = block_count
    lengths = []
    for i in order:
        if remaining <= 0:
            break
        if mask[i]:
            continue
        span = length if p["block_length_range"] is None else int(c.rng.integers(
            p["block_length_range"][0], p["block_length_range"][1] + 1))
        positions = np.arange(i, min(i + span, len(mask)))
        positions = positions[eligible[positions] & ~mask[positions]][:remaining]
        if not len(positions):
            continue
        mask[positions] = True
        starts.append(int(i))
        lengths.append(int(len(positions)))
        remaining -= len(positions)
    if remaining:
        raise Reject("block_budget_unreachable", missing=remaining)
    count = int(mask.sum())
    for i in order if pattern == "isolated" else _score_order(c, score, triggerable):
        if count >= wanted:
            break
        if mask[i]:
            continue
        if pattern == "isolated":
            # Strictly isolated in the artificial mask, and not next to a native NaN.
            lo, hi = max(0, i-1), min(len(mask), i+2)
            if mask[lo:hi].any() or np.any(~np.isfinite(c.x[c.idx[lo:hi]])):
                continue
        mask[i] = True
        count += 1
        starts.append(int(i))
    if count != wanted:
        raise Reject("missing_budget_unreachable", requested=wanted, achieved=count, pattern=pattern)
    return mask, starts, {"rate_control": "fixed_count", "block_missing_count": block_count,
                          "block_new_missing_counts": lengths}


def _calibrate(score, eligible, target, floor=0.0):
    """Match mean Bernoulli probability over eligible observations."""
    lo, hi = -max(50.0, float(np.max(abs(score))) + 50), max(50.0, float(np.max(abs(score))) + 50)
    for _ in range(64):
        mid = (lo + hi) / 2
        if np.maximum(_sigmoid(score[eligible] + mid), floor).mean() < target:
            lo = mid
        else:
            hi = mid
    offset = (lo + hi) / 2
    p = np.where(eligible, np.maximum(_sigmoid(score + offset), floor), 0.0)
    return offset, p


def _stationary_chain(c, eligible, target, *, leaky):
    """TSGap-style stationary on/off or packet-loss model in record order."""
    persist = c.p["persist"]
    good, bad = (c.p["good_loss"], c.p["bad_loss"]) if leaky else (0.0, 1.0)
    occupancy = (target - good) / (bad - good)
    if not 0 <= occupancy < 1:
        raise Reject("infeasible_burst_rate", target=target, good_loss=good, bad_loss=bad)
    onset = occupancy * (1-persist) / (1-occupancy)
    if onset > 1 + 1e-12:
        raise Reject("infeasible_burst_rate", target=target, maximum=good + (bad-good)/(2-persist))
    onset = min(1.0, onset)
    states = np.zeros(len(eligible), bool)
    states[0] = c.rng.random() < occupancy
    for t in range(1, len(states)):
        states[t] = c.rng.random() < (persist if states[t-1] else onset)
    mask = eligible & (c.rng.random(len(states)) < np.where(states, bad, good))
    return mask, np.flatnonzero(states & ~np.r_[False, states[:-1]] & eligible), {
        "rate_control": "expected_fraction", "expected_missing_fraction": target,
        "persist": persist, "onset_probability": onset, "good_loss": good, "bad_loss": bad,
        "bad_state_count": int(states.sum())}


def _dependent_markov(c, score, eligible, triggerable, target):
    """Mechanism-dependent onset, state persistence; calibrate expected *new* loss.

    At unknown/ineligible readings a new outage cannot be triggered, but an
    existing one can continue. Cap onset by persistence for monotone calibration.
    """
    persist = c.p["persist"]
    if persist <= 0:
        raise Reject("dependent_markov_requires_positive_persistence")

    def expected(hazard):
        state, total = 0.0, 0.0
        for h, e in zip(hazard, eligible):
            state = persist * state + (1-state) * h
            if e:
                total += state
        return total / eligible.sum()

    maximum = expected(persist * triggerable)
    if target > maximum + 1e-10:
        raise Reject("infeasible_burst_rate", target=target, maximum=maximum)
    bound = max(50.0, float(np.max(abs(score))) + 50)
    lo, hi = -bound, bound
    for _ in range(48):
        mid = (lo + hi) / 2
        hazard = np.where(triggerable, persist * _sigmoid(score + mid), 0.0)
        if expected(hazard) < target:
            lo = mid
        else:
            hi = mid
    intercept = (lo + hi) / 2
    hazard = np.where(triggerable, persist * _sigmoid(score + intercept), 0.0)
    state = False
    states = np.zeros(len(score), bool)
    starts = []
    for i, h in enumerate(hazard):
        prior = state
        state = c.rng.random() < (persist if prior else h)
        states[i] = state
        if state and not prior:
            starts.append(i)
    return states & eligible, starts, {"rate_control": "expected_fraction",
        "expected_missing_fraction": expected(hazard), "persist": persist, "b0": intercept,
        "mean_start_probability": float(hazard[triggerable].mean()), "max_onset_probability": persist}


def _limit(c: Context, target: float) -> float:
    """Legacy, explicitly selected deterministic scenario; not the MNAR default."""
    upper = c.p["side"] == "upper"
    if c.p["limit_source"] == "hardware":
        limit = c.meta.get("upper_limit" if upper else "lower_limit")
        if limit is None or not np.isfinite(limit):
            raise Reject("hardware_limit_unavailable", side=c.p["side"])
        return float(limit)
    if not len(c.stats.values):
        raise Reject("limit_requires_reference_values")
    return float(np.quantile(c.stats.values, 1-target if upper else target, method=c.stats.quantile_method))


def transform_mechanism(c: Context) -> Candidate:
    p, x, n = c.p, c.x[c.idx], len(c.idx)
    eligible = np.isfinite(x) if c.eligible is None else c.eligible.copy() & np.isfinite(x)
    target = float(map_severity(c.severity, p["target_fraction"]))
    pattern = p["pattern"]
    mode = _rate_mode(c.key, p)
    length = 1 if pattern in {"pointwise", "isolated"} else int(np.floor(map_severity(c.severity, p["block_length"]) + .5))
    params = {"representation": p["representation"], "mechanism": c.key, "pattern": pattern,
              "target_fraction": target, "rate_mode": mode, "requested_rate_mode": p["rate_mode"],
              "rate_tolerance": p["rate_tolerance"], "block_length": length, "time_axis": "record_order",
              "mechanism_scope": "gap_onset" if pattern in {"block", "markov"} else "point"}
    metrics = {"native_missing_in_support": int(np.isnan(x).sum()),
               "excluded_before_driver_alignment": int((~eligible).sum())}
    checks = []
    triggerable = eligible.copy()
    if c.key == "mar":
        names = driver_names(p)
        cause = None if c.cause is None else np.asarray(c.cause).reshape(n, len(names))
        if cause is None:
            raise Reject("cause_not_observed", channels=names)
        triggerable &= np.isfinite(cause).all(axis=1)
        if not triggerable.any():
            raise Reject("cause_not_observed", channels=names)
        if pattern not in {"block", "markov"}:
            eligible = triggerable.copy()
    checks.append(check("eligible_measurements", eligible.any(), count=int(eligible.sum())))
    z = np.zeros(n)
    slope = 0.0
    if c.key == "mar":
        sides = p["cause_sides"] or [p["cause_side"]] * len(names)
        weights = np.asarray(p["cause_weights"] or [1.] * len(names), dtype=float)
        weights /= weights.max()
        weights /= weights.sum()
        correlations = {}
        for j, (name, weight, side) in enumerate(zip(names, weights, sides)):
            observed = cause[triggerable, j]
            checks.append(check("cause_varies", len(np.unique(observed)) >= p["min_cause_levels"],
                                channel=name, levels=int(len(np.unique(observed))), required=p["min_cause_levels"]))
            correlations[name] = (None if np.ptp(x[triggerable]) == 0 else
                                  float(np.corrcoef(observed, x[triggerable])[0, 1]))
            z += weight * _standardize(cause[:, j], triggerable) * (1 if side == "high" else -1)
        if np.std(z[triggerable]) <= 1e-12:
            raise Reject("constant_combined_driver")
        slope = float(map_severity(c.severity, p["slope"]))
        params.update(cause_channel=p["cause_channel"], cause_channels=names, cause_side=p["cause_side"],
                      cause_sides=sides, cause_weights=weights.tolist())
        metrics.update(driver_correlations=correlations,
                       high_correlation_drivers=[name for name, r in correlations.items()
                           if r is not None and abs(r) > p["max_cause_correlation"]])
    elif c.key == "mnar":
        params.update(rule=p["rule"], side=p["side"])
        if p["rule"] == "soft":
            standardized = _standardize(x, eligible)
            z = abs(standardized) if p["side"] == "extreme" else standardized * (1 if p["side"] == "upper" else -1)
            if np.std(z[eligible]) <= 1e-12:
                raise Reject("constant_mechanism_signal")
            slope = float(map_severity(c.severity, p["slope"]))
    score = slope * z
    eligible_count = int(eligible.sum())
    wanted = int(np.floor(target * eligible_count + .5))
    if mode == "exact_count" and (wanted == 0 or wanted / eligible_count > p["max_fraction"]):
        raise Reject("exact_count_infeasible", requested_count=wanted, eligible_count=eligible_count,
                     maximum_fraction=p["max_fraction"])
    if mode == "expected_rate" and p["rate_tolerance"] is not None:
        tolerance = p["rate_tolerance"]
        min_count = max(1, int(np.ceil((target - tolerance) * eligible_count - 1e-10)))
        max_count = int(np.floor(min(target + tolerance, p["max_fraction"]) * eligible_count + 1e-10))
        if min_count > max_count:
            raise Reject("rate_tolerance_infeasible", eligible_count=eligible_count,
                         target_fraction=target, rate_tolerance=tolerance)
    starts = []
    if c.key == "mnar" and p["rule"] == "limit":
        limit = _limit(c, target)
        beyond = eligible & ((x > limit) if p["side"] == "upper" else (x < limit))
        mask = beyond
        params.update(pattern="beyond_limit", limit=limit, limit_source=p["limit_source"], mechanism_scope="point")
        metrics.update(rate_control="threshold", share_of_missing_beyond_limit=1.0)
    elif pattern == "pointwise" and c.key == "mcar" and mode == "exact_count":
        mask = np.zeros(n, bool)
        mask[c.rng.choice(np.flatnonzero(eligible), wanted, replace=False)] = True
        starts = np.flatnonzero(mask)
        metrics.update(rate_control="fixed_count", sampling_method="uniform_without_replacement")
    elif pattern in {"isolated", "block"}:
        mask, starts, achieved = _budget_draw(c, score, eligible, triggerable, wanted, pattern, length)
        metrics.update(achieved)
        params.update(block_density=p["block_density"], block_length_range=p["block_length_range"])
    elif pattern == "monotone":
        mask = np.zeros(n, bool)
        mask[np.flatnonzero(eligible)[-wanted:]] = True
        starts = [int(np.flatnonzero(mask)[0])]
        metrics["rate_control"] = "fixed_count"
        params["mechanism_scope"] = "value_independent_time_pattern"
    elif pattern == "decay" and c.key == "mcar" and mode == "exact_count":
        weights = np.maximum(_sigmoid(p["decay_rate"] * (np.linspace(0, 1, n) - p["decay_center"])), .01)
        weights = weights[eligible]
        mask = np.zeros(n, bool)
        mask[c.rng.choice(np.flatnonzero(eligible), wanted, replace=False, p=weights/weights.sum())] = True
        starts = np.flatnonzero(mask)
        params.update(decay_rate=p["decay_rate"], decay_center=p["decay_center"],
                      mechanism_scope="value_independent_time_pattern")
        metrics.update(rate_control="fixed_count", sampling_method="time_weighted_without_replacement")
    elif pattern in {"pointwise", "decay"}:
        floor = min(p.get("base_rate", 0.0), target / 2)
        if pattern == "decay":
            # Time changes probability directly; never move already selected positions.
            weights = _sigmoid(p["decay_rate"] * (np.linspace(0, 1, n) - p["decay_center"]))
            score = score + np.log(np.maximum(weights, .01))
            params.update(decay_rate=p["decay_rate"], decay_center=p["decay_center"])
            if c.key == "mcar":
                params["mechanism_scope"] = "value_independent_time_pattern"
        if mode == "exact_count":
            # Select the first K logistic priorities. High scores favor selection,
            # but no calibrated absolute Bernoulli probability is claimed.
            starts = _score_order(c, score, eligible)[:wanted]
            mask = np.zeros(n, bool)
            mask[starts] = True
            metrics.update(rate_control="fixed_count", sampling_method="logistic_priority_without_replacement")
        else:
            beta, probability = _calibrate(score, eligible, target, floor)
            mask = eligible & (c.rng.random(n) < probability)
            starts = np.flatnonzero(mask)
            metrics.update(rate_control="expected_fraction", sampling_method="bernoulli",
                           expected_missing_fraction=float(probability[eligible].mean()),
                           mean_start_probability=float(probability[eligible].mean()))
            params["b0"] = beta
    elif pattern in {"markov", "gilbert_elliott"}:
        if c.key == "mcar":
            mask, starts, achieved = _stationary_chain(c, eligible, target, leaky=pattern == "gilbert_elliott")
        else:
            mask, starts, achieved = _dependent_markov(c, score, eligible, triggerable, target)
            params["b0"] = achieved["b0"]
        metrics.update(achieved)
        params.update(persist=p["persist"])
        if pattern == "gilbert_elliott":
            params.update(good_loss=p["good_loss"], bad_loss=p["bad_loss"],
                          mechanism_scope="value_independent_hidden_state")
    else:
        raise AssertionError(f"unhandled pattern {pattern}")
    checks.append(check("new_missing_values", bool(mask.any()), count=int(mask.sum())))
    checks.append(check("only_eligible_values_masked", not (mask & ~eligible).any()))
    share = float(mask.sum() / eligible.sum())
    checks.append(check("enough_values_left", share <= p["max_fraction"], missing_fraction=share,
                        maximum=p["max_fraction"]))
    if mode == "exact_count":
        checks.append(check("exact_missing_count", int(mask.sum()) == wanted,
                            requested=wanted, achieved=int(mask.sum())))
    if mode == "expected_rate" and p["rate_tolerance"] is not None:
        details = dict(target_fraction=target, achieved_fraction=share, tolerance=p["rate_tolerance"])
        if abs(share-target) > p["rate_tolerance"] + 1e-12:
            raise Reject("missing_rate_outside_tolerance", **details)
        checks.append(check("missing_rate_within_tolerance", True, **details))
    params["b1"] = slope
    starts = np.asarray(starts, dtype=int)
    selected_starts = np.zeros(n, bool)
    selected_starts[starts] = True
    if slope and (selected_starts & triggerable).any() and (triggerable & ~selected_starts).any():
        # Realized evidence is a diagnostic, not a reason to select only unusually easy cases.
        metrics["mean_shift_of_cause_at_starts"] = float(
            z[selected_starts & triggerable].mean() - z[triggerable & ~selected_starts].mean())
    if slope and (triggerable & mask).any() and (triggerable & ~mask).any():
        metrics["mean_shift_of_score_at_missing"] = float(z[triggerable & mask].mean() - z[triggerable & ~mask].mean())
    gaps = int(np.sum(np.diff(np.r_[0, mask.astype(int)]) == 1))
    metrics.update(pattern=params["pattern"], missing_count=int(mask.sum()), eligible_count=int(eligible.sum()),
                   triggering_eligible_count=int(triggerable.sum()),
                   missing_fraction_eligible=share, interval_missing_fraction=float(mask.mean()),
                   target_missing_count=wanted, missing_count_error=int(mask.sum())-wanted,
                   missing_rate_error=share-target, gap_count=gaps, sampled_start_count=len(starts),
                   longest_gap_samples=longest_run(mask), channel_missing_fraction=float(mask.sum() / len(c.x)))
    phase = Phase(c.family, c.subtype, c.idx.copy(), missing=p["representation"], mask=mask, metrics=metrics)
    return Candidate([phase], params, checks)


__all__ = ["MECHANISMS", "PATTERNS", "RATE_MODES", "driver_names", "transform_mechanism", "validate_mechanism_params"]
