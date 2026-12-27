"""Reproducible, restartable execution of the screening across datasets.

For each dataset config (``configs/screening/<dataset>.yaml``) and each declared input job:
1. fingerprint inputs (size + mtime for the resume check; full SHA-256 recorded in the manifest);
2. skip the job when a completed manifest with identical config hash, code version and input
   fingerprints exists (``--force`` overrides);
3. load via the dataset adapter, fit or reuse the FROZEN calibration profile (fitted only on the
   declared partition), screen, and write all artifacts atomically (temp dir, then rename).
"""
from __future__ import annotations

import functools
import hashlib
import os
import json
import platform
import shutil
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import __version__
from .context import load_catalog, sha256_file
from .ingest import read_job
from .review import build_review_queue
from .screen import Screener, fit_profile

REPO = Path(__file__).resolve().parents[2]
# Data folder: <repo>/data/original_datasets next to this dataset_checking folder.
# Set the environment variable FYP_DATA_ROOT to use another folder.
DATA_ROOT = Path(os.environ.get("FYP_DATA_ROOT") or (REPO.parent / "data" / "original_datasets"))
DEFAULTS = {"contexts": REPO / "configs" / "contexts", "configs": REPO / "configs" / "screening",
            "events": REPO / "configs" / "events" / "event_registry.csv", "data_root": DATA_ROOT,
            "output": REPO / "results" / "screening"}


