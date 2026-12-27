"""Phase 4 regression tests: BATADAL static-context leakage fix, reference-segment cutting, accounting identity,
the positive-evidence rule for qualified_reference and decision-file integrity. Output-file tests skip when the
Phase 4 outputs are absent."""
from __future__ import annotations

import importlib
import sys

import pandas as pd
import pytest
import yaml

from fyp_checker.cli import validate_contexts

from conftest import CONTEXTS, EVENTS, REPO

P4 = REPO / "results" / "phase4"
sys.path.insert(0, str(REPO / "scripts" / "phase4"))

ALLOWED_DISPOSITIONS = {"confirmed_measurement_defect", "probable_measurement_defect", "documented_process_event",
                        "plausible_normal_operation", "structurally_invalid", "uncertain_requires_human_review"}
ALLOWED_STATUS = {"qualified_reference", "provisional_reference", "excluded", "reserved_process_event",
                  "requires_human_approval"}


def _needs(path):
    return pytest.mark.skipif(not path.exists(), reason=f"{path.name} not built")


# ---------------------------------------------------------------- BATADAL static context
def test_batadal_static_context_has_no_label_wording():
    text = (CONTEXTS / "batadal" / "llm_static_context_NO_LABELS.yaml").read_text(encoding="utf-8")
    low = text.lower()
    for term in ("att_flag", "partially labeled", "partially_labeled", "attack-free", "attack free"):
        assert term not in low, term


def test_context_index_hash_matches_batadal_static_context():
    import hashlib
    idx = yaml.safe_load((CONTEXTS / "context_index.yaml").read_text(encoding="utf-8"))
    p = CONTEXTS / "batadal" / "llm_static_context_NO_LABELS.yaml"
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    assert h in yaml.safe_dump(idx), "context_index.yaml does not pin the current BATADAL static-context hash"


def test_validate_contexts_has_no_pending_allowlist_entries():
    allow = yaml.safe_load((CONTEXTS / "leakage_allowlist.yaml").read_text(encoding="utf-8")) or {}
    entries = allow.get("entries", allow if isinstance(allow, list) else []) or []
    assert not [e for e in entries if isinstance(e, dict) and "pending" in str(e.get("status", "")).lower()]
    assert validate_contexts(CONTEXTS, EVENTS) == []


# ---------------------------------------------------------------- cut()
def test_cut_splits_and_trims_segments():
    brc = importlib.import_module("build_reference_candidates")
    seg = pd.Series({"start_row_id": 10, "end_row_id": 30})
    assert brc.cut(seg, [], 1) == [(10, 30)]
    assert brc.cut(seg, [(15, 17)], 1) == [(10, 14), (18, 30)]
    assert brc.cut(seg, [(0, 12), (28, 40)], 1) == [(13, 27)]
    assert brc.cut(seg, [(0, 100)], 1) == []
    assert brc.cut(seg, [(31, 40), (0, 9)], 1) == [(10, 30)]
    assert brc.cut(seg, [(15, 15), (20, 20)], 1) == [(10, 14), (16, 19), (21, 30)]


def test_only_positive_evidence_partitions_can_qualify():
    brc = importlib.import_module("build_reference_candidates")
    qualifying = {k for k, v in brc.POLICY.items() if v[0]}
    assert qualifying == {("tennessee_eastman_process", "fault_free_training"),
                          ("tennessee_eastman_process", "fault_free_testing"),
                          ("batadal", "train1_attack_free"), ("household_electric_power", "full")}
    assert brc.POLICY[("bdg2", "raw_electricity_pilot15")][1] == "requires_human_approval"


@_needs(P4 / "final_reference_candidates_full.parquet")
def test_reference_candidates_respect_policy():
    brc = importlib.import_module("build_reference_candidates")
    s = pd.read_parquet(P4 / "final_reference_candidates_full.parquet")
    assert set(s["status"]) <= ALLOWED_STATUS
    q = s[s["status"] == "qualified_reference"]
    allowed = {k for k, v in brc.POLICY.items() if v[0]}
    assert set(map(tuple, q[["dataset", "job"]].drop_duplicates().to_numpy())) <= allowed
    # household qualified segments carry no physical-check violation
    hh = q[q["dataset"] == "household_electric_power"]
    assert (hh["physical_check_violations"].fillna(0) == 0).all()
    # nothing from faulty TEP runs or BATADAL attack-bearing files is ever a reference
    assert not s[(s["dataset"] == "tennessee_eastman_process") & ~s["job"].str.startswith("fault_free")
                 & s["status"].isin(["qualified_reference", "provisional_reference"])].shape[0]
    assert not s[(s["dataset"] == "batadal") & (s["job"] != "train1_attack_free")
                 & s["status"].isin(["qualified_reference", "provisional_reference"])].shape[0]
    # segments only shrink in Phase 4
    seg = s[(s["granularity"] == "segment") & s["start_row_id"].notna()]  # fleet rows carry positions, not row ids
    assert (seg["end_row_id"] >= seg["start_row_id"]).all()
    assert ((seg["end_row_id"] - seg["start_row_id"] + 1) >= seg["n_points"]).all()


@_needs(P4 / "reference_accounting.csv")
def test_phase4_accounting_identity():
    acc = pd.read_csv(P4 / "reference_accounting.csv", low_memory=False)
    assert acc["identity_ok"].all()
    p4 = acc[[c for c in acc.columns if c.startswith("phase4_")]].sum(axis=1)
    assert (p4 == acc["phase3_retained"]).all()


# ---------------------------------------------------------------- decisions and registry
@_needs(REPO / "CONTEXTUAL_REVIEW_DECISIONS.csv")
def test_decisions_file_integrity():
    d = pd.read_csv(REPO / "CONTEXTUAL_REVIEW_DECISIONS.csv", low_memory=False)
    assert d["case_id"].is_unique
    assert set(d["disposition"]) <= ALLOWED_DISPOSITIONS
    assert (d["llm_visibility"] == "forbidden").all()
    assert d["evidence_summary"].notna().all() and d["confidence"].notna().all()
    assert d["human_signoff"].isna().all(), "no case may be pre-signed by the pipeline"
    # every screening-queue item has at least one decision
    q = d[d["case_source"] == "screening_queue"]
    assert q["item_id"].nunique() == 2431


@_needs(REPO / "PROCESS_EVENT_REGISTRY.csv")
def test_process_event_registry_is_forbidden_and_contains_all_documented_events():
    r = pd.read_csv(REPO / "PROCESS_EVENT_REGISTRY.csv")
    reg = pd.read_csv(REPO / "configs" / "events" / "event_registry.csv")
    assert set(reg["event_id"]) <= set(r["event_id"])
    assert (r["llm_visibility"] == "forbidden").all()
    inferred = r[r["registry_section"] == "phase4_inferred_operating_state"]
    assert inferred["evidence_level"].str.startswith("inferred").all()
