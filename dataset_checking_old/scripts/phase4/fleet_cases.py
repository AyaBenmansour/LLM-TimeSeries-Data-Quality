"""Phase 4 contextual verification for collection-level cases that are not rows of a per-job review queue:
Smart Factory complete collections, the BDG2 fleet queue (13 items, constants split by value composition), and
the Section-3 dataset investigations (Air Quality record count, BATADAL static context, Penmanshiel transitions,
TEP detectability). Evidence comes from results/screening/* (read-only) and results/phase4/evidence/*.
Output: results/phase4/decisions_fleet.csv (same columns as decisions_from_queues.csv).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_cases import SRC, Book  # noqa: E402
from p4lib import P4, ROOT, SCREEN  # noqa: E402

EVID = P4 / "evidence"
SF = SCREEN / "smart_factory_iot_full"
BF = SCREEN / "bdg2_full"


def case(item_id, dataset, job, rule, category, question, channels="*", n_obs=None, start=None, end=None,
         action="none", queue="(collection-level, Phase 4)"):
    return {"item_id": item_id, "dataset": dataset, "job": job, "group_id": "*", "channels": channels,
            "start_time": start, "end_time": end, "n_observations": n_obs, "n_flags": None, "category": category,
            "rule": rule, "current_reference_action": action, "evidence_level": None,
            "question_for_reviewer": question, "_queue_file": queue}


def smart_factory(book: Book):
    inv = pd.read_csv(SF / "file_inventory.csv")
    cov = pd.read_csv(SF / "coverage_reconciliation.csv").set_index("version")
    fl = pd.read_parquet(SF / "candidate_flags.parquet", columns=["version", "rule", "kind", "n_observations"])
    agg = fl.groupby(["version", "rule"])["n_observations"].agg(["size", "sum"])
    vp = pd.read_csv(SF / "version_pairing.csv")
    dup = pd.read_csv(EVID / "smart_factory_duplicate_timestamps.csv")
    bnd = json.loads((EVID / "smart_factory_dup_boundary.json").read_text())
    dj = json.loads((EVID / "smart_factory_duplicate_timestamps.json").read_text())
    md5 = (P4 / "sources/smart_factory_local_md5.txt").read_text().split("\n")
    fig = json.loads((P4 / "sources/figshare_20130794_article.json").read_text())
    pub = {f["name"]: f.get("supplied_md5") or f.get("computed_md5") for f in fig["files"]}
    loc = {ln.split(" *", 1)[1].strip(): ln.split(" ", 1)[0] for ln in md5 if " *" in ln}
    match = {k: loc.get(k) == v for k, v in pub.items()}
    zero = inv[(inv["version"] == "issues") & (inv["bytes"] == 0)]
    D = "smart_factory_iot"

    it = case("P4-SF-01", D, "issues_full", "zero_byte_subprocess_files", "structural_issue",
              "Are the 159 zero-byte issues files part of the published dataset or a release problem?",
              n_obs=0, action="exclude")
    book.add(it, "structurally_invalid", "high",
             f"{len(zero)} issues-version SubProcess files are 0 bytes although MainProcess references them. All five "
             f"local archives are MD5-identical to the publisher's figshare v{fig.get('version')} files "
             f"({sum(match.values())}/{len(match)} match: {match}), and every extracted file is CRC-identical to its zip "
             f"member. The empty files are therefore part of the published release, not local corruption. The publisher "
             f"paper describes delayed/missing events but does not mention empty files; whether they are intentional "
             f"issues or a packaging defect of the release is not stated. They contain no records to verify.",
             metrics={"n_zero_byte": int(len(zero)), "md5_match": match, "figshare_version": fig.get("version"),
                      "figshare_published": fig.get("published_date"), "unmatched_issues_files_all_zero_byte":
                      int((vp["match_basis"] == "unmatched_issues").sum())},
             ds_sources=f"{SRC['sf_figshare']}; results/phase4/sources/smart_factory_local_md5.txt; {SRC['sf_paper']}",
             uncertainties="Publisher intent unknown (contact: README). Re-download not needed: MD5 already equals publisher.",
             injection="no data; excluded", ref_action="exclude")

    sal = inv[inv["n_unparseable_point_fragments"] > 0]
    it = case("P4-SF-02", D, "issues_full", "malformed_xml_points", "structural_issue",
              "Malformed point fragments in issues files 2d66a7e8 and 034dfff5: published or corrupted?",
              n_obs=int(cov.loc["issues", "points_unparseable_fragments"]), action="exclude")
    book.add(it, "structurally_invalid", "high",
             f"{int(cov.loc['issues', 'points_unparseable_fragments']):,} point fragments cannot be parsed: file 2d66a7e8 "
             f"breaks at byte 164,049,394 and continues with 1,569,764 copies of one malformed point (corrupted "
             f"stream:system attribute, identical timestamp 2021-07-06T17:02:27.040628 and value), truncated mid-tag; file "
             f"034dfff5 has 1 malformed point. The archive MD5 equals the publisher's, so the corruption is in the "
             f"published release. The records are preserved as a coverage limitation: not reconstructed, not labelled.",
             metrics={"files": sal[["file", "n_unparseable_point_fragments", "n_points_parsed"]].to_dict("records"),
                      "issues_points_parsed": int(cov.loc["issues", "points_parsed"]),
                      "issues_raw_point_tags": int(cov.loc["issues", "raw_point_tags"])},
             ds_sources="results/screening/smart_factory_iot_full/file_inventory.csv (unparseable_examples)",
             uncertainties="Whether the repetition is an intended 'data quality issue' is undocumented; its form "
                           "(identical copies, broken attribute) indicates a writer fault rather than a sensor process.",
             injection="excluded; never ground truth", ref_action="exclude")

    it = case("P4-SF-03", D, "issues_full", "duplicate_timestamp_conflicting_values", "statistical_candidate",
              "Conflicting duplicate timestamps (issues only).",
              n_obs=int(agg.loc[("issues", "duplicate_timestamp_conflicting_values"), "sum"]), action="exclude")
    ex = dj.get("conflicting_examples", [{}])[0]
    book.add(it, "structurally_invalid", "high",
             f"{int(agg.loc[('issues', 'duplicate_timestamp_conflicting_values'), 'sum']):,} points in "
             f"{int(agg.loc[('issues', 'duplicate_timestamp_conflicting_values'), 'size'])} stream groups. Inspection of "
             f"file 4f68e445 shows the 'values' are serialised pandas Series dumps (e.g. 'shop_floor_1_temperature_vgr_1_"
             f"temperature 33.928 ... Name: 0, dtype: object'), 294 per timestamp, differing only in the 'Name:' index - "
             f"a serialisation fault of the log writer, not conflicting sensor readings. Occurs only in the issues "
             f"version.",
             metrics={"example_stream": ex.get("stream"), "example_n_points": ex.get("n_points"),
                      "example_conflicting_timestamps": ex.get("n_conflicting_ts")},
             ds_sources="results/phase4/evidence/smart_factory_duplicate_timestamps.json", ref_action="exclude",
             injection="issues version is a separate (publisher) quality-issue benchmark, never a clean base")

    it = case("P4-SF-04", D, "issues_full", "invalid_data_type", "structural_issue",
              "Invalid data types (issues only).", n_obs=int(agg.loc[("issues", "invalid_data_type"), "sum"]), action="exclude")
    book.add(it, "structurally_invalid", "high",
             f"{int(agg.loc[('issues', 'invalid_data_type'), 'sum']):,} non-numeric values in numeric streams, all in the "
             f"issues version (VGR/OV/MM/SM temperature and pneumatic-pressure streams). They are the same Series-dump "
             f"strings as P4-SF-03 - a serialisation defect. Not reconstructed.",
             ds_sources="candidate_flags.parquet (invalid_data_type); evidence json", ref_action="exclude",
             injection="excluded")

    a = dup[dup["dup_group_size_mode"] == 2]
    b = dup[dup["dup_group_size_mode"] >= 12]
    it = case("P4-SF-05", D, "both_full", "duplicate_timestamp_identical_values", "statistical_candidate",
              "Identical duplicate timestamps: batch timestamping, precision or defect?",
              n_obs=int(agg.loc[("cleaned", "duplicate_timestamp_identical_values"), "sum"] +
                        agg.loc[("issues", "duplicate_timestamp_identical_values"), "sum"]), action="review")
    book.add(it, "plausible_normal_operation", "medium",
             "Sensor- and file-level inspection (6 files, both versions, read-only). Two distinct mechanisms, neither a "
             "sensor fault and neither batch timestamping (values inside a duplicate group are always identical, so "
             "they are copies, not distinct samples sharing a stamp): (A) pairs of identical points that sit in two "
             f"consecutive subevents - {sum(v['groups_in_consecutive_events'] for v in bnd.values())} of "
             f"{sum(v['dup_groups'] for v in bnd.values())} groups in 3 files span exactly two consecutive events: the "
             "sensor windows of adjacent subevents overlap; (B) every point of the HBW crane BMX055 IMU streams repeated "
             f"{int(b['dup_group_size_mode'].max()) if len(b) else 'n/a'} times consecutively in file 7e512b05 / partner "
             "4c288c22 (vector3; values change between distinct timestamps). Counts are identical in cleaned and issues "
             "partners, so both mechanisms come from the native recording and the publisher did not treat them as "
             "issues. Timestamps carry microsecond digits, so precision is not the cause. Handling: de-duplicate exact "
             "(stream, timestamp, value) copies before any per-stream use; no information is lost.",
             metrics={"pattern_A_streams": int(len(a)), "pattern_B_streams": int(len(b)), "boundary_check": bnd},
             ds_sources="results/phase4/evidence/smart_factory_duplicate_timestamps.csv; smart_factory_dup_boundary.json; "
                        + SRC["sf_paper"],
             uncertainties="Sampled 6 files; 99% of identical duplicates are in vector3 IMU streams consistent with (B). "
                           "Mechanism (B) origin (acquisition re-send vs writer) unknown.",
             injection="usable after exact de-duplication; never inject 'duplicates' expecting them to be anomalous",
             ref_action="keep_eligible_provisional")

    pc = vp[vp["match_basis"] == "content"].dropna(subset=["main_key_cleaned", "main_key_issues"])
    kc, ki = pc["main_key_cleaned"].str.split("|", expand=True), pc["main_key_issues"].str.split("|", expand=True)
    dis = pc[(kc[1] != ki[1]) | (kc[2] != ki[2])]
    it = case("P4-SF-06", D, "both_full", "activity_label_discrepancy", "uncertain_requires_review",
              "14 content-identical pairs carry different milling-machine activities.", n_obs=int(dis["issues_points"].sum()))
    book.add(it, "uncertain_requires_human_review", "medium",
             f"{len(dis)} pairs: cleaned activity /mm/deburr vs issues /mm/mill (12) or /mm/drill (2). In "
             f"{int((dis['shared_points'] == dis['issues_points']).sum())} of them every issues point is contained in the "
             f"cleaned file, which is ~2.4x larger: the cleaned log re-attributed the sensor window of a mill/drill "
             f"subprocess to a deburr subprocess (or merged both). The paper says the gold log restored missing events and "
             f"remapped sensor data; which activity label is correct is not documented. Sensor values themselves agree.",
             metrics={"pairs": dis[["main_key_cleaned", "main_key_issues", "shared_points", "cleaned_points",
                                    "issues_points"]].to_dict("records")},
             ds_sources="version_pairing.csv; " + SRC["sf_paper"],
             injection="sensor values usable; do not condition references or evaluation on the activity label of these 14",
             ref_action="keep_eligible_provisional", human=True)

    amb = vp[vp["match_basis"] == "ambiguous_content"]
    it = case("P4-SF-07", D, "both_full", "ambiguous_content_match", "uncertain_requires_review",
              "37 ambiguous content matches.", n_obs=None)
    book.add(it, "uncertain_requires_human_review", "medium",
             f"{len(amb)} issues files share only part of their sample with a cleaned file that already has a mutual-best "
             f"partner (median coverage of issues sample {amb['sample_coverage_of_issues'].median():.2f}). They are "
             f"fragments of tasks that the cleaned log merged or re-split. Left unpaired; the cleaned collection does not "
             f"depend on the mapping.",
             metrics={"n": int(len(amb)), "coverage_median": float(amb["sample_coverage_of_issues"].median())},
             ds_sources="version_pairing.csv", injection="no effect on cleaned references",
             ref_action="keep_eligible_provisional")

    ren = pc[(kc[0] != ki[0]) & (kc[1] == ki[1]) & (kc[2] == ki[2])]
    it = case("P4-SF-08", D, "both_full", "sub_instance_renumbering", "uncertain_requires_review",
              "Sub-instance numbering differs between versions.")
    book.add(it, "documented_process_event", "medium",
             f"{len(ren)} of {len(pc)} content pairs differ only in the case/sub-instance number (e.g. WF_101_13 vs "
             f"WF_101_14). Consistent with the publisher's statement that missing events were restored in the gold log, "
             f"which shifts instance numbering. A documented cleaning effect, not a data defect. Content pairing is the "
             f"recommended version mapping.",
             metrics={"n_renumbered": int(len(ren)), "n_content_pairs": int(len(pc))},
             ds_sources=SRC["sf_paper"], injection="use content pairing", ref_action="none")

    it = case("P4-SF-09", D, "both_full", "points_without_observation_attribute", "uncertain_requires_review",
              "Points without stream:observation (SM_1, SM_2).",
              n_obs=int(cov.loc["cleaned", "points_missing_observation_attr"] + cov.loc["issues", "points_missing_observation_attr"]))
    book.add(it, "plausible_normal_operation", "medium",
             f"{int(cov.loc['cleaned', 'points_missing_observation_attr']):,} cleaned and "
             f"{int(cov.loc['issues', 'points_missing_observation_attr']):,} issues points from systems SM_1/SM_2 lack the "
             f"optional stream:observation attribute; the DataStream XES extension does not make it mandatory. Kept as "
             f"their own streams; values are parsed normally.",
             ds_sources="file_inventory.csv; DataStream XES extension (Mangler et al. 2023)", ref_action="keep_eligible_provisional",
             injection="eligible (stream identified by system)")

    it = case("P4-SF-10", D, "both_full", "trailing_content_after_document", "structural_issue",
              "Trailing content after a complete XES document.", n_obs=0)
    book.add(it, "structurally_invalid", "high",
             f"72 cleaned and 22 issues files carry bytes after the closing root element. The raw point census equals the "
             f"parsed census in every one of these files, so no record is lost; the trailing bytes are serialisation "
             f"residue with no observations.", metrics={"cleaned_files": 72, "issues_files": 22},
             ds_sources="file_inventory.csv (xml_error, point_census_match)", ref_action="none",
             injection="no effect")

    it = case("P4-SF-11", D, "issues_full", "unrecoverable_records", "structural_issue",
              "Preserve 1,569,766 unrecoverable records as a coverage limitation.",
              n_obs=int(cov.loc["issues", "points_unparseable_fragments"]), action="exclude")
    book.add(it, "structurally_invalid", "high",
             f"Issues collection: {int(cov.loc['issues', 'raw_point_tags']):,} point tags = "
             f"{int(cov.loc['issues', 'points_parsed']):,} parsed + {int(cov.loc['issues', 'points_unparseable_fragments']):,} "
             f"unparseable ({cov.loc['issues', 'points_parsed'] / cov.loc['issues', 'raw_point_tags']:.3%} parsed). The "
             f"unparseable fragments are recorded as a coverage limitation and are neither reconstructed nor labelled.",
             ds_sources="coverage_reconciliation.csv; FULL_DATASET_COVERAGE_SUMMARY.csv", ref_action="exclude",
             injection="excluded")

    it = case("P4-SF-12", D, "both_full", "cleaned_version_as_ground_truth", "uncertain_requires_review",
              "May the cleaned log be treated as perfect ground truth?")
    nonvec = int(agg.loc[("cleaned", "long_exact_constant"), "sum"])
    book.add(it, "uncertain_requires_human_review", "high",
             f"No. The cleaned log still contains the overlapping/replicated duplicates (P4-SF-05), {nonvec:,} points in "
             f"long exact constants, {int(agg.loc[('cleaned', 'recording_gap'), 'size']):,} intra-event gaps (> 5x median "
             f"step), {int(agg.loc[('cleaned', 'NaT_value_token'), 'sum']):,} NaT value tokens and the 14 re-attributed "
             f"activities (P4-SF-06). The publisher's corrections target event-level issues (missing/duplicate events, "
             f"time shifts); sensor values were not validated. Use the cleaned log as the better-structured version, with "
             f"its own screening outcome, not as verified-clean ground truth.",
             ds_sources=SRC["sf_paper"] + "; candidate_flags.parquet", ref_action="none",
             injection="cleaned log = provisional base only", human=False)

    it = case("P4-SF-13", D, "both_full", "recording_gap_definition", "uncertain_requires_review",
              "Gap definition > 5x within-event median step; no sampling specification.")
    book.add(it, "uncertain_requires_human_review", "medium",
             f"{int(agg.loc[('cleaned', 'recording_gap'), 'size']):,} cleaned / {int(agg.loc[('issues', 'recording_gap'), 'size']):,} "
             f"issues gaps by the 5x-median-step heuristic. The paper only says HBW records ~160 values/s and HW ~40; no "
             f"sampling specification exists, so the threshold stays a heuristic segment boundary (no values affected).",
             ds_sources=SRC["sf_paper"] + " Section 4", ref_action="segment_boundary", injection="segments split at gaps")


def bdg2(book: Book):
    ev = json.loads((EVID / "bdg2_phase4_evidence.json").read_text())
    q = pd.read_csv(BF / "contextual_review_queue.csv")
    D, J = "bdg2", "raw_fleet_all_types"
    for _, r in q.iterrows():
        it = case(f"bdg2_full::{r['item_id']}", D, J, r["item_id"], "uncertain_requires_review", r["question"],
                  queue="results/screening/bdg2_full/contextual_review_queue.csv")
        iid = r["item_id"]
        if iid.startswith("constant::"):
            t = iid.split("::")[1]
            c = ev["constants"][t]
            zm = c["zero_hours_by_month"]
            tot = max(sum(zm.values()), 1)
            winter = sum(v for k, v in zm.items() if int(k) in (10, 11, 12, 1, 2, 3)) / tot
            # zero-valued runs
            if t == "solar":
                zd, zc, zt = ("plausible_normal_operation", "high",
                              "Solar generation is legitimately zero at night and under snow/overcast; zero runs are expected (solar was review-only).")
            elif t == "electricity":
                zd, zc, zt = ("probable_measurement_defect", "medium",
                              f"Zero-valued whole-building electricity runs: publisher documentation says electricity 'shouldn't be absolute zero'; "
                              f"{zm.get('1', zm.get(1, 0)) / tot:.0%} of zero hours fall in January (start of record: meters "
                              f"not yet reporting, coded 0). Probable missing-data coding; publisher-cleaned mask covers "
                              f"{c['publisher_masked_share_zero_runs']:.0%} of these hours (annotation only).")
            elif t == "chilledwater":
                zd, zc, zt = ("plausible_normal_operation", "medium",
                              f"{winter:.0%} of zero chilled-water hours fall in October-March: seasonal plant shutdown, "
                              f"consistent with the publisher note that long zero runs may mean 'the system is down because of the season'.")
            else:
                zd, zc, zt = ("uncertain_requires_human_review", "low",
                              f"Zero runs spread over the year (Oct-Mar share {winter:.0%}); no-demand periods and stuck/"
                              f"non-reporting meters cannot be told apart from the data; the publisher states both explanations.")
            book.add(it, zd, zc, zt + f" ({c['zero_runs']:,} runs, {c['zero_hours']:,} h).", sub="zero_valued",
                     n_obs=c["zero_hours"], n_flags=c["zero_runs"], channels=f"{t} meters",
                     metrics={"zero_hours_by_month": zm}, ds_sources=SRC["bdg2_wiki"] + "; bdg2_constant_runs_composition.parquet",
                     ref_action="exclude" if zd == "probable_measurement_defect" else "requires_human_approval",
                     human=zd != "probable_measurement_defect" and t != "solar",
                     injection="not a clean base (zero/flat); decision H-BDG2-1")
            if c["nonzero_runs"]:
                book.add(it, "probable_measurement_defect", "medium",
                         f"{c['nonzero_runs_with_stale_signature']:,} of {c['nonzero_runs']:,} non-zero exact constant runs "
                         f"({c['nonzero_hours_with_stale_signature']:,} of {c['nonzero_hours']:,} h) are on meters whose "
                         f"non-zero values repeat so rarely that a run of that length is not expected even once in the "
                         f"record (expected count < 0.01 under the meter's own repeat rate). A non-zero hourly reading "
                         f"repeated exactly for >= 12 h is the signature of a stale or gap-filled value. The publisher's "
                         f"cleaning leaves {1 - c['publisher_masked_share_nonzero_runs']:.0%} of these hours unmasked, "
                         f"so the cleaned tables are not a substitute for this hold.",
                         sub="nonzero_stale_signature", n_obs=c["nonzero_hours_with_stale_signature"],
                         n_flags=c["nonzero_runs_with_stale_signature"], channels=f"{t} meters",
                         ds_sources="results/phase4/evidence/bdg2_constant_runs_composition.parquet",
                         uncertainties="Repeat-rate model assumes independence; coarse-resolution meters are protected by "
                                       "their own (higher) repeat rate.",
                         ref_action="exclude", injection="exclude")
                rest_h = c["nonzero_hours"] - c["nonzero_hours_with_stale_signature"]
                if rest_h:
                    book.add(it, "uncertain_requires_human_review", "low",
                             f"{c['nonzero_runs'] - c['nonzero_runs_with_stale_signature']:,} non-zero constant runs "
                             f"({rest_h:,} h) on meters that repeat values often (coarse resolution); cannot be separated "
                             f"from genuine flat load.", sub="nonzero_coarse_meter",
                             n_obs=rest_h, n_flags=c["nonzero_runs"] - c["nonzero_runs_with_stale_signature"],
                             channels=f"{t} meters", ref_action="hold_pending_human", human=True,
                             injection="keep held until H-BDG2-1")
        elif iid == "all_missing_meters":
            e = ev["empty_meters"]
            book.add(it, "structurally_invalid", "high",
                     f"{e['n']} meter columns are empty in the raw table and also in the cleaned table "
                     f"({e['all_cleaned_also_empty']}), while metadata flags all {e['metadata_flag_yes']} as present. "
                     f"Sites: {e['by_site']}; types: {e['by_type']}. No observations: keep in the inventory, exclude from "
                     f"every plan.", metrics=e, ds_sources="metadata.csv; raw and cleaned tables",
                     ref_action="exclude", injection="exclude", n_obs=0)
        elif iid == "weather_negative_codes":
            w = ev["weather_negative_precip"]
            book.add(it, "plausible_normal_operation", "high",
                     f"All negative precipitation values are exactly -1 ({w['precipDepth1HR']['n_negative']:,} in "
                     f"precipDepth1HR at {len(w['precipDepth1HR']['sites_with_negative'])} sites; "
                     f"{w['precipDepth6HR']['n_negative']:,} in precipDepth6HR at {len(w['precipDepth6HR']['sites_with_negative'])} "
                     f"sites). BDG2 weather comes from NOAA ISD-Lite (BDG2 wiki), whose format documentation states "
                     f"'Trace precipitation is coded as -1'. A documented code, not a negative depth and not a defect: it "
                     f"must be decoded (trace > 0) before numeric use. Additional finding: every positive value is an "
                     f"integer (minimum {w['precipDepth1HR']['min_positive']}, maximum 597), which matches ISD-Lite's "
                     f"scaling factor 10 (tenths of mm) rather than the wiki's 'mm' (597 mm/h would be physically "
                     f"implausible; 59.7 mm/h is not).", metrics=w,
                     ds_sources=f"{SRC['isd']}; BDG2 wiki Weather-data-collection / Weather-features",
                     domain="Rain rates of several hundred mm/h are far above observed hourly extremes (general).",
                     ref_action="none", injection="decode -1 as trace and treat values as 0.1 mm units before any use",
                     human=True)
        elif iid == "kaggle_derivative_values":
            kr = pd.read_csv(EVID / "bdg2_kaggle_unit_ratios.csv")
            book.add(it, "plausible_normal_operation", "high",
                     "Resolved: per site and meter code the kaggle/raw ratio is a constant equal to a documented unit "
                     "conversion of the BDG2 wiki table (3.41214 = kWh->kBTU, 0.28435 = kWh->tons, 3.6 = kWh->MJ, "
                     "0.00341 = kWh->mmBTU, 3.27869 = litres->lbs; 1.0 where units are kWh); "
                     f"{int((kr['share_ratio_within_0_1pct_of_median'] >= 0.99).sum())} of {len(kr)} site/meter groups have "
                     ">= 99% of rows within 0.1% of that factor. kaggle.csv is a unit-converted 2017 copy of raw rows: no "
                     "independent information. Keep excluded from screening and from reference selection (justified).",
                     metrics={"groups": kr.to_dict("records")}, ds_sources=SRC["bdg2_kaggle"] +
                     "; results/phase4/evidence/bdg2_kaggle_unit_ratios.csv", ref_action="none",
                     injection="excluded (derivative)")
        elif iid == "cleaned_vs_raw":
            book.add(it, "plausible_normal_operation", "high",
                     "Publisher wiki documents the cleaned tables: outliers (S-H-ESD), zero runs > 24 h and all electricity "
                     "zeros replaced with NaN. Observed: 1,162,747 zeros and 259,522 non-zeros masked, 0 values changed or "
                     "added - consistent with that description. The cleaned tables are a publisher annotation; they are "
                     "never used as defect labels (masked values are not 'defects') and never as clean ground truth "
                     "(they keep stale non-zero runs, see constant:: cases).", ds_sources=SRC["bdg2_wiki"],
                     ref_action="none", injection="annotation only")
        elif iid == "bdg2_full_timezone_dst":
            d = ev["dst_spring_forward_single_hour_missing"]
            book.add(it, "plausible_normal_operation", "medium",
                     f"{d['n_meter_hours']:,} single missing meter-hours on {d['n_meters']} meters fall exactly on "
                     f"2016-03-13 02:00 / 2017-03-12 02:00 (US DST spring-forward) at sites {d['sites']}: meter timestamps "
                     f"are local clock time with DST (wiki: 'local timezone'), and those empty hours do not exist on the "
                     f"local clock. The weather wiki states 'DST is ignored' for weather, so meter-weather alignment is off "
                     f"by 1 h during DST at DST-observing sites.", metrics=d, ds_sources=SRC["bdg2_wiki"],
                     ref_action="none", injection="naive hourly index acceptable; document 1-h DST misalignment with weather",
                     human=True)
    sub = pd.read_csv(P4 / "bdg2_recommended_injection_subset.csv")
    it = case("P4-BDG2-SUBSET", D, J, "recommended_injection_subset", "uncertain_requires_review",
              "Recommend a defensible injection subset.")
    s = ev["subset"]
    book.add(it, "uncertain_requires_human_review", "medium",
             f"Proposed {s['n']} meters from the {sum(s['pool_by_type'].values())}-meter pool: {s['by_type']}; "
             f"{s['n_sites']} sites (the whole pool covers only {s['pool_sites']}), {s['n_primary_uses']} primary uses, "
             f"100% at sites with >= 99% air-temperature completeness. Rule: per-type quota, round-robin across sites, "
             f"prefer an unseen primary use within each site, then provisional rank. Pool limits: hot water 2 and gas 5 "
             f"meters only; irrigation/solar none.", metrics=s,
             ds_sources="results/phase4/bdg2_recommended_injection_subset.csv", ref_action="requires_human_approval",
             injection="recommended subset (provisional)", human=True)


def section3(book: Book):
    aq = json.loads((EVID / "air_quality_row_count.json").read_text())
    it = case("P4-AQ-01", "air_quality", "full", "record_count_9357_vs_9358", "uncertain_requires_review",
              "Resolve 9,357 vs 9,358 rows.")
    book.add(it, "plausible_normal_operation", "high", aq["conclusion"], metrics=aq,
             ds_sources="air+quality.zip (CSV and XLSX); UCI page (context YAML)", ref_action="none",
             injection="no effect")
    it = case("P4-BAT-01", "batadal", "*", "llm_static_context_att_flag", "uncertain_requires_review",
              "Remove ATT_FLAG wording from the LLM-facing static context.")
    book.add(it, "plausible_normal_operation", "high",
             "Done in Phase 4: removed 'ATT_FLAG only in training files' and the 'partially labeled' / 'partial label "
             "codes' source notes, and neutralised the omission sentences from configs/contexts/batadal/"
             "llm_static_context_NO_LABELS.yaml; context_index.yaml static hash 9f9d33d3... -> ab704e37...; the "
             "pending allowlist entry was removed so any re-appearance fails validate-contexts; validate-contexts: "
             "schema OK, leakage scan OK, 0 pending. The pre-revision file is archived in results/phase4/provenance/. "
             "The upstream copy Datasets/batadal/context/llm_input_context_NO_LABELS.yaml is immutable source material "
             "and still contains the sentence - it must never be passed to an evaluated model (export only via "
             "`python -m fyp_checker export-llm-static`). Historical screening manifests keep the old static hash "
             "(their resume key is the full-context hash, which is unchanged).",
             ds_sources="configs/contexts/context_index.yaml; results/phase4/provenance/", ref_action="none",
             injection="LLM context only")
    for k, t in (("T1", "2018-04-05 14:00"), ("T2", "2018-04-21 07:00"), ("T3", "2018-05-16 11:00")):
        tr = json.loads((EVID / "penmanshiel_transitions.json").read_text())
        key = [x for x in tr if x.startswith(k)][0]
        v = tr[key]
        it = case(f"P4-PEN-{k}", "penmanshiel_wt08", "hourly_parquet", "export_regime_transition", "uncertain_requires_review",
                  f"Investigate the transition at {t}.", start=t, end=t)
        sel = {c: r for c, r in v["channels_level_change"].items() if any(s in c for s in ("Grid voltage", "Gear oil", "Drive train"))}
        book.add(it, "uncertain_requires_human_review", "high" if k != "T1" else "medium",
                 f"{v['n_level_change_ge_1_5x']} of 65 channels change level >= 1.5x across the switch; definition-bearing "
                 f"channels: {sel}; share of values on the 1/600 grid {v['median_grid600_share_before']:.3f} -> "
                 f"{v['median_grid600_share_after']:.3f}. Placebo dates show neither sqrt(3) nor ~100x factors. "
                 f"Definition/export change (not physical). Regimes kept separate; no rescaling or merging without "
                 f"upstream channel definitions."
                 + (" At this switch weather also changed, so several weather-driven channels moved too." if k == "T1" else ""),
                 metrics=v, ds_sources="results/phase4/evidence/penmanshiel_transitions.csv; " + SRC["pen_readme"],
                 ref_action="regime_boundary", human=(k == "T3"),
                 injection="affected channels within-regime only")
    rates = pd.read_csv(SCREEN / "tennessee_eastman_process/INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/fault_onset_flag_rates.csv")
    st = rates[rates["category"] == "statistical_candidate"]
    low = st[st["post_rate_per_1000"] <= 3 * 0.038]
    it = case("P4-TEP-01", "tennessee_eastman_process", "faulty_*", "fault_detectability", "uncertain_requires_review",
              "Explain why some faults are not detected.")
    book.add(it, "documented_process_event", "high",
             f"Faults at baseline statistical rate (<= 3x fault-free 0.038 per 1,000): "
             f"{sorted(set(low['job'].str[-2:].astype(int)))} across partitions ({len(low)} job partitions). IDV(3), "
             f"IDV(9), IDV(15) are widely reported as practically undetectable in TEP (the control system compensates a "
             f"D-feed temperature step/random variation and a sticking condenser-cooling valve); IDV(19) has low "
             f"reported detectability. Poor detectability is a property of these faults under closed-loop control, not "
             f"evidence of mislabelled runs. Faulty runs remain reserved; never references.",
             metrics={"low_detectability_jobs": low[["job", "post_rate_per_1000"]].to_dict("records")},
             ds_sources="fault_onset_flag_rates.csv (INTERNAL); " + SRC["tep_rieth"], domain=SRC["tep_dv"],
             ref_action="reserve_event", injection="if used as benchmarks, report that screening-level detectors do not see them")


def main():
    book = Book()
    smart_factory(book)
    bdg2(book)
    section3(book)
    out = pd.DataFrame(book.rows)
    out.to_csv(P4 / "decisions_fleet.csv", index=False)
    print(out["disposition"].value_counts().to_string(), len(out))


if __name__ == "__main__":
    main()
