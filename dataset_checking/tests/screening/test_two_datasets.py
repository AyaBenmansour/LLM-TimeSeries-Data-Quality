"""Step 2 (dataset B labels + dataset A clean pieces) and step 3 (approval lock) on synthetic data."""
from __future__ import annotations

import pandas as pd
import pytest

import fyp_checker.datasets as D
from conftest import EVENTS
from test_generic_dataset import _setup
from fyp_checker.newdataset import create
from fyp_checker.pipeline import run_dataset


@pytest.fixture()
def built(tmp_path, monkeypatch):
    cfg, ctx, data = _setup(tmp_path)
    create("demo", "demo/data/demo.csv", data_root=data, configs=cfg, contexts=ctx, missing_markers=["?"],
           log=lambda *a: None)
    scr = tmp_path / "out"
    run_dataset("demo", contexts=ctx, configs=cfg, events=EVENTS, data_root=data, output=scr, log=lambda *a: None)
    monkeypatch.setattr(D, "DATASETS_OUT", tmp_path / "datasets")
    monkeypatch.setattr(D, "APPROVALS", tmp_path / "reviews" / "approvals")
    reviews = tmp_path / "reviews"
    reviews.mkdir(exist_ok=True)
    kw = dict(data_root=data, contexts=ctx, configs=cfg, screening=scr, reviews=reviews, log=lambda *a: None)
    return kw, scr, reviews


def _labels(kw):
    return pd.read_parquet(D.DATASETS_OUT / "demo" / "full" / "B_point_labels.parquet")


def test_without_decisions_suspicious_flags_are_pending(built):
    kw, scr, reviews = built
    s = D.annotate_job("demo", "full", **kw)
    pt = _labels(kw)
    assert s["flags_pending"] >= 1                                   # the frozen day is not decided
    assert (pt["temperature__label"] == "pending").sum() >= 144
    assert (pt["pressure__label"] == "real_defect").sum() == 11      # '?' values = Missing Values
    assert set(pt.loc[pt["pressure__label"] == "real_defect", "pressure__type"]) == {"Missing Values"}
    assert pt["__gap_after__"].sum() == 1                            # the two-hour gap
    pieces = pd.read_csv(D.DATASETS_OUT / "demo" / "full" / "A_pieces.csv")
    for p in pieces.itertuples():                                    # no piece contains a cut value or a gap
        lab = pt[(pt.__row_id__ >= p.start_row_id) & (pt.__row_id__ <= p.end_row_id)]
        for c in p.channels.split(";"):
            assert not lab[f"{c}__label"].isin(["real_defect", "pending", "boundary"]).any()
        assert not lab["__gap_after__"].iloc[:-1].any()
    with pytest.raises(ValueError):
        D.approve("demo", "tester")                                  # pending flags block the approval


def test_decisions_then_approval_lock(built):
    kw, scr, reviews = built
    q = pd.read_csv(scr / "demo" / "full" / "contextual_review_queue.csv", dtype=str, keep_default_na=False)
    rows = []
    for r in q.itertuples():
        dec = "confirmed_measurement_defect" if r.rule == "long_exact_constant" else "plausible_normal_operation"
        rows.append(dict(item_id=r.item_id, dataset="demo", job="full", rule=r.rule, channels=r.channels,
                         start_time=r.start_time, end_time=r.end_time, reviewer_decision=dec, defect_type="",
                         decision_evidence="test", reviewer="tester", decision_date="2026-01-01T00:00:00"))
    rows.append(dict(item_id="EV1", dataset="demo", job="full", rule="manual_event", channels="pressure",
                     start_time="2024-01-05 00:00:00", end_time="2024-01-05 05:50:00",
                     reviewer_decision="observed_process_event", defect_type="", decision_evidence="test",
                     reviewer="tester", decision_date="2026-01-01T00:00:00"))
    pd.DataFrame(rows).to_csv(reviews / "decisions_tester.csv", index=False)
    s = D.annotate_job("demo", "full", **kw)
    pt = _labels(kw)
    assert s["flags_pending"] == 0
    assert set(pt.loc[pt["temperature__label"] == "real_defect", "temperature__type"]) == {"Flat Line"}
    assert (pt["temperature__label"] == "event").sum() == 36         # events cover every channel
    pieces = pd.read_csv(D.DATASETS_OUT / "demo" / "full" / "A_pieces.csv")
    assert pieces["n_event_rows"].max() == 36                        # events stay inside A pieces
    D.approve("demo", "tester")
    assert D.approval_status("demo").startswith("approved by tester")
    pid = pieces.loc[pieces.n_event_rows > 0, "piece_id"].iloc[0]
    x = D.load_piece(pid, data_root=kw["data_root"], contexts=kw["contexts"], configs=kw["configs"])
    assert x["__event__"].sum() == 36
    rows[-1]["end_time"] = "2024-01-05 09:50:00"                     # a decision changes after approval
    rows[-1]["decision_date"] = "2026-01-02T00:00:00"
    pd.DataFrame(rows).to_csv(reviews / "decisions_tester.csv", index=False)
    D.annotate_job("demo", "full", **kw)
    assert D.approval_status("demo").startswith("CHANGED")
    with pytest.raises(PermissionError):
        D.load_piece(pid, data_root=kw["data_root"], contexts=kw["contexts"], configs=kw["configs"])
