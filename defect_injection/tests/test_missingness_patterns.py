"""Regression and statistical checks for the merged missingness implementation."""
import numpy as np
import pandas as pd
import pytest

from tsdq import DefectInjector


def frame(n=1800):
    t = np.arange(n)
    rng = np.random.default_rng(94)
    driver = np.sin(t / 39)
    values = {"target": rng.normal(size=n), "voltage": driver,
              "load": -driver * 10000, "other": rng.normal(size=n)}
    return pd.concat([pd.DataFrame({"timestamp": t, "sensor_id": name, "value": value,
                                    "measured": True}) for name, value in values.items()], ignore_index=True)


def inject(data, key="mcar", *, params=None, seed=19, duration=1000, start=600, config=None, channels=None):
    item = {"family": "missing_values", "subtype": key, "duration": duration, "duration_unit": "samples",
            "params": {"target_fraction": .20, **(params or {})},
            "schedule": {"channels": channels or ["target"], "onset_index": start, "max_attempts": 40}}
    result = DefectInjector(config, seed=seed).inject(data, [item])
    assert not result.failures, result.failures
    detail = result.episodes[0]["channel_details"]["target"]
    return result, detail


PATTERNS = ["pointwise", "isolated", "block", "monotone", "decay", "markov", "gilbert_elliott"]


@pytest.mark.parametrize("pattern", PATTERNS)
def test_all_mcar_patterns_preserve_provenance_and_reproduce(pattern):
    data = frame()
    data.loc[[650, 810, 901], "value"] = np.nan
    data.loc[[700, 950, 1100], "measured"] = False
    config = {"adapter": {"scorable_col": "measured"}}
    r, d = inject(data, params={"pattern": pattern}, config=config)
    repeated, _ = inject(data, params={"pattern": pattern}, config=config)
    pd.testing.assert_frame_equal(r.masks, repeated.masks)
    assert r.episodes == repeated.episodes
    detail = d["achieved"]
    assert detail["eligible_count"] == 994
    assert detail["native_missing_in_support"] == 3
    assert detail["missing_count"] == len(r.masks)
    assert detail["missing_fraction_eligible"] == pytest.approx(len(r.masks)/994)
    assert detail["interval_missing_fraction"] == pytest.approx(len(r.masks)/1000)
    assert r.masks.scorable.all()
    assert r.masks.sensor_id.eq("target").all()
    assert not set(r.masks.record_id) & {650, 810, 901, 700, 950, 1100}
    assert set(r.masks.record_id) == set(r.episodes[0]["record_ids"])
    actual = r.corrupted.value.isna() & r.clean.value.notna()
    assert set(r.corrupted.record_id[actual]) == set(r.masks.record_id)
    if pattern in {"pointwise", "block", "isolated", "monotone", "decay"}:
        assert len(r.masks) == 199
        assert detail["rate_control"] == "fixed_count"
    else:
        assert detail["rate_control"] == "expected_fraction"
        assert detail["expected_missing_fraction"] == pytest.approx(.20)
    if pattern == "isolated":
        assert detail["longest_gap_samples"] == 1
        missing = r.corrupted.value.iloc[600:1600].isna().to_numpy()
        new = actual.iloc[600:1600].to_numpy()
        assert not (new[1:] & missing[:-1]).any()
        assert not (new[:-1] & missing[1:]).any()
    if pattern == "monotone":
        expected = [i for i in range(600, 1600) if i not in {650, 810, 901, 700, 950, 1100}][-199:]
        assert sorted(r.masks.record_id) == expected


def test_variable_block_lengths_and_mixed_budget():
    r, detail = inject(frame(), params={"pattern": "block", "block_density": .65, "block_length_range": [4, 12]})
    d = detail["achieved"]
    assert d["block_missing_count"] == 130
    assert sum(d["block_new_missing_counts"]) == 130
    assert max(d["block_new_missing_counts"]) <= 12
    assert len(r.masks) == 200


