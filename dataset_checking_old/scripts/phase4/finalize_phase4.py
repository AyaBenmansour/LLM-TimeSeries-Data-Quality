"""Phase 4 finalisation: merge decisions, build PROCESS_EVENT_REGISTRY.csv and summary figures for the reports.

Reads results/phase4/decisions_from_queues.csv, results/phase4/decisions_fleet.csv, configs/events/event_registry.csv
and results/phase4/final_reference_candidates_full.parquet. Writes CONTEXTUAL_REVIEW_DECISIONS.csv,
PROCESS_EVENT_REGISTRY.csv and results/phase4/phase4_summary.json. Nothing upstream is modified.
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p4lib import P4, ROOT  # noqa: E402


def main():
    q = pd.read_csv(P4 / "decisions_from_queues.csv", low_memory=False)
    f = pd.read_csv(P4 / "decisions_fleet.csv", low_memory=False)
    d = pd.concat([q, f], ignore_index=True)
    d.insert(1, "case_source", ["screening_queue"] * len(q) + ["collection_or_section3"] * len(f))
    d["llm_visibility"] = "forbidden"  # contains real-event labels and reviewer findings
    assert d["case_id"].is_unique
    d.to_csv(ROOT / "CONTEXTUAL_REVIEW_DECISIONS.csv", index=False)

    # ---------------------------------------------------------------- process event registry
    reg = pd.read_csv(ROOT / "configs/events/event_registry.csv")
    reg.insert(1, "registry_section", "documented_publisher_event")
    reg["phase4_review"] = "confirmed as documented process/security event; reserved; never sensor-corruption ground truth"
    reg["phase4_case"] = reg["event_id"].map(lambda e: ";".join(d.loc[d["original_rule"] == f"documented_event:{e}", "case_id"]))
    inferred = []
    pick = d[(d["disposition"] == "plausible_normal_operation") &
             d["original_rule"].isin(["six_loads_simultaneously_zero", "low_power_in_strong_wind_operating_mode"])]
    for r in pick.itertuples(index=False):
        inferred.append({"event_id": f"p4_{r.case_id}", "registry_section": "phase4_inferred_operating_state",
                         "dataset": r.dataset, "job": r.job, "group_id": r.group_id, "start": r.start_time,
                         "end": r.end_time, "end_inclusive": r.end_time,
                         "event_type": "de-energised transformer (outage)" if r.original_rule.startswith("six")
                         else "turbine stopped/idling in wind (stop, maintenance or curtailment)",
                         "affected_channels": r.channels, "source": "Phase 4 cross-channel evidence (no operator log)",
                         "source_locator": r.case_id, "evidence_level": "inferred_from_data_not_documented",
                         "llm_visibility": "forbidden",
                         "notes": "Inferred operating state, NOT a documented event; listed so it is not mistaken for a sensor defect.",
                         "phase4_review": r.disposition, "phase4_case": r.case_id})
    tep6 = d[(d["dataset"] == "tennessee_eastman_process") & (d["original_rule"] == "long_exact_constant")]
    for r in tep6.itertuples(index=False):
        inferred.append({"event_id": f"p4_{r.case_id}", "registry_section": "phase4_inferred_operating_state",
                         "dataset": r.dataset, "job": r.job, "group_id": "<multiple runs>", "start": r.start_time,
                         "end": r.end_time, "end_inclusive": r.end_time,
                         "event_type": "simulated plant shutdown/freeze after fault (inside documented fault interval)",
                         "affected_channels": "<multiple>", "source": "Phase 4 flag analysis", "source_locator": r.case_id,
                         "evidence_level": "inferred_within_documented_event", "llm_visibility": "forbidden",
                         "notes": "Sub-state of the documented fault interval.", "phase4_review": r.disposition,
                         "phase4_case": r.case_id})
    out = pd.concat([reg, pd.DataFrame(inferred)], ignore_index=True)
    out.to_csv(ROOT / "PROCESS_EVENT_REGISTRY.csv", index=False)

    # ---------------------------------------------------------------- summary figures
    seg = pd.read_parquet(P4 / "final_reference_candidates_full.parquet")
    segs = seg[seg["granularity"] == "segment"]
    acc = pd.read_csv(P4 / "reference_accounting.csv", low_memory=False)
    s = {
        "n_cases": int(len(d)), "n_queue_items": int(q["item_id"].nunique()), "n_queue_cases": int(len(q)),
        "n_collection_cases": int(len(f)),
        "disposition_counts": d["disposition"].value_counts().to_dict(),
        "disposition_by_dataset": d.groupby(["dataset", "disposition"]).size().unstack(fill_value=0).to_dict("index"),
        "confidence_counts": d["confidence"].value_counts().to_dict(),
        "human_decision_cases": int(d["requires_human_decision"].sum()),
        "segments_by_status": segs.groupby(["interval_type", "status"]).agg(
            n=("n_points", "size"), points=("n_points", "sum")).reset_index().to_dict("records"),
        "segments_by_dataset_status": segs[segs["interval_type"] == "per_channel"].groupby(["dataset", "job", "status"]).agg(
            n=("n_points", "size"), points=("n_points", "sum"), median_len=("n_points", "median")).reset_index().to_dict("records"),
        "accounting_identity_ok": bool(acc["identity_ok"].all()), "accounting_rows": int(len(acc)),
        "accounting_by_dataset": acc.groupby("dataset")[[c for c in acc.columns if c.startswith(("n_original", "phase"))]].sum().to_dict("index"),
        "registry_rows": {"documented": int(len(reg)), "phase4_inferred": int(len(inferred))},
    }
    (P4 / "phase4_summary.json").write_text(json.dumps(s, indent=1, default=str))
    print(json.dumps({k: s[k] for k in ("n_cases", "n_queue_items", "disposition_counts", "human_decision_cases",
                                         "registry_rows", "accounting_identity_ok")}, indent=1))
    for r in s["segments_by_status"]:
        print(r)


if __name__ == "__main__":
    main()
