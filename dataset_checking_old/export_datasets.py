"""Export datasets A and B in files you can open in Excel.

    python export_datasets.py               every built dataset
    python export_datasets.py etth1 bdg2    only these datasets
    python export_datasets.py --excel-only only the Excel file (quick), not the full CSV files
    (or FYP_tools.bat, option 8)

For each dataset job it writes, in results/exports/<dataset>/<job>/:

  <dataset>_A_and_B.xlsx   one Excel file to open first, with the sheets:
                           Read me    what every sheet and column means
                           Summary    counts: rows, defects by type, events, clean pieces
                           B labels   every labelled period of dataset B (defects, events, boundaries)
                                      with the decision line and the reason
                           A pieces   every clean piece of dataset A (start, end, length, event rows)
                           B data     the original values with the label of every value (first rows)
                           A data     the clean values of dataset A (first rows)
  B_data_partN.csv         dataset B in full: time, then for every sensor its value and its label
  A_data_partN.csv         dataset A in full: time, then for every sensor its clean value
                           (each part has at most 1,000,000 rows, so it opens in Excel)

Nothing in results/ is pushed to GitHub. Keep these files inside the team and supervisors: the
ETTh1 licence (CC BY-ND) does not allow sharing modified copies of the data publicly.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from fyp_checker.context import load_catalog  # noqa: E402
from fyp_checker.datasets import DATASETS_OUT, approval_status  # noqa: E402
from fyp_checker.ingest import read_job  # noqa: E402
from fyp_checker.pipeline import DEFAULTS, _resolved_spec, load_config  # noqa: E402

EXPORTS = HERE / "results" / "exports"
PART_ROWS = 1_000_000          # rows per CSV part (Excel opens at most 1,048,576 rows)
SHEET_CELLS = 400_000          # cells per data sheet in the Excel file (keeps it quick to open)
LABEL_WORDS = {"allowed": "normal", "real_defect": "real defect", "event": "real event",
               "boundary": "break (cut in A)", "pending": "not decided"}

READ_ME = [
    ("What this file is", "Datasets A and B of one dataset, built from the checker's flags and the reviewers' "
                          "decisions. Original values are never changed."),
    ("Dataset B", "The full original series. Every value has a label: normal, real defect (with its type), "
                  "real event, break (cut in A) or not decided."),
    ("Dataset A", "Only the clean parts of the series (clean pieces), cut at every real defect, gap or break and "
                  "never joined. Real events stay inside the pieces and are marked: no defect will be injected there."),
    ("Sheet Summary", "Counts for this dataset."),
    ("Sheet B labels", "One line per labelled period of B: label, defect type, sensors, start, end, number of rows, "
                       "the decision line it comes from and the reason written by the reviewer."),
    ("Sheet A pieces", "One line per clean piece of A: piece id, sensor (or group of sensors), start, end, number of "
                       "rows, number of real-event rows inside, rows where a defect may be injected."),
    ("Sheet B data", "First rows of B: the time, then for every sensor its original value and its label."),
    ("Sheet A data", "First rows of A: the time, then for every sensor its clean value (empty when the value is not "
                     "in a clean piece) and yes on real-event rows."),
    ("Full data", "The complete B and A data are in the CSV files next to this file (B_data_part1.csv, "
                  "A_data_part1.csv...). In Excel: Data > From Text/CSV."),
]


def _load_original(key: str, job: str) -> tuple[pd.DataFrame, list[str]]:
    contexts, configs, data_root = Path(DEFAULTS["contexts"]), Path(DEFAULTS["configs"]), Path(DEFAULTS["data_root"])
    ds = load_catalog(contexts)[key]
    cfg, _ = load_config(configs / f"{key}.yaml")
    spec = next(s for s in cfg["inputs"] if s["job"] == job)
    L = read_job(ds, job, {**_resolved_spec(spec, data_root), "_contexts_root": str(contexts)}, data_root)
    df = L.df.sort_values("__row_id__", kind="stable").reset_index(drop=True)
    return df, [c for c in L.channels if c in df.columns]


CHUNK = 200_000                # rows built at once (keeps memory low on the big datasets)


def _write_parts(n: int, build, out: Path, stem: str) -> list[str]:
    """Write rows 0..n of build(lo, hi) as CSV parts of PART_ROWS rows, CHUNK rows at a time."""
    names = []
    for k, a in enumerate(range(0, max(n, 1), PART_ROWS), start=1):
        p = out / f"{stem}_part{k}.csv"
        for lo in range(a, max(min(a + PART_ROWS, n), a + 1), CHUNK):
            build(lo, min(lo + CHUNK, a + PART_ROWS, n)).to_csv(p, index=False, mode="w" if lo == a else "a",
                                                                 header=lo == a)
        names.append(p.name)
    for old in out.glob(f"{stem}_part*.csv"):          # parts left from an older, longer export
        if old.name not in names:
            try:
                old.unlink()
            except OSError:
                print(f"  note: delete the old file {old.name} by hand, it is not part of this export")
    return names


def export_job(key: str, job: str, log=print, csv: bool = True) -> Path:
    src = DATASETS_OUT / key / job
    out = EXPORTS / key / job
    out.mkdir(parents=True, exist_ok=True)
    df, chans = _load_original(key, job)
    summ = json.loads((src / "summary.json").read_text(encoding="utf-8"))
    pts = pd.read_parquet(src / "B_point_labels.parquet")
    if not np.array_equal(pts["__row_id__"].to_numpy(), df["__row_id__"].to_numpy()):
        raise ValueError(f"{key}/{job}: dataset B does not match the original data (rebuild with option 5)")
    labels = pd.read_csv(src / "B_labels.csv", dtype=str, keep_default_na=False)
    pieces = pd.read_csv(src / "A_pieces.csv", dtype={"piece_id": str, "name": str, "channels": str})
    a = pd.read_parquet(src / "A_data.parquet")

    # dataset B: time, then value + label per sensor (labels kept as small codes, words added per chunk)
    b_time = df["__ts__"].to_numpy()
    b_val = {c: pd.to_numeric(df[c], errors="coerce").to_numpy() for c in chans}
    del df
    b_lab = {}
    for c in chans:
        lab = pts[f"{c}__label"].astype(str).map(LABEL_WORDS).fillna(pts[f"{c}__label"].astype(str))
        typ = pts[f"{c}__type"].fillna("").astype(str)
        word = lab.where(~((pts[f"{c}__label"].astype(str) == "real_defect") & (typ != "")), lab + ": " + typ)
        b_lab[c] = word.astype("category")
    del pts
    n_b = len(b_time)
    b_cols = 1 + 2 * len(chans)

    def build_b(lo, hi):
        d = {"time": b_time[lo:hi]}
        for c in chans:
            d[c] = b_val[c][lo:hi]
            d[f"{c} | label"] = b_lab[c].iloc[lo:hi].to_numpy()
        return pd.DataFrame(d)

    # dataset A: time, then clean value + real event per sensor
    n_a = len(a)
    a_cols = 1 + 2 * len(chans)

    def build_a(lo, hi):
        part = a.iloc[lo:hi]
        d = {"time": part["__ts__"].to_numpy()}
        for c in chans:
            d[c] = part[c].to_numpy()
            d[f"{c} | real event"] = np.where(part[f"{c}__event"].to_numpy(), "yes", "")
        return pd.DataFrame(d)

    b_parts = _write_parts(n_b, build_b, out, "B_data") if csv else ["not written (--excel-only)"]
    a_parts = _write_parts(n_a, build_a, out, "A_data") if csv else ["not written (--excel-only)"]

    # --- Excel file
    rows_b = min(n_b, max(1, SHEET_CELLS // b_cols))
    rows_a = min(n_a, max(1, SHEET_CELLS // a_cols))
    summary = [("Dataset", key), ("Part (job)", job), ("Approval", approval_status(key)),
               ("Rows", summ["rows"]), ("Sensors", summ["channels"]),
               ("Rows with a real defect", f'{summ["rows_with_real_defect"]:,} ({100 * summ["share_rows_with_real_defect"]:.1f}%)'),
               ("Values labelled real defect", summ["cells_by_label"]["real_defect"]),
               ("Values labelled real event", summ["cells_by_label"]["event"]),
               ("Values labelled break", summ["cells_by_label"]["boundary"]),
               ("Values not decided", summ["cells_by_label"]["pending"]),
               ("Clean pieces in A", summ["pieces"]),
               ("Minimum piece length", summ["min_points"]),
               ("Average share of each sensor kept in A", f'{100 * summ["rows_in_channel_pieces_mean_share"]:.1f}%'),
               ("Rows in A", summ.get("A_data_rows", len(a)))]
    summary += [(f"Real defects of type {k} (values)", v) for k, v in summ.get("defect_cells_by_type", {}).items()]
    summary += [("Full B data", ", ".join(b_parts)), ("Full A data", ", ".join(a_parts)),
                ("Rows shown in sheet B data", f"{rows_b:,} of {n_b:,}"),
                ("Rows shown in sheet A data", f"{rows_a:,} of {n_a:,}")]
    lab_view = labels.rename(columns={"label": "Label", "type": "Defect type / event", "channels": "Sensors (* = all)",
                                      "start_time": "From", "end_time": "To", "n_rows": "Rows", "source": "Source",
                                      "item_id": "Decision line", "decided_by": "Decided by", "evidence": "Why"})
    lab_view["Label"] = lab_view["Label"].map(LABEL_WORDS).fillna(lab_view["Label"])
    lab_view = lab_view[["Label", "Defect type / event", "Sensors (* = all)", "From", "To", "Rows", "Decision line",
                         "Decided by", "Why", "Source"]]
    piece_view = pieces.rename(columns={"piece_id": "Piece", "kind": "One sensor or group", "name": "Sensor / group",
                                        "channels": "Sensors", "start_time": "From", "end_time": "To", "n_rows": "Rows",
                                        "n_event_rows": "Real-event rows", "injectable_rows": "Rows open to injection"})
    piece_view = piece_view[["Piece", "One sensor or group", "Sensor / group", "Sensors", "From", "To", "Rows",
                             "Real-event rows", "Rows open to injection"]]
    xlsx = out / f"{key}_A_and_B.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        pd.DataFrame(READ_ME, columns=["Item", "Meaning"]).to_excel(w, sheet_name="Read me", index=False)
        pd.DataFrame(summary, columns=["Item", "Value"]).to_excel(w, sheet_name="Summary", index=False)
        lab_view.to_excel(w, sheet_name="B labels", index=False)
        piece_view.to_excel(w, sheet_name="A pieces", index=False)
        build_b(0, rows_b).to_excel(w, sheet_name="B data", index=False)
        build_a(0, rows_a).to_excel(w, sheet_name="A data", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "B2"
            for col in ws.columns:
                width = max(len(str(col[0].value or "")), *(len(str(c.value or "")) for c in col[1:50]))
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 60)
    log(f"[{key}/{job}] written: {xlsx.relative_to(HERE)}" + (f"  (+ {len(b_parts)} B part(s), {len(a_parts)} A part(s))" if csv else ""))
    return xlsx


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("datasets", nargs="*", help="dataset names (default: every built dataset)")
    ap.add_argument("--excel-only", action="store_true", help="write only the Excel file (quick), not the full CSV files")
    args = ap.parse_args(argv)
    jobs = sorted((p.parent.parent.name, p.parent.name) for p in DATASETS_OUT.glob("*/*/summary.json"))
    if args.datasets:
        jobs = [j for j in jobs if j[0] in args.datasets]
    if not jobs:
        print("No built dataset found. Build them first (FYP_tools.bat, option 5).")
        return 1
    for key, job in jobs:
        try:
            export_job(key, job, csv=not args.excel_only)
        except Exception as ex:  # noqa: BLE001
            print(f"[{key}/{job}] FAILED: {ex!r}")
    print(f"Done. Open the Excel files in {EXPORTS.relative_to(HERE)}\\<dataset>\\<job>\\")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