@pytest.mark.parametrize("pattern", ["pointwise", "isolated", "block", "decay", "markov"])
def test_mar_mnar_dependence_kept_with_temporal_patterns(pattern):
    data = frame(6000)
    # Slow, monotonically rising target and driver; an outage can outlast trigger values.
    time = np.arange(6000)
    data.loc[data.sensor_id == "target", "value"] = np.linspace(-3, 3, len(time))
    data.loc[data.sensor_id == "voltage", "value"] = np.sin(time / 260)
    for key, extra in [("mar", {"cause_channel": "voltage"}), ("mnar", {"side": "upper"})]:
        r, d = inject(data, key, duration=4000, start=1900,
                      params={"pattern": pattern, "slope": 4, **extra})
        assert d["achieved"]["mean_shift_of_cause_at_starts"] > .10
        assert d["parameters"]["b1"] == 4
        assert d["parameters"]["mechanism_scope"] == ("gap_onset" if pattern in {"block", "markov"} else "point")
        if key == "mnar":
            assert d["parameters"]["rule"] == "soft"
            assert "limit" not in d["parameters"]
            assert not d["identifiable_given_context"]
        if pattern == "markov":
            assert d["achieved"]["expected_missing_fraction"] == pytest.approx(.2, abs=1e-8)
            assert "b0" in d["parameters"]
        else:
            assert d["achieved"]["missing_count"] == 800
            assert d["parameters"]["rate_mode"] == "exact_count"
            assert "b0" not in d["parameters"]


def test_extreme_mnar_removes_both_tails_without_hardware_metadata():
    data = frame(6000)
    data.loc[data.sensor_id == "target", "value"] = np.linspace(-5, 5, 6000)
    r, d = inject(data, "mnar", duration=4000, start=1900,
                  params={"pattern": "pointwise", "side": "extreme", "slope": 5})
    removed = r.masks.clean_value.to_numpy()
    midpoint = data.value.iloc[1900:5900].mean()
    assert (removed < midpoint).sum() > 100 and (removed > midpoint).sum() > 100
    assert np.mean(abs(removed-midpoint)) > 1.3 * np.mean(abs(data.value.iloc[1900:5900]-midpoint))
    assert "limit" not in d["parameters"]


def test_multi_driver_directions_weights_partial_availability_and_protection():
    data = frame()
    # Missing driver observations must not be filled or used as evidence for pointwise MAR.
    voltage_start, load_start = 1800, 3600
    data.loc[[voltage_start+700, load_start+800], "value"] = np.nan
    data.loc[load_start+900, "measured"] = False
    p = {"pattern": "pointwise", "cause_channels": ["voltage", "load"], "cause_sides": ["high", "low"],
         "cause_weights": [3, 1], "slope": 4}
    r, d = inject(data, "mar", params=p, config={"adapter": {"scorable_col": "measured"}})
    assert d["parameters"]["cause_weights"] == pytest.approx([.75, .25])
    assert d["achieved"]["eligible_count"] == 997
    assert len(r.masks) == 199
    assert not set(r.masks.record_id) & {700, 800, 900}
    assert d["achieved"]["mean_shift_of_cause_at_starts"] > .5
    pd.testing.assert_series_equal(r.corrupted.value.iloc[1800:], r.clean.value.iloc[1800:])
    # A later timestamp edit on either driver must fail, rather than alter the evidence.
    missing = {"family": "missing_values", "subtype": "mar", "duration": 1000, "duration_unit": "samples",
               "params": p, "schedule": {"channels": ["target"], "onset_index": 600}}
    edit = {"family": "timestamp", "subtype": "fixed_shift", "duration": 1, "duration_unit": "samples",
            "schedule": {"channels": ["load"], "onset_index": 750, "max_attempts": 1}}
    result = DefectInjector(seed=19).inject(data, [missing, edit])
    assert [f.reason for f in result.failures] == ["requires_unaffected_context"]


def test_mar_block_can_continue_when_driver_is_unavailable_but_cannot_start_there():
    data = frame()
    data.loc[1800+650:1800+1500, "value"] = np.nan
    _, d = inject(data, "mar", params={"pattern": "block", "cause_channel": "voltage", "block_length": 150,
                                       "target_fraction": .15})
    assert d["achieved"]["triggering_eligible_count"] == 149
    assert d["achieved"]["eligible_count"] == 1000
    assert d["achieved"]["missing_count"] == 150


