"""Dataset adapters: built-in readers for the nine original datasets, plus a generic reader
(``load_generic``) for datasets added later. Original files are opened read-only and never modified.

Every adapter returns a :class:`Loaded` with
* ``df``: ``__row_id__`` (source order), ``__ts__`` (datetime64 or relative float seconds),
  ``__group__`` (independent recording unit) and one float64 column per screened channel;
* per-channel *type* masks (missing marker, empty cell, non-numeric token, non-finite) so that
  structural problems are attributed precisely instead of being silently coerced to NaN;
* internal-only label columns and publisher annotations kept OUTSIDE the screened channels.

Large inputs are handled memory-consciously: only the needed columns are read (``usecols``),
ZIP members are streamed without extraction, XES is parsed with an event-driven parser.
"""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .context import Dataset, sha256_file, smart_factory_stream_id

LABEL_COLUMNS = {"ATT_FLAG", "faultNumber"}


@dataclass
class Loaded:
    dataset: str
    job: str
    df: pd.DataFrame
    channels: list[str]
    kinds: dict[str, str]
    sensor_of: dict[str, str]
    time_kind: str = "datetime"
    group_channels: dict[str, list[str]] | None = None
    group_reference_role: dict[str, str] = field(default_factory=dict)
    type_masks: dict[str, dict[str, np.ndarray]] = field(default_factory=dict)
    labels: pd.DataFrame | None = None
    annotations: dict[str, pd.DataFrame] = field(default_factory=dict)
    pre_flags: list[dict] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)

    def channels_for(self, group: str) -> list[str]:
        if self.group_channels is None:
            return self.channels
        return self.group_channels.get(group, [])


# ----------------------------------------------------------------------------- helpers
def _resolve(root: Path, rel: str) -> Path:
    p = (root / rel)
    if not p.exists():
        raise FileNotFoundError(f"Input not found: {p}")
    return p


def _file_meta(path: Path, member: str | None = None) -> dict:
    return {"path": str(path), "sha256": sha256_file(path), "bytes": path.stat().st_size, "member": member}


def _open_member(path: Path, member: str):
    zf = zipfile.ZipFile(path)
    if member not in zf.namelist():
        zf.close()
        raise ValueError(f"{path.name} does not contain member {member!r}")
    return zf, zf.open(member)


