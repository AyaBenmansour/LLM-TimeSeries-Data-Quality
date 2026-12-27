"""Build DATASET_COVERAGE_MANIFEST.csv (one row per dataset file or file group) from the run outputs.

Run after `python -m fyp_checker coverage` (which writes results/screening/_coverage/file_inventory.csv,
archive_equivalence.json and FULL_DATASET_COVERAGE_SUMMARY.csv):

    python scripts/build_coverage_deliverables.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
import sys  # noqa: E402
sys.path.insert(0, str(REPO / "src"))
from fyp_checker.pipeline import DATA_ROOT  # noqa: E402
RES = REPO / "results" / "screening"
COV = RES / "_coverage"

SOURCES = {
    "household_electric_power": "UCI ML Repository #235 (Individual household electric power consumption)",
    "air_quality": "UCI ML Repository #360 (Air Quality)",
    "batadal": "BATADAL competition (batadal.net), datasets 03/04/test",
    "etth1": "ETDataset (zhouhaoyi/ETDataset) ETTh1",
    "metropt3": "UCI ML Repository #791 (MetroPT-3)",
    "penmanshiel_wt08": "Zenodo 23797057 Penmanshiel WT08 hourly derivative (v2)",
    "bdg2": "BuildingsBench/BDG2 GitHub repository, commit 9b97ccbe (2023-10-14)",
    "tennessee_eastman _process": "Harvard Dataverse doi:10.7910/DVN/6C3JR1 v1.0 (Rieth et al. 2017)",
    "smart_factory_iot": "figshare 20130794 (IoT-enriched event log, cleaned + data-quality-issues versions)",
}
KEY = {"tennessee_eastman _process": "tennessee_eastman_process"}


def _job(ds, job):
    d = RES / ds / job
    s = json.loads((d / "screening_summary.json").read_text()) if (d / "screening_summary.json").exists() else {}
    m = json.loads((d / "run_manifest.json").read_text()) if (d / "run_manifest.json").exists() else {}
    return s, m


def main():
    inv = pd.read_csv(COV / "file_inventory.csv")
    arch = json.loads((COV / "archive_equivalence.json").read_text())
    summ = pd.read_csv(REPO / "FULL_DATASET_COVERAGE_SUMMARY.csv")
    rows = []

    def add(ds_dir, file, fmt, nbytes, sha, role, exp, obs, units, temporal, status, gaps, evidence):
        rows.append({"dataset": KEY.get(ds_dir, ds_dir), "source_version": SOURCES.get(ds_dir, ""), "file_or_group": file,
                     "format": fmt, "bytes": nbytes, "sha256": sha, "role_in_screening": role,
                     "expected_records": exp, "observed_records": obs, "channels_meters_runs_traces": units,
                     "temporal_coverage": temporal, "screening_status": status, "gaps_or_issues": gaps,
                     "evidence": evidence})

    def status_of(ds, part):
        r = summ[(summ["dataset"] == ds) & (summ["partition"] == part)]
        return r["status"].iloc[0] if len(r) else "n/a"

    data = inv[inv["role"] == "data_or_publisher_file"]
    xes = data[data["format"] == "xes"]
    data = data[data["format"] != "xes"]
    handled = set()
    # ---- pipeline jobs (one row per job, tied to its input file)
    exp = {p["name"]: p for ds, spec in __import__("yaml").safe_load(
        (REPO / "configs/screening/expected_coverage.yaml").read_text(encoding="utf-8"))["datasets"].items()
        for p in spec["partitions"] for _ in [0]}
    for ds_dir in ["household_electric_power", "air_quality", "batadal", "etth1", "metropt3", "penmanshiel_wt08",
                   "bdg2", "tennessee_eastman _process", "smart_factory_iot"]:
        ds = KEY.get(ds_dir, ds_dir)
        for jd in sorted((RES / ds).glob("*/run_manifest.json")):
            job = jd.parent.name
            s, m = _job(ds, job)
            if not s:
                continue
            f = (m.get("input_files") or [{}])[0]
            rel = Path(f.get("path", "")).relative_to(DATA_ROOT).as_posix() if f.get("path") else ""
            handled.add(rel)
            e = exp.get(job, {})
            units = f"{s['n_channels_screened']} channels" + (f", {s['n_groups']} groups" if s["n_groups"] > 1 else "")
            ta = s.get("time_axis", {})
            gaps = (f"missing cells {s.get('missing_cells', 0)}; invalid ts {ta.get('n_invalid_timestamps', 0)}; "
                    f"dup ts {ta.get('n_duplicate_timestamp_rows', 0)}; gaps {ta.get('n_recording_gaps', 0)}")
            member = f.get("member")
            add(ds_dir, rel + (f" :: {member}" if member else "") + f"  [job {job}]",
                Path(member or rel).suffix.lstrip("."), f.get("bytes"), f.get("sha256"),
                m.get("job_spec", {}).get("role", "reference_candidate"), e.get("expected_records"), s["n_rows"],
                units, json.dumps(s.get("time_range")), status_of(ds, job), gaps,
                f"results/screening/{ds}/{job}/ (run_manifest.json, channel_summary.csv)"
                + (f"; publisher MD5 match={f.get('md5_matches_publisher')}" if "md5_matches_publisher" in f else ""))
    # ---- BDG2 full fleet
    bf = RES / "bdg2_full"
    cov = pd.read_csv(bf / "coverage_reconciliation.csv").set_index("partition")
    binv = pd.read_csv(bf / "input_inventory.csv")
    for _, r in binv.iterrows():
        rel = "bdg2/data/building-data-genome-project-2/data/" + r["file"]
        handled.add(rel)
        part = None
        if r["file"].startswith("meters/raw/"):
            part = "raw/" + Path(r["file"]).stem
        elif r["file"].startswith("weather/"):
            part = "weather"
        if part:
            c = cov.loc[part]
            add("bdg2", rel + "  [bdg2-full]", "csv", r["bytes"], r["sha256"], "screened (full fleet)",
                17544 if part != "weather" else None, int(c["rows_parsed"]),
                f"{int(c['meters_found'])} meters" if pd.notna(c.get("meters_found")) else "19 sites x 8 variables",
                "2016-01-01 00:00 .. 2017-12-31 23:00 (hourly)", status_of("bdg2", "fleet_" + part.replace("/", "_")),
                f"cells {int(c['cells_screened'])}/{int(c['expected_cells'])}; metadata missing "
                f"{c.get('metadata_missing_meters', '')}", "results/screening/bdg2_full/coverage_reconciliation.csv")
        else:
            role = {"annotation_compared": "publisher-cleaned twin: compared cell by cell (annotation only)",
                    "joined": "metadata joined to every meter",
                    "excluded_by_scope_reconciled": "excluded by scope (derivative / archive), reconciled"}.get(r["scope"], r["scope"])
            add("bdg2", rel, Path(r["file"]).suffix.lstrip("."), r["bytes"], r["sha256"], role, None,
                r.get("n_data_rows"), "", "", "COMPLETE" if r["scope"] != "excluded_by_scope_reconciled" else "EXCLUDED_BY_SCOPE",
                "", "results/screening/bdg2_full/ (derivative_reconciliation.json, publisher_cleaned_vs_raw_runs.parquet)")
    # ---- Smart Factory full collections
    sf = RES / "smart_factory_iot_full"
    sc = pd.read_csv(sf / "coverage_reconciliation.csv").set_index("version")
    finv = pd.read_csv(sf / "file_inventory.csv")
    for v, folder in (("cleaned", "Cleaned Event Log"), ("issues", "Data Quality Issues Event Log")):
        sub = xes[xes["file"].str.contains(f"/{folder}/{folder}/", regex=False)]
        combo = hashlib.sha256("".join(sorted(sub["sha256"])).encode()).hexdigest()
        c = sc.loc[v]
        fi = finv[finv["version"] == v]
        add("smart_factory_iot", f"smart_factory_iot/data/20130794/{folder}/{folder}/*.xes  [sf-full {v}]", "xes",
            int(sub["bytes"].sum()), f"sha256-of-sorted-file-sha256s:{combo}",
            "reference_candidate (calibration)" if v == "cleaned" else "not_reference_split (diagnostics)",
            f"{int(c['files_on_disk'])} files incl. MainProcess.xes", f"{int(c['subprocess_files_processed'])} subprocess files; "
            f"{int(c['points_parsed'])} points; {int(c['events_parsed'])} events",
            f"{int(c['main_process_traces'])} main traces", f"{fi['first_event_start'].min()} .. {fi['last_event_end'].max()}"
            if "first_event_start" in fi else "", status_of("smart_factory_iot", f"full_{v}"),
            f"raw point tags {int(c['raw_point_tags'])}; unparseable fragments {int(c.get('points_unparseable_fragments', 0))}; "
            f"xml errors {int(c['subprocess_files_with_xml_error'])} files; missing observation attr "
            f"{int(c['points_missing_observation_attr'])} points (kept)",
            "results/screening/smart_factory_iot_full/coverage_reconciliation.csv, file_inventory.csv")
        handled.update(sub["file"])
    # ---- everything else in the inventory: archives, twins, documentation
    eqs = {"smart_factory_iot/data/20130794.zip": f"outer figshare archive; members identical to folder: "
           f"{arch['sf_outer_20130794_zip']['all_identical']}",
           "smart_factory_iot/data/20130794/Cleaned Event Log.zip": f"archive of the cleaned collection; "
           f"{arch['sf_Cleaned Event Log']['n_members']} members, all CRC-identical to extracted files: "
           f"{arch['sf_Cleaned Event Log']['all_identical']}",
           "smart_factory_iot/data/20130794/Data Quality Issues Event Log.zip": f"archive of the issues collection; "
           f"{arch['sf_Data Quality Issues Event Log']['n_members']} members, all CRC-identical: "
           f"{arch['sf_Data Quality Issues Event Log']['all_identical']}",
           "smart_factory_iot/data/20130794/pairs.zip": f"earlier 5-pair subset; byte-identical to collection files: "
           f"{arch['sf_pairs_zip_subset']['all_identical_to_collection_files']}",
           "penmanshiel_wt08/dataset/penmanshiel_hourly_wt08.csv": "publisher CSV mirror; cells equal "
           f"{arch['twins']['penmanshiel_csv_vs_parquet']['cells_equal']}/{arch['twins']['penmanshiel_csv_vs_parquet']['cells_compared']}"}
    for _, r in inv.iterrows():
        if r["file"] in handled or r["format"] == "xes" or r["role"] == "methodology_material_not_data":
            continue
        if any(r["file"] == h.split(" :: ")[0].split("  [")[0] for h in handled):
            continue
        role = r["role"]
        note = eqs.get(r["file"], "")
        if r["file"].startswith("smart_factory_iot/data/20130794/") and r["file"].endswith(".zip") and "bpmn" not in r["file"]:
            role = "archive_duplicate_verified"
        add(r["dataset_dir"], r["file"], r["format"], r["bytes"], r["sha256"], role, None, None, "", "",
            "NOT_TIME_SERIES_OR_DUPLICATE" if role != "context_documentation" else "CONTEXT", note, "results/screening/_coverage/")
    out = pd.DataFrame(rows)
    out.to_csv(REPO / "DATASET_COVERAGE_MANIFEST.csv", index=False)
    print(f"DATASET_COVERAGE_MANIFEST.csv: {len(out)} rows")


# ----------------------------------------------------------------------------------------------- TEP onset
def tep_onset_table(results: Path, events_csv: Path) -> pd.DataFrame:
    """INTERNAL (label-derived, never LLM context): per faulty job, statistical/uncertain flag observations per
    1,000 channel-samples before vs after the documented fault onset. Shows whether the screening reacts to the
    simulated process faults (it should: they are process disturbances, not measurement defects)."""
    ev = pd.read_csv(events_csv)
    ev = ev[(ev["dataset"] == "tennessee_eastman_process") & ev["event_id"].str.endswith("_onset")]
    rows = []
    for _, e in ev.iterrows():
        d = results / "tennessee_eastman_process" / e["job"]
        if not (d / "candidate_flags.csv").exists():
            continue
        f = pd.read_csv(d / "candidate_flags.csv", usecols=["rule", "category", "start_time", "n_observations"])
        s = json.loads((d / "screening_summary.json").read_text())
        onset = float(e["start"])
        n_samples = s["n_rows"] // s["n_groups"]
        pre_samples = int(round(onset / 180.0))  # samples strictly before the onset sample
        chans = s["n_channels_screened"]
        st = pd.to_numeric(f["start_time"].astype(str).str.rstrip("s"), errors="coerce")
        for cat in ("statistical_candidate", "uncertain_requires_review"):
            g = f[f["category"] == cat]
            sg = st[g.index]
            pre = int(g.loc[sg < onset, "n_observations"].sum())
            post = int(g.loc[sg >= onset, "n_observations"].sum())
            pre_cells = s["n_groups"] * pre_samples * chans
            post_cells = s["n_groups"] * (n_samples - pre_samples) * chans
            rows.append({"job": e["job"], "category": cat, "onset_rel_s": onset, "runs": s["n_groups"],
                         "samples_per_run": n_samples, "pre_onset_obs": pre, "post_onset_obs": post,
                         "pre_rate_per_1000": round(1000 * pre / pre_cells, 4) if pre_cells else None,
                         "post_rate_per_1000": round(1000 * post / post_cells, 4) if post_cells else None})
    out = pd.DataFrame(rows)
    p = results / "tennessee_eastman_process" / "INTERNAL_labels_DO_NOT_SHARE_WITH_LLM"
    p.mkdir(parents=True, exist_ok=True)
    out.to_csv(p / "fault_onset_flag_rates.csv", index=False)
    return out


if __name__ == "__main__":
    main()
    tep_onset_table(RES, REPO / "configs" / "events" / "event_registry.csv")