def test_default_mar_selects_non_driver_and_explicit_overlap_is_rejected():
    data = frame()
    item = {"family": "missing_values", "subtype": "mar", "duration": 500, "duration_unit": "samples",
            "params": {"cause_channels": ["voltage", "load"], "cause_sides": ["high", "low"], "pattern": "block"}}
    result = DefectInjector(seed=10).inject(data, [item])
    assert not result.failures
    assert len(result.episodes[0]["channels"]) == 1
    assert set(result.episodes[0]["channels"]) <= {"target", "other"}
    with pytest.raises(ValueError, match="overlap"):
        DefectInjector(seed=10).inject(data, [{**item, "schedule": {"channels": ["target", "load"]}}])
    cancelling = {**item, "params": {**item["params"], "cause_sides": ["high", "high"]},
                  "schedule": {"channels": ["target"], "max_attempts": 1}}
    assert DefectInjector(seed=10).inject(data, [cancelling]).failures[0].reason == "constant_combined_driver"


@pytest.mark.parametrize("key,pattern,extra", [
    ("mar", "monotone", {"cause_channel": "voltage"}),
    ("mnar", "gilbert_elliott", {}),
])
def test_no_mislabelled_combinations(key, pattern, extra):
    with pytest.raises(ValueError, match="value-independent"):
        inject(frame(), key, params={"pattern": pattern, **extra})


def test_infeasible_gilbert_elliott_has_explicit_diagnostic():
    item = {"family": "missing_values", "subtype": "mcar", "duration": 500, "duration_unit": "samples",
            "params": {"pattern": "gilbert_elliott", "target_fraction": .02, "good_loss": .10},
            "schedule": {"channels": ["target"], "onset_index": 600, "max_attempts": 1}}
    result = DefectInjector(seed=19).inject(frame(), [item])
    assert result.failures[0].reason == "infeasible_burst_rate"
    assert result.masks.empty


def test_markov_and_packet_loss_have_expected_approximate_statistics():
    data = frame(20000)
    for pattern in ["markov", "gilbert_elliott"]:
        r, d = inject(data, duration=13000, start=6500,
                      params={"pattern": pattern, "persist": .9, "bad_loss": .8, "good_loss": .02})
        assert d["achieved"]["missing_fraction_eligible"] == pytest.approx(.2, abs=.04)
        if pattern == "markov":
            assert len(r.masks)/d["achieved"]["gap_count"] == pytest.approx(10., rel=.25)
        else:
            assert d["achieved"]["bad_state_count"] > 0
            assert len(r.masks)/d["achieved"]["gap_count"] < 10


def test_missingness_can_hide_part_of_long_term_drift_without_reintroducing_native_gaps():
    data = frame()
    data.loc[750:760, "value"] = np.nan
    cfg = {"validation": {"native_gaps_allowed": ["drift"]},
           "composition": {"allow_overlap": [["value", "missing"]]}}
    schedule = {"channels": ["target"], "onset_index": 600}
    plan = [
        {"family": "drift", "duration": 1000, "duration_unit": "samples", "schedule": schedule},
        {"family": "missing_values", "subtype": "mcar", "duration": 1000, "duration_unit": "samples",
         "schedule": schedule, "params": {"pattern": "block", "target_fraction": .2}},
    ]
    r = DefectInjector(cfg, seed=19).inject(data, plan)
    assert not r.failures
    assert r.corrupted.value.iloc[750:761].isna().all()
    assert not set(r.masks.record_id) & set(range(750, 761))
    hidden = r.episodes[0]["channel_details"]["target"]["hidden_record_ids"]
    assert hidden
    assert set(hidden) <= set(r.masks[r.masks.kind == "missing"].record_id)


@pytest.mark.parametrize("key,extra", [("mcar", {}), ("mar", {"cause_channel": "voltage"}), ("mnar", {"side": "upper"})])
@pytest.mark.parametrize("pattern", ["pointwise", "decay"])
def test_exact_and_expected_modes_are_available_for_all_point_patterns(key, extra, pattern):
    data = frame()
    data.loc[650, "value"] = np.nan
    data.loc[700, "measured"] = False
    if key == "mar":
        data.loc[1800+800, "value"] = np.nan  # a missing driver cannot start MAR
    cfg = {"adapter": {"scorable_col": "measured"}}
    p = {"pattern": pattern, **extra}
    r, d = inject(data, key, params={**p, "rate_mode": "exact_count"}, config=cfg)
    n = 997 if key == "mar" else 998
    assert d["parameters"]["rate_mode"] == "exact_count"
    assert d["achieved"]["eligible_count"] == n
    assert len(r.masks) == int(np.floor(.2*n + .5))
    assert d["achieved"]["missing_count_error"] == 0
    assert "expected_missing_fraction" not in d["achieved"]
    assert "b0" not in d["parameters"]
    assert d["achieved"]["longest_gap_samples"] > 1  # exact count is not strict isolation
    assert not set(r.masks.record_id) & {650, 700}
    if key == "mar":
        assert 800 not in set(r.masks.record_id)
    r2, d2 = inject(data, key, params={**p, "rate_mode": "expected_rate"}, config=cfg)
    assert d2["parameters"]["rate_mode"] == "expected_rate"
    assert d2["achieved"]["rate_control"] == "expected_fraction"
    assert d2["achieved"]["expected_missing_fraction"] == pytest.approx(.2, abs=1e-9)
    assert d2["achieved"]["missing_rate_error"] == pytest.approx(len(r2.masks)/n - .2)
    assert d2["achieved"]["missing_count_error"] == len(r2.masks) - d2["achieved"]["target_missing_count"]
    assert "b0" in d2["parameters"]


