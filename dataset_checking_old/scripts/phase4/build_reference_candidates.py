"""Phase 4 reference qualification (Section 4) and final deliverable tables.

Starts from the screening candidate segments (results/screening/**, read-only) and applies the Phase 4 decisions:
  * flag-level actions from results/phase4/interval_actions.csv (exclude / requires_human_approval / hold);
  * dataset policies recorded below (POLICY), including positive verification evidence where it exists.
No hold was released in Phase 4, so existing segments can only shrink, never grow.

Status vocabulary (exclusive per interval):
  qualified_reference        segment with no candidate of any kind inside, after Phase 4 exclusions, in a partition
                             with POSITIVE verification evidence (POLICY) - never "verified clean" by absence of flags
  provisional_reference      surviving segment without positive verification evidence or with statistical/uncertain
                             candidates kept inside
  excluded                   removed: invalid, held defects, Phase 4 exclusions, too short after cutting
  reserved_process_event     documented events (registry) - kept for separate event evaluation
  requires_human_approval    intervals/partitions whose use depends on a decision in HUMAN_APPROVAL_REQUIRED.md

Outputs:
  FINAL_REFERENCE_CANDIDATES.csv                  segment rows (52 screening jobs) + aggregate rows for the BDG2
                                                  fleet and the Smart Factory complete collections
  results/phase4/final_reference_candidates_full.parquet   every segment incl. BDG2 fleet and SF collections
  results/phase4/reference_accounting.csv         observation accounting per dataset/job/channel
  PROCESS_EVENT_REGISTRY.csv                      documented events + Phase 4 process-state findings
  CONTEXTUAL_REVIEW_DECISIONS.csv                 merged decisions (queues + fleet/collection cases)
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from p4lib import P4, ROOT, SCREEN, load_job, read_csv_safe  # noqa: E402

POLICY = {
    # (dataset, job) -> (positive_evidence or None, partition_status_override or None, note)
    ("tennessee_eastman_process", "fault_free_training"): (
        "Publisher-generated fault-free simulation runs (Rieth et al. 2017, faultNumber 0); no faults by construction.", None, ""),
    ("tennessee_eastman_process", "fault_free_testing"): (
        "Publisher-generated fault-free simulation runs (Rieth et al. 2017, faultNumber 0); no faults by construction.", None, ""),
    ("batadal", "train1_attack_free"): (
        "Publisher states dataset03 contains no attacks (BATADAL data page); EPANET simulation.", None, ""),
    ("household_electric_power", "full"): ("PHYSICAL_CHECKS", None, ""),
    ("bdg2", "raw_electricity_pilot15"): (
        None, "requires_human_approval", "Pilot meter set is provisional (collaborator list absent; H-BDG2-2)."),
}
TEP_CONTEXT_ONLY = {f"xmv_{i}" for i in range(1, 12)} | {"xmeas_37"}


def target_role(dataset: str, channel: str) -> str:
    c = str(channel)
    if dataset == "tennessee_eastman_process" and c in TEP_CONTEXT_ONLY:
        return "context_only"
    if dataset == "penmanshiel_wt08" and ("Power factor" in c):
        return "not_recommended_target"
    if dataset == "penmanshiel_wt08" and any(s in c for s in ("Grid voltage", "Gear oil", "Drive train")):
        return "within_regime_only"
    if dataset == "penmanshiel_wt08" and c.startswith("Wind speed Sensor 1, M"):
        return "not_recommended_target"
    if dataset == "metropt3" and c == "COMP":
        return "target_with_caution"
    return "target"


# ------------------------------------------------------------------------------------------ helpers
def cut(seg: pd.Series, excl: list[tuple[int, int]], min_points: int):
    """Remove excluded row-id ranges from one segment; return surviving pieces and removed count."""
    a, b = int(seg["start_row_id"]), int(seg["end_row_id"])
    pieces = [(a, b)]
    for x0, x1 in excl:
        nxt = []
        for p0, p1 in pieces:
            if x1 < p0 or x0 > p1:
                nxt.append((p0, p1))
                continue
            if p0 < x0:
                nxt.append((p0, x0 - 1))
            if x1 < p1:
                nxt.append((x1 + 1, p1))
        pieces = nxt
    return pieces


def household_checks(job_rows: pd.DataFrame) -> dict:
    """Per-row physical consistency for the household data: (1) sub-meter energy <= total energy + 1.5 Wh,
    (2) apparent power V*I >= active power P (I quantised to 0.2 A, tolerance one quantum)."""
    L = load_job("household_electric_power", "full")
    df = L.df
    P = df["Global_active_power"].to_numpy(float)
    S = (df["Sub_metering_1"] + df["Sub_metering_2"] + df["Sub_metering_3"]).to_numpy(float)
    V = df["Voltage"].to_numpy(float)
    Ia = df["Global_intensity"].to_numpy(float)
    ok1 = (P * 1000 / 60 - S) >= -1.5
    ok2 = (V * (Ia + 0.2) / 1000) >= P
    bad = ~(ok1 & ok2)
    cum = np.r_[0, np.cumsum(bad)]
    rid = df["__row_id__"].to_numpy()
    pos = {int(r): i for i, r in enumerate(rid)}
    return {"cum": cum, "pos": pos, "n_bad_identity": int((~ok1).sum()), "n_bad_apparent": int((~ok2).sum())}


# --------------------------------------------------------------------------------------- main build
def main():
    acts = read_csv_safe(P4 / "interval_actions.csv")
    excl_acts = acts[acts["phase4_action"].isin(["exclude"])]
    appr_acts = acts[acts["phase4_action"].isin(["requires_human_approval", "hold_pending_human"])]
    seg_rows, acc_rows = [], []
    hh = None
    for f in sorted(glob.glob(str(SCREEN / "*" / "*" / "candidate_reference_intervals_per_channel.csv"))):
        dataset, job = Path(f).parts[-3], Path(f).parts[-2]
        segs = read_csv_safe(f)
        summ = read_csv_safe(Path(f).parent / "channel_summary.csv")
        pol = POLICY.get((dataset, job), (None, None, ""))
        if dataset == "household_electric_power" and hh is None:
            hh = household_checks(segs)
        mp = {(str(r.group_id), str(r.channel)): int(r.min_points) for r in summ.itertuples()} if len(summ) else {}
        ex = excl_acts[(excl_acts["dataset"] == dataset) & (excl_acts["job"] == job)]
        for s in segs.itertuples(index=False):
            s = pd.Series(s._asdict())
            key = (str(s["group_id"]), str(s["channel"]))
            mpts = mp.get(key, 24)
            ch_ex = ex[(ex["group_id"].astype(str) == key[0]) &
                       ((ex["channel"].astype(str) == key[1]) | ex["channel"].astype(str).str.startswith("<all"))]
            rng = [(int(r.start_row_id), int(r.end_row_id)) for r in ch_ex.itertuples()]
            pieces = cut(s, rng, mpts) if rng else [(int(s["start_row_id"]), int(s["end_row_id"]))]
            removed = int(s["n_points"]) - sum(p1 - p0 + 1 for p0, p1 in pieces)
            for k, (p0, p1) in enumerate(pieces):
                n = p1 - p0 + 1
                rec = {"dataset": dataset, "job": job, "group_id": key[0], "channel": key[1], "channel_set": "",
                       "interval_type": "per_channel", "granularity": "segment",
                       "start_row_id": p0, "end_row_id": p1, "n_points": n,
                       "start_time": s["start_time"] if p0 == int(s["start_row_id"]) else None,
                       "end_time": s["end_time"] if p1 == int(s["end_row_id"]) else None,
                       "phase3_segment": f"{s['start_row_id']}-{s['end_row_id']}", "phase4_cut": bool(rng and len(pieces) != 1 or removed),
                       "n_statistical_review_inside_phase3": int(s["n_statistical_review_inside"]),
                       "n_uncertain_review_inside_phase3": int(s["n_uncertain_review_inside"]),
                       "injection_target_role": target_role(dataset, key[1])}
                if n < mpts:
                    rec.update(status="excluded", status_reason=f"shorter than min_points={mpts} after Phase 4 cut")
                elif pol[1]:
                    rec.update(status=pol[1], status_reason=pol[2])
                else:
                    clean_inside = (rec["n_statistical_review_inside_phase3"] == 0 and rec["n_uncertain_review_inside_phase3"] == 0
                                    and not rec["phase4_cut"])
                    ev = pol[0]
                    if ev == "PHYSICAL_CHECKS":
                        i0, i1 = hh["pos"][p0], hh["pos"][p1]
                        nbad = int(hh["cum"][i1 + 1] - hh["cum"][i0])
                        rec["physical_check_violations"] = nbad
                        ev = ("Household identities hold on every row: sub-meter energy <= total + 1.5 Wh and apparent >= "
                              "active power (UCI attribute definitions)") if nbad == 0 else None
                    if clean_inside and ev:
                        rec.update(status="qualified_reference", status_reason=ev)
                    else:
                        why = []
                        if not clean_inside:
                            why.append("candidates kept inside" if not rec["phase4_cut"] else "cut by Phase 4 exclusion")
                        if not ev:
                            why.append("no independent positive verification available for this partition")
                        rec.update(status="provisional_reference", status_reason="; ".join(why))
                seg_rows.append(rec)
            acc_rows.append({"dataset": dataset, "job": job, "group_id": key[0], "channel": key[1],
                             "phase3_retained": int(s["n_points"]), "phase4_removed_by_exclusion": removed})
        # multivariate
        mv = read_csv_safe(Path(f).parent / "candidate_reference_intervals_multivariate.csv")
        for m in mv.itertuples(index=False):
            m = pd.Series(m._asdict())
            hit = ex[(ex["group_id"].astype(str) == str(m["group_id"])) &
                     (ex["start_row_id"] <= m["end_row_id"]) & (ex["end_row_id"] >= m["start_row_id"])]
            rec = {"dataset": dataset, "job": job, "group_id": str(m["group_id"]), "channel": "",
                   "channel_set": m["channel_set"], "interval_type": "multivariate_aligned", "granularity": "segment",
                   "start_row_id": int(m["start_row_id"]), "end_row_id": int(m["end_row_id"]),
                   "n_points": int(m["n_points"]), "start_time": m["start_time"], "end_time": m["end_time"],
                   "phase3_segment": f"{m['start_row_id']}-{m['end_row_id']}", "phase4_cut": bool(len(hit)),
                   "n_statistical_review_inside_phase3": int(m["n_rows_with_statistical_review"]),
                   "n_uncertain_review_inside_phase3": None, "injection_target_role": "multivariate"}
            if len(hit):
                rec.update(status="excluded", status_reason=f"overlaps {len(hit)} Phase 4 exclusion(s); re-derive from per-channel pieces")
            elif pol[1]:
                rec.update(status=pol[1], status_reason=pol[2])
            elif rec["n_statistical_review_inside_phase3"] == 0 and pol[0] and pol[0] != "PHYSICAL_CHECKS":
                rec.update(status="qualified_reference", status_reason=pol[0])
            elif rec["n_statistical_review_inside_phase3"] == 0 and pol[0] == "PHYSICAL_CHECKS":
                i0, i1 = hh["pos"][rec["start_row_id"]], hh["pos"][rec["end_row_id"]]
                nbad = int(hh["cum"][i1 + 1] - hh["cum"][i0])
                rec["physical_check_violations"] = nbad
                rec.update(status="qualified_reference" if nbad == 0 else "provisional_reference",
                           status_reason="Household identities hold on every row" if nbad == 0 else "identity violations inside")
            else:
                rec.update(status="provisional_reference",
                           status_reason="statistical candidates inside or no positive verification for this partition")
            seg_rows.append(rec)
    # intervals that require approval or are reserved/excluded by Phase 4 decisions (outside segments)
    for a in appr_acts.itertuples(index=False):
        seg_rows.append({"dataset": a.dataset, "job": a.job, "group_id": a.group_id, "channel": a.channel,
                         "interval_type": "held_interval", "granularity": "interval", "start_row_id": a.start_row_id,
                         "end_row_id": a.end_row_id, "n_points": a.n_observations, "start_time": a.start_time,
                         "end_time": a.end_time, "status": "requires_human_approval",
                         "status_reason": f"Phase 4 case {a.case_id} ({a.rule})", "injection_target_role": "n/a"})
    for a in acts[acts["phase4_action"] == "reserve_event"].itertuples(index=False):
        seg_rows.append({"dataset": a.dataset, "job": a.job, "group_id": a.group_id, "channel": a.channel,
                         "interval_type": "documented_event", "granularity": "interval", "start_row_id": a.start_row_id,
                         "end_row_id": a.end_row_id, "n_points": a.n_observations, "start_time": a.start_time,
                         "end_time": a.end_time, "status": "reserved_process_event",
                         "status_reason": f"{a.rule} (registry)", "injection_target_role": "n/a"})
    out = pd.DataFrame(seg_rows)
    out = pd.concat([out, bdg2_fleet(), smart_factory_full()], ignore_index=True)
    out.to_parquet(P4 / "final_reference_candidates_full.parquet", index=False)
    csv = out[~((out["dataset"] == "bdg2") & (out["job"] == "raw_fleet_all_types") & (out["granularity"] == "segment")
                & (~out["recommended_subset"].fillna(False).astype(bool)))]
    csv = csv[~((csv["dataset"] == "smart_factory_iot") & (csv["job"].str.endswith("_full")) & (csv["granularity"] == "segment"))]
    csv.to_csv(ROOT / "FINAL_REFERENCE_CANDIDATES.csv", index=False)
    accounting(out, pd.DataFrame(acc_rows))
    print(out.groupby(["dataset", "interval_type", "status"]).agg(n=("n_points", "size"), pts=("n_points", "sum")).to_string())


def bdg2_fleet() -> pd.DataFrame:
    seg = pd.read_parquet(SCREEN / "bdg2_full/candidate_reference_segments.parquet")
    sub = pd.read_csv(P4 / "bdg2_recommended_injection_subset.csv")[["meter_type", "meter_id"]]
    sub["recommended_subset"] = True
    seg = seg.merge(sub, on=["meter_type", "meter_id"], how="left")
    seg["recommended_subset"] = seg["recommended_subset"].fillna(False).astype(bool)
    out = pd.DataFrame({
        "dataset": "bdg2", "job": "raw_fleet_all_types", "group_id": seg["meter_type"], "channel": seg["meter_id"],
        "interval_type": "per_channel", "granularity": "segment", "start_row_id": seg["start_row_id"],
        "end_row_id": seg["end_row_id"], "n_points": seg["n_points"], "start_time": seg["start_time"].astype(str),
        "end_time": seg["end_time"].astype(str), "n_statistical_review_inside_phase3": seg["n_statistical_review_inside"],
        "n_uncertain_review_inside_phase3": seg["n_uncertain_review_inside"], "recommended_subset": seg["recommended_subset"],
        "injection_target_role": "target"})
    out["status"] = np.where(out["recommended_subset"], "provisional_reference", "requires_human_approval")
    out["status_reason"] = np.where(out["recommended_subset"],
                                    "recommended subset member; no positive verification (publisher cleaning is an annotation)",
                                    "outside the recommended subset; fleet use pending H-BDG2-2")
    agg = out.groupby(["group_id", "status"]).agg(n_points=("n_points", "sum"), n_segments=("n_points", "size")).reset_index()
    rows = [{"dataset": "bdg2", "job": "raw_fleet_all_types", "group_id": r.group_id, "channel": "<all meters of type>",
             "interval_type": "per_channel", "granularity": "aggregate", "n_points": int(r.n_points),
             "n_segments": int(r.n_segments), "status": r.status,
             "status_reason": "aggregate of fleet segments (details: results/phase4/final_reference_candidates_full.parquet)"}
            for r in agg.itertuples()]
    return pd.concat([out, pd.DataFrame(rows)], ignore_index=True)


def smart_factory_full() -> pd.DataFrame:
    seg = pd.read_parquet(SCREEN / "smart_factory_iot_full/candidate_reference_segments.parquet")
    out = pd.DataFrame({
        "dataset": "smart_factory_iot", "job": seg["version"] + "_full", "group_id": seg["file"],
        "channel": seg["stream_id"], "interval_type": "per_channel", "granularity": "segment",
        "n_points": seg["n_points"], "start_time": seg["start_time"].astype(str), "end_time": seg["end_time"].astype(str),
        "n_uncertain_review_inside_phase3": seg["n_constant_review_inside"], "injection_target_role": seg["kind"]})
    issues = seg["version"] == "issues"
    out["status"] = np.where(issues, "excluded", "provisional_reference")
    out["status_reason"] = np.where(
        issues, "issues version = publisher quality-issue benchmark; never a clean base (P4-SF-03/04/12)",
        "cleaned log is not verified ground truth (P4-SF-12); exact duplicates must be collapsed first (P4-SF-05)")
    agg = out.groupby(["job", "injection_target_role", "status"]).agg(
        n_points=("n_points", "sum"), n_segments=("n_points", "size")).reset_index()
    rows = [{"dataset": "smart_factory_iot", "job": r.job, "group_id": "<all files>", "channel": f"<{r.injection_target_role} streams>",
             "interval_type": "per_channel", "granularity": "aggregate", "n_points": int(r.n_points),
             "n_segments": int(r.n_segments), "status": r.status, "injection_target_role": r.injection_target_role,
             "status_reason": "aggregate of collection segments (details: results/phase4/final_reference_candidates_full.parquet)"}
            for r in agg.itertuples()]
    return pd.concat([out, pd.DataFrame(rows)], ignore_index=True)


def accounting(out: pd.DataFrame, acc: pd.DataFrame):
    """Observation accounting per dataset/job/channel: Phase 3 channel_summary categories + Phase 4 split of the
    retained (segment) observations. Identity: phase3_retained = qualified + provisional + approval + phase4_excluded."""
    rows = []
    seg = out[(out["granularity"] == "segment") & (out["interval_type"] == "per_channel")]
    for f in sorted(glob.glob(str(SCREEN / "*" / "*" / "channel_summary.csv"))):
        dataset, job = Path(f).parts[-3], Path(f).parts[-2]
        if dataset.endswith("_full"):  # collection runs are accounted in their own coverage reconciliation
            continue
        cs = read_csv_safe(f)
        if not len(cs):
            continue
        cs = cs[~cs["channel"].astype(str).str.startswith("[set]")]  # channel-set rows overlap by design
        s = seg[(seg["dataset"] == dataset) & (seg["job"] == job)]
        piv = s.groupby(["group_id", "channel", "status"])["n_points"].sum().unstack(fill_value=0)
        for r in cs.itertuples(index=False):
            k = (str(r.group_id), str(r.channel))
            p = piv.loc[k] if k in piv.index else pd.Series(dtype=float)
            q, pr = int(p.get("qualified_reference", 0)), int(p.get("provisional_reference", 0))
            ap, ex = int(p.get("requires_human_approval", 0)), int(p.get("excluded", 0))
            retained = int(r.n_retained_in_segments)
            removed = retained - (q + pr + ap + ex)
            rows.append({"dataset": dataset, "job": job, "group_id": k[0], "channel": k[1],
                         "n_original": int(r.n_original), "phase3_invalid": int(r.n_invalid_total),
                         "phase3_held": int(r.n_provisional_hold), "phase3_reserved_event": int(r.n_reserved_documented_event),
                         "phase3_not_reference_split": int(r.n_not_reference_split),
                         "phase3_short_excluded": int(r.n_short_interval_excluded), "phase3_retained": retained,
                         "phase4_qualified": q, "phase4_provisional": pr, "phase4_requires_approval": ap,
                         "phase4_excluded_short_after_cut": ex, "phase4_removed_by_exclusion": removed,
                         "identity_ok": (int(r.n_invalid_total) + int(r.n_provisional_hold) + int(r.n_reserved_documented_event)
                                         + int(r.n_not_reference_split) + int(r.n_short_interval_excluded) + retained
                                         == int(r.n_original)) and removed >= 0})
    a = pd.DataFrame(rows)
    a.to_csv(P4 / "reference_accounting.csv", index=False)
    print("accounting rows", len(a), "identity ok", bool(a["identity_ok"].all()))


if __name__ == "__main__":
    main()
