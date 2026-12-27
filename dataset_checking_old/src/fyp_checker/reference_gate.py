"""Fail-closed, human-signed interval export for subsequent controlled injection.

This is a *staging gate*, not a modification of the injector: the injector must
consume ONLY this approved export when integrated in the next project phase.
Neither a Phase-3 provisional segment nor a Phase-4 policy-derived
``qualified_reference`` status replaces a named human approval.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

IDENTITY_FIELDS = ("dataset", "job", "group_id", "channel", "channel_set", "interval_type",
                   "start_row_id", "end_row_id", "n_points", "status", "injection_target_role")
APPROVAL_FIELDS = ("candidate_sha256", "decision", "reviewer", "approved_on", "evidence")
ALLOWED_STATUS = {"qualified_reference", "provisional_reference"}


def candidate_sha256(row: dict) -> str:
    """Pin the exact context, channel(s), row bounds, and Phase-4 status."""
    obj = {key: str(row.get(key, "") or "").strip() for key in IDENTITY_FIELDS}
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _load_rows(path: Path) -> tuple[list[dict], list[str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        if not r.fieldnames:
            raise ValueError(f"Empty CSV header: {path}")
        return list(r), list(r.fieldnames)


def prepare_approval_template(candidates: Path, output: Path, limit: int | None = None) -> int:
    """Generate an unsigned template; never fabricate reviewer decisions."""
    rows, cols = _load_rows(candidates)
    missing = set(IDENTITY_FIELDS) - set(cols)
    if missing:
        raise ValueError(f"Candidate CSV is missing required fields: {sorted(missing)}")
    out = []
    for row in rows:
        if row.get("status") not in ALLOWED_STATUS or row.get("injection_target_role") != "target":
            continue
        out.append({"candidate_sha256": candidate_sha256(row), "decision": "", "reviewer": "",
                    "approved_on": "", "evidence": "", "dataset": row["dataset"], "job": row["job"],
                    "channel": row["channel"], "start_time": row.get("start_time", ""),
                    "end_time": row.get("end_time", "")})
        if limit is not None and len(out) >= limit:
            break
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[*APPROVAL_FIELDS, "dataset", "job", "channel", "start_time", "end_time"])
        w.writeheader()
        w.writerows(out)
    return len(out)


def export_approved_intervals(candidates: Path, approvals: Path, output: Path) -> int:
    """Export exactly and only individually approved intervals; fail on stale/ambiguous approvals.

    This refuses broad approvals, missing evidence, altered candidate identities,
    duplicated approval entries, non-target roles and excluded/reserved segments.
    """
    rows, fields = _load_rows(candidates)
    missing = set(IDENTITY_FIELDS) - set(fields)
    if missing:
        raise ValueError(f"Candidate CSV is missing required fields: {sorted(missing)}")
    by_id: dict[str, dict] = {}
    for row in rows:
        digest = candidate_sha256(row)
        if digest in by_id:
            raise ValueError(f"Duplicate candidate identity: {digest}")
        by_id[digest] = row
    signed, approval_fields = _load_rows(approvals)
    missing = set(APPROVAL_FIELDS) - set(approval_fields)
    if missing:
        raise ValueError(f"Approval CSV is missing fields: {sorted(missing)}")
    allowed = []
    seen = set()
    for entry in signed:
        if not any((entry.get(k) or "").strip() for k in APPROVAL_FIELDS):
            continue  # unsigned template row
        if entry.get("decision", "").strip() != "approved_for_injection":
            continue  # explicitly rejected/undecided decisions do not authorize usage
        key = entry["candidate_sha256"].strip()
        if not key or key not in by_id:
            raise ValueError(f"Unknown/stale approval candidate hash: {key}")
        if key in seen:
            raise ValueError(f"Multiple approvals for the same candidate: {key}")
        seen.add(key)
        for k in ("reviewer", "approved_on", "evidence"):
            if not entry.get(k, "").strip():
                raise ValueError(f"Approval {key} missing {k}")
        row = by_id[key]
        if row.get("status") not in ALLOWED_STATUS or row.get("injection_target_role") != "target":
            raise ValueError(f"Approval {key} references an ineligible segment")
        allowed.append({**row, "approval_sha256": key, "approved_by": entry["reviewer"].strip(),
                        "approved_on": entry["approved_on"].strip(),
                        "approval_evidence": entry["evidence"].strip()})
    if not allowed:
        raise ValueError("No valid human-approved injection intervals; refusing to export")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=[*fields, "approval_sha256", "approved_by", "approved_on",
                                         "approval_evidence"], extrasaction="ignore")
        w.writeheader()
        w.writerows(allowed)
    return len(allowed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "verify"):
        p = sub.add_parser(command)
        p.add_argument("--candidates", type=Path, required=True)
        p.add_argument("--output", type=Path, required=True)
        if command == "prepare":
            p.add_argument("--limit", type=int, default=100)
        else:
            p.add_argument("--approvals", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "prepare":
        count = prepare_approval_template(args.candidates, args.output, args.limit)
        print(f"Created {count} UNSIGNED approval template rows: {args.output}")
    else:
        count = export_approved_intervals(args.candidates, args.approvals, args.output)
        print(f"Exported {count} explicitly approved intervals: {args.output}")


if __name__ == "__main__":
    main()
