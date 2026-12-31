"""Missingness mechanisms, local hard-over, sensor storage, native gaps and rebuilt values."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tsdq import DefectInjector
from tsdq.resolution import detect_grid, quantize


def table(n=1200, seed=0, decimals=1, gaps=()):
    t = np.arange(n)
    rng = np.random.default_rng(seed)
    x = np.round(20 + 4 * np.sin(t / 60) + rng.normal(0, .3, n), decimals)
    x[list(gaps)] = np.nan
    z = np.round(5 + rng.normal(0, 1, n), 2)
    return pd.concat([pd.DataFrame({"timestamp": t, "sensor_id": name, "value": v})
                      for name, v in (("target", x), ("cause", z))], ignore_index=True)


def run(frame, item, config=None, seed=1, **metadata):
    item = {**item, "schedule": {"channels": ["target"], "max_attempts": 200, **item.get("schedule", {})}}
    result = DefectInjector(config, metadata=metadata, seed=seed).inject(frame, [item])
    assert not result.failures, result.failures
    return result


def mechanism(kind, params=None, severity=.6, seed=1, frame=None, **metadata):
    item = {"family": "missing_values", "subtype": kind, "severity": severity, "duration": 300,
            "duration_unit": "samples", "params": params or {}}
    r = run(table() if frame is None else frame, item, seed=seed, **metadata)
    return r, r.episodes[0], r.episodes[0]["channel_details"]["target"]


STORE = {"validation": {"store_like_sensor": True}}


# ---- missingness -----------------------------------------------------------------
@pytest.mark.parametrize("kind,params", [("mcar", {}), ("mar", {"cause_channel": "cause"}), ("mnar", {"rule": "soft"})])
@pytest.mark.parametrize("severity", [0, .5, 1])
@pytest.mark.parametrize("pattern", ["block", "isolated"])
def test_missing_share_meets_its_target(kind, params, severity, pattern):
    r, label, d = mechanism(kind, {**params, "pattern": pattern}, severity)
    target, length = .02 + .28 * severity, d["parameters"]["block_length"]
    assert abs(d["achieved"]["missing_count"] - 300 * target) <= max(1, length)
    assert label["subtype"] == kind
    lost = r.corrupted.value.isna()
    assert set(r.corrupted.record_id[lost]) == set(label["record_ids"]) == set(r.masks.record_id)
    assert r.manifest["missing"]["record_count"] == lost.sum()
    pd.testing.assert_series_equal(r.corrupted.value[~lost], r.clean.value[~lost])
    if pattern == "isolated":
        assert d["achieved"]["longest_gap_samples"] == 1


def test_mcar_starts_ignore_the_value_and_mar_starts_follow_the_cause():
    frame = table()
    z = frame.value[frame.sensor_id == "cause"].to_numpy()
    shift = {}
    for kind, params in (("mcar", {}), ("mar", {"cause_channel": "cause"}),
                         ("mar_low", {"cause_channel": "cause", "cause_side": "low"})):
        means = []
        for seed in range(25):
            _, _, d = mechanism(kind.split("_")[0], {**params, "pattern": "isolated"}, seed=seed, frame=frame)
            lo, hi = d["scheduled_support"]["start_index"], d["scheduled_support"]["end_index"] + 1
            r_mask = np.zeros(len(z), bool)
            r_mask[[i for i in _["record_ids"]]] = True
            means.append(z[r_mask].mean() - z[lo:hi].mean())
        shift[kind] = np.mean(means)
    assert abs(shift["mcar"]) < .1
    assert shift["mar"] > .5 and shift["mar_low"] < -.5


@pytest.mark.parametrize("side", ["upper", "lower"])
def test_mnar_limit_removes_exactly_the_values_beyond_it(side):
    r, label, d = mechanism("mnar", {"rule": "limit", "side": side})
    limit = d["parameters"]["limit"]
    lo, hi = d["scheduled_support"]["start_index"], d["scheduled_support"]["end_index"] + 1
    x = r.clean.value.to_numpy()[lo:hi]
    beyond = x > limit if side == "upper" else x < limit
    np.testing.assert_array_equal(np.isnan(r.corrupted.value.to_numpy()[lo:hi]), beyond)
    assert 0 < beyond.mean() <= .5


def test_mnar_can_use_the_real_sensor_limit():
    _, _, d = mechanism("mnar", {"rule": "limit", "limit_source": "hardware"}, target={"upper_limit": 23.})
    assert d["parameters"]["limit"] == 23.


def test_dropped_records_disappear_from_the_stream():
    r, label, _ = mechanism("mcar", {"representation": "drop_records"})
    assert not set(label["record_ids"]) & set(r.corrupted.record_id)
    assert r.masks.dropped.all()


def test_mar_records_high_correlation_but_refuses_constant_driver():
    item = {"family": "missing_values", "subtype": "mar", "duration": 300, "duration_unit": "samples",
            "params": {"cause_channel": "cause"}, "schedule": {"channels": ["target"], "max_attempts": 5}}
    x = table()
    same = x.assign(value=np.tile(x.value[x.sensor_id == "target"].to_numpy(), 2))
    flat = x.assign(value=x.value.where(x.sensor_id == "target", 3.))
    r = DefectInjector(seed=1).inject(same, [item])
    assert not r.failures
    d = r.episodes[0]["channel_details"]["target"]["achieved"]
    assert d["high_correlation_drivers"] == ["cause"]
    assert d["driver_correlations"]["cause"] == pytest.approx(1.)
    assert DefectInjector(seed=1).inject(flat, [item]).failures[0].reason == "cause_varies"
    with pytest.raises(ValueError, match="cause_channel"):
        DefectInjector(seed=1).inject(x, [{**item, "params": {}}])


def test_the_cause_shown_with_mar_stays_as_recorded():
    frame = table()
    missing = {"family": "missing_values", "subtype": "mar", "duration": 300, "duration_unit": "samples",
               "params": {"cause_channel": "cause"}, "schedule": {"channels": ["target"], "onset_index": 500}}
    spike = {"family": "point_outlier", "subtype": "spike",
             "schedule": {"channels": ["cause"], "onset_index": 600}}
    r = DefectInjector(seed=1).inject(frame, [spike, missing])
    assert [f.reason for f in r.failures] == ["cause_already_changed"]


# ---- hard-over -------------------------------------------------------------------
def test_local_hard_over_is_abnormal_here_but_normal_for_the_series():
    r = run(table(), {"family": "flat_line", "subtype": "hard_over", "duration": 30, "duration_unit": "samples",
                      "params": {"range": "local"}})
    d = r.episodes[0]["channel_details"]["target"]
    held = d["parameters"]["held_value"]
    lo, hi = d["scheduled_support"]["start_index"], d["scheduled_support"]["end_index"] + 1
    x = r.clean.value.to_numpy()
    near = np.r_[x[lo - 8:lo], x[hi:hi + 8]]
    q1, q3 = np.quantile(near, [.25, .75])
    assert held < q1 - 1.5 * (q3 - q1) or held > q3 + 1.5 * (q3 - q1)
    assert d["reference"]["lower"] <= held <= d["reference"]["upper"]
    assert set(r.corrupted.value.to_numpy()[lo:hi]) == {held}


# ---- storage ---------------------------------------------------------------------
def test_grid_keeps_clean_values_and_handles_uneven_converter_steps():
    rng = np.random.default_rng(0)
    counts = rng.integers(0, 60, 4000)
    levels = np.round(50 + counts * .02134, 3)
    grid = detect_grid(levels)
    np.testing.assert_array_equal(quantize(levels, grid), levels)
    assert set(quantize(rng.uniform(50, 51.2, 500), grid)) <= set(grid.levels)
    assert detect_grid(rng.normal(size=500)) is None
    single = rng.normal(size=500).astype(np.float32).astype(float)
    stored = quantize(rng.normal(size=50), detect_grid(single))
    np.testing.assert_array_equal(stored, stored.astype(np.float32))


@pytest.mark.parametrize("item", [
    {"family": "point_outlier", "subtype": "spike"}, {"family": "point_outlier", "subtype": "glitch"},
    {"family": "burst", "subtype": "global"}, {"family": "bias"}, {"family": "drift"}, {"family": "scaling"},
    {"family": "noise"}, {"family": "flat_line", "subtype": "hard_over"},
    {"family": "flat_line", "subtype": "saturation"},
    {"family": "flat_line", "subtype": "saturation", "params": {"soft_coefficient": .6}}],
    ids=lambda i: str(i.get("subtype") or i["family"]))
def test_decimals_do_not_reveal_the_defect(item):
    r = run(table(), item, STORE)
    def target(result): return result.corrupted.value[result.corrupted.sensor_id == "target"].to_numpy()
    values = target(r)
    np.testing.assert_array_equal(values, np.round(values, 1))
    plain = target(run(table(), item))
    if item.get("subtype") != "saturation" or "params" in item:
        assert (np.round(plain, 1) != plain).any()


def test_noise_reaches_its_ratio_on_a_signal_whose_rounding_hides_all_variation():
    n = 1200
    x = np.round(20 + 3 * np.sin(np.arange(n) / 200), 1)
    frame = pd.DataFrame({"timestamp": np.arange(n), "sensor_id": "target", "value": x})
    item = {"family": "noise", "severity": 1, "duration": 200, "duration_unit": "samples"}
    failed = DefectInjector(STORE, seed=1).inject(frame, [{**item, "schedule": {"max_attempts": 20}}])
    assert failed.failures[0].reason == "healthy_residual_scale"
    r = run(frame, {**item, "params": {"scale_source": "segment"}}, STORE)
    assert r.episodes[0]["channel_details"]["target"]["achieved"]["achieved_ratio"] == pytest.approx(3, rel=.2)


# ---- native gaps and rebuilt values ----------------------------------------------
@pytest.mark.parametrize("item", [{"family": "bias"}, {"family": "drift"}, {"family": "scaling"},
                                  {"family": "drift", "params": {"end_mode": "recovery"}},
                                  {"family": "drift", "params": {"end_mode": "hold", "tail_samples": 60}}],
                         ids=["bias", "drift", "scaling", "recovery", "hold"])
def test_long_defects_pass_over_native_gaps_and_leave_them_missing(item):
    gaps = [620, 621, 640, 655]
    frame = table(gaps=gaps)
    item = {**item, "duration": 50, "duration_unit": "samples", "schedule": {"channels": ["target"], "onset_index": 610}}
    blocked = DefectInjector(seed=1).inject(frame, [item])
    assert blocked.failures
    r = run(frame, item, {"validation": {"native_gaps_allowed": ["bias", "drift", "scaling"]}})
    values = r.corrupted.value.to_numpy()
    assert np.flatnonzero(np.isnan(values)).tolist() == gaps
    assert not set(gaps) & set(r.masks.record_id)
    assert np.isfinite(r.masks.clean_value).all() and (r.masks.clean_value != r.masks.corrupt_value).all()
    assert r.episodes[0]["channel_details"]["target"]["achieved"]["already_missing_in_support"] == 4


def test_short_defects_still_refuse_native_gaps():
    with pytest.raises(ValueError, match="native_gaps_allowed"):
        DefectInjector({"validation": {"native_gaps_allowed": ["noise"]}})


def test_rebuilt_values_are_changed_by_long_defects_but_never_scored():
    frame = table()
    frame["measured"] = True
    frame.loc[600:620, "measured"] = False
    cfg = {"adapter": {"scorable_col": "measured"}}
    place = {"channels": ["target"], "onset_index": 590}
    r = run(frame, {"family": "bias", "duration": 50, "duration_unit": "samples", "schedule": place}, cfg)
    assert len(r.masks) == 50
    assert set(r.masks.record_id[~r.masks.scorable]) == set(range(600, 621))
    assert "scorable" not in r.manifest["config"]["output"]["observation_columns"]
    burst = {"family": "burst", "subtype": "global", "duration": 5, "duration_unit": "samples",
             "schedule": {"channels": ["target"], "onset_index": 598}}
    assert DefectInjector(cfg, seed=1).inject(frame, [burst]).failures[0].reason == "no_eligible_onsets"


def test_windows_cut_after_injection_report_only_the_gaps_they_hold():
    item = {"family": "missing_values", "subtype": "mcar", "duration": 300, "duration_unit": "samples",
            "schedule": {"channels": ["target"], "onset_index": 600}}
    r = run(table(), item, {"windows": {"lengths": [100], "stride": 100}})
    lost = set(r.episodes[0]["record_ids"])
    assert any(w["episodes"] for w in r.windows)
    for w in r.windows:
        inside = lost & set(w["clean_record_ids"])
        assert w["class"] == ("single" if inside else "clean")
        assert inside == {i for e in w["episodes"] for i in e["affected_record_ids"]}


# ---- severity, strength and length -----------------------------------------------
@pytest.mark.parametrize("strength,length", [(0, 0), (0, 1), (1, 0), (1, 1)])
def test_strength_and_length_are_set_separately(strength, length):
    r = run(table(), {"family": "bias", "severity": .5, "severity_magnitude": strength, "severity_duration": length},
            {"reference_window": 300})
    d = r.episodes[0]["channel_details"]["target"]
    error = (r.corrupted.value - r.clean.value)[r.clean.record_id.isin(r.masks.record_id)]
    np.testing.assert_allclose(error.abs(), (.25 + 2.75 * strength) * d["reference"]["scale"])
    assert len(r.masks) == (300 if length else 60)


@pytest.mark.parametrize("severity,copies", [(0, 3), (.5, 17), (1, 30)])
def test_duplicated_share_follows_severity(severity, copies):
    r = run(table(), {"family": "timestamp", "subtype": "duplicate", "severity": severity, "duration": 300,
                      "duration_unit": "samples", "params": {"enabled": True, "fraction": {"min": .01, "max": .10}}})
    added = r.corrupted[~r.corrupted.record_id.isin(r.clean.record_id)].set_index("record_id")
    assert len(added) == len(r.masks) == copies and len(r.corrupted) == len(r.clean) + copies
    source = r.clean.set_index("record_id")
    for m in r.masks.itertuples():
        copy, original = added.loc[m.record_id], source.loc[m.source_record_id]
        assert copy.timestamp == original.timestamp == m.recorded_timestamp and copy.value == original.value
    kept = r.corrupted[r.corrupted.record_id.isin(r.clean.record_id)].sort_values("record_id").reset_index(drop=True)
    pd.testing.assert_series_equal(kept.value, r.clean.sort_values("record_id").value.reset_index(drop=True))


def test_duplicated_share_cannot_exceed_the_interval():
    with pytest.raises(ValueError, match="fraction"):
        run(table(), {"family": "timestamp", "subtype": "duplicate", "duration": 300, "duration_unit": "samples",
                      "params": {"enabled": True, "fraction": {"min": .5, "max": 1.5}}})


def test_drift_is_largest_at_the_last_reading():
    r = run(table(), {"family": "drift", "severity": 1, "duration": 300, "duration_unit": "samples",
                      "params": {"end_mode": "continue"}, "schedule": {"onset_index": 900}})
    d = r.episodes[0]["channel_details"]["target"]
    target = (r.clean.sensor_id == "target").to_numpy()
    error = (r.corrupted.value - r.clean.value).abs().to_numpy()[target]
    assert error[:901].max() == 0 and (np.diff(error[900:]) > 0).all()
    assert error[-1] == pytest.approx(3 * d["reference"]["scale"])


# ---- saving ------------------------------------------------------------------------
def test_saving_waits_for_a_short_windows_lock(tmp_path, monkeypatch):
    real, calls = Path.rename, []

    def locked_twice(self, target):
        calls.append(target)
        if len(calls) < 3:
            raise PermissionError("locked")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", locked_twice)
    r = run(table(), {"family": "bias", "duration": 60, "duration_unit": "samples"})
    assert (r.write(tmp_path / "run") / "ground_truth").is_dir() and len(calls) >= 3
