"""Event-label isolation, LLM-context leakage, hash pinning, calibration guards and restartability."""
import json
import shutil

import numpy as np
import pandas as pd
import pytest
import yaml

from fyp_checker.cli import validate_contexts
from fyp_checker.context import (export_llm_static, load_catalog, scan_static_context_for_leakage,
                                 smart_factory_stream_id)
from fyp_checker.ingest import read_job
from fyp_checker.pipeline import event_row_mask, load_events, run_dataset
from fyp_checker.review import build_review_queue

from conftest import CONFIGS, CONTEXTS, DATA, EVENTS, acc_row, make_ds, make_loaded, minutes, needs, screen

BASE = {"time": {"nominal_interval_s": 60, "interval_tolerance_s": 0, "gap_threshold_s": 60},
        "segments": {"min_points": 3}}


def _event(start, end, channels="*"):
    return pd.DataFrame([{"event_id": "ev1", "dataset": "synthetic", "job": "*", "group_id": "*", "start": start,
                          "end": end, "end_inclusive": end, "event_type": "documented_test_event",
                          "affected_channels": channels, "source": "unit test", "llm_visibility": "forbidden"}])


# ---------------------------------------------------------------- documented events vs sensor labels
def test_documented_event_is_reserved_not_a_defect_label():
    ds = make_ds({"a": "continuous", "b": "continuous"})
    L = make_loaded(ds, minutes(60), {"a": np.arange(60.0), "b": np.arange(60.0)})
    flags, scr = screen(ds, L, BASE, events=_event("2020-01-01 00:10", "2020-01-01 00:19", "a"))
    f = flags[flags["rule"] == "documented_event:ev1"].iloc[0]
    assert f["category"] == "documented_process_event" and f["reference_action"] == "reserve"
    assert f["evidence_level"] == "documented_evidence" and "NOT a sensor-corruption label" in f["details"]
    assert acc_row(scr, "a")["n_reserved_documented_event"] == 10
    assert acc_row(scr, "b")["n_reserved_documented_event"] == 0
    assert not (flags["category"] == "suspected_measurement_defect").any()


def test_event_rows_removed_from_calibration_partition():
    ds = make_ds({"a": "continuous"})
    L = make_loaded(ds, minutes(30), {"a": np.arange(30.0)})
    m = event_row_mask(L, _event("2020-01-01 00:05", "2020-01-01 00:09"))
    assert m.sum() == 5 and m[5:10].all()


def test_not_reference_groups_produce_no_reference_intervals():
    ds = make_ds({"a": "continuous"})
    L = make_loaded(ds, minutes(20), {"a": np.arange(20.0)}, roles={"all": "not_reference_split"})
    _, scr = screen(ds, L, BASE)
    assert scr.segments == [] and acc_row(scr, "a")["n_not_reference_split"] == 20


def test_review_queue_decisions_blank_and_statistics_aggregated(rng):
    ds = make_ds({"y": "continuous"})
    x = rng.normal(0, 1, 300)
    x[[50, 120, 250]] = 30.0
    x[200:230] = 1.2345
    cfg = {**BASE, "constant_run": {"channels": ["@continuous"], "min_points": 10},
           "statistical": {"channels": ["@continuous"], "global_outlier": {"k": 8}}}
    from fyp_checker.screen import fit_profile
    L = make_loaded(ds, minutes(300), {"y": x})
    prof = fit_profile(ds, L, cfg, np.ones(300, bool), {})
    flags, _ = screen(ds, L, cfg, profile=prof)
    q = build_review_queue(ds, L, flags, cfg)
    assert (q["reviewer_decision"] == "").all() and (q["reviewer"] == "").all()
    stat = q[q["category"] == "statistical_candidate"]
    assert len(stat) == 1 and stat.iloc[0]["n_flags"] >= 3  # one aggregated item per rule x channel
    assert q["item_id"].is_unique


