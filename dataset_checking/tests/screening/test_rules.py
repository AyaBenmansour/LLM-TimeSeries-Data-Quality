"""Context-dependent rules: constants, freezes, sensor-specific conditions, run boundaries, regimes."""
import numpy as np
import pandas as pd

from fyp_checker.screen import fit_profile

from conftest import acc_row, make_ds, make_loaded, minutes, screen

BASE = {"time": {"nominal_interval_s": 60, "interval_tolerance_s": 0, "gap_threshold_s": 60},
        "segments": {"min_points": 3}}


def test_legitimate_constant_at_documented_value_is_not_flagged(rng):
    ds = make_ds({"flow": "continuous"})
    x = rng.normal(10, 1, 200)
    x[50:150] = 0.0  # pump off: documented legitimate state
    cfg = {**BASE, "constant_run": {"channels": ["@continuous"], "min_points": 10, "exempt_values": {"flow": [0.0]}}}
    flags, scr = screen(ds, make_loaded(ds, minutes(200), {"flow": x}), cfg)
    assert (flags["rule"] == "long_exact_constant").sum() == 0
    assert acc_row(scr, "flow")["n_constant_at_documented_value"] == 100


def test_constant_run_is_review_not_defect_by_default(rng):
    ds = make_ds({"t": "continuous"})
    x = rng.normal(20, 1, 100)
    x[30:60] = 21.37
    cfg = {**BASE, "constant_run": {"channels": ["@continuous"], "min_points": 10}}
    flags, scr = screen(ds, make_loaded(ds, minutes(100), {"t": x}), cfg)
    f = flags[flags["rule"] == "long_exact_constant"].iloc[0]
    assert f["category"] == "uncertain_requires_review" and f["reference_action"] == "review"
    assert acc_row(scr, "t")["n_provisional_hold"] == 0  # review keeps the data eligible


def test_abnormal_joint_freeze_held_with_margin(rng):
    ds = make_ds({"a": "continuous", "b": "continuous", "c": "continuous"})
    X = {k: rng.normal(0, 1, 120) for k in "abc"}
    for k in "abc":
        X[k][40:60] = X[k][40]
    cfg = {**BASE, "rules": [{"type": "joint_constant", "name": "all_freeze", "channels": ["@all"], "min_points": 6,
                              "category": "suspected_measurement_defect", "action": "hold", "margin_points": 2}]}
    flags, scr = screen(ds, make_loaded(ds, minutes(120), X), cfg)
    f = flags[flags["rule"] == "all_freeze"]
    assert len(f) == 1 and f.iloc[0]["n_observations"] == 20
    assert acc_row(scr, "a")["n_provisional_hold"] == 24  # 20 + 2 margin each side


def test_sample_and_hold_sensor_needs_longer_constant(rng):
    # analyser refreshed every 6 minutes: 6 equal one-minute samples are expected, not a freeze
    ds = make_ds({"an": ("continuous", "sampled_analyzer", None, 6.0)})
    x = np.repeat(rng.normal(0, 1, 20), 6)
    cfg = {**BASE, "constant_run": {"channels": ["@continuous"], "min_points": 4, "sample_and_hold_multiplier": 3}}
    flags, _ = screen(ds, make_loaded(ds, minutes(len(x)), {"an": x}), cfg)
    assert (flags["rule"] == "long_exact_constant").sum() == 0
    x[30:60] = x[30]  # 30 min unchanged = 5 refresh periods > 3 x 6 min
    flags, _ = screen(ds, make_loaded(ds, minutes(len(x)), {"an": x}), cfg)
    assert (flags["rule"] == "long_exact_constant").sum() == 1


def test_sensor_specific_condition_only_on_named_channels(rng):
    ds = make_ds({"rh": "continuous", "temp": "continuous"})
    rh = rng.uniform(20, 80, 50)
    temp = rng.uniform(-5, 5, 50)
    rh[10] = 104.0
    cfg = {**BASE, "rules": [{"type": "per_channel_condition", "name": "rh_outside_0_100", "channels": ["rh"],
                              "expr": "(x < 0) | (x > 100)", "category": "suspected_measurement_defect",
                              "evidence_level": "documented_evidence", "action": "hold"}]}
    flags, scr = screen(ds, make_loaded(ds, minutes(50), {"rh": rh, "temp": temp}), cfg)
    f = flags[flags["rule"] == "rh_outside_0_100"]
    assert f["channel"].tolist() == ["rh"] and f["n_observations"].sum() == 1
    assert acc_row(scr, "temp")["n_provisional_hold"] == 0  # negative temperatures are not touched


