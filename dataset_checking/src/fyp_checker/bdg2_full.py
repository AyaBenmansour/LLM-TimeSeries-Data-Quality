"""BDG2 full-fleet screening: every meter of every meter type, raw vs publisher-cleaned, metadata and weather.

Each meter-type raw table is one job. All of its meters are channels of a single Loaded frame and pass through
the same Screener / fit_profile engine as the 15-meter pilot (so pilot meters must reproduce the pilot result
exactly, which ``pilot_comparison.csv`` verifies). Meters are independent: no multivariate sets.

Outputs (results/screening/bdg2_full/):
  input_inventory.csv              every file in scope or excluded, SHA-256, bytes, rows, columns
  types/<type>/                    per-type engine artifacts (flags, accounting, segments, time audit, profile)
  meter_summary.csv                one row per meter: accounting, value statistics, raw-vs-cleaned, metadata
  building_summary.csv / site_summary.csv / meter_type_summary.csv / fleet_summary.json
  candidate_flags.parquet          every flag of every meter (run level)
  candidate_reference_segments.parquet   provisional per-meter intervals (never "clean")
  publisher_cleaned_vs_raw_runs.parquet  publisher masking/changes as runs (annotation, not defects)
  weather/                         site-level weather screening (engine), per site x variable summary
  injection_suitability.csv        separate analysis with the pilot thresholds (not a screening result)
  derivative_reconciliation.json   kaggle.csv value reconciliation + meters.zip CRC check
  coverage_reconciliation.csv      expected vs parsed vs screened, per type
  pilot_comparison.csv             fleet result vs the earlier pilot run for the 15 pilot meters
  contextual_review_queue.csv
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
import shutil
import time
import warnings
import zipfile
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import __version__
from . import checks as C
from .context import Sensor, load_catalog, sha256_file
from .ingest import _finish, parse_numeric
from .pipeline import DEFAULTS, _replace_dir, calibration_mask, software_versions
from .screen import Screener, fit_profile

HERE = Path(__file__).resolve().parent


def code_sha256() -> str:
    h = hashlib.sha256()
    for f in ("bdg2_full.py", "screen.py", "checks.py", "ingest.py"):
        h.update((HERE / f).read_bytes())
    return h.hexdigest()


def _cfg_for(cfg: dict, typ: str) -> dict:
    c = copy.deepcopy({k: v for k, v in cfg.items() if k not in ("type_overrides",)})
    ov = (cfg.get("type_overrides") or {}).get(typ) or {}
    c["rules"] = list(c.get("rules", [])) + list(ov.get("extra_rules", []))
    if "constant_run" in ov:
        c["constant_run"] = {**c["constant_run"], **ov["constant_run"]}
    return c


def _hash_cfg(c: dict) -> str:
    return hashlib.sha256(json.dumps(c, sort_keys=True, default=str).encode()).hexdigest()


def _read_wide(path: Path):
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])
    if raw.columns[0] != "timestamp":
        raise ValueError(f"{path.name}: first column is {raw.columns[0]!r}, expected 'timestamp'")
    meters = [c for c in raw.columns[1:]]
    if len(set(meters)) != len(meters):
        raise ValueError(f"{path.name}: duplicated meter columns")
    ts = pd.to_datetime(raw["timestamp"].str.strip(), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    return raw, meters, ts


def _runs_table(mask2d: np.ndarray, meters: list[str], ts: pd.Series, label: str, extra: dict | None = None):
    rows = []
    tsv = ts.astype(str).to_numpy()
    for j in np.flatnonzero(mask2d.any(axis=0)):
        s, e = C.runs(mask2d[:, j])
        for a, b in zip(s, e):
            rows.append({"meter_id": meters[j], "publisher_action": label, "start_time": tsv[a], "end_time": tsv[b],
                         "start_pos": int(a), "end_pos": int(b), "n_hours": int(b - a + 1), **(extra or {})})
    return rows


def _longest_true_run(m: np.ndarray) -> np.ndarray:
    """Column-wise longest run of True (vectorized over rows)."""
    out = np.zeros(m.shape[1], np.int64)
    cur = np.zeros(m.shape[1], np.int64)
    for i in range(m.shape[0]):
        cur = np.where(m[i], cur + 1, 0)
        out = np.maximum(out, cur)
    return out


def _value_stats(X: np.ndarray) -> dict[str, np.ndarray]:
    fin = np.isfinite(X)
    eq = C.equal_to_previous(X, np.r_[True, np.zeros(X.shape[0] - 1, bool)])
    longest_repeat = _longest_true_run(eq) + 1          # points in the longest exact-repeat run
    longest_repeat[~fin.any(axis=0)] = 0
    zero = fin & (X == 0)
    nuniq = np.array([np.unique(X[fin[:, j], j]).size for j in range(X.shape[1])])
    first = np.where(fin.any(axis=0), fin.argmax(axis=0), -1)
    last = np.where(fin.any(axis=0), X.shape[0] - 1 - fin[::-1].argmax(axis=0), -1)
    return {"n_observed": fin.sum(axis=0), "n_zero": zero.sum(axis=0), "n_negative": (fin & (X < 0)).sum(axis=0),
            "n_unique_values": nuniq, "longest_exact_repeat_h": longest_repeat,
            "longest_zero_run_h": _longest_true_run(zero), "longest_missing_run_h": _longest_true_run(~fin),
            "first_observed_pos": first, "last_observed_pos": last}


# ----------------------------------------------------------------------------------------------- meter types
def screen_type(typ: str, cfg: dict, base: Path, ds0, md: pd.DataFrame, out_dir: Path, force: bool, log) -> dict:
    raw_path = base / cfg["raw_pattern"].format(type=typ)
    cl_path = base / cfg["cleaned_pattern"].format(type=typ)
    ct = _cfg_for(cfg, typ)
    status_path = out_dir / "status.json"
    key = {"code_sha256": code_sha256(), "config_sha256": _hash_cfg(ct), "code_version": __version__,
           "raw_sha256": sha256_file(raw_path), "cleaned_sha256": sha256_file(cl_path)}
    if status_path.exists() and not force:
        old = json.loads(status_path.read_text())
        if old.get("status") == "complete" and all(old.get(k) == v for k, v in key.items()):
            log(f"[bdg2-full/{typ}] up to date; skipping")
            return old
    t0 = time.time()
    raw, meters, ts = _read_wide(raw_path)
    site_of = dict(zip(md["building_id"], md["site_id"]))
    sensors = {m: Sensor(m, "continuous", group=site_of.get(m)) for m in meters}
    ds = dataclasses.replace(ds0, sensors=sensors)
    vals, masks = {}, {}
    for m in meters:
        vals[m], masks[m] = parse_numeric(raw[m])
    del raw
    job = f"raw_{typ}_all"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", pd.errors.PerformanceWarning)
        loaded = _finish(ds, job, ts.to_numpy(), vals, masks,
                         meta={"files": [{"path": str(raw_path), "sha256": key["raw_sha256"],
                                          "bytes": raw_path.stat().st_size, "member": None}]})
        loaded.df = loaded.df.copy()
    loaded.metadata["job_role"] = "reference_candidate"
    cmask = np.array(calibration_mask(loaded, ct["calibration"]["partition"]), dtype=bool, copy=True)
    prov = {"source_job": job, "partition": ct["calibration"]["partition"],
            "calibration_config_sha256": key["config_sha256"], "source_input_sha256": [key["raw_sha256"]],
            "n_rows_in_partition": int(cmask.sum()), "n_documented_event_rows_removed_from_partition": 0,
            "fitted_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "code_version": __version__}
    profile = fit_profile(ds, loaded, ct, cmask, prov)
    scr = Screener(ds, loaded, ct, profile, None, cmask)
    flags = scr.run()
    acc = pd.DataFrame(scr.accounting)
    seg = pd.DataFrame(scr.segments)
    X = np.column_stack([vals[m] for m in meters])
    st = _value_stats(X)
    # ---- publisher-cleaned comparison (annotation only)
    cl, cmeters, cts = _read_wide(cl_path)
    if cmeters != meters:
        raise ValueError(f"{typ}: raw and cleaned meter columns differ "
                         f"({len(set(meters) ^ set(cmeters))} differences)")
    if not np.array_equal(cts.to_numpy(), ts.to_numpy()):
        raise ValueError(f"{typ}: raw and cleaned timestamp axes differ")
    Y = np.column_stack([parse_numeric(cl[m])[0] for m in meters])
    del cl
    rf, cf = np.isfinite(X), np.isfinite(Y)
    masked = rf & ~cf
    zero_masked, nonzero_masked = masked & (X == 0), masked & (X != 0)
    changed = rf & cf & ~np.isclose(X, Y, rtol=0, atol=1e-9, equal_nan=False)
    added = ~rf & cf
    ann = (_runs_table(zero_masked, meters, ts, "raw_zero_masked") +
           _runs_table(nonzero_masked, meters, ts, "raw_nonzero_masked") +
           _runs_table(changed, meters, ts, "value_changed") + _runs_table(added, meters, ts, "cleaned_value_added"))
    ann = pd.DataFrame(ann, columns=["meter_id", "publisher_action", "start_time", "end_time", "start_pos",
                                     "end_pos", "n_hours"])
    ms = pd.DataFrame({"meter_id": meters, "meter_type": typ, **st,
                       "cleaned_n_observed": cf.sum(axis=0), "cleaned_n_zero": (cf & (Y == 0)).sum(axis=0),
                       "cleaned_raw_zero_masked": zero_masked.sum(axis=0),
                       "cleaned_raw_nonzero_masked": nonzero_masked.sum(axis=0),
                       "cleaned_value_changed": changed.sum(axis=0), "cleaned_value_added": added.sum(axis=0)})
    tsv = ts.astype(str).to_numpy()
    ms["first_observed"] = [tsv[i] if i >= 0 else None for i in ms["first_observed_pos"]]
    ms["last_observed"] = [tsv[i] if i >= 0 else None for i in ms["last_observed_pos"]]
    tmp = out_dir.parent / f".{typ}.tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    flags.to_parquet(tmp / "candidate_flags.parquet", index=False)
    acc.to_csv(tmp / "channel_summary.csv", index=False)
    seg.to_parquet(tmp / "candidate_reference_segments.parquet", index=False)
    pd.DataFrame(scr.time_audit).to_csv(tmp / "time_axis_audit.csv", index=False)
    ann.to_parquet(tmp / "publisher_cleaned_vs_raw_runs.parquet", index=False)
    ms.to_csv(tmp / "meter_value_stats.csv", index=False)
    (tmp / "frozen_profile.json").write_text(json.dumps(profile, indent=2, default=float))
    ident = acc["n_original"] == (acc["n_invalid_total"] + acc["n_provisional_hold"] + acc["n_reserved_documented_event"]
                                  + acc["n_not_reference_split"] + acc["n_eligible_before_min_length"])
    ident2 = acc["n_eligible_before_min_length"] == acc["n_retained_in_segments"] + acc["n_short_interval_excluded"]
    status = {**key, "status": "complete", "meter_type": typ, "job": job, "n_meters": len(meters),
              "n_rows": int(len(ts)), "n_time_parse_failures": int(ts.isna().sum()),
              "first_timestamp": str(ts.min()), "last_timestamp": str(ts.max()),
              "n_cells": int(len(ts) * len(meters)), "n_cells_screened": int(acc["n_original"].sum()),
              "accounting_identity_ok": bool(ident.all() and ident2.all()),
              "n_flags": int(len(flags)), "n_segments": int(len(seg)),
              "cleaned_columns_identical": True, "cleaned_timestamps_identical": True,
              "seconds": round(time.time() - t0, 1), "run_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (tmp / "status.json").write_text(json.dumps(status, indent=2, default=str))
    _replace_dir(tmp, out_dir)
    log(f"[bdg2-full/{typ}] {len(meters)} meters x {len(ts)} rows screened in {status['seconds']}s: "
        f"{len(flags)} flags, {len(seg)} segments")
    return status


# ----------------------------------------------------------------------------------------------- weather
def screen_weather(cfg: dict, base: Path, ds0, out_dir: Path, force: bool, log) -> dict:
    path = base / cfg["weather_path"]
    wc = cfg["weather"]
    variables = list(wc["variables"])
    ct = {"time": cfg["time"], "constant_run": {"channels": ["@all"], "min_points": int(wc["constant_run_min_points"]),
                                                "category": "uncertain_requires_review", "action": "review",
                                                "rationale": "Exact repeat of a weather variable >= 24 h."},
          "rules": [], "events": {"enabled": False}, "segments": {"min_points": 24, "multivariate_sets": {}}}
    key = {"code_sha256": code_sha256(), "config_sha256": _hash_cfg(ct), "input_sha256": sha256_file(path)}
    status_path = out_dir / "status.json"
    if status_path.exists() and not force:
        old = json.loads(status_path.read_text())
        if old.get("status") == "complete" and all(old.get(k) == v for k, v in key.items()):
            log("[bdg2-full/weather] up to date; skipping")
            return old
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])
    missing_cols = sorted(set(["timestamp", "site_id", *variables]) - set(raw.columns))
    if missing_cols:
        raise ValueError(f"weather.csv lacks {missing_cols}")
    raw = raw.sort_values(["site_id", "timestamp"], kind="mergesort").reset_index(drop=True)
    ts = pd.to_datetime(raw["timestamp"].str.strip(), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    vals, masks = {}, {}
    for v in variables:
        vals[v], masks[v] = parse_numeric(raw[v])
    ds = dataclasses.replace(ds0, sensors={v: Sensor(v, "continuous") for v in variables})
    loaded = _finish(ds, "weather_all_sites", ts.to_numpy(), vals, masks, groups=raw["site_id"].to_numpy(object),
                     meta={"files": [{"path": str(path), "sha256": key["input_sha256"], "bytes": path.stat().st_size}]})
    scr = Screener(ds, loaded, ct, None, None, np.zeros(len(ts), bool))
    flags = scr.run()
    acc = pd.DataFrame(scr.accounting)
    grid = pd.date_range(cfg["grid_start"], cfg["grid_end"], freq="h")
    rows = []
    for site, g in raw.assign(__ts=ts).groupby("site_id", sort=True):
        present = pd.DatetimeIndex(g["__ts"].dropna().unique())
        rec = {"site_id": site, "n_rows": len(g), "n_unique_timestamps": len(present),
               "n_grid_hours": len(grid), "n_grid_hours_missing": int((~grid.isin(present)).sum()),
               "n_rows_off_grid": int((~present.isin(grid)).sum()),
               "first_time": str(present.min()), "last_time": str(present.max())}
        for v in variables:
            x = vals[v][g.index.to_numpy()]
            rec[f"{v}__n_missing"] = int(np.isnan(x).sum())
            rec[f"{v}__n_negative"] = int((x < 0).sum())
        rows.append(rec)
    site_sum = pd.DataFrame(rows)
    tmp = out_dir.parent / ".weather.tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    flags.to_parquet(tmp / "candidate_flags.parquet", index=False)
    acc.to_csv(tmp / "channel_summary.csv", index=False)
    pd.DataFrame(scr.segments).to_parquet(tmp / "candidate_reference_segments.parquet", index=False)
    pd.DataFrame(scr.time_audit).to_csv(tmp / "time_axis_audit.csv", index=False)
    site_sum.to_csv(tmp / "site_weather_summary.csv", index=False)
    status = {**key, "status": "complete", "n_rows": int(len(raw)), "n_sites": int(raw["site_id"].nunique()),
              "variables": variables, "n_cells_screened": int(acc["n_original"].sum()), "n_flags": int(len(flags)),
              "n_time_parse_failures": int(ts.isna().sum())}
    (tmp / "status.json").write_text(json.dumps(status, indent=2, default=str))
    _replace_dir(tmp, out_dir)
    log(f"[bdg2-full/weather] {len(raw)} rows, {status['n_sites']} sites: {len(flags)} flags")
    return status


# ----------------------------------------------------------------------------------------------- derivatives
def reconcile_derivatives(cfg: dict, base: Path, md: pd.DataFrame, out: Path, log) -> dict:
    res: dict = {}
    # ---- meters.zip: member CRC-32 and size vs the extracted files
    zpath = base / "meters.zip"
    if zpath.exists():
        members = []
        with zipfile.ZipFile(zpath) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                f = base / info.filename
                rec = {"member": info.filename, "zip_size": info.file_size, "zip_crc32": info.CRC,
                       "extracted_exists": f.exists()}
                if f.exists():
                    crc = 0
                    with open(f, "rb") as fh:
                        for chunk in iter(lambda: fh.read(1 << 24), b""):
                            crc = zlib.crc32(chunk, crc)
                    rec.update(extracted_size=f.stat().st_size, extracted_crc32=crc,
                               identical=(crc == info.CRC and f.stat().st_size == info.file_size))
                members.append(rec)
        res["meters_zip"] = {"path": str(zpath), "sha256": sha256_file(zpath), "bytes": zpath.stat().st_size,
                             "n_members": len(members), "all_identical": all(m.get("identical") for m in members),
                             "members": members}
        log(f"[bdg2-full/derivatives] meters.zip: {len(members)} members, identical={res['meters_zip']['all_identical']}")
    # ---- kaggle.csv: value-by-value reconciliation against raw and cleaned tables
    kpath = base / "meters/kaggle/kaggle.csv"
    if kpath.exists():
        import pyarrow.csv as pacsv
        tab = pacsv.read_csv(kpath, convert_options=pacsv.ConvertOptions(
            column_types={"row_id": "int64", "building_id": "int64", "meter": "int64", "timestamp": "string",
                          "meter_reading": "float64"}))
        k = tab.to_pandas()
        del tab
        kts = pd.to_datetime(k["timestamp"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
        hour = ((kts - pd.Timestamp(cfg["grid_start"])) // pd.Timedelta(hours=1)).to_numpy()
        rec = {"path": str(kpath), "sha256": sha256_file(kpath), "bytes": kpath.stat().st_size, "n_rows": int(len(k)),
               "columns": list(k.columns), "time_range": [str(kts.min()), str(kts.max())],
               "n_time_parse_failures": int(kts.isna().sum()),
               "n_kaggle_buildings": int(k["building_id"].nunique()),
               "meter_codes": {int(a): int(b) for a, b in k["meter"].value_counts().sort_index().items()},
               "n_duplicate_building_meter_timestamp": int(k.duplicated(["building_id", "meter", "timestamp"]).sum()),
               "n_missing_reading": int(k["meter_reading"].isna().sum())}
        kmap = md.dropna(subset=["building_id_kaggle"]).set_index(md.dropna(subset=["building_id_kaggle"])
                                                                  ["building_id_kaggle"].astype(int))["building_id"]
        rec["n_kaggle_buildings_mapped_to_bdg2"] = int(k["building_id"].drop_duplicates().isin(kmap.index).sum())
        bname = k["building_id"].map(kmap)
        per_code = {}
        cache: dict = {}
        for code, sel in k.groupby("meter").groups.items():
            sel = np.asarray(sel)
            best = None
            cand = {}
            for typ in cfg["meter_types"]:
                for version, pat in (("raw", cfg["raw_pattern"]), ("cleaned", cfg["cleaned_pattern"])):
                    p = base / pat.format(type=typ)
                    hdr = pd.read_csv(p, nrows=0).columns
                    col_ix = {c: i for i, c in enumerate(hdr[1:])}
                    bi = bname.iloc[sel].map(col_ix)
                    ok = bi.notna().to_numpy() & (hour[sel] >= 0) & (hour[sel] < cfg["expected"]["rows_per_meter_table"])
                    if ok.sum() == 0:
                        continue
                    if p not in cache:
                        cache[p] = pd.read_csv(p, dtype=np.float64, converters={"timestamp": str}).iloc[:, 1:].to_numpy()
                    M = cache[p]
                    ref = M[hour[sel][ok].astype(int), bi.to_numpy()[ok].astype(int)]
                    kv = k["meter_reading"].to_numpy()[sel][ok]
                    eq = (np.isclose(kv, ref, rtol=1e-6, atol=5e-4) | (np.isnan(kv) & np.isnan(ref)))
                    cand[f"{typ}/{version}"] = {"rows_compared": int(ok.sum()), "rows_equal": int(eq.sum()),
                                                "rows_reference_missing": int(np.isnan(ref).sum()),
                                                "fraction_equal": float(eq.mean())}
                    # best match = most equal rows (a fraction over a handful of rows is not evidence)
                    if best is None or cand[f"{typ}/{version}"]["rows_equal"] > cand[best]["rows_equal"]:
                        best = f"{typ}/{version}"
            per_code[int(code)] = {"n_rows": int(sel.size), "n_rows_unmapped_building": int(bname.iloc[sel].isna().sum()),
                                   "best_match": best, "candidates": cand}
        rec["per_meter_code"] = per_code
        cache.clear()
        res["kaggle_csv"] = rec
        log(f"[bdg2-full/derivatives] kaggle.csv: {len(k)} rows; best matches "
            f"{ {c: v['best_match'] for c, v in per_code.items()} }")
        del k
    (out / "derivative_reconciliation.json").write_text(json.dumps(res, indent=2, default=str))
    return res


# ----------------------------------------------------------------------------------------------- aggregate
def aggregate(cfg: dict, base: Path, md: pd.DataFrame, out: Path, statuses: dict, wstatus: dict, log) -> dict:
    types = cfg["meter_types"]
    acc = pd.concat([pd.read_csv(out / "types" / t / "channel_summary.csv").assign(meter_type=t) for t in types])
    acc = acc.rename(columns={"channel": "meter_id"}).drop(columns=["dataset", "group_id", "kind"], errors="ignore")
    vs = pd.concat([pd.read_csv(out / "types" / t / "meter_value_stats.csv") for t in types])
    seg = pd.concat([pd.read_parquet(out / "types" / t / "candidate_reference_segments.parquet").assign(meter_type=t)
                     for t in types], ignore_index=True)
    seg = seg.rename(columns={"channel": "meter_id"})
    flags = pd.concat([pd.read_parquet(out / "types" / t / "candidate_flags.parquet").assign(meter_type=t)
                       for t in types], ignore_index=True)
    ann = pd.concat([pd.read_parquet(out / "types" / t / "publisher_cleaned_vs_raw_runs.parquet").assign(meter_type=t)
                     for t in types], ignore_index=True)
    seg.to_parquet(out / "candidate_reference_segments.parquet", index=False)
    flags.to_parquet(out / "candidate_flags.parquet", index=False)
    ann.to_parquet(out / "publisher_cleaned_vs_raw_runs.parquet", index=False)
    seg_stats = seg.groupby(["meter_type", "meter_id"]).agg(longest_segment_h=("n_points", "max")).reset_index()
    rule_counts = (flags.groupby(["meter_type", "channel", "rule"])["n_observations"].sum().unstack(fill_value=0)
                   .add_prefix("obs_flagged__").reset_index().rename(columns={"channel": "meter_id"}))
    ms = acc.merge(vs, on=["meter_type", "meter_id"], how="outer", validate="one_to_one")
    ms = ms.merge(seg_stats, on=["meter_type", "meter_id"], how="left").merge(rule_counts, on=["meter_type", "meter_id"],
                                                                              how="left")
    ms["longest_segment_h"] = ms["longest_segment_h"].fillna(0).astype(int)
    for c in [c for c in ms.columns if c.startswith("obs_flagged__")]:
        ms[c] = ms[c].fillna(0).astype(int)
    mcols = ["building_id", "site_id", "building_id_kaggle", "primaryspaceusage", "sub_primaryspaceusage", "sqm",
             "timezone", "yearbuilt"]
    ms = ms.merge(md[mcols], left_on="meter_id", right_on="building_id", how="left")
    ms["metadata_joined"] = ms["building_id"].notna()
    ms["metadata_meter_flag_yes"] = [str(md.set_index("building_id").at[b, t]) == "Yes"
                                     if isinstance(b, str) and b in set(md["building_id"]) else False
                                     for b, t in zip(ms["meter_id"], ms["meter_type"])]
    ms["building_id"] = ms["meter_id"]
    ms["observed_fraction"] = ms["n_observed"] / ms["n_original"]
    ms["zero_fraction"] = ms["n_zero"] / ms["n_original"]
    ms["retained_fraction"] = ms["n_retained_in_segments"] / ms["n_original"]
    ms["qualified_clean"] = False
    ms = ms.sort_values(["meter_type", "meter_id"]).reset_index(drop=True)
    ms.to_csv(out / "meter_summary.csv", index=False)
    # ---- suitability (separate analysis; pilot thresholds)
    sc = cfg["suitability"]
    su = ms[["meter_type", "meter_id", "site_id", "primaryspaceusage", "observed_fraction", "zero_fraction",
             "longest_exact_repeat_h", "n_unique_values", "metadata_joined", "n_provisional_hold",
             "n_retained_in_segments", "longest_segment_h", "cleaned_raw_zero_masked", "cleaned_raw_nonzero_masked"]].copy()
    su["pass_observed"] = su["observed_fraction"] >= sc["min_observed_fraction"]
    su["zero_gating"] = su["meter_type"].isin(sc["zero_fraction_gating_types"])
    su["pass_zero"] = ~su["zero_gating"] | (su["zero_fraction"] <= sc["max_zero_fraction"])
    su["pass_repeat"] = su["longest_exact_repeat_h"] < sc["max_longest_repeat_h"]
    su["pass_unique"] = su["n_unique_values"] >= sc["min_unique_values"]
    su["pass_metadata"] = su["metadata_joined"] | (not sc["require_metadata_join"])
    pcols = ["pass_observed", "pass_zero", "pass_repeat", "pass_unique", "pass_metadata"]
    su["meets_pilot_thresholds"] = su[pcols].all(axis=1)
    su["failed_criteria"] = su[pcols].apply(lambda r: ";".join(c[5:] for c in pcols if not r[c]), axis=1)
    su["suitability_status"] = np.where(su["meets_pilot_thresholds"], "candidate_for_injection_provisional",
                                        "not_meeting_pilot_thresholds")
    su = su.sort_values(["meets_pilot_thresholds", "meter_type", "n_retained_in_segments", "longest_segment_h",
                         "meter_id"], ascending=[False, True, False, False, True]).reset_index(drop=True)
    su["rank_within_type"] = su.groupby("meter_type").cumcount() + 1
    su["note"] = "Provisional ranking for injection planning; not a clean certification. Thresholds from the " \
                 "electricity pilot; zero share gates electricity only."
    su.to_csv(out / "injection_suitability.csv", index=False)
    # ---- building / site / type summaries
    num = ["n_original", "n_invalid_total", "n_provisional_hold", "n_statistical_review_candidates",
           "n_eligible_before_min_length", "n_retained_in_segments", "n_segments", "n_observed", "n_zero",
           "n_negative", "cleaned_raw_zero_masked", "cleaned_raw_nonzero_masked", "cleaned_value_changed",
           "cleaned_value_added"]
    sut = su.set_index(["meter_type", "meter_id"])["meets_pilot_thresholds"]
    ms["meets_pilot_thresholds"] = [bool(sut.get((t, m), False)) for t, m in zip(ms["meter_type"], ms["meter_id"])]
    b = ms.groupby("meter_id").agg(site_id=("site_id", "first"), primaryspaceusage=("primaryspaceusage", "first"),
                                   n_meters=("meter_type", "size"),
                                   meter_types=("meter_type", lambda s: ";".join(sorted(s))),
                                   n_meters_meeting_pilot_thresholds=("meets_pilot_thresholds", "sum"),
                                   **{c: (c, "sum") for c in num}).reset_index().rename(columns={"meter_id": "building_id"})
    nb_meta = md[~md["building_id"].isin(b["building_id"])][["building_id", "site_id", "primaryspaceusage"]]
    b = pd.concat([b, nb_meta.assign(n_meters=0, meter_types="")], ignore_index=True).sort_values("building_id")
    b.to_csv(out / "building_summary.csv", index=False)
    sites = ms.groupby("site_id", dropna=False).agg(n_buildings=("meter_id", "nunique"), n_meters=("meter_type", "size"),
                                                    n_meters_meeting_pilot_thresholds=("meets_pilot_thresholds", "sum"),
                                                    **{c: (c, "sum") for c in num}).reset_index()
    tcount = ms.pivot_table(index="site_id", columns="meter_type", values="meter_id", aggfunc="count",
                            fill_value=0).add_prefix("n_meters__").reset_index()
    sites = sites.merge(tcount, on="site_id", how="left")
    wpath = out / "weather" / "site_weather_summary.csv"
    if wpath.exists():
        w = pd.read_csv(wpath)[["site_id", "n_rows", "n_grid_hours_missing"]].rename(
            columns={"n_rows": "weather_rows", "n_grid_hours_missing": "weather_grid_hours_missing"})
        sites = sites.merge(w, on="site_id", how="left")
    sites.to_csv(out / "site_summary.csv", index=False)
    tsum = ms.groupby("meter_type").agg(n_meters=("meter_id", "size"),
                                        n_meters_meeting_pilot_thresholds=("meets_pilot_thresholds", "sum"),
                                        n_meters_metadata_missing=("metadata_joined", lambda s: int((~s).sum())),
                                        **{c: (c, "sum") for c in num}).reset_index()
    tsum["expected_meters"] = tsum["meter_type"].map(cfg["expected"]["meters"])
    tsum.to_csv(out / "meter_type_summary.csv", index=False)
    # ---- coverage reconciliation
    cov = []
    for t in types:
        s = statuses[t]
        cov.append({"partition": f"raw/{t}", "expected_meters": cfg["expected"]["meters"][t], "meters_found": s["n_meters"],
                    "expected_rows": cfg["expected"]["rows_per_meter_table"], "rows_parsed": s["n_rows"],
                    "time_parse_failures": s["n_time_parse_failures"],
                    "expected_cells": cfg["expected"]["meters"][t] * cfg["expected"]["rows_per_meter_table"],
                    "cells_screened": s["n_cells_screened"], "accounting_identity_ok": s["accounting_identity_ok"],
                    "cleaned_columns_identical": s["cleaned_columns_identical"],
                    "cleaned_timestamps_identical": s["cleaned_timestamps_identical"],
                    "metadata_missing_meters": int((~ms.loc[ms["meter_type"] == t, "metadata_joined"]).sum()),
                    "status": "complete" if (s["n_meters"] == cfg["expected"]["meters"][t] and
                                             s["n_cells_screened"] == s["n_cells"] and s["accounting_identity_ok"])
                    else "check"})
    cov.append({"partition": "weather", "expected_rows": None, "rows_parsed": wstatus["n_rows"],
                "cells_screened": wstatus["n_cells_screened"], "time_parse_failures": wstatus["n_time_parse_failures"],
                "expected_cells": wstatus["n_rows"] * len(wstatus["variables"]),
                "status": "complete" if wstatus["n_cells_screened"] == wstatus["n_rows"] * len(wstatus["variables"])
                else "check"})
    cov = pd.DataFrame(cov)
    cov.to_csv(out / "coverage_reconciliation.csv", index=False)
    # ---- comparison with the 15-meter pilot run (logic invariance)
    pilot = DEFAULTS["output"] / "bdg2" / "raw_electricity_pilot15" / "channel_summary.csv"
    if pilot.exists():
        p = pd.read_csv(pilot)
        f = ms[ms["meter_type"] == "electricity"].set_index("meter_id")
        cols = ["n_original", "n_invalid_total", "n_provisional_hold", "n_statistical_review_candidates",
                "n_eligible_before_min_length", "n_short_interval_excluded", "n_retained_in_segments", "n_segments"]
        rows = []
        for _, r in p.iterrows():
            m = r["channel"]
            rec = {"meter_id": m, "in_fleet": m in f.index}
            for c in cols:
                rec[f"pilot__{c}"] = int(r[c])
                rec[f"fleet__{c}"] = int(f.at[m, c]) if m in f.index else None
            rec["identical"] = all(rec[f"pilot__{c}"] == rec[f"fleet__{c}"] for c in cols)
            rows.append(rec)
        pd.DataFrame(rows).to_csv(out / "pilot_comparison.csv", index=False)
    # ---- review queue (aggregated: one item per question, never per point)
    q = []

    def add(qid, scope, question, evidence, n=None):
        q.append({"item_id": qid, "scope": scope, "question": question, "evidence": evidence, "n_affected": n,
                  "reviewer_decision": "", "reviewer_notes": ""})
    add("bdg2_full_timezone_dst", "fleet", "Timestamps are site-local (metadata 'timezone'); DST convention "
        "unverified. Accept the naive hourly index for all 19 sites?", "metadata.csv timezone column; time_axis_audit")
    neg = ms[ms["n_negative"] > 0]
    for _, r in neg.iterrows():
        add(f"neg::{r['meter_type']}::{r['meter_id']}", f"{r['meter_type']}/{r['meter_id']}",
            "Negative readings held. Is a negative value valid for this meter (export, net metering, sign)?",
            f"{int(r['n_negative'])} negative hourly values", int(r["n_negative"]))
    for t in types:
        sub = ms[ms["meter_type"] == t]
        add(f"constant::{t}", t, f"{t}: exact constant runs >= 12 h are held (solar: review only). Are long "
            "flat/zero runs genuine operation (shutdown, seasonal, no demand) for this meter type?",
            f"{int(sub.get('obs_flagged__long_exact_constant', pd.Series(0)).sum())} observations in constant runs "
            f"across {int((sub.get('obs_flagged__long_exact_constant', pd.Series(0)) > 0).sum())} meters")
    nometa = ms[~ms["metadata_joined"]]
    if len(nometa):
        add("metadata_join", "fleet", "Meters without a metadata row: keep them, or exclude them from planning?",
            ";".join(nometa["meter_id"].head(50)), len(nometa))
    flagmis = ms[ms["metadata_joined"] & ~ms["metadata_meter_flag_yes"]]
    if len(flagmis):
        add("metadata_meter_flag", "fleet", "Meter column present but the metadata meter flag is not 'Yes'. Is the "
            "metadata flag stale?", ";".join(f"{a}/{b}" for a, b in zip(flagmis["meter_type"], flagmis["meter_id"]))[:2000],
            len(flagmis))
    add("cleaned_vs_raw", "fleet", "The publisher-cleaned tables mask raw values (incl. zeros). They are an "
        "annotation, not defect labels. Confirm we never use them as ground truth.",
        f"zero masked {int(ms['cleaned_raw_zero_masked'].sum())}, nonzero masked "
        f"{int(ms['cleaned_raw_nonzero_masked'].sum())}, changed {int(ms['cleaned_value_changed'].sum())}")
    empty = ms[ms["n_observed"] == 0]
    if len(empty):
        add("all_missing_meters", "fleet", "Meter columns that contain no observation at all (every hour empty). "
            "Keep them in the inventory but exclude from any planning?",
            ";".join(f"{a}/{b}" for a, b in zip(empty["meter_type"], empty["meter_id"])), len(empty))
    dpath = out / "derivative_reconciliation.json"
    if dpath.exists():
        kd = json.loads(dpath.read_text()).get("kaggle_csv", {})
        parts = [f"code {c}: best {v['best_match']} {v['candidates'][v['best_match']]['fraction_equal']:.3f} equal"
                 for c, v in kd.get("per_meter_code", {}).items() if v.get("best_match")]
        add("kaggle_derivative_values", "kaggle.csv", "kaggle.csv (GEPIII layout, 2017 only) is not value-identical "
            "to the raw tables. Keep it out of scope as a separate derivative, or investigate the differences "
            "(units/processing are not documented in the repository)?", "; ".join(parts))
    add("weather_negative_codes", "weather", "Negative precipitation depths occur (e.g. -1). Their meaning in the "
        "upstream source is not documented in the BDG2 repository. Treat as missing-code or value?",
        "weather/site_weather_summary.csv *_n_negative")
    pd.DataFrame(q).to_csv(out / "contextual_review_queue.csv", index=False)
    fleet = {"n_meters": int(len(ms)), "n_meter_types": len(types), "n_buildings_with_meters": int(ms["meter_id"].nunique()),
             "n_buildings_metadata": int(md["building_id"].nunique()), "n_sites": int(md["site_id"].nunique()),
             "n_cells_screened": int(ms["n_original"].sum()),
             "n_cells_expected": int(sum(cfg["expected"]["meters"].values()) * cfg["expected"]["rows_per_meter_table"]),
             "totals": {c: int(ms[c].sum()) for c in num},
             "n_flags": int(len(flags)), "flags_by_rule": flags.groupby("rule").size().astype(int).to_dict(),
             "observations_by_rule": flags.groupby("rule")["n_observations"].sum().astype(int).to_dict(),
             "n_segments": int(len(seg)),
             "n_meters_meeting_pilot_thresholds": int(su["meets_pilot_thresholds"].sum()),
             "weather": wstatus, "qualification": "provisional_not_verified: no segment is certified clean",
             "code_sha256": code_sha256(), "code_version": __version__, "software": software_versions(),
             "run_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (out / "fleet_summary.json").write_text(json.dumps(fleet, indent=2, default=str))
    return fleet


def inventory(cfg: dict, base: Path, out: Path) -> pd.DataFrame:
    rows = []
    for f in sorted(base.rglob("*")):
        if f.is_dir():
            continue
        rel = f.relative_to(base).as_posix()
        scope = "screened"
        if rel.startswith("meters/cleaned/"):
            scope = "annotation_compared"
        elif rel in [e["path"] for e in cfg["scope_exclusions"]]:
            scope = "excluded_by_scope_reconciled"
        elif rel.startswith("metadata/"):
            scope = "joined"
        rec = {"file": rel, "bytes": f.stat().st_size, "sha256": sha256_file(f), "scope": scope}
        if f.suffix == ".csv" and f.stat().st_size < 400_000_000:
            hdr = pd.read_csv(f, nrows=0).columns
            with open(f, "rb") as fh:
                n = sum(buf.count(b"\n") for buf in iter(lambda: fh.read(1 << 24), b""))
            rec.update(n_columns=len(hdr), n_data_rows=n - 1)
        rows.append(rec)
    inv = pd.DataFrame(rows)
    inv.to_csv(out / "input_inventory.csv", index=False)
    return inv


def run(data_root: Path, out: Path, cfg_path: Path, contexts: Path, force: bool = False, log=print) -> dict:
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    cfg.setdefault("grid_start", "2016-01-01 00:00:00")
    cfg.setdefault("grid_end", "2017-12-31 23:00:00")
    base = data_root / cfg["base_dir"]
    out.mkdir(parents=True, exist_ok=True)
    ds0 = load_catalog(contexts)["bdg2"]
    md = pd.read_csv(base / cfg["metadata_path"])
    t0 = time.time()
    statuses = {}
    for t in cfg["meter_types"]:
        statuses[t] = screen_type(t, cfg, base, ds0, md, out / "types" / t, force, log)
    wstatus = screen_weather(cfg, base, ds0, out / "weather", force, log)
    log("[bdg2-full] inventory + derivative reconciliation")
    inventory(cfg, base, out)
    deriv_path = out / "derivative_reconciliation.json"
    if force or not deriv_path.exists():
        reconcile_derivatives(cfg, base, md, out, log)
    fleet = aggregate(cfg, base, md, out, statuses, wstatus, log)
    fleet["seconds_total"] = round(time.time() - t0, 1)
    (out / "run_status.json").write_text(json.dumps({"status": "complete", "types": statuses, "weather": wstatus,
                                                     "seconds": fleet["seconds_total"],
                                                     "config_path": str(cfg_path),
                                                     "config_sha256": sha256_file(cfg_path)}, indent=2, default=str))
    log(f"[bdg2-full] complete: {fleet['n_meters']} meters, {fleet['n_cells_screened']} cells in "
        f"{fleet['seconds_total']}s")
    return fleet