# ---------------------------------------------------------------- LLM static context isolation
def test_leakage_scan_detects_event_dates_and_label_terms():
    text = "notes:\n- attack window 13/09/2016 noted\n- column ATT_FLAG exists\n"
    probs = scan_static_context_for_leakage(text, ["2016-09-13 23:00:00"])
    assert any("event date 13/09/2016" in p for p in probs)
    assert any("ATT_FLAG" in p for p in probs)


@needs(CONTEXTS / "context_index.yaml")
def test_repository_static_contexts_pass_leakage_scan():
    assert validate_contexts(CONTEXTS, EVENTS) == []


@needs(CONTEXTS / "context_index.yaml")
def test_hash_pin_rejects_modified_static_context(tmp_path):
    root = tmp_path / "contexts"
    shutil.copytree(CONTEXTS, root)
    cat = load_catalog(root)
    p = root / cat["etth1"].llm_source_path
    p.write_text(p.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
    with pytest.raises(Exception):
        load_catalog(root)


@needs(CONTEXTS / "context_index.yaml")
def test_export_is_exact_pinned_static_bytes(tmp_path):
    cat = load_catalog(CONTEXTS)
    dest = tmp_path / "static.yaml"
    export_llm_static(CONTEXTS, "batadal", dest)
    assert dest.read_bytes() == (CONTEXTS / cat["batadal"].llm_source_path).read_bytes()
    assert dest.read_bytes() != (CONTEXTS / cat["batadal"].context_source_path).read_bytes()


@needs(EVENTS)
def test_registry_events_are_forbidden_for_llm():
    ev = pd.read_csv(EVENTS, dtype=str, keep_default_na=False)
    assert (ev["llm_visibility"] == "forbidden").all()
    assert ev["event_id"].is_unique


def test_smart_factory_stream_id_keeps_pair_and_full_uris():
    a = smart_factory_stream_id(1, "http://x#ADXL345_1", "http://x#Acc")
    b = smart_factory_stream_id(2, "http://x#ADXL345_1", "http://x#Acc")
    assert a != b and a.startswith("pair1|http://x#ADXL345_1|")


def test_xes_parser_handles_both_encodings():
    from fyp_checker.xes import iter_points
    ns = 'xmlns="http://code.deckfour.org/xes" xmlns:stream="https://cpee.org/datastream/datastream.xesext"'
    kv = (f'<log {ns}><trace><string key="SubProcessID" value="s1"/><event><string key="concept:name" value="A"/>'
          '<list key="stream:point" stream:system="S" stream:observation="O"><date key="stream:timestamp" '
          'value="2021-01-01T00:00:00"/><string key="stream:value" value="1.5"/></list></event></trace></log>')
    at = (f'<log {ns}><trace><string key="SubProcessID" value="s1"/><event><string key="concept:name" value="A"/>'
          '<list key="stream:point" stream:system="S" stream:observation="O"><date stream:timestamp='
          '"2021-01-01T00:00:00"/><string stream:value="1.5"/></list></event></trace></log>')
    p1, p2 = list(iter_points(kv.encode())), list(iter_points(at.encode()))
    assert len(p1) == len(p2) == 1
    assert (p1[0]["timestamp"], p1[0]["value"]) == (p2[0]["timestamp"], p2[0]["value"]) == ("2021-01-01T00:00:00", "1.5")
    assert {p1[0]["encoding"], p2[0]["encoding"]} == {"key_value", "namespaced_attribute"}


# ---------------------------------------------------------------- real-data checks (skipped if absent)
@needs(DATA / "batadal" / "data" / "BATADAL_dataset04.csv")
def test_batadal_labels_isolated_and_inside_registry_attacks():
    cat = load_catalog(CONTEXTS)
    cfg = yaml.safe_load((CONFIGS / "batadal.yaml").read_text(encoding="utf-8"))
    spec = next(j for j in cfg["inputs"] if j["job"] == "train2_partially_labeled")
    L = read_job(cat["batadal"], spec["job"], {**spec, "_contexts_root": str(CONTEXTS)}, DATA)
    assert "ATT_FLAG" not in L.channels and "ATT_FLAG" not in L.df.columns
    lab = L.labels
    ts = pd.to_datetime(lab.loc[lab["ATT_FLAG"] == 1, "timestamp"])
    ev = load_events(EVENTS, "batadal", spec["job"])
    inside = np.zeros(len(ts), bool)
    for _, e in ev.iterrows():
        inside |= ((ts >= pd.Timestamp(e["start"])) & (ts <= pd.Timestamp(e["end_inclusive"]))).to_numpy()
    assert len(ts) == 219 and inside.all()  # every published positive label lies in a registry attack


@needs(DATA / "penmanshiel_wt08" / "dataset" / "penmanshiel_hourly_wt08.csv")
def test_penmanshiel_csv_and_parquet_are_identical():
    pq = pd.read_parquet(DATA / "penmanshiel_wt08" / "dataset" / "penmanshiel_hourly_wt08.parquet")
    csv = pd.read_csv(DATA / "penmanshiel_wt08" / "dataset" / "penmanshiel_hourly_wt08.csv")
    assert pq.shape == csv.shape and list(pq.columns) == list(csv.columns)
    num = [c for c in pq.columns if pd.api.types.is_numeric_dtype(pq[c])]
    assert np.allclose(pq[num].to_numpy(float), csv[num].to_numpy(float), rtol=0, atol=1e-9, equal_nan=True)


@needs(DATA / "etth1" / "data" / "ETTh1.csv")
def test_restart_skips_up_to_date_and_force_recomputes(tmp_path):
    kw = dict(contexts=CONTEXTS, configs=CONFIGS, events=EVENTS, data_root=DATA, output=tmp_path, log=lambda *_: None)
    r1 = run_dataset("etth1", **kw)
    assert r1["full"]["status"] == "complete"
    man = json.loads((tmp_path / "etth1" / "full" / "run_manifest.json").read_text())
    assert man["code_sha256"] and man["config_sha256"] and man["input_fingerprint"]
    assert run_dataset("etth1", **kw)["full"]["status"] == "skipped_up_to_date"
    assert run_dataset("etth1", force=True, **kw)["full"]["status"] == "complete"
    prof = json.loads((tmp_path / "etth1" / "_calibration" / "frozen_profile.json").read_text())
    assert prof["provenance"]["partition"]["type"] == "chronological_fraction"


@needs(DATA / "etth1" / "data" / "ETTh1.csv")
def test_calibration_refuses_non_reference_source_job(tmp_path):
    cfgdir = tmp_path / "cfg"
    cfgdir.mkdir()
    cfg = yaml.safe_load((CONFIGS / "etth1.yaml").read_text(encoding="utf-8"))
    cfg["inputs"][0]["role"] = "not_reference_split"
    (cfgdir / "etth1.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    r = run_dataset("etth1", contexts=CONTEXTS, configs=cfgdir, events=EVENTS, data_root=DATA,
                    output=tmp_path / "out", log=lambda *_: None)
    assert r["full"]["status"] == "failed"
    man = json.loads((tmp_path / "out" / "etth1" / "full" / "run_manifest.json").read_text())
    assert "only a reference_candidate job may calibrate" in man["traceback"]


def test_calibration_masks_are_writable_for_every_partition_type():
    # regression: reference_groups returned a read-only array and broke event exclusion (Smart Factory)
    from fyp_checker.pipeline import calibration_mask
    ds = make_ds({"a": "continuous"})
    groups = np.array(["g1"] * 5 + ["g2"] * 5, dtype=object)
    L = make_loaded(ds, minutes(10), {"a": np.arange(10.0)}, groups=groups,
                    roles={"g1": "reference_candidate", "g2": "not_reference_split"})
    for part in ({"type": "whole_job"}, {"type": "reference_groups"}, {"type": "chronological_fraction", "fraction": 0.5},
                 {"type": "time_range", "start": "2020-01-01 00:00", "end": "2020-01-01 00:03"}):
        m = np.array(calibration_mask(L, part), dtype=bool, copy=True)
        m &= ~event_row_mask(L, _event("2020-01-01 00:01", "2020-01-01 00:02"))
        assert not m[1:3].any()
    assert calibration_mask(L, {"type": "reference_groups"}).tolist() == [True] * 5 + [False] * 5