def test_discrete_state_outside_documented_states():
    ds = make_ds({"s": "binary"})
    flags, _ = screen(ds, make_loaded(ds, minutes(6), {"s": np.array([0, 1, 1, 2, 0, 1], float)}), BASE)
    f = flags[flags["rule"] == "unexpected_discrete_state"]
    assert f["n_observations"].sum() == 1


def test_simulation_runs_never_merge():
    ds = make_ds({"x": "continuous"}, cadence=180)
    n = 10
    ts = np.tile(np.arange(n) * 180.0, 2)
    groups = np.array(["run0001"] * n + ["run0002"] * n, dtype=object)
    x = np.r_[np.full(n, 1.0), np.full(n, 1.0)]  # identical constants across the run seam
    cfg = {"time": {"nominal_interval_s": 180, "interval_tolerance_s": 0},
           "constant_run": {"channels": ["@continuous"], "min_points": 12}, "segments": {"min_points": 3}}
    L = make_loaded(ds, pd.Series(ts), {"x": x}, groups=groups, time_kind="relative_seconds")
    flags, scr = screen(ds, L, cfg)
    assert (flags["rule"] == "long_exact_constant").sum() == 0  # 10 + 10 must not be joined into 20
    seg = pd.DataFrame(scr.segments)
    assert sorted(seg["group_id"]) == ["run0001", "run0002"] and (seg["n_points"] == n).all()
    assert (flags["rule"] == "duplicate_timestamp_identical_values").sum() == 0


def test_statistical_candidates_stay_review_only(rng):
    ds = make_ds({"y": "continuous"})
    x = rng.normal(0, 1, 400)
    x[300] = 40.0
    cfg = {**BASE, "statistical": {"channels": ["@continuous"], "global_outlier": {"k": 8},
                                   "isolated_spike": {"k": 8}}}
    L = make_loaded(ds, minutes(400), {"y": x})
    calib = np.zeros(400, bool)
    calib[:200] = True
    prof = fit_profile(ds, L, cfg, calib, {"test": True})
    flags, scr = screen(ds, L, cfg, profile=prof, calib=calib)
    st = flags[flags["category"] == "statistical_candidate"]
    assert len(st) >= 1 and set(st["reference_action"]) == {"review"}
    assert set(st["evidence_level"]) == {"statistical_suspicion"}
    r = acc_row(scr, "y")
    assert r["n_provisional_hold"] == 0 and r["n_invalid_total"] == 0
    assert r["n_eligible_before_min_length"] == 400  # never auto-converted into a defect/exclusion


def test_per_test_channel_restriction_and_diff_scale(rng):
    ds = make_ds({"duty": "continuous", "temp": "continuous"})
    duty = np.where((np.arange(600) // 50) % 2 == 0, 0.0, 6.0) + rng.normal(0, 0.01, 600)  # bimodal
    temp = rng.normal(50, 1, 600)
    cfg = {**BASE, "statistical": {"channels": ["@continuous"],
                                   "global_outlier": {"k": 10, "channels": ["temp"]}}}
    L = make_loaded(ds, minutes(600), {"duty": duty, "temp": temp})
    calib = np.zeros(600, bool)
    calib[:40] = True  # calibration sees only the 'off' state
    prof = fit_profile(ds, L, cfg, calib, {})
    flags, _ = screen(ds, L, cfg, profile=prof, calib=calib)
    assert "duty" not in set(flags.loc[flags["rule"] == "global_outlier", "channel"])


def test_value_resolution_regime_splits_segments():
    ds = make_ds({"a": "continuous", "b": "continuous"}, cadence=3600)
    n = 200
    k = np.arange(n)
    a = np.where(k < 100, (k % 37) / 600.0, (k % 37) / 600.0 + 1e-4 * np.sqrt(2))
    b = np.where(k < 100, (k % 11) / 600.0, (k % 11) / 600.0 + 1e-4 * np.sqrt(3))
    cfg = {"time": {"nominal_interval_s": 3600, "interval_tolerance_s": 0}, "segments": {"min_points": 10},
           "rules": [{"type": "value_resolution_regime", "channels": ["@continuous"], "grid_denominator": 600,
                      "row_fraction": 0.95, "min_run_points": 24}]}
    L = make_loaded(ds, pd.Series(pd.date_range("2020-01-01", periods=n, freq="h")), {"a": a, "b": b})
    flags, scr = screen(ds, L, cfg)
    f = flags[flags["rule"] == "value_resolution_regime_change"]
    assert len(f) == 1 and f.iloc[0]["reference_action"] == "boundary"
    assert [s["n_points"] for s in scr.segments if s["channel"] == "a"] == [100, 100]
    assert [r["on_grid"] for r in scr.resolution_regimes] == [True, False]