def test_exact_mar_and_mnar_keep_score_dependence_across_seeds():
    data = frame()
    for key, extra in [("mar", {"cause_channel": "voltage"}), ("mnar", {"side": "upper"})]:
        shifts = []
        for seed in range(6):
            r, d = inject(data, key, seed=seed, params={"pattern": "pointwise", "slope": 4, **extra})
            assert len(r.masks) == 200
            shifts.append(d["achieved"]["mean_shift_of_score_at_missing"])
        assert np.mean(shifts) > .8


@pytest.mark.parametrize("pattern,mode", [("block", "expected_rate"), ("isolated", "expected_rate"),
                                           ("monotone", "expected_rate"), ("markov", "exact_count"),
                                           ("gilbert_elliott", "exact_count")])
def test_rate_modes_do_not_silently_change_patterns(pattern, mode):
    with pytest.raises(ValueError, match="fixed budget|requires expected_rate"):
        inject(frame(), params={"pattern": pattern, "rate_mode": mode})


def test_expected_rate_can_opt_in_to_realized_rate_tolerance():
    r, d = inject(frame(), "mar", params={"cause_channel": "voltage", "pattern": "pointwise",
                                         "rate_mode": "expected_rate", "rate_tolerance": .02})
    assert 180 <= len(r.masks) <= 220
    assert d["parameters"]["rate_tolerance"] == .02
    assert any(c["name"] == "missing_rate_within_tolerance" for c in d["checks"])
    with pytest.raises(ValueError, match="rate_tolerance applies only"):
        inject(frame(), params={"pattern": "pointwise", "rate_tolerance": .02})


def test_outside_tolerance_draw_is_rejected_instead_of_trimmed_or_padded():
    data = frame()
    item = {"family": "missing_values", "subtype": "mar", "duration": 1000, "duration_unit": "samples",
            "params": {"cause_channel": "voltage", "pattern": "pointwise", "target_fraction": .2,
                       "rate_mode": "expected_rate"},
            "schedule": {"channels": ["target"], "onset_index": 600, "max_attempts": 1}}
    for seed in range(10):
        unconstrained = DefectInjector(seed=seed).inject(data, [item])
        assert not unconstrained.failures
        if len(unconstrained.masks) != 200:
            break
    else:
        pytest.fail("expected at least one Bernoulli realization to differ from the count target")
    constrained = {**item, "params": {**item["params"], "rate_tolerance": 0}}
    rejected = DefectInjector(seed=seed).inject(data, [constrained])
    assert rejected.failures[0].reason == "missing_rate_outside_tolerance"
    assert rejected.masks.empty and not rejected.episodes
    pd.testing.assert_frame_equal(rejected.corrupted, rejected.clean)


@pytest.mark.parametrize("duration,params,reason", [
    (10, {"target_fraction": .02}, "exact_count_infeasible"),
    (3, {"target_fraction": .5}, "exact_count_infeasible"),
    (7, {"target_fraction": .2, "rate_mode": "expected_rate", "rate_tolerance": 0}, "rate_tolerance_infeasible"),
])
def test_infeasible_small_budget_is_not_silently_rounded_up_or_committed(duration, params, reason):
    item = {"family": "missing_values", "subtype": "mcar", "duration": duration, "duration_unit": "samples",
            "params": {"pattern": "pointwise", **params},
            "schedule": {"channels": ["target"], "onset_index": 600, "max_attempts": 1}}
    r = DefectInjector(seed=19).inject(frame(), [item])
    assert r.failures[0].reason == reason
    assert r.masks.empty
