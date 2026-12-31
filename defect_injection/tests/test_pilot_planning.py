import numpy as np
import pandas as pd
import pytest
from tsdq import DefectInjector
from tsdq.pilot import assign_splits, observation_blocks, long_episode_budget, validate_training_reference


def test_shared_group_and_forced_event_split():
    groups = ["001", "014", "014", "031", "031", "032", "033", "034"]
    roles = assign_splits(groups, forced_test=["031"])
    assert len(roles) == 6
    assert roles["031"] == "test"
    assert set(roles.values()) == {"train", "validation", "test"}
    assert roles == assign_splits(groups[::-1], forced_test=["031"])


def test_bounded_blocks_and_budget():
    clock = pd.date_range("2022-01-01", periods=72, freq="h")
    assert observation_blocks(clock) == [(0,24),(24,48),(48,72)]
    assert long_episode_budget(1000, 188) == 0
    assert long_episode_budget(10000, 188) == 7
    with pytest.raises(ValueError):
        observation_blocks(clock[::-1])


def data():
    n=1000
    return pd.DataFrame(dict(timestamp=np.arange(n),sensor_id="target",
                             value=10+np.sin(np.arange(n)/20)))


def test_combined_long_coverage_budget_and_native_missing():
    frame=data()
    frame.loc[510:515,"value"]=np.nan
    cfg={"validation":{"max_long_support_fraction":.15,"native_gaps_allowed":["bias","drift","scaling"]},
         "reference":{"train_fraction":.2}}
    plan=[dict(family="bias",duration=100,duration_unit="samples",schedule={"onset_index":500}),
          dict(family="bias",duration=100,duration_unit="samples",schedule={"onset_index":750})]
    r=DefectInjector(cfg,seed=2).inject(frame,plan)
    assert len(r.episodes)==1
    assert any(f.reason=="long_support_budget_exceeded" for f in r.failures)
    assert r.corrupted.loc[510:515,"value"].isna().all()
    assert len(r.masks)==94


def test_native_plateau_rejected_for_stuck_and_hard_over_but_preserved():
    frame=data()
    frame.loc[600:629,"value"]=10
    for subtype in ("stuck","outlier_flatline"):
        plan=[dict(family="flat_line",subtype=subtype,duration=30,duration_unit="samples",
                   schedule={"onset_index":600})]
        r=DefectInjector(seed=2).inject(frame,plan)
        assert not r.episodes
        assert r.failures[0].reason=="existing_flatline_support"
        pd.testing.assert_series_equal(r.clean.value,r.corrupted.value)

def test_training_reference_must_use_train_group_and_time():
    allocation = pd.DataFrame([
        dict(dataset="eye2sky",split="train",group="a",use="synthetic_candidate",start="2022-01-01",end="2022-01-02"),
        dict(dataset="eye2sky",split="test",group="b",use="synthetic_candidate",start="2022-01-03",end="2022-01-04")])
    training = pd.DataFrame(dict(source_group=["a"],split=["train"],timestamp=["2022-01-01"]))
    validate_training_reference(training,allocation,"eye2sky")
    with pytest.raises(ValueError,match="outside"):
        validate_training_reference(training.assign(timestamp="2022-01-03"),allocation,"eye2sky")
    with pytest.raises(ValueError,match="non-training"):
        validate_training_reference(training.assign(source_group="b"),allocation,"eye2sky")
