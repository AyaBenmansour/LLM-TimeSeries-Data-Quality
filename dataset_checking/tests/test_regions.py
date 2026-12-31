import pandas as pd
import numpy as np
from fyp_checker.checker import check
from fyp_checker.settings import Settings, SegmentPolicy, TimeAxis, Limits


def make(seconds, a, b=None, policy=SegmentPolicy(), limits=Limits()):
    df = pd.DataFrame({"t": pd.to_datetime(seconds, unit="s"), "a": a})
    channels = {"a": limits}
    if b is not None:
        df["b"] = b
        channels["b"] = Limits()
    return check(df, Settings("unused", TimeAxis("t", "1s"), channels, segments=policy))


def test_duplicates_resolved_per_channel_and_state_kept_on_reset():
    r = make([0, 1, 1, 2, 3, 1, 2, 3], [4, 5, 5, 6, 7, 8, 9, 10],
             [1, 2, 99, 3, 4, 5, 6, 7])
    assert r.summary["usable_rows_by_channel"] == {"a": 7, "b": 6}
    a = r.segments.query("channel == 'a'")
    assert list(a.period) == [0, 1] and list(a.readings) == [4,3]
    b = r.segments.query("channel == 'b'")
    assert list(b.unusable) == [1,0]
    assert r.summary["problems"]["duplicate_conflict"] == 2
    assert r.summary["problems"]["duplicate_redundant"] == 1
    assert not hasattr(r, "windows")
    assert r.summary["readings_in_segments"] == 13
    assert r.summary["missing_in_segments"] == 0


def test_small_gaps_invalids_and_irregular_steps_do_not_cut():
    r = make([0, 1, 3, 4, 5, 7, 1000], [1, np.nan, 2, "bad", 4, 5, 6],
             policy=SegmentPolicy(max_gap=360))
    assert r.segments.readings.tolist() == [4,1]
    assert r.segments.iloc[0].missing == 3 # lost at 2 and 6; NaN at 1
    assert r.segments.iloc[0].unusable == 1
    r = make([0, 1.2, 2.2], [1,2,3])
    assert r.summary["lost_records"] == 0
    assert r.summary["problems"]["irregular_step"] == 1


def test_ambiguous_codes_and_unverified_bounds_are_not_deleted():
    r = make([0,1,2], [-1,-40,2], limits=Limits(min=-25, max=30, ambiguous_codes=[-1]))
    assert r.summary["usable_rows"] == 3
    assert r.summary["problems"] == {"ambiguous_code": 1, "outside_unverified_range": 1}
    r = make([0,1,2], [-1,-40,2], limits=Limits(min=-25, max=30, constraint_source="test declared range"))
    assert r.summary["usable_rows"] == 2
    assert r.segments.iloc[0].unusable == 1


def test_invalid_time_separates_periods_without_reordering():
    r = make([0,1,np.nan,1,2],[1,2,3,4,5])
    assert r.segments.readings.tolist() == [2,2]
    assert r.summary["problems"]["invalid_timestamp"] == 1
