"""Integration regressions for Wissam's review, applied to the CURRENT full-coverage branch."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from conftest import acc_row, make_ds, make_loaded, minutes, screen
from fyp_checker.reference_gate import (candidate_sha256, export_approved_intervals,
                                        prepare_approval_template)
from fyp_checker.review import build_review_queue
from fyp_checker.screen import _dilate_within_boundaries

BASE = {"time": {"nominal_interval_s": 60, "interval_tolerance_s": 0, "gap_threshold_s": 60},
        "segments": {"min_points": 1}}


def test_hold_margin_never_crosses_gap_or_short_recording_segment():
    mask = np.zeros((6, 2), dtype=bool)
    mask[2, 0] = True
    mask[3, 1] = True
    boundary = np.array([True, False, False, True, False, False])
    got = _dilate_within_boundaries(mask, margin=6, boundary=boundary)
    assert got[:, 0].tolist() == [True, True, True, False, False, False]
    assert got[:, 1].tolist() == [False, False, False, True, True, True]


def test_real_hold_action_does_not_carry_across_missing_hour():
    ts = pd.Series(pd.to_datetime(["2020-01-01 00:00", "2020-01-01 01:00", "2020-01-01 02:00",
                                   "2020-01-01 04:00", "2020-01-01 05:00"]))
    ds = make_ds({"a": "continuous"}, cadence=3600)
    cfg = {"time": {"nominal_interval_s": 3600, "interval_tolerance_s": 0,
                    "gap_threshold_s": 3600},
           "rules": [{"type": "condition", "name": "target", "expr": "a == 7", "requires": ["a"],
                      "apply_to": ["a"], "action": "hold", "margin_points": 3}],
           "segments": {"min_points": 1}}
    flags, s = screen(ds, make_loaded(ds, ts, {"a": np.array([1., 2., 7., 3., 4.])}), cfg)
    assert (flags["rule"] == "recording_gap").any()  # exactly one skipped hour detected
    assert int(acc_row(s, "a")["n_provisional_hold"]) == 3
    segments = pd.DataFrame(s.segments)
    assert set(segments["start_row_id"]) == {3}  # later recording remains eligible


def _state_case(status, normal_rules=None, group_flags=None):
    ds = make_ds({"flow": "continuous", "status": "binary"})
    vals = np.r_[np.arange(10, dtype=float) + 10, np.zeros(20), np.arange(10, dtype=float) + 40]
    cfg = {**BASE, "constant_run": {"channels": ["flow"], "min_points": 8, "action": "review"},
           "normal_state_rules": normal_rules or []}
    if group_flags:
        cfg["review_queue"] = {"group_simultaneous_review_rules": group_flags}
    L = make_loaded(ds, minutes(40), {"flow": vals, "status": status})
    return ds, L, cfg


def _approved_rule():
    return {"id": "approved_flow_off", "enabled": True, "status": "approved", "channels": ["flow"],
            "applies_to": ["long_exact_constant"], "normal_when": "status == 0",
            "approved_by": "Independent reviewer", "approved_on": "2026-12-07",
            "evidence": "Reviewed 20 instrument/status plots; approval record REV-123"}


def test_approved_operating_state_explains_but_does_not_delete_candidate():
    status = np.r_[np.ones(10), np.zeros(20), np.ones(10)]
    ds, L, cfg = _state_case(status, [_approved_rule()])
    flags, s = screen(ds, L, cfg)
    fl = flags[flags["rule"] == "long_exact_constant"]
    assert len(fl) == 1
    assert fl.iloc[0]["operating_state_rule_id"] == "approved_flow_off"
    assert fl.iloc[0]["reference_action"] == "review"
    assert acc_row(s, "flow")["n_provisional_hold"] == 0
    queue = build_review_queue(ds, L, flags, cfg)
    assert len(queue) == 1 and int(queue.iloc[0]["n_flags"]) == 1
    assert queue.iloc[0]["priority"] == 4


def test_unapproved_rule_never_suppresses_flag_and_partial_state_does_not_explain():
    status = np.r_[np.ones(10), np.zeros(19), np.ones(11)]
    ds, L, cfg = _state_case(status, [_approved_rule()])
    flags, _ = screen(ds, L, cfg)
    assert flags.loc[flags["rule"] == "long_exact_constant", "operating_state_rule_id"].isna().all()
    cfg["normal_state_rules"][0]["approved_by"] = ""
    with pytest.raises(ValueError, match="not approved"):
        screen(ds, L, cfg)
    cfg["normal_state_rules"][0]["enabled"] = False
    flags, _ = screen(ds, L, cfg)
    assert flags.loc[flags["rule"] == "long_exact_constant", "operating_state_rule_id"].isna().all()


def test_simultaneous_channel_freezes_group_only_review_items():
    ds = make_ds({"a": "continuous", "b": "continuous"})
    x = np.arange(40, dtype=float)
    y = x + 100
    x[10:30] = 5
    y[10:30] = 55
    cfg = {**BASE, "constant_run": {"channels": ["a", "b"], "min_points": 8, "action": "review"},
           "review_queue": {"group_simultaneous_review_rules": ["long_exact_constant"]}}
    L = make_loaded(ds, minutes(40), {"a": x, "b": y})
    flags, _ = screen(ds, L, cfg)
    per_sensor = flags[flags["rule"] == "long_exact_constant"]
    assert len(per_sensor) == 2
    q = build_review_queue(ds, L, flags, cfg)
    assert len(q) == 1 and int(q.iloc[0]["n_flags"]) == 2
    assert int(q.iloc[0]["n_observations"]) == 20
    assert "a" in q.iloc[0]["channels"] and "b" in q.iloc[0]["channels"]


def _candidate_csv(path: Path, status="provisional_reference"):
    row = {"dataset": "etth1", "job": "full", "group_id": "all", "channel": "OT", "channel_set": "",
           "interval_type": "per_channel", "start_row_id": "10", "end_row_id": "20", "n_points": "11",
           "status": status, "injection_target_role": "target"}
    with path.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=row.keys()); w.writeheader(); w.writerow(row)
    return row


def test_human_approval_gate_fails_closed_and_detects_stale_approval(tmp_path):
    candidates = tmp_path / "candidates.csv"
    approvals = tmp_path / "unsigned.csv"
    output = tmp_path / "approved.csv"
    row = _candidate_csv(candidates)
    assert prepare_approval_template(candidates, approvals) == 1
    with pytest.raises(ValueError, match="No valid human-approved"):
        export_approved_intervals(candidates, approvals, output)
    assert not output.exists()
    with approvals.open(newline="", encoding="utf8") as f:
        entries = list(csv.DictReader(f))
    entries[0].update({"decision": "approved_for_injection", "reviewer": "Wissam",
                       "approved_on": "2026-12-07", "evidence": "Signed review RQ-01"})
    with approvals.open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=entries[0].keys()); w.writeheader(); w.writerows(entries)
    assert export_approved_intervals(candidates, approvals, output) == 1
    assert pd.read_csv(output)["approved_by"].tolist() == ["Wissam"]
    _candidate_csv(candidates, status="requires_human_approval")  # status changed after signing
    with pytest.raises(ValueError, match="stale"):
        export_approved_intervals(candidates, approvals, output)
