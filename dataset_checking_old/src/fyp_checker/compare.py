"""Reconcile unified-checker outputs with the previous dataset-specific screening.

Reads ``configs/screening/previous_results.yaml`` (metrics transcribed from the earlier audit documents) and
evaluates each metric's ``current`` selector on ``results/screening/<dataset>/<job>/``. Writes
``comparison_with_previous.csv`` and a per-dataset overview ``dataset_overview.csv`` to the output folder.
Nothing here changes screening results.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import yaml

COLUMNS = ["dataset", "metric", "job", "previous", "current", "status", "difference", "definition_note", "source"]


def _summary(job_dir: Path) -> dict:
    return json.loads((job_dir / "screening_summary.json").read_text(encoding="utf-8"))


def _flags(job_dir: Path, cache: dict) -> pd.DataFrame:
    if job_dir not in cache:
        cache[job_dir] = pd.read_csv(job_dir / "candidate_flags.csv", low_memory=False)
    return cache[job_dir]


def evaluate(sel: dict, job_dir: Path, cache: dict):
    """Return the current value for one metric selector (None when absent)."""
    if not job_dir.exists():
        raise FileNotFoundError(f"no screening output at {job_dir}")
    man = job_dir / "run_manifest.json"
    status = json.loads(man.read_text(encoding="utf-8")).get("status") if man.exists() else None
    if status != "complete":
        raise RuntimeError(f"latest run of {job_dir.name} is {status!r}; outputs on disk may be stale")
    if "summary" in sel:
        cur = _summary(job_dir)
        for k in sel["summary"]:
            if not isinstance(cur, dict) or k not in cur:
                return 0 if k in ("flags", "observations") else None
            cur = cur[k]
        return cur
    if "rule" in sel:
        f = _flags(job_dir, cache)
        f = f[f["rule"] == sel["rule"]]
        if "channel" in sel:
            f = f[f["channel"].astype(str) == str(sel["channel"])]
        if "channel_contains" in sel:
            f = f[f["channel"].astype(str).str.contains(sel["channel_contains"], regex=False)]
        if "group_prefix" in sel:
            f = f[f["group_id"].astype(str).str.startswith(sel["group_prefix"])]
        return int(len(f)) if sel.get("stat", "obs") == "flags" else int(f["n_observations"].sum())
    if "annotation" in sel:
        a = pd.read_csv(job_dir / f"publisher_annotation__{sel['annotation']}.csv")
        return int(a[sel["column"]].sum()) if sel.get("agg", "sum") == "sum" else None
    if "time_audit" in sel:
        return int(pd.read_csv(job_dir / "time_axis_audit.csv")[sel["time_audit"]].sum())
    raise ValueError(f"unknown selector {sel}")


def compare_all(output_dir: Path, previous_path: Path) -> pd.DataFrame:
    spec = yaml.safe_load(Path(previous_path).read_text(encoding="utf-8"))
    rows, cache = [], {}
    for ds, d in spec["datasets"].items():
        for m in d["metrics"]:
            sel = m["current"]
            job_dir = Path(output_dir) / ds / sel["job"]
            try:
                cur = evaluate(sel, job_dir, cache)
                err = None
            except Exception as exc:  # missing output -> reported, never invented
                cur, err = None, f"{type(exc).__name__}: {exc}"
            prev = m.get("previous")
            if err:
                status = "not_run"
            elif prev is None:
                status = "no_previous_value"
            elif cur is None:
                status = "not_available"
            else:
                tol = float(m.get("tolerance", 0))
                status = "match" if abs(float(cur) - float(prev)) <= tol else (
                    "differs_explained" if m.get("definition_note") else "differs_UNEXPLAINED")
            diff = (float(cur) - float(prev)) if (prev is not None and cur is not None and not err) else None
            rows.append({"dataset": ds, "metric": m["id"], "job": sel["job"], "previous": prev, "current": cur,
                         "status": status, "difference": diff,
                         "definition_note": m.get("definition_note", err or ""), "source": d.get("source", "")})
    table = pd.DataFrame(rows, columns=COLUMNS)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "comparison_with_previous.csv", index=False)
    overview(out).to_csv(out / "dataset_overview.csv", index=False)
    return table


def overview(output_dir: Path) -> pd.DataFrame:
    """One row per dataset/job with the headline numbers used in the validation report."""
    rows = []
    for summ in sorted(Path(output_dir).glob("*/*/screening_summary.json")):
        man = summ.parent / "run_manifest.json"
        if not man.exists() or json.loads(man.read_text(encoding="utf-8")).get("status") != "complete":
            continue  # stale outputs of a failed/blocked run are never summarised
        s = json.loads(summ.read_text(encoding="utf-8"))
        cat = s.get("flags_by_category", {})
        tot = s.get("channel_totals", {})
        ta = s.get("time_axis", {})
        mv = s.get("multivariate_sets", {})
        best = max(mv.items(), key=lambda kv: kv[1].get("n_retained_in_segments", 0)) if mv else (None, {})
        rows.append({
            "dataset": s["dataset_key"], "job": s["job"], "reference_role": s.get("reference_role"),
            "rows": s["n_rows"], "groups": s["n_groups"], "channels": s["n_channels_screened"],
            "time_start": (s.get("time_range") or [None, None])[0], "time_end": (s.get("time_range") or [None, None])[1],
            "invalid_ts": ta.get("n_invalid_timestamps"), "duplicate_ts_rows": ta.get("n_duplicate_timestamp_rows"),
            "recording_gaps": ta.get("n_recording_gaps"), "missing_cells": s.get("missing_cells"),
            **{f"{c}_flags": cat.get(c, {}).get("flags", 0) for c in
               ("structural_issue", "suspected_measurement_defect", "uncertain_requires_review",
                "documented_process_event", "statistical_candidate")},
            "channel_obs": tot.get("n_original"), "held_obs": tot.get("n_provisional_hold"),
            "reserved_event_obs": tot.get("n_reserved_documented_event"),
            "not_reference_split_obs": tot.get("n_not_reference_split"),
            "statistical_review_obs": tot.get("n_statistical_review_candidates"),
            "retained_channel_obs": tot.get("n_retained_in_segments"),
            "per_channel_segments": tot.get("n_segments"),
            "largest_multivariate_set": best[0], "mv_retained_rows": best[1].get("n_retained_in_segments"),
            "mv_segments": best[1].get("n_segments"), "review_queue_items": s.get("review_queue_items")})
    return pd.DataFrame(rows)