def parse_numeric(raw: pd.Series, markers: tuple = (), decimal_comma: bool = False,
                  numeric_markers: tuple = ()) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Strictly parse a column of raw text into float64.

    Returns values and masks: ``empty`` (blank cell), ``marker`` (documented missing-value
    encoding, e.g. '?' or -200), ``bad_type`` (non-empty token that is not a number and not a
    documented marker), ``nonfinite`` (inf/-inf literal).
    """
    s = raw.astype("string").str.strip()
    empty = np.array((s.isna() | (s == "")).to_numpy(dtype=bool), dtype=bool, copy=True)
    if decimal_comma:
        s = s.str.replace(",", ".", regex=False)
    marker = np.array(s.isin([str(m) for m in markers]).fillna(False).to_numpy(dtype=bool), dtype=bool, copy=True)
    vals = pd.to_numeric(s.where(~(empty | marker)), errors="coerce").to_numpy(dtype="float64", na_value=np.nan).copy()
    for m in numeric_markers:
        hit = vals == float(m)
        marker |= hit
        vals[hit] = np.nan
    nonfinite = np.isinf(vals)
    vals[nonfinite] = np.nan
    bad = ~empty & ~marker & ~nonfinite & np.isnan(vals)
    return vals, {"empty": empty, "marker": marker, "bad_type": bad, "nonfinite": nonfinite}


def _numeric_frame(raw: pd.DataFrame, channels: list[str], **kw):
    out, masks = {}, {}
    for c in channels:
        out[c], masks[c] = parse_numeric(raw[c], **kw)
    return out, masks


def _finish(ds: Dataset, job: str, ts, values: dict, masks: dict, groups=None, meta=None,
            time_kind="datetime", labels=None, kinds=None) -> Loaded:
    n = len(ts)
    df = pd.DataFrame({"__row_id__": np.arange(n, dtype=np.int64), "__ts__": ts,
                       "__group__": groups if groups is not None else np.full(n, "all", dtype=object)})
    for c, v in values.items():
        df[c] = v
    channels = list(values)
    kinds = kinds or {c: ds.sensors[c].kind for c in channels}
    meta = meta or {}
    meta.setdefault("rows", n)
    meta["time_parse_failures"] = int(pd.isna(df["__ts__"]).sum())
    meta["channels_screened"] = len(channels)
    meta["channels_expected"] = len(ds.sensors)
    meta["unmatched_expected_channels"] = sorted(set(ds.sensors) - {c for c in channels})
    return Loaded(ds.key, job, df, channels, kinds, {c: c for c in channels}, time_kind,
                  type_masks=masks, labels=labels, metadata=meta)


def _expected(ds: Dataset, columns) -> list[str]:
    cols = [c for c in ds.sensors if c in set(columns)]
    if not cols:
        raise ValueError(f"No expected {ds.key} channels in file; got {list(columns)[:10]}")
    return cols


# ----------------------------------------------------------------------------- adapters
def load_household(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    member = spec.get("member", "household_power_consumption.txt")
    zf, fp = _open_member(path, member)
    with zf, fp:
        raw = pd.read_csv(fp, sep=";", dtype=str, keep_default_na=False, na_values=[])
    raw.columns = [c.strip() for c in raw.columns]
    ts = pd.to_datetime(raw["Date"].str.strip() + " " + raw["Time"].str.strip(), format="%d/%m/%Y %H:%M:%S",
                        errors="coerce")
    chans = _expected(ds, raw.columns)
    vals, masks = _numeric_frame(raw, chans, markers=("?",))
    meta = {"files": [_file_meta(path, member)], "missing_encodings": {
        c: {"question_mark": int(masks[c]["marker"].sum()), "empty": int(masks[c]["empty"].sum())} for c in chans}}
    return _finish(ds, job, ts.to_numpy(), vals, masks, meta=meta)


def load_air_quality(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    member = spec.get("member", "AirQualityUCI.csv")
    zf, fp = _open_member(path, member)
    with zf, fp:
        raw = pd.read_csv(fp, sep=";", dtype=str, keep_default_na=False, na_values=[], encoding="latin-1")
    raw.columns = [c.strip() for c in raw.columns]
    unnamed = [c for c in raw.columns if c.startswith("Unnamed")]
    trailing_cols_empty = all((raw[c].str.strip() == "").all() for c in unnamed)
    raw = raw.drop(columns=unnamed)
    blank_row = raw.apply(lambda col: col.str.strip() == "").all(axis=1).to_numpy()
    meta_blank = {"blank_records_dropped": int(blank_row.sum()),
                  "blank_record_source_rows": [int(i) for i in np.flatnonzero(blank_row)[:5]],
                  "blank_records_all_after_last_data_row": bool(blank_row.sum() == 0 or
                      np.flatnonzero(blank_row).min() > np.flatnonzero(~blank_row).max()),
                  "trailing_empty_columns_dropped": unnamed, "trailing_columns_all_empty": trailing_cols_empty}
    raw = raw.loc[~blank_row].reset_index(drop=True)
    ts = pd.to_datetime(raw["Date"].str.strip() + " " + raw["Time"].str.strip(), format="%d/%m/%Y %H.%M.%S",
                        errors="coerce")
    chans = _expected(ds, raw.columns)
    vals, masks = _numeric_frame(raw, chans, decimal_comma=True, numeric_markers=(-200,))
    meta = {"files": [_file_meta(path, member)], **meta_blank,
            "missing_marker_-200_counts": {c: int(masks[c]["marker"].sum()) for c in chans}}
    return _finish(ds, job, ts.to_numpy(), vals, masks, meta=meta)


def load_batadal(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    if path.suffix.lower() == ".zip":
        member = spec.get("member", "BATADAL_test_dataset.csv")
        zf, fp = _open_member(path, member)
        with zf, fp:
            raw = pd.read_csv(fp, dtype=str, keep_default_na=False, na_values=[])
    else:
        member = None
        raw = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])
    raw.columns = [c.strip() for c in raw.columns]
    ts = pd.to_datetime(raw["DATETIME"].str.strip(), format="%d/%m/%y %H", errors="coerce")
    labels = None
    label_summary = {}
    if "ATT_FLAG" in raw.columns:
        att = pd.to_numeric(raw["ATT_FLAG"].str.strip(), errors="coerce")
        labels = pd.DataFrame({"__row_id__": np.arange(len(raw)), "timestamp": ts, "ATT_FLAG": att})
        label_summary = {str(k): int(v) for k, v in att.value_counts(dropna=False).items()}
    chans = _expected(ds, raw.columns)
    vals, masks = _numeric_frame(raw, chans)
    meta = {"files": [_file_meta(path, member)], "label_columns_isolated": ["ATT_FLAG"] if labels is not None else [],
            "ATT_FLAG_value_counts_internal_only": label_summary}
    return _finish(ds, job, ts.to_numpy(), vals, masks, meta=meta, labels=labels)


def load_etth1(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[])
    ts = pd.to_datetime(raw["date"].str.strip(), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    chans = _expected(ds, raw.columns)
    vals, masks = _numeric_frame(raw, chans)
    return _finish(ds, job, ts.to_numpy(), vals, masks, meta={"files": [_file_meta(path)]})


def load_penmanshiel(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    checks = {}
    manifest = path.parent / "checksums.sha256"
    if manifest.exists():
        for line in manifest.read_text().splitlines():
            if line.strip():
                digest, name = line.split()[0], line.split()[-1]
                f = path.parent / name
                checks[name] = {"expected": digest, "observed": sha256_file(f) if f.exists() else None}
                checks[name]["match"] = checks[name]["observed"] == digest
    if path.suffix.lower() == ".parquet":
        raw = pd.read_parquet(path)
        chans = _expected(ds, raw.columns)
        vals, masks = {}, {}
        for c in chans:
            if not pd.api.types.is_numeric_dtype(raw[c]):
                vals[c], masks[c] = parse_numeric(raw[c])
            else:
                v = raw[c].to_numpy(dtype="float64", na_value=np.nan)
                nonfinite = np.isinf(v)
                v = v.copy()
                v[nonfinite] = np.nan
                z = np.zeros(len(v), bool)
                vals[c], masks[c] = v, {"empty": np.isnan(v) & ~nonfinite, "marker": z, "bad_type": z,
                                        "nonfinite": nonfinite}
        tcol = raw["datetime"]
        ts = pd.to_datetime(tcol, errors="coerce") if not pd.api.types.is_datetime64_any_dtype(tcol) else tcol
    else:
        raw = pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[], encoding="utf-8")
        chans = _expected(ds, raw.columns)
        vals, masks = _numeric_frame(raw, chans)
        ts = pd.to_datetime(raw["datetime"].str.strip(), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    ts = pd.Series(ts)
    if getattr(ts.dt, "tz", None) is not None:
        ts = ts.dt.tz_localize(None)
    meta = {"files": [_file_meta(path)], "publisher_checksum_manifest": checks}
    return _finish(ds, job, ts.to_numpy(), vals, masks, meta=meta)


def load_bdg2(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    meters = list(ds.sensors)
    raw = pd.read_csv(path, usecols=["timestamp", *meters], dtype=str, keep_default_na=False, na_values=[])
    ts = pd.to_datetime(raw["timestamp"].str.strip(), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    vals, masks = _numeric_frame(raw, meters)
    meta = {"files": [_file_meta(path)]}
    loaded = _finish(ds, job, ts.to_numpy(), vals, masks, meta=meta)
    # Publisher-cleaned comparison: a separate annotation artifact, NOT defect ground truth.
    if spec.get("cleaned_path"):
        cpath = _resolve(root, spec["cleaned_path"])
        cl = pd.read_csv(cpath, usecols=["timestamp", *meters])
        cts = pd.to_datetime(cl["timestamp"], format="%Y-%m-%d %H:%M:%S")
        if not np.array_equal(cts.to_numpy(), ts.to_numpy()):
            raise ValueError("BDG2 raw and cleaned timestamp axes differ")
        rows = []
        for m in meters:
            r, c = vals[m], cl[m].to_numpy(dtype=float)
            masked = np.isnan(c) & ~np.isnan(r)
            for reason, sel in (("raw_zero_masked", masked & (r == 0)), ("raw_nonzero_masked", masked & (r != 0))):
                for i in np.flatnonzero(sel):
                    rows.append({"meter_id": m, "timestamp": ts.iloc[i], "raw_value": r[i],
                                 "cleaned_value": np.nan, "publisher_action": reason})
            diff = ~np.isnan(c) & ~np.isnan(r) & ~np.isclose(c, r, rtol=0, atol=1e-9)
            for i in np.flatnonzero(diff):
                rows.append({"meter_id": m, "timestamp": ts.iloc[i], "raw_value": r[i], "cleaned_value": c[i],
                             "publisher_action": "value_changed"})
        loaded.annotations["publisher_cleaned_vs_raw"] = pd.DataFrame(
            rows, columns=["meter_id", "timestamp", "raw_value", "cleaned_value", "publisher_action"])
        loaded.metadata["files"].append(_file_meta(cpath))
    if spec.get("metadata_path"):
        mpath = _resolve(root, spec["metadata_path"])
        md = pd.read_csv(mpath)
        sel = md[md["building_id"].isin(meters)]
        loaded.extra["building_metadata"] = sel
        loaded.metadata["files"].append(_file_meta(mpath))
        loaded.metadata["metadata_join_missing"] = sorted(set(meters) - set(sel["building_id"]))
    if spec.get("weather_path"):
        wpath = _resolve(root, spec["weather_path"])
        sites = sorted({ds.sensors[m].group for m in meters})
        w = pd.read_csv(wpath, usecols=["timestamp", "site_id", "airTemperature"])
        w = w[w["site_id"].isin(sites)].copy()
        w["timestamp"] = pd.to_datetime(w["timestamp"])
        loaded.extra["weather"] = w
        loaded.metadata["files"].append(_file_meta(wpath))
    return loaded


_RDATA_CACHE: dict = {}
_SHA_CACHE: dict = {}


def _read_rdata_from_zip(path: Path, member: str) -> pd.DataFrame:
    """Decode one RData member. The last decoded frame is cached in-process (keyed by path, member, size,
    mtime) so per-fault jobs of the same 0.5-0.8 GB partition decode it once. MD5/SHA-256 of the member bytes
    are recorded for verification against the publisher manifest."""
    import hashlib
    import rdata
    st = path.stat()
    key = (str(path), member, st.st_size, st.st_mtime_ns)
    if key in _RDATA_CACHE:
        return _RDATA_CACHE[key]
    _RDATA_CACHE.clear()
    with zipfile.ZipFile(path) as zf:
        raw = zf.read(member)
    digests = {"member_md5": hashlib.md5(raw).hexdigest(), "member_sha256": hashlib.sha256(raw).hexdigest(),
               "member_bytes": len(raw)}
    conv = rdata.conversion.convert(rdata.parser.parse_data(raw))
    del raw
    frames = [(k, v) for k, v in conv.items() if isinstance(v, pd.DataFrame)]
    if len(frames) != 1:
        raise ValueError(f"RData must contain exactly one data frame; found {[k for k, _ in frames]}")
    frame = frames[0][1].reset_index(drop=True)
    frame.attrs["digests"] = digests
    frame.attrs["r_object_name"] = frames[0][0]
    _RDATA_CACHE[key] = frame
    return frame


def _file_meta_cached(path: Path, member: str | None = None) -> dict:
    st = path.stat()
    k = (str(path), st.st_size, st.st_mtime_ns)
    if k not in _SHA_CACHE:
        _SHA_CACHE[k] = sha256_file(path)
    return {"path": str(path), "sha256": _SHA_CACHE[k], "bytes": st.st_size, "member": member}


def load_tep(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    member = spec["member"]
    if path.suffix.lower() == ".zip":
        frame = _read_rdata_from_zip(path, member)
    else:
        import rdata
        conv = rdata.conversion.convert(rdata.parser.parse_file(path))
        frame = next(v for v in conv.values() if isinstance(v, pd.DataFrame)).reset_index(drop=True)
    for col in ("simulationRun", "sample", "faultNumber"):
        if col not in frame:
            raise ValueError(f"TEP frame lacks {col}")
    digests = dict(frame.attrs.get("digests", {}))
    n_partition_rows = len(frame)
    expected_fault = int(spec.get("expected_fault", 0))
    if "fault_filter" in spec:  # per-fault job over a multi-fault partition
        fcol = pd.to_numeric(frame["faultNumber"], errors="coerce")
        frame = frame[fcol == int(spec["fault_filter"])].reset_index(drop=True)
    run = pd.to_numeric(frame["simulationRun"], errors="coerce")
    sample = pd.to_numeric(frame["sample"], errors="coerce")
    fault = pd.to_numeric(frame["faultNumber"], errors="coerce")
    chans = _expected(ds, frame.columns)
    vals, masks = {}, {}
    for c in chans:
        v = frame[c].to_numpy(dtype="float64", na_value=np.nan).copy()
        nonfinite = np.isinf(v)
        v[nonfinite] = np.nan
        z = np.zeros(len(v), bool)
        vals[c], masks[c] = v, {"empty": np.isnan(v) & ~nonfinite, "marker": z, "bad_type": z, "nonfinite": nonfinite}
    groups = np.array([f"run{int(r):04d}" if np.isfinite(r) else "run<NA>" for r in run], dtype=object)
    ts = ((sample - 1) * float(ds.cadence_seconds)).to_numpy(dtype=float)
    # Run integrity (structural): sample sequence 1..N per run, expected length, fault code.
    integ = []
    expected_len = spec.get("expected_samples_per_run")
    for r, part in frame.assign(_s=sample).groupby(run, sort=True):
        s = part["_s"].to_numpy()
        n = len(s)
        integ.append({"group_id": f"run{int(r):04d}", "n_samples": n,
                      "samples_are_1_to_n": bool(np.array_equal(np.sort(s), np.arange(1, n + 1))),
                      "length_matches_expected": (expected_len is None or n == expected_len)})
    integ = pd.DataFrame(integ)
    labels = pd.DataFrame({"__row_id__": np.arange(len(frame)), "simulationRun": run, "sample": sample,
                           "faultNumber": fault})
    fm = _file_meta_cached(path, member)
    fm.update(digests)
    if spec.get("expected_md5"):
        fm["md5_matches_publisher"] = digests.get("member_md5") == spec["expected_md5"]
        if not fm["md5_matches_publisher"]:
            raise ValueError(f"{member}: MD5 {digests.get('member_md5')} != publisher {spec['expected_md5']}")
    meta = {"files": [fm], "runs": int(run.nunique()), "partition_rows_total": n_partition_rows,
            "rows_in_job": int(len(frame)), "expected_fault": expected_fault,
            "faultNumber_value_counts_internal_only": {str(k): int(v) for k, v in fault.value_counts().items()},
            "runs_with_bad_sample_sequence": int((~integ["samples_are_1_to_n"]).sum()),
            "runs_with_unexpected_length": int((~integ["length_matches_expected"]).sum()),
            "expected_samples_per_run": expected_len}
    loaded = _finish(ds, job, ts, vals, masks, groups=groups, meta=meta, time_kind="relative_seconds",
                     labels=labels)
    loaded.extra["run_integrity"] = integ
    if (fault != expected_fault).any():
        loaded.pre_flags.append({"group_id": "*", "channel": "faultNumber", "rule": "unexpected_fault_code",
                                 "category": "structural_issue", "evidence_level": "deterministic_observation",
                                 "reference_action": "exclude", "n_observations": int((fault != expected_fault).sum()),
                                 "details": f"faultNumber differs from the job's expected code {expected_fault}"})
    rr = pd.to_numeric(run, errors="coerce")
    if spec.get("expected_runs") and int(rr.nunique()) != int(spec["expected_runs"]):
        loaded.pre_flags.append({"group_id": "*", "channel": "simulationRun", "rule": "unexpected_run_count",
                                 "category": "structural_issue", "evidence_level": "deterministic_observation",
                                 "reference_action": "none", "n_observations": int(rr.nunique()),
                                 "details": f"{int(rr.nunique())} runs, publisher documents {spec['expected_runs']}"})
    return loaded


def load_metropt(ds, job, spec, root) -> Loaded:
    path = _resolve(root, spec["path"])
    member = spec.get("member", "MetroPT3(AirCompressor).csv")
    zf, fp = _open_member(path, member)
    with zf, fp:
        raw = pd.read_csv(fp, dtype=str, keep_default_na=False, na_values=[])
    raw.columns = [c.strip() for c in raw.columns]
    idx_col = [c for c in raw.columns if c == "" or c.startswith("Unnamed")]
    index_note = {}
    if idx_col:
        iv = pd.to_numeric(raw[idx_col[0]], errors="coerce").to_numpy()
        steps = np.diff(iv)
        index_note = {"source_index_column": idx_col[0], "index_step_values": {str(int(k)): int(v) for k, v in
                      pd.Series(steps).value_counts().head(5).items()}}
    ts = pd.to_datetime(raw["timestamp"].str.strip(), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    chans = _expected(ds, raw.columns)
    vals, masks = _numeric_frame(raw, chans)
    meta = {"files": [_file_meta(path, member)], **index_note}
    return _finish(ds, job, ts.to_numpy(), vals, masks, meta=meta)


def _parse_vector(v: str):
    m = re.fullmatch(r"\s*\[\s*([^,\]]+)\s*,\s*([^,\]]+)\s*,\s*([^,\]]+)\s*\]\s*", v or "")
    if not m:
        return None
    try:
        return tuple(float(x) for x in m.groups())
    except ValueError:
        return None


def load_smart_factory(ds, job, spec, root) -> Loaded:
    """Parse the five reviewed XES pairs (both publisher versions) into per-stream groups."""
    from .xes import iter_points
    path = _resolve(root, spec["path"])
    ctx_path = _resolve(root, spec["full_context"]) if spec.get("full_context") else \
        Path(spec["_contexts_root"]) / ds.context_source_path
    pairs = yaml.safe_load(ctx_path.read_text(encoding="utf-8"))["pair_contexts"]
    zf = zipfile.ZipFile(path)
    names = {Path(n).name: n for n in zf.namelist() if n.endswith(".xes")}
    records = []
    file_meta = [_file_meta(path)]
    for pc in pairs:
        for version, fname in (("cleaned", pc["cleaned_file"]), ("issues", pc["issues_file"])):
            raw = zf.read(names[fname])
            enc = set()
            for i, p in enumerate(iter_points(raw)):
                enc.add(p["encoding"])
                p.update(pair=int(pc["pair"]), version=version, file=fname, point_order=i)
                records.append(p)
            file_meta.append({"member": names[fname], "sha256": __import__("hashlib").sha256(raw).hexdigest(),
                              "version": version, "pair": int(pc["pair"]), "encodings": sorted(map(str, enc))})
    zf.close()
    pts = pd.DataFrame.from_records(records)
    pts["ts"] = pd.to_datetime(pts["timestamp"], format="ISO8601", errors="coerce")
    pts["stream_id"] = [smart_factory_stream_id(p, s, o) for p, s, o in
                        zip(pts["pair"], pts["system"], pts["observation"])]
    known = set(ds.sensors)
    unknown = sorted(set(pts["stream_id"]) - known)
    all_pts = pts

    # ---- original-vs-cleaned relationship (publisher annotation artifact; never LLM input).
    # Computed on ALL parsed points, including points of streams that the context does not catalogue.
    key = ["pair", "event_index", "system", "observation", "timestamp", "value"]
    c = all_pts[all_pts.version == "cleaned"][key + ["point_order"]]
    s = all_pts[all_pts.version == "issues"][key]
    m = c.merge(s.assign(_in_issues=True), on=key, how="outer", indicator=True)
    cmp_rows = []
    for pair, part in m.groupby("pair"):
        cleaned_only = part[part["_merge"] == "left_only"]
        first_ev = pts[(pts.pair == pair) & (pts.version == "issues")]["ts"].min()
        cmp_rows.append({"pair": int(pair),
                         "cleaned_points": int((part["_merge"] != "right_only").sum()),
                         "issues_points": int((part["_merge"] != "left_only").sum()),
                         "matched_points": int((part["_merge"] == "both").sum()),
                         "cleaned_only_points": len(cleaned_only),
                         "issues_only_points": int((part["_merge"] == "right_only").sum()),
                         "cleaned_only_all_before_first_issues_timestamp": bool(
                             (pd.to_datetime(cleaned_only["timestamp"], format="ISO8601") < first_ev).all()),
                         "cleaned_only_max_event_index": int(cleaned_only["event_index"].max()) if len(cleaned_only) else None})
    comparison = pd.DataFrame(cmp_rows)

    # ---- points whose stream is not catalogued (e.g. stream:point without an observation attribute):
    # reported as a structural finding, not silently dropped; they cannot be typed, so they are not screened.
    uncatalogued_flags = []
    for (version, sid), part in all_pts[~all_pts["stream_id"].isin(known)].groupby(["version", "stream_id"]):
        obs_missing = part["observation"].isna().all()
        uncatalogued_flags.append({
            "group_id": f"{version}::{sid}", "channel": sid, "rule": "uncatalogued_stream_points",
            "category": "structural_issue", "evidence_level": "deterministic_observation",
            "reference_action": "exclude",
            "start_time": str(part["ts"].min()), "end_time": str(part["ts"].max()),
            "n_observations": int(len(part)),
            "details": ("stream:point elements " + ("without a stream:observation attribute" if obs_missing
                        else "of a stream absent from the audited context") +
                        f" (system={part['system'].iloc[0]}, file={part['file'].iloc[0]}); not screened.")})
    pts = all_pts[all_pts["stream_id"].isin(known)].copy()

    # ---- build per-stream groups
    frames, group_channels, kinds, sensor_of, roles, masks_all = [], {}, {}, {}, {}, {}
    text_rows, text_flags = [], []
    for (version, sid), part in pts.groupby(["version", "stream_id"], sort=True):
        part = part.sort_values("point_order", kind="stable")
        kind = ds.sensors[sid].kind
        gid = f"{version}::{sid}"
        roles[gid] = "reference_candidate" if version == "cleaned" else "not_reference_split"
        vals = part["value"].astype("string")
        empty = (vals.isna() | (vals.str.strip() == "")).to_numpy(dtype=bool)
        if kind == "text":
            nat = (vals.str.strip() == "NaT").fillna(False).to_numpy(dtype=bool)
            text_rows.append({"group_id": gid, "version": version, "pair": int(part["pair"].iloc[0]),
                              "stream_id": sid, "n_points": len(part), "n_empty": int(empty.sum()),
                              "n_NaT_token": int(nat.sum()), "n_distinct_states": int(vals.nunique()),
                              "states_sample": "; ".join(map(str, vals.dropna().unique()[:6]))})
            for label, sel in (("empty_text_observation", empty), ("NaT_identifier_token", nat)):
                if sel.any():
                    t = part["ts"].to_numpy()[sel]
                    text_flags.append({
                        "group_id": gid, "channel": sid, "rule": label,
                        "category": "uncertain_requires_review", "evidence_level": "deterministic_observation",
                        "reference_action": "none_context_stream",
                        "start_time": str(pd.Timestamp(t.min())), "end_time": str(pd.Timestamp(t.max())),
                        "n_observations": int(sel.sum()),
                        "details": "Context-only text stream; absence may be legitimate (e.g. no NFC tag present)."})
            continue
        base = {"__ts__": part["ts"].to_numpy(), "__group__": gid,
                "__src_order__": part["point_order"].to_numpy(),
                "__event_index__": part["event_index"].to_numpy()}
        if kind == "vector3":
            parsed = [_parse_vector(v) if isinstance(v, str) else None for v in part["value"]]
            cols = {}
            bad = np.array([p is None for p in parsed]) & ~empty
            for ax_i, ax in enumerate("xyz"):
                cname = f"{sid}#{ax}"
                arr = np.array([p[ax_i] if p is not None else np.nan for p in parsed], dtype=float)
                cols[cname] = arr
                kinds[cname], sensor_of[cname] = "continuous", sid
                masks_all[(gid, cname)] = {"empty": empty, "marker": np.zeros(len(arr), bool), "bad_type": bad,
                                           "nonfinite": np.zeros(len(arr), bool)}
            frames.append(pd.DataFrame({**base, **cols}))
            group_channels[gid] = list(cols)
        else:
            arr, mk = parse_numeric(part["value"])
            frames.append(pd.DataFrame({**base, sid: arr}))
            kinds[sid], sensor_of[sid] = kind, sid
            masks_all[(gid, sid)] = mk
            group_channels[gid] = [sid]
    df = pd.concat(frames, ignore_index=True, sort=False)
    df.insert(0, "__row_id__", np.arange(len(df), dtype=np.int64))
    channels = sorted({c for g in group_channels.values() for c in g})
    # type masks must be aligned to df rows: expand per-group masks into full-length arrays
    type_masks = {}
    for c in channels:
        type_masks[c] = {k: np.zeros(len(df), bool) for k in ("empty", "marker", "bad_type", "nonfinite")}
    offset = 0
    for fr in frames:
        gid = fr["__group__"].iloc[0]
        n = len(fr)
        for c in group_channels[gid]:
            for k, v in masks_all[(gid, c)].items():
                type_masks[c][k][offset:offset + n] = v
        offset += n
    meta = {"files": file_meta, "points_parsed": int(len(records)), "points_in_context_streams": int(len(pts)),
            "points_in_uncatalogued_streams": int(len(all_pts) - len(pts)),
            "streams_not_in_context": unknown, "text_stream_summary_rows": len(text_rows),
            "scope": "five reviewed subprocess pairs only (pairs.zip); full 1+ GB release NOT screened"}
    loaded = Loaded(ds.key, job, df, channels, kinds, sensor_of, "datetime", group_channels, roles,
                    type_masks, None, {"original_vs_cleaned_comparison": comparison,
                                       "text_stream_summary": pd.DataFrame(text_rows)},
                    text_flags + uncatalogued_flags, meta)
    loaded.metadata["rows"] = len(df)
    loaded.metadata["time_parse_failures"] = int(df["__ts__"].isna().sum())
    loaded.metadata["channels_screened"] = len(channels)
    loaded.metadata["channels_expected"] = len(ds.sensors)
    loaded.metadata["unmatched_expected_channels"] = sorted(set(ds.sensors) - set(sensor_of.values())
                                                            - {s for s in ds.sensors if ds.sensors[s].kind == "text"})
    return loaded


def _read_table(path: Path, spec: dict) -> pd.DataFrame:
    """Read a plain table (CSV/TXT/TSV, Excel or Parquet, optionally a member of a ZIP) as text."""
    member = spec.get("member")
    fmt = (spec.get("format") or Path(member or path.name).suffix.lstrip(".")).lower()
    if fmt in ("parquet", "pq"):
        if member:
            zf, fp = _open_member(path, member)
            with zf, fp:
                raw = pd.read_parquet(io.BytesIO(fp.read()))
        else:
            raw = pd.read_parquet(path)
        return raw.astype("string")
    if fmt in ("xlsx", "xls", "excel"):
        if member:
            zf, fp = _open_member(path, member)
            with zf, fp:
                return pd.read_excel(io.BytesIO(fp.read()), sheet_name=spec.get("sheet", 0), dtype=str)
        return pd.read_excel(path, sheet_name=spec.get("sheet", 0), dtype=str)
    sep = spec.get("sep") or ("\t" if fmt == "tsv" else ",")
    kw = dict(sep=sep, dtype=str, keep_default_na=False, na_values=[], encoding=spec.get("encoding", "utf-8"),
              skiprows=spec.get("skiprows"), engine="python" if len(sep) > 1 else "c")
    if member:
        zf, fp = _open_member(path, member)
        with zf, fp:
            return pd.read_csv(fp, **kw)
    return pd.read_csv(path, **kw)


def load_generic(ds, job, spec, root) -> Loaded:
    """Generic reader for datasets added later: one table, one time column, one column per channel.

    Everything comes from the config (input spec) or the dataset context, so no Python is needed:
    ``path`` (+ ``member`` inside a ZIP), ``format`` (csv/tsv/txt/xlsx/parquet, default from the
    extension), ``sep``, ``decimal`` ("," for decimal commas), ``encoding``, ``skiprows``, ``sheet``,
    ``time_column`` (one name, or a list of columns joined with a space, e.g. [Date, Time]),
    ``time_format`` (strptime format, or ``relative_seconds`` for a numeric clock),
    ``missing_markers`` (text codes meaning missing, e.g. ['?', 'NA']), ``missing_numeric`` (numbers
    meaning missing, e.g. [-200]), ``group_column`` (independent units, e.g. a machine id).
    Defaults for the time column and format come from the context's ``time:`` section.
    """
    path = _resolve(root, spec["path"])
    raw = _read_table(path, spec)
    raw.columns = [str(c).strip() for c in raw.columns]
    tcol = spec.get("time_column") or ds.time_column
    if not tcol:
        raise ValueError(f"{ds.key}: no time column; set time_column in the config or time.column in the context")
    tcols = [tcol] if isinstance(tcol, str) else list(tcol)
    miss = [c for c in tcols if c not in raw.columns]
    if miss:
        raise ValueError(f"{ds.key}: time column(s) {miss} not in the file; columns are {list(raw.columns)[:20]}")
    ttext = raw[tcols[0]].astype("string").str.strip()
    for c in tcols[1:]:
        ttext = ttext + " " + raw[c].astype("string").str.strip()
    tfmt = spec.get("time_format") or ds.time_format
    time_kind = "datetime"
    if tfmt == "relative_seconds":
        ts = pd.to_numeric(ttext, errors="coerce").to_numpy(dtype="float64")
        time_kind = "relative_seconds"
    elif tfmt:
        ts = pd.to_datetime(ttext, format=tfmt, errors="coerce").to_numpy()
    else:
        raise ValueError(f"{ds.key}: no time format; set time_format in the config (e.g. '%Y-%m-%d %H:%M:%S')")
    chans = _expected(ds, raw.columns)
    vals, masks = _numeric_frame(raw, chans, markers=tuple(str(m) for m in spec.get("missing_markers", [])),
                                 decimal_comma=str(spec.get("decimal", ".")) == ",",
                                 numeric_markers=tuple(spec.get("missing_numeric", [])))
    groups = None
    gcol = spec.get("group_column")
    if gcol:
        if gcol not in raw.columns:
            raise ValueError(f"{ds.key}: group_column {gcol!r} not in the file")
        groups = raw[gcol].astype("string").fillna("").to_numpy(dtype=object)
    meta = {"files": [_file_meta(path, spec.get("member"))], "reader": "generic",
            "time_columns": tcols, "time_format": tfmt}
    return _finish(ds, job, ts, vals, masks, groups=groups, meta=meta, time_kind=time_kind)


ADAPTERS = {
    "household_electric_power": load_household, "air_quality": load_air_quality, "batadal": load_batadal,
    "etth1": load_etth1, "penmanshiel_wt08": load_penmanshiel, "bdg2": load_bdg2,
    "tennessee_eastman_process": load_tep, "metropt3": load_metropt, "smart_factory_iot": load_smart_factory,
}


ADAPTERS["generic"] = load_generic


def read_job(ds: Dataset, job: str, spec: dict, data_root: str | Path) -> Loaded:
    """Use the reader named in the job spec ('reader: generic'), else the dataset's built-in
    reader; a dataset without a built-in reader uses the generic one."""
    reader = spec.get("reader") or (ds.key if ds.key in ADAPTERS else "generic")
    if reader not in ADAPTERS:
        raise ValueError(f"{ds.key}: unknown reader {reader!r}; available: {sorted(ADAPTERS)}")
    loaded = ADAPTERS[reader](ds, job, spec, Path(data_root))
    loaded.metadata["job_role"] = spec.get("role", "reference_candidate")
    if not loaded.group_reference_role:
        loaded.group_reference_role = {g: spec.get("role", "reference_candidate")
                                       for g in pd.unique(loaded.df["__group__"])}
    return loaded
