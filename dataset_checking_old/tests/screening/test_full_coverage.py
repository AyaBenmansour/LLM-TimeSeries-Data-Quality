"""Full-dataset coverage tests: streaming XES across read chunks, record accounting, truncated files, restart,
TEP per-fault filtering, Penmanshiel regime-specific calibration, BDG2 fleet adapter."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from fyp_checker import sf_full
from fyp_checker.pipeline import assign_regime_segments, calibration_mask
from fyp_checker.screen import fit_profile

from conftest import CONFIGS, CONTEXTS, DATA, make_ds, make_loaded, screen

HEAD = ('<?xml version="1.0" encoding="UTF-8" ?><log xes.version="1.0" '
        'xmlns:stream="https://cpee.org/datastream/datastream.xesext" xmlns="http://code.deckfour.org/xes">'
        '<trace><string key="SubProcessID" value="sp-1"/>')


def _point(sys_, obs, proc, ts, val):
    o = f' stream:observation="{obs}"' if obs is not None else ""
    return (f'<list key="stream:point" stream:system="{sys_}" stream:system_type="sosa:Sensor"{o} '
            f'stream:procedure_type="stream:{proc}" stream:interaction_type="sosa:Observation">'
            f'<date key="stream:timestamp" value="{ts}"/><string key="stream:value" value="{val}"/></list>\n')


def _event(i, points, activity="act"):
    return (f'<event><string key="concept:name" value="{activity}"/><string key="org:resource" value="r1"/>'
            f'<date key="time:timestamp" value="2021-07-01T10:00:{i:02d}.000000"/>'
            f'<date key="operation_end_time" value="2021-07-01T11:00:00.000000"/>'
            f'<list key="stream:datastream">{"".join(points)}</list></event>')


def _ts(k):
    return (pd.Timestamp("2021-07-01T10:00:00") + pd.Timedelta(milliseconds=100 * k)).strftime("%Y-%m-%dT%H:%M:%S.%f")


def _sf_cfg():
    cfg = yaml.safe_load((CONFIGS / "smart_factory_iot_full.yaml").read_text(encoding="utf-8"))
    cfg["_sha"] = "test"
    return cfg


def _write_xes(path: Path, n_const=3000, truncate_at: int | None = None):
    """One event with a long constant continuous stream (spans many 32 KiB parser reads), one stream without
    an observation attribute, and one event without any measurement."""
    pts = [_point("S1", "obsA", "continuous", _ts(k), "5.0") for k in range(n_const)]
    pts += [_point("S2", None, "continuous", _ts(k), str(k % 7)) for k in range(40)]
    body = HEAD + _event(1, pts) + _event(2, []) + "</trace></log>"
    data = body.encode()
    if truncate_at is not None:
        data = data[:truncate_at]
    path.write_bytes(data)
    return data


def test_streaming_constant_run_spans_parser_chunks_and_census_matches(tmp_path):
    f = tmp_path / "a.xes"
    data = _write_xes(f)
    assert len(data) > 20 * 32768  # the constant run crosses many read() chunks
    res = sf_full.process_file((str(f), "cleaned", str(tmp_path / "out"), _sf_cfg(), "h", True))
    assert res["status"] == "complete"
    assert res["sha256"] == hashlib.sha256(data).hexdigest() and res["bytes_read"] == len(data)
    assert res["raw_point_tags"] == res["n_points_parsed"] == 3040 and res["point_census_match"]
    assert res["n_events"] == res["raw_event_open_tags"] == 2 and res["n_events_without_points"] == 1
    # records without an observation attribute are kept (own stream key), not discarded
    assert res["n_points_missing_observation_attr"] == 40
    fl = pd.read_parquet(tmp_path / "out" / "_files" / "cleaned" / "a.flags.parquet")
    const = fl[fl["rule"] == "long_exact_constant"]
    assert len(const) == 1 and int(const["n_observations"].iloc[0]) == 3000  # one run, not split per chunk
    ev = pd.read_parquet(tmp_path / "out" / "_files" / "cleaned" / "a.events.parquet")
    assert list(ev["n_points"]) == [3040, 0]  # event without measurements is distinct from missing values


def test_truncated_xes_keeps_parsed_records_and_reports(tmp_path):
    f = tmp_path / "t.xes"
    full = _write_xes(f)
    cut = full.find(b"</list>", len(full) // 2) + len(b"</list>")  # ends right after a complete point
    data = _write_xes(f, truncate_at=cut)
    res = sf_full.process_file((str(f), "issues", str(tmp_path / "out"), _sf_cfg(), "h", True))
    assert res["status"] == "complete_xml_error" and res["xml_error"]
    assert res["bytes_read"] == len(data)            # whole file hashed despite the error
    assert res["raw_point_tags"] == res["n_points_parsed"]  # every complete point before the cut was screened
    assert res["n_unterminated_events"] == 1
    fl = pd.read_parquet(tmp_path / "out" / "_files" / "issues" / "t.flags.parquet")
    assert "xml_not_well_formed" in set(fl["rule"])


def test_restart_skips_completed_file_and_recomputes_on_change(tmp_path):
    f = tmp_path / "r.xes"
    _write_xes(f, n_const=60)
    args = (str(f), "cleaned", str(tmp_path / "out"), _sf_cfg(), "h", False)
    first = sf_full.process_file(args)
    assert not first.get("_skipped")
    again = sf_full.process_file(args)
    assert again.get("_skipped") and again["sha256"] == first["sha256"]
    changed = sf_full.process_file((str(f), "cleaned", str(tmp_path / "out"), _sf_cfg(), "other-code", False))
    assert not changed.get("_skipped")  # code hash changed -> recomputed


def test_tep_fault_filter_keeps_only_that_fault_and_runs(tmp_path, monkeypatch):
    from fyp_checker import ingest
    from fyp_checker.context import load_catalog
    ds = load_catalog(CONTEXTS)["tennessee_eastman_process"]
    rows = []
    for fault in (1, 2):
        for run in (1, 2):
            for s in range(1, 6):
                rows.append({"faultNumber": float(fault), "simulationRun": float(run), "sample": s,
                             **{c: float(s) for c in ds.sensors}})
    frame = pd.DataFrame(rows)
    frame.attrs["digests"] = {"member_md5": "abc"}
    monkeypatch.setattr(ingest, "_read_rdata_from_zip", lambda p, m: frame)
    z = tmp_path / "x.zip"
    z.write_bytes(b"")
    spec = {"path": "x.zip", "member": "m", "fault_filter": 2, "expected_fault": 2, "expected_md5": "abc",
            "expected_runs": 2, "expected_samples_per_run": 5}
    L = ingest.load_tep(ds, "faulty_fault02", spec, tmp_path)
    assert len(L.df) == 10 and set(L.labels["faultNumber"]) == {2}
    assert sorted(L.df["__group__"].unique()) == ["run0001", "run0002"]
    assert L.metadata["partition_rows_total"] == 20 and L.metadata["rows_in_job"] == 10
    assert not L.pre_flags
    with pytest.raises(ValueError, match="MD5"):
        ingest.load_tep(ds, "j", {**spec, "expected_md5": "zzz"}, tmp_path)


def test_regime_segments_split_groups_and_calibrate_per_class():
    ds = make_ds({"x": "continuous"}, cadence=3600)
    n = 400
    ts = pd.Series(pd.date_range("2020-01-01", periods=n, freq="h"))
    x = np.r_[np.random.default_rng(0).normal(700, 1, 200), np.random.default_rng(1).normal(400, 1, 200)]
    L = make_loaded(ds, ts, {"x": x})
    segs = [{"label": "A", "class": "a", "start": "2019-01-01", "end": str(ts[199])},
            {"label": "B", "class": "b", "start": str(ts[200]), "end": "2030-01-01"}]
    assign_regime_segments(L, segs)
    assert L.df["__group__"].value_counts().to_dict() == {"A": 200, "B": 200}
    cm = calibration_mask(L, {"type": "per_regime_class", "fraction": 0.5})
    assert cm[:100].all() and not cm[100:200].any() and cm[200:300].all() and not cm[300:].any()
    cfg = {"time": {"nominal_interval_s": 3600, "gap_threshold_s": 3600}, "statistical": {"channels": ["@all"],
           "global_outlier": {"k": 8}}, "segments": {"min_points": 24}}
    per = {}
    for c, sel in (("a", np.arange(n) < 200), ("b", np.arange(n) >= 200)):
        per[c] = fit_profile(ds, L, cfg, cm & sel, {})
    prof = {"per_class": per, "group_class": {"A": "a", "B": "b"}, "channels": {}, "relations": {}}
    flags, _ = screen(ds, L, cfg, prof, None, cm)
    assert (flags["rule"] == "global_outlier").sum() == 0  # each regime judged by its own profile
    single = fit_profile(ds, L, cfg, calibration_mask(L, {"type": "chronological_fraction", "fraction": 0.5}), {})
    flags2, _ = screen(ds, L, cfg, single, None, cm)
    assert flags2.loc[flags2["rule"] == "global_outlier", "n_observations"].sum() == 200  # mixed-regime artefact
    with pytest.raises(ValueError, match="outside"):
        L2 = make_loaded(ds, ts, {"x": x})
        assign_regime_segments(L2, segs[:1])


@pytest.mark.skipif(not (DATA / "bdg2/data/building-data-genome-project-2/data/meters/raw/solar.csv").exists(),
                    reason="full BDG2 (all meter types) not available")
def test_bdg2_fleet_type_screen_accounts_every_cell(tmp_path):
    from fyp_checker import bdg2_full
    from fyp_checker.context import load_catalog
    cfg = yaml.safe_load((CONFIGS / "bdg2_full.yaml").read_text(encoding="utf-8"))
    base = DATA / cfg["base_dir"]
    md = pd.read_csv(base / cfg["metadata_path"])
    st = bdg2_full.screen_type("solar", cfg, base, load_catalog(CONTEXTS)["bdg2"], md, tmp_path / "solar", True,
                               lambda *a: None)
    assert st["n_meters"] == cfg["expected"]["meters"]["solar"]
    assert st["n_cells_screened"] == st["n_cells"] == st["n_meters"] * cfg["expected"]["rows_per_meter_table"]
    assert st["accounting_identity_ok"]
    acc = pd.read_csv(tmp_path / "solar" / "channel_summary.csv")
    assert not acc["qualified_clean"].any()
    again = bdg2_full.screen_type("solar", cfg, base, load_catalog(CONTEXTS)["bdg2"], md, tmp_path / "solar", False,
                                  lambda *a: None)
    assert again["run_utc"] == st["run_utc"]  # restart: reused, not recomputed


def test_corrupted_point_mid_file_is_salvaged_with_exact_accounting(tmp_path):
    f = tmp_path / "c.xes"
    data = _write_xes(f, n_const=500)
    marker = b'stream:system="S1" stream:system_type="sosa:Sensor" stream:observation="obsA"'
    i = data.find(marker, len(data) // 3)
    bad = data[:i] + b'stream:system="S1 stream:observation="obsA"' + data[i + len(marker):]  # broken attribute
    f.write_bytes(bad)
    res = sf_full.process_file((str(f), "issues", str(tmp_path / "out"), _sf_cfg(), "h", True))
    assert res["status"] == "complete_salvaged"
    assert res["n_unparseable_point_fragments"] == 1
    assert res["n_points_parsed"] == res["raw_point_tags"] - 1 == 539
    assert res["point_census_match_incl_unparseable"]
    assert res["n_events"] == 2 and res["n_events_without_points"] == 1  # event structure kept after the error