def load_config(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    return yaml.safe_load(raw), hashlib.sha256(raw).hexdigest()


def load_events(path: Path, dataset: str, job: str) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    ev = pd.read_csv(path, dtype=str, keep_default_na=False)
    ev = ev[(ev["dataset"] == dataset) & ev["job"].isin([job, "*"])]
    return ev.reset_index(drop=True)


def code_sha256() -> str:
    """SHA-256 over the package's own source files (so any code edit invalidates resume)."""
    h = hashlib.sha256()
    for f in sorted(Path(__file__).resolve().parent.glob("*.py")):
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def event_row_mask(loaded, events: pd.DataFrame) -> np.ndarray:
    """Rows (by __row_id__) inside any documented event interval of the registry (all groups/channels)."""
    out = np.zeros(len(loaded.df), bool)
    if events is None or events.empty:
        return out
    ts = loaded.df["__ts__"]
    rid = loaded.df["__row_id__"].to_numpy()
    grp = loaded.df["__group__"].astype(str).to_numpy()
    for _, e in events.iterrows():
        if loaded.time_kind == "relative_seconds":
            t = pd.to_numeric(ts).to_numpy()
            m = (t >= float(e["start"])) & (t <= float(e["end"]))
        else:
            t = pd.to_datetime(ts)
            m = ((t >= pd.Timestamp(e["start"])) & (t <= pd.Timestamp(e["end_inclusive"]))).to_numpy()
        g = str(e.get("group_id", "*"))
        if g not in ("*", ""):
            m &= grp == g
        out[rid[m]] = True
    return out


def _fingerprint(paths: list[Path]) -> list[dict]:
    return [{"path": str(p), "bytes": p.stat().st_size, "mtime_ns": p.stat().st_mtime_ns} for p in paths]


INPUT_KEYS = ("path", "cleaned_path", "metadata_path", "weather_path", "full_context")


def dataset_keys(configs=None) -> list[str]:
    """Datasets known to the checker = every configs/screening/<key>.yaml whose 'dataset:' is <key>
    and that declares 'inputs:' (helper files such as expected_coverage.yaml are ignored)."""
    keys = []
    for f in sorted(Path(configs or DEFAULTS["configs"]).glob("*.yaml")):
        try:
            cfg = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except yaml.YAMLError:
            continue
        if isinstance(cfg, dict) and cfg.get("dataset") == f.stem and cfg.get("inputs"):
            keys.append(f.stem)
    return keys


def _simple(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def locate_input(root: Path, rel: str) -> Path:
    """Find an input file. First the exact path from the config (``<data root>/<rel>``).
    If it is not there, look for a file with the same name (1) inside the dataset's folder
    (the first folder of ``rel``, also matched ignoring case, spaces and '_'/'-'), then
    (2) anywhere in the data folder, accepted only if exactly one file has that name. So a
    different folder layout still works. Returns the expected path when nothing is found."""
    return _locate(str(Path(root)), str(rel))


@functools.lru_cache(maxsize=4096)
def _locate(root_s: str, rel: str) -> Path:
    root = Path(root_s)
    p = root / rel
    if p.exists():
        return p
    rel_p = Path(rel)
    name = rel_p.name
    bases = []
    if root.is_dir():
        if len(rel_p.parts) > 1:
            top = _simple(rel_p.parts[0])
            bases = [d for d in sorted(root.iterdir()) if d.is_dir() and _simple(d.name) == top]
        bases.append(root)
    for base in bases:
        hits = sorted(h for h in base.rglob(name) if h.is_file())
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            if base == root:      # same file name in several datasets: do not guess
                break
            raise ValueError(f"Several files named {name!r} in {base}: {[str(h) for h in hits]}. "
                             "Keep only one, or write the exact path in the dataset's config.")
    return p


def _job_inputs(spec: dict, root: Path) -> list[Path]:
    return [locate_input(root, spec[k]) for k in INPUT_KEYS if spec.get(k)]


def _resolved_spec(spec: dict, root: Path) -> dict:
    """Same job spec, with every input path replaced by the file actually found."""
    out = dict(spec)
    for k in INPUT_KEYS:
        if spec.get(k):
            found = locate_input(root, spec[k])
            if found != Path(root) / spec[k]:
                out[k] = str(found.resolve())
    return out


def has_data(key: str, configs=None, data_root=None) -> bool:
    """True when at least one (non-blocked) job of the dataset has all its input files present."""
    cfg, _ = load_config(Path(configs or DEFAULTS["configs"]) / f"{key}.yaml")
    root = Path(data_root or DEFAULTS["data_root"])
    for spec in cfg.get("inputs", []):
        if spec.get("status") == "blocked":
            continue
        ins = _job_inputs(spec, root)
        if ins and all(p.exists() for p in ins):
            return True
    return False


def software_versions() -> dict:
    import importlib.metadata as md
    out = {"python": sys.version.split()[0], "platform": platform.platform(), "fyp_checker": __version__}
    for pkg in ("numpy", "pandas", "pyarrow", "PyYAML", "rdata", "lxml", "jsonschema"):
        try:
            out[pkg] = md.version(pkg)
        except Exception:  # noqa: BLE001
            out[pkg] = None
    return out


def calibration_mask(loaded, part: dict) -> np.ndarray:
    n = len(loaded.df)
    typ = part.get("type")
    if typ == "whole_job":
        return np.ones(n, bool)
    if typ == "none":
        return np.zeros(n, bool)
    if typ == "chronological_fraction":
        t = loaded.df["__ts__"]
        tt = pd.to_datetime(t) if loaded.time_kind == "datetime" else pd.to_numeric(t)
        valid = tt.notna()
        cut = tt[valid].sort_values().iloc[int(np.floor(float(part["fraction"]) * (valid.sum() - 1)))]
        m = (tt <= cut).to_numpy() & valid.to_numpy()
        out = np.zeros(n, bool)
        out[loaded.df["__row_id__"].to_numpy()] = m
        return out
    if typ == "reference_groups":
        roles = loaded.group_reference_role
        return loaded.df.sort_values("__row_id__")["__group__"].map(
            lambda g: roles.get(g, "reference_candidate") == "reference_candidate").to_numpy(bool)
    if typ == "per_regime_class":
        # chronological first `fraction` of the rows of EACH regime class (declared regime segments)
        gclass = loaded.extra.get("group_class") or {}
        tt = pd.to_datetime(loaded.df["__ts__"])
        cls = loaded.df["__group__"].map(gclass)
        out = np.zeros(n, bool)
        for c in sorted(set(gclass.values())):
            sel = (cls == c).to_numpy() & tt.notna().to_numpy()
            if not sel.any():
                continue
            ts_c = tt[sel].sort_values()
            cut = ts_c.iloc[int(np.floor(float(part["fraction"]) * (len(ts_c) - 1)))]
            m = sel & (tt <= cut).to_numpy()
            out[loaded.df["__row_id__"].to_numpy()[m]] = True
        return out
    if typ == "time_range":
        tt = pd.to_datetime(loaded.df["__ts__"])
        m = ((tt >= pd.Timestamp(part["start"])) & (tt <= pd.Timestamp(part["end"]))).to_numpy()
        out = np.zeros(n, bool)
        out[loaded.df["__row_id__"].to_numpy()] = m
        return out
    raise ValueError(f"Unknown calibration partition type {typ}")


def assign_regime_segments(loaded, segments: list[dict]) -> None:
    """Split the job into declared regime segments: each segment becomes its own group (nothing is compared
    across a regime boundary) and carries a regime class used for regime-specific calibration."""
    tt = pd.to_datetime(loaded.df["__ts__"])
    lab = pd.Series(np.full(len(tt), None, dtype=object), index=loaded.df.index)
    for sg in segments:
        m = (tt >= pd.Timestamp(sg["start"])) & (tt <= pd.Timestamp(sg["end"]))
        if lab[m].notna().any():
            raise ValueError(f"regime segment {sg['label']} overlaps another segment")
        lab[m] = sg["label"]
    if lab.isna().any():
        raise ValueError(f"{int(lab.isna().sum())} rows fall outside the declared regime segments")
    loaded.df["__group__"] = lab.to_numpy(object)
    loaded.extra["group_class"] = {sg["label"]: sg["class"] for sg in segments}
    loaded.metadata["regime_segments"] = segments


def _write(df: pd.DataFrame, path: Path):
    df.to_csv(path, index=False)


def _replace_dir(tmp: Path, out: Path, attempts: int = 10, wait_s: float = 1.0) -> None:
    """Swap a finished temp directory into place. On Windows, indexers/antivirus may hold a handle on
    freshly written files for a moment, so removal/rename is retried before giving up."""
    last = None
    for _ in range(attempts):
        try:
            if out.exists():
                shutil.rmtree(out)
            tmp.rename(out)
            return
        except PermissionError as exc:  # pragma: no cover - platform timing
            last = exc
            time.sleep(wait_s)
    raise last


def run_dataset(key: str, *, contexts=None, configs=None, events=None, data_root=None, output=None,
                force=False, jobs: list[str] | None = None, log=print) -> dict:
    contexts = Path(contexts or DEFAULTS["contexts"])
    configs = Path(configs or DEFAULTS["configs"])
    events_path = Path(events or DEFAULTS["events"])
    data_root = Path(data_root or DEFAULTS["data_root"])
    output = Path(output or DEFAULTS["output"])
    catalog = load_catalog(contexts)
    if not (configs / f"{key}.yaml").exists():
        raise ValueError(f"No config for dataset {key!r}: expected {configs / (key + '.yaml')}")
    if key not in catalog:
        raise ValueError(f"No context for dataset {key!r} in {contexts / 'context_index.yaml'} "
                         "(create it with: python -m fyp_checker new-dataset ...)")
    ds = catalog[key]
    cfg, cfg_hash = load_config(configs / f"{key}.yaml")
    if cfg.get("dataset") != key:
        raise ValueError(f"Config dataset mismatch: {cfg.get('dataset')} != {key}")
    results = {}
    cal = cfg.get("calibration", {"partition": {"type": "none"}})
    ordered = sorted(cfg["inputs"], key=lambda j: 0 if j["job"] == cal.get("source_job") else 1)
    for spec in ordered:
        job = spec["job"]
        if jobs and job not in jobs:
            continue
        if spec.get("status") == "blocked":
            results[job] = {"status": "blocked", "reason": spec.get("blocked_reason")}
            out = output / key / job
            out.mkdir(parents=True, exist_ok=True)
            (out / "run_manifest.json").write_text(json.dumps({"dataset": key, "job": job, "status": "blocked",
                                                               "reason": spec.get("blocked_reason")}, indent=2))
            continue
        inputs = _job_inputs(spec, data_root)
        missing = [str(p) for p in inputs if not p.exists()]
        out = output / key / job
        manifest_path = out / "run_manifest.json"
        if missing:
            results[job] = {"status": "blocked", "reason": f"missing input(s): {missing}"}
            out.mkdir(parents=True, exist_ok=True)
            manifest_path.write_text(json.dumps({"dataset": key, "job": job, "status": "blocked",
                                                 "reason": results[job]["reason"]}, indent=2))
            log(f"[{key}/{job}] BLOCKED: {results[job]['reason']}")
            continue
        fp = _fingerprint(inputs)
        if manifest_path.exists() and not force:
            old = json.loads(manifest_path.read_text())
            if (old.get("status") == "complete" and old.get("config_sha256") == cfg_hash
                    and old.get("code_version") == __version__ and old.get("code_sha256") == code_sha256()
                    and old.get("input_fingerprint") == fp
                    and old.get("context_sha256") == ds.context_sha256):
                log(f"[{key}/{job}] up to date; skipping (use --force to recompute)")
                results[job] = {"status": "skipped_up_to_date"}
                continue
        t0 = time.time()
        tmp = out.parent / f".{job}.tmp"
        try:
            if tmp.exists():
                shutil.rmtree(tmp)
            tmp.mkdir(parents=True)
            log(f"[{key}/{job}] loading ...")
            loaded = read_job(ds, job, {**_resolved_spec(spec, data_root), "_contexts_root": str(contexts)},
                              data_root)
            if spec.get("regime_segments"):
                assign_regime_segments(loaded, spec["regime_segments"])
            t_load = time.time() - t0
            # ---- calibration (frozen)
            prof_dir = output / key / "_calibration"
            prof_dir.mkdir(parents=True, exist_ok=True)
            prof_path = prof_dir / "frozen_profile.json"
            cmask = np.zeros(len(loaded.df), bool)
            profile = None
            cal_events = load_events(events_path, key, cal.get("source_job", "")).to_dict("records")
            cal_section_hash = hashlib.sha256(json.dumps({"cal": cal, "stat": cfg.get("statistical"),
                                                          "events": cal_events,
                                                          "rel": [r for r in cfg.get("rules", [])
                                                                  if r["type"] == "calibrated_relation"]},
                                                         sort_keys=True).encode()).hexdigest()
            if cal.get("partition", {}).get("type", "none") != "none":
                if job == cal["source_job"]:
                    if spec.get("role", "reference_candidate") != "reference_candidate":
                        raise RuntimeError(f"Calibration source job {job!r} has role {spec.get('role')!r}; only a "
                                           "reference_candidate job may calibrate (no labelled/held-out data).")
                    cmask = np.array(calibration_mask(loaded, cal["partition"]), dtype=bool, copy=True)
                    ev_rows = event_row_mask(loaded, load_events(events_path, key, job))
                    n_event_rows_removed = int((cmask & ev_rows).sum())
                    cmask &= ~ev_rows
                    reuse = False
                    if prof_path.exists():
                        p = json.loads(prof_path.read_text())
                        pv = p.get("provenance", {})
                        reuse = (pv.get("calibration_config_sha256") == cal_section_hash and
                                 pv.get("source_input_sha256") == [f["sha256"] for f in loaded.metadata["files"]])
                        if reuse:
                            profile = p
                    if profile is None:
                        provenance = {"source_job": job, "partition": cal["partition"],
                                      "calibration_config_sha256": cal_section_hash,
                                      "source_input_sha256": [f["sha256"] for f in loaded.metadata["files"]],
                                      "n_rows_in_partition": int(cmask.sum()),
                                      "n_documented_event_rows_removed_from_partition": n_event_rows_removed,
                                      "partition_time_range": _time_range(loaded, cmask),
                                      "fitted_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                      "code_version": __version__}
                        if cal["partition"]["type"] == "per_regime_class":
                            gclass = loaded.extra["group_class"]
                            cls_of_row = loaded.df["__group__"].map(gclass).to_numpy()
                            rid = loaded.df["__row_id__"].to_numpy()
                            per = {}
                            for c in sorted(set(gclass.values())):
                                m = np.zeros(len(loaded.df), bool)
                                m[rid[cls_of_row == c]] = True
                                pv = {**provenance, "regime_class": c, "n_rows_in_partition": int((cmask & m).sum()),
                                      "partition_time_range": _time_range(loaded, cmask & m)}
                                per[c] = fit_profile(ds, loaded, cfg, cmask & m, pv)
                            profile = {"per_class": per, "group_class": gclass, "provenance": provenance,
                                       "channels": {}, "relations": {}}
                        else:
                            profile = fit_profile(ds, loaded, cfg, cmask, provenance)
                        prof_path.write_text(json.dumps(profile, indent=2, default=float))
                    log(f"[{key}/{job}] calibration profile {'reused (frozen)' if reuse else 'fitted and frozen'}")
                else:
                    if not prof_path.exists():
                        raise RuntimeError(f"Frozen calibration profile missing; run job {cal['source_job']} first")
                    profile = json.loads(prof_path.read_text())
                    if profile["provenance"].get("calibration_config_sha256") != cal_section_hash:
                        raise RuntimeError("Frozen profile was fitted with a different calibration config; "
                                           f"re-run {cal['source_job']} with --force")
            ev = load_events(events_path, key, job)
            scr = Screener(ds, loaded, cfg, profile, ev if cfg.get("events", {}).get("enabled", True) else None, cmask)
            flags = scr.run()
            t_screen = time.time() - t0 - t_load
            # ---- write artifacts
            _write(flags, tmp / "candidate_flags.csv")
            _write(pd.DataFrame(scr.accounting), tmp / "channel_summary.csv")
            seg = pd.DataFrame(scr.segments)
            _write(seg, tmp / "candidate_reference_intervals_per_channel.csv")
            _write(pd.DataFrame(scr.mv_segments), tmp / "candidate_reference_intervals_multivariate.csv")
            _write(pd.DataFrame(scr.time_audit), tmp / "time_axis_audit.csv")
            if scr.resolution_regimes:
                _write(pd.DataFrame(scr.resolution_regimes), tmp / "value_resolution_regimes.csv")
            _write(ev, tmp / "documented_events_applied.csv")
            for name, ann in loaded.annotations.items():
                _write(ann, tmp / f"publisher_annotation__{name}.csv")
            if loaded.labels is not None:
                lab = loaded.labels
                (tmp / "INTERNAL_labels_DO_NOT_SHARE_WITH_LLM").mkdir()
                _write(lab, tmp / "INTERNAL_labels_DO_NOT_SHARE_WITH_LLM" / "labels.csv")
            for name, frame in loaded.extra.items():
                if isinstance(frame, pd.DataFrame) and name in ("run_integrity",):
                    _write(frame, tmp / f"{name}.csv")
            queue = build_review_queue(ds, loaded, flags, cfg)
            _write(queue, tmp / "contextual_review_queue.csv")
            summary = _summary(ds, loaded, cfg, flags, scr, seg, queue)
            manifest = {"dataset": key, "job": job, "status": "complete", "code_version": __version__,
                        "code_sha256": code_sha256(),
                        "config_path": str(configs / f"{key}.yaml"), "config_version": cfg.get("config_version"),
                        "config_sha256": cfg_hash, "context_sha256": ds.context_sha256,
                        "llm_static_sha256": ds.llm_static_sha256,
                        "input_fingerprint": fp, "input_files": loaded.metadata.get("files"),
                        "event_registry_sha256": sha256_file(events_path) if events_path.exists() else None,
                        "calibration_profile": str(prof_path) if profile else None,
                        "calibration_provenance": profile.get("provenance") if profile else None,
                        "job_spec": spec, "software": software_versions(),
                        "timing_s": {"load": round(t_load, 2), "screen": round(t_screen, 2),
                                     "total": round(time.time() - t0, 2)},
                        "run_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            (tmp / "screening_summary.json").write_text(json.dumps(summary, indent=2, default=str))
            (tmp / "run_manifest.json").write_text(json.dumps(manifest, indent=2, default=str))
            _replace_dir(tmp, out)
            results[job] = {"status": "complete", "seconds": round(time.time() - t0, 1)}
            log(f"[{key}/{job}] complete in {time.time() - t0:.1f}s: {len(flags)} flags, "
                f"{len(seg)} per-channel intervals")
        except Exception as ex:  # noqa: BLE001
            out.mkdir(parents=True, exist_ok=True)
            (out / "run_manifest.json").write_text(json.dumps({
                "dataset": key, "job": job, "status": "failed", "error": repr(ex),
                "traceback": traceback.format_exc(), "config_sha256": cfg_hash}, indent=2))
            results[job] = {"status": "failed", "error": repr(ex)}
            log(f"[{key}/{job}] FAILED: {ex!r}")
            if tmp.exists():
                shutil.rmtree(tmp, ignore_errors=True)
    return results


def _time_range(loaded, mask):
    sel = loaded.df.loc[mask[loaded.df["__row_id__"].to_numpy()], "__ts__"]
    if sel.empty:
        return None
    return [str(sel.min()), str(sel.max())]


def _summary(ds, loaded, cfg, flags, scr, seg, queue) -> dict:
    acc = pd.DataFrame(scr.accounting)
    ch = acc[acc["kind"] != "multivariate"] if not acc.empty else acc
    tl = pd.DataFrame(scr.time_audit)
    cat = flags.groupby("category")["n_observations"].agg(["count", "sum"]).to_dict("index") if len(flags) else {}
    return {
        "dataset_key": ds.key, "job": loaded.job, "reference_role": loaded.metadata.get("job_role"),
        "n_rows": int(len(loaded.df)), "n_groups": int(loaded.df["__group__"].nunique()),
        "n_channels_screened": len(loaded.channels),
        "time_range": [tl["first_time"].min(), tl["last_time"].max()] if len(tl) else None,
        "time_axis": {k: int(tl[k].sum()) for k in ("n_invalid_timestamps", "n_duplicate_timestamp_rows",
                                                     "n_conflicting_duplicate_rows", "n_out_of_order_source_rows",
                                                     "n_recording_gaps", "n_irregular_intervals",
                                                     "estimated_missing_nominal_steps")} if len(tl) else {},
        "missing_cells": int(ch["n_invalid_total"].sum() - ch["n_invalid_timestamp_or_duplicate"].sum()) if len(ch) else 0,
        "missing_breakdown": {k: int(ch[k].sum()) for k in ("n_missing_marker", "n_missing_empty", "n_invalid_type",
                                                             "n_nonfinite")} if len(ch) else {},
        "flags_by_category": {k: {"flags": int(v["count"]), "observations": int(v["sum"])} for k, v in cat.items()},
        "flags_by_rule": flags.groupby("rule").size().to_dict() if len(flags) else {},
        "channel_totals": {k: int(ch[k].sum()) for k in ("n_original", "n_invalid_total", "n_provisional_hold",
                                                          "n_reserved_documented_event", "n_not_reference_split",
                                                          "n_statistical_review_candidates", "n_eligible_before_min_length",
                                                          "n_short_interval_excluded", "n_retained_in_segments",
                                                          "n_segments")} if len(ch) else {},
        "multivariate_sets": acc[acc["kind"] == "multivariate"].groupby("channel")[[
            "n_original", "n_eligible_before_min_length", "n_retained_in_segments", "n_segments"]].sum().to_dict("index")
        if len(acc) and (acc["kind"] == "multivariate").any() else {},
        "review_queue_items": int(len(queue)),
        "metadata": loaded.metadata,
        "qualification": "provisional_not_verified: no segment is certified clean",
    }


def run_all(keys=None, **kw) -> dict:
    """Check the given datasets, or every dataset that has a config. A dataset whose files are not
    in the data folder is skipped (status 'no_data'), so each person checks the datasets they have."""
    log = kw.get("log", print)
    keys = keys or dataset_keys(kw.get("configs"))
    status = {}
    for k in keys:
        try:
            if not has_data(k, kw.get("configs"), kw.get("data_root")):
                root = Path(kw.get("data_root") or DEFAULTS["data_root"])
                log(f"[{k}] no data found in {root / k} - skipped")
                status[k] = {"_dataset": {"status": "no_data"}}
                continue
            status[k] = run_dataset(k, **kw)
        except Exception as ex:  # noqa: BLE001
            status[k] = {"_dataset": {"status": "failed", "error": repr(ex)}}
            kw.get("log", print)(f"[{k}] FAILED before jobs: {ex!r}")
    out = Path(kw.get("output") or DEFAULTS["output"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_status.json").write_text(json.dumps(status, indent=2))
    checked = [k for k, v in status.items() if "_dataset" not in v]
    nodata = [k for k, v in status.items() if v.get("_dataset", {}).get("status") == "no_data"]
    failed = [k for k, v in status.items() if any(j.get("status") == "failed" for j in v.values())]
    log("")
    log(f"Checked : {', '.join(checked) or '-'}")
    log(f"No data : {', '.join(nodata) or '-'}")
    log(f"Failed  : {', '.join(failed) or '-'}")
    return status
