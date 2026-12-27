"""Create or update a reviewer's decisions file: reviews/decisions_<name>.csv

    python make_decisions_file.py aya            (or double-click FYP_tools.bat, option 4)

1. Collects every review item of the datasets checked on this computer
   (results/screening/<dataset>/<job>/contextual_review_queue.csv).
2. If reviews/decisions_<name>.csv already exists, it is read and repaired first:
   - a file saved by Excel (';' separator, other encoding, dates rewritten) is read correctly;
   - a date that Excel rewrote (other format, seconds lost) or an emptied cell is restored from
     the review item (matched by item_id); a period changed on purpose (a proper
     YYYY-MM-DD HH:MM:SS time) is kept;
   - decision words are checked; a decided line without a decision_date gets the current time.
   Your decisions are never deleted or changed.
3. Adds the review items that are not in the file yet, with an empty decision.
   Items already decided in someone else's decisions file are not added (use --all to add them).
4. Writes the file back (UTF-8, ',' separator) and prints how many items are still to decide.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results" / "screening"
REVIEWS = HERE / "reviews"

COLUMNS = ["item_id", "dataset", "job", "rule", "channels", "start_time", "end_time", "reviewer_decision",
           "defect_type", "decision_evidence", "reviewer", "decision_date", "proposed_disposition",
           "observation", "question_for_reviewer"]
FROM_QUEUE = ["dataset", "job", "rule", "channels", "start_time", "end_time"]
DECISIONS = {
    "confirmed_measurement_defect": "real defect: the data is wrong here (labelled as a real defect)",
    "structurally_invalid": "invalid data (impossible values, broken time axis)",
    "plausible_normal_operation": "normal: nothing wrong, the flag is a false alarm",
    "documented_process_event": "real event written in the publisher's documents (e.g. a reported failure)",
    "observed_process_event": "real event seen in the data, not documented (e.g. a shutdown)",
    "boundary": "a break that is not data loss (e.g. a DST hour that does not exist): cut in A, not a defect in B",
}
# Optional column defect_type (only for real defects): leave empty to use the type of the rule.
DEFECT_TYPES = ("Missing Values", "Flat Line", "Point Outlier", "Burst", "Noise", "Bias", "Drift", "Scaling",
                "Timestamp", "Invalid Value")


def _excel_damaged(col: str, value: str, queue_value: str) -> bool:
    """True when a cell was only damaged by Excel (empty, or a date rewritten in another format or
    without its seconds). A period or channel list changed on purpose is never overwritten."""
    value, queue_value = value.strip(), queue_value.strip()
    if value == queue_value:
        return False
    if not value:
        return True
    if col not in ("start_time", "end_time"):
        return False
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}( \d{2}:\d{2}(:\d{2}(\.\d+)?)?)?", value):
        return False                       # a proper ISO time: keep it, even if it differs
    t = pd.to_datetime(value, dayfirst=True, errors="coerce")
    q = pd.to_datetime(queue_value, errors="coerce")
    if pd.isna(t) or pd.isna(q):
        return pd.isna(t)
    return t.floor("min") == q.floor("min")    # same moment, other format: repair


def read_any_csv(path: Path) -> pd.DataFrame:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    first = text.split("\n", 1)[0]
    sep = ";" if first.count(";") > first.count(",") else ","
    return pd.read_csv(io.StringIO(text), sep=sep, dtype=str, keep_default_na=False)


def review_items() -> pd.DataFrame:
    qs = []
    for p in sorted(RESULTS.glob("*/*/contextual_review_queue.csv")):
        q = pd.read_csv(p, dtype=str, keep_default_na=False)
        if len(q):
            qs.append(q)
    if not qs:
        return pd.DataFrame(columns=["item_id"] + FROM_QUEUE)
    return pd.concat(qs, ignore_index=True).drop_duplicates("item_id", keep="last")


def decided_elsewhere(name: str) -> set[str]:
    done = set()
    for p in REVIEWS.glob("decisions_*.csv"):
        if p.stem == f"decisions_{name}":
            continue
        try:
            d = read_any_csv(p)
        except Exception:  # noqa: BLE001
            continue
        if {"item_id", "reviewer_decision"} <= set(d.columns):
            done |= set(d.loc[d.reviewer_decision.str.strip() != "", "item_id"])
    return done


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", help="your first name in lowercase, e.g. aya")
    ap.add_argument("--all", action="store_true", help="also add items already decided by someone else")
    ap.add_argument("--datasets", nargs="*", help="only these datasets (default: all checked datasets)")
    a = ap.parse_args(argv)
    name = a.name.strip().lower()
    if not re.fullmatch(r"[a-z0-9_]+", name):
        print("The name must use only lowercase letters, digits or '_' (e.g. aya).")
        return 2
    path = REVIEWS / f"decisions_{name}.csv"
    queue = review_items()
    if a.datasets:
        queue = queue[queue.dataset.isin(a.datasets)]
    if not len(queue):
        print("No review items found. Run FYP_tools.bat (option 1) first.")
        return 1
    by_id = queue.set_index("item_id")
    now = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

    problems = []
    had_help = True
    if path.exists():
        cur = read_any_csv(path)
        had_help = {"observation", "question_for_reviewer"} <= set(cur.columns)
        for c in COLUMNS:
            if c not in cur.columns:
                cur[c] = ""
        extra = [c for c in cur.columns if c not in COLUMNS]
        cur = cur[COLUMNS + extra].copy()
        for c in ("observation", "question_for_reviewer"):   # filled again below from the queue
            m = (cur[c].str.strip() == "") & cur.item_id.isin(by_id.index)
            if c in by_id.columns:
                cur.loc[m, c] = by_id.loc[cur.loc[m, "item_id"], c].to_numpy()
        cur["reviewer_decision"] = cur["reviewer_decision"].str.strip()
        for i, r in cur.iterrows():
            if r.item_id in by_id.index:
                for c in FROM_QUEUE:
                    q = by_id.at[r.item_id, c]
                    if _excel_damaged(c, str(r[c]), str(q)):
                        cur.at[i, c] = q
            dec = r.reviewer_decision
            if dec and dec not in DECISIONS:
                problems.append(f"line {i + 2} ({r.item_id}): unknown decision {dec!r}")
            dtype = str(r.defect_type).strip()
            if dtype and dtype not in DEFECT_TYPES:
                problems.append(f"line {i + 2} ({r.item_id}): unknown defect_type {dtype!r} "
                                f"(allowed: {', '.join(DEFECT_TYPES)})")
            if dec and not str(r.decision_date).strip():
                cur.at[i, "decision_date"] = now
            if dec and not str(r.reviewer).strip():
                cur.at[i, "reviewer"] = name
    else:
        cur = pd.DataFrame(columns=COLUMNS)

    skip = set(cur.item_id) | (set() if a.all else decided_elsewhere(name))
    new = queue[~queue.item_id.isin(skip)].copy()
    if len(new):
        new["reviewer_decision"] = ""
        new["decision_evidence"] = ""
        new["reviewer"] = name
        new["decision_date"] = ""
        new["proposed_disposition"] = new.get("category", "")
        for c in COLUMNS:
            if c not in new.columns:
                new[c] = ""
        cur = pd.concat([cur, new[COLUMNS]], ignore_index=True)

    if not had_help and not len(new):          # a finished file without the help columns: keep it as is
        cur = cur.drop(columns=["observation", "question_for_reviewer"])
    REVIEWS.mkdir(exist_ok=True)
    cur.to_csv(path, index=False, quoting=csv.QUOTE_MINIMAL, encoding="utf-8")

    todo = cur[cur.reviewer_decision.str.strip() == ""]
    print(f"File: {path}")
    print(f"Items in the file: {len(cur)}  (added now: {len(new)})")
    print(f"Decided: {len(cur) - len(todo)}   Still to decide: {len(todo)}")
    if not len(cur):
        print("All review items of the checked datasets are already decided in another decisions file "
              "(add --all to copy them into yours).")
    if len(todo):
        print("\nStill to decide, per dataset:")
        for ds, n in todo.groupby("dataset").size().items():
            print(f"  {ds:<28} {n}")
    if problems:
        print("\nPROBLEMS - write one of the allowed words in reviewer_decision:")
        for p in problems:
            print("  " + p)
        print("Allowed words:")
        for k, v in DECISIONS.items():
            print(f"  {k:<30} {v}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
