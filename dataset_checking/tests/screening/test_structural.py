"""Timestamp integrity, missingness encodings and gap boundaries."""
import numpy as np
import pandas as pd

from fyp_checker.ingest import parse_numeric

from conftest import acc_row, make_ds, make_loaded, minutes, screen

BASE = {"time": {"nominal_interval_s": 60, "interval_tolerance_s": 0, "gap_threshold_s": 60},
        "segments": {"min_points": 3}}


def test_parse_numeric_distinguishes_marker_empty_badtype_nonfinite():
    v, m = parse_numeric(pd.Series(["1.5", "?", "", None, "abc", "inf", "-200", " 2 "], dtype=object),
                         markers=("?",), numeric_markers=(-200,))
    assert np.isnan(v[[1, 2, 3, 4, 5, 6]]).all() and v[0] == 1.5 and v[7] == 2.0
    assert m["marker"].tolist() == [False, True, False, False, False, False, True, False]
    assert m["empty"].tolist() == [False, False, True, True, False, False, False, False]
    assert m["bad_type"].tolist() == [False, False, False, False, True, False, False, False]
    assert m["nonfinite"].tolist() == [False, False, False, False, False, True, False, False]


def test_parse_numeric_decimal_comma_and_writable_masks():
    v, m = parse_numeric(pd.Series(["2,6", "-200", "13,6"], dtype=object), decimal_comma=True,
                         numeric_markers=(-200,))
    assert v[0] == 2.6 and np.isnan(v[1]) and v[2] == 13.6
    m["marker"][0] = True  # regression: masks must be writable (Air Quality failure in v0.2 dev)


def test_identical_vs_conflicting_duplicate_timestamps():
    ds = make_ds({"a": "continuous"})
    ts = pd.Series(pd.to_datetime(["2020-01-01 00:00", "2020-01-01 00:01", "2020-01-01 00:01",
                                   "2020-01-01 00:02", "2020-01-01 00:02", "2020-01-01 00:03"]))
    L = make_loaded(ds, ts, {"a": np.array([1, 2, 2, 3, 4, 5], float)})
    flags, scr = screen(ds, L, BASE)
    rules = flags.groupby("rule")["n_observations"].sum().to_dict()
    assert rules["duplicate_timestamp_identical_values"] == 2
    assert rules["duplicate_timestamp_conflicting_values"] == 2
    assert acc_row(scr, "a")["n_invalid_total"] == 4  # duplicates never enter reference intervals


def test_invalid_timestamp_flagged_and_excluded():
    ds = make_ds({"a": "continuous"})
    ts = pd.Series(pd.to_datetime(["2020-01-01 00:00", None, "2020-01-01 00:01", "2020-01-01 00:02"]))
    L = make_loaded(ds, ts, {"a": np.arange(4, dtype=float)})
    flags, scr = screen(ds, L, BASE)
    assert (flags["rule"] == "invalid_timestamp").sum() == 1
    assert acc_row(scr, "a")["n_invalid_total"] == 1


def test_missing_markers_counted_by_encoding_and_split_segments():
    ds = make_ds({"a": "continuous"})
    raw = ["1", "2", "?", "", "5", "6", "7", "8"]
    L = make_loaded(ds, minutes(8), {}, raw={"a": raw})
    flags, scr = screen(ds, L, BASE)
    r = acc_row(scr, "a")
    assert r["n_missing_marker"] == 1 and r["n_missing_empty"] == 1 and r["n_invalid_total"] == 2
    seg = pd.DataFrame(scr.segments)
    # [1,2] is shorter than min_points=3 -> excluded and counted; [5..8] retained
    assert seg["n_points"].tolist() == [4]
    assert r["n_short_interval_excluded"] == 2 and r["n_retained_in_segments"] == 4


def test_gap_is_boundary_not_rejection():
    ds = make_ds({"a": "continuous"})
    ts = pd.concat([minutes(5), minutes(5, "2020-01-01 01:00")], ignore_index=True)
    L = make_loaded(ds, ts, {"a": np.arange(10, dtype=float)})
    flags, scr = screen(ds, L, BASE)
    gap = flags[flags["rule"] == "recording_gap"]
    assert len(gap) == 1 and gap.iloc[0]["reference_action"] == "boundary"
    r = acc_row(scr, "a")
    assert r["n_invalid_total"] == 0 and r["n_segments"] == 2 and r["n_retained_in_segments"] == 10


def test_out_of_order_rows_are_sorted_and_reported():
    ds = make_ds({"a": "continuous"})
    ts = minutes(6).iloc[[0, 1, 3, 2, 4, 5]].reset_index(drop=True)
    L = make_loaded(ds, ts, {"a": np.arange(6, dtype=float)})
    flags, scr = screen(ds, L, BASE)
    assert scr.time_audit[0]["n_out_of_order_source_rows"] == 1
    assert (flags["rule"] == "recording_gap").sum() == 0


def test_accounting_is_exclusive_and_complete():
    ds = make_ds({"a": "continuous", "b": "continuous"})
    x = np.arange(30, dtype=float)
    y = x.copy()
    y[10:20] = 5.0  # constant run -> hold via constant_run rule
    raw_b = [str(v) for v in y]
    raw_b[2] = "?"
    cfg = {**BASE, "constant_run": {"channels": ["@continuous"], "min_points": 6, "action": "hold"}}
    L = make_loaded(ds, minutes(30), {"a": x}, raw={"b": raw_b})
    flags, scr = screen(ds, L, cfg)
    r = acc_row(scr, "b")
    parts = (r["n_invalid_total"] + r["n_provisional_hold"] + r["n_reserved_documented_event"]
             + r["n_not_reference_split"] + r["n_eligible_before_min_length"])
    assert parts == r["n_original"] == 30
    assert r["n_eligible_before_min_length"] == r["n_retained_in_segments"] + r["n_short_interval_excluded"]
    assert r["qualified_clean"] is False or r["qualified_clean"] == False  # noqa: E712
    assert all(s["qualification"] == "provisional_not_verified" for s in scr.segments)
