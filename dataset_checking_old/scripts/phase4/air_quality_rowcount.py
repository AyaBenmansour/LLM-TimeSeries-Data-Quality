"""Phase 4 evidence: Air Quality 9,357 (files) vs 9,358 (UCI page) instances.

Reads the CSV and XLSX inside air+quality.zip (read-only) and records: physical line structure of the CSV
(header, data, blank, trailing), the XLSX row structure (incl. date-only / empty rows), hourly continuity of the
time axis and NMHC(GT) coverage. Output: results/phase4/evidence/air_quality_row_count.json
"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from fyp_checker.coverage import _xlsx_sheet  # noqa: E402  (minimal read-only XLSX reader used in screening)

z = zipfile.ZipFile(ROOT / "Datasets/air_quality/data/air+quality.zip")
raw = z.read("AirQualityUCI.csv").decode("latin-1")
lines = raw.split("\n")
blank = [i for i, ln in enumerate(lines) if re.fullmatch(r"[;\r]*", ln)]
data_lines = [ln for i, ln in enumerate(lines[1:], 1) if i not in set(blank)]
d = pd.read_csv(io.StringIO(raw), sep=";", decimal=",").dropna(subset=["Date"])
ts = pd.to_datetime(d["Date"] + " " + d["Time"], format="%d/%m/%Y %H.%M.%S")
expected = int((ts.max() - ts.min()) / pd.Timedelta("1h")) + 1
x = _xlsx_sheet(z.read("AirQualityUCI.xlsx"))
x_rows = len(x) - 1 if len(x) else 0
x_nonempty = sum(1 for r in x[1:] if any(str(v).strip() not in ("", "nan", "None") for v in r)) if len(x) else 0
nmhc = pd.to_numeric(d["NMHC(GT)"], errors="coerce")
nm_obs = nmhc[nmhc != -200]
out = {
    "csv_physical_lines_incl_final_empty": len(lines), "csv_header_lines": 1, "csv_data_lines": len(data_lines),
    "csv_blank_separator_lines": len(blank), "csv_parsed_records": int(len(d)),
    "first_timestamp": str(ts.min()), "last_timestamp": str(ts.max()),
    "hours_first_to_last_inclusive": expected, "duplicate_timestamps": int(ts.duplicated().sum()),
    "all_steps_one_hour": bool((ts.diff().dropna() == pd.Timedelta("1h")).all()),
    "xlsx_rows_after_header": x_rows, "xlsx_nonempty_rows_after_header": x_nonempty,
    "uci_documented_instances": 9358,
    "nmhc_missing": float((nmhc == -200).mean()),
    "nmhc_last_observed": str(ts[nmhc != -200].max()), "nmhc_n_observed": int(len(nm_obs)),
    "conclusion": ("Both files hold 9,357 records forming a complete, gap-free, duplicate-free hourly grid from the "
                   "first to the last timestamp. A 9,358th record cannot exist inside that span, and no truncated "
                   "terminal record is present (the CSV ends with blank ';' separator lines). The UCI figure 9,358 "
                   "equals the CSV data lines + header (9,357 + 1) - most likely a documentation count that includes "
                   "the header. Treated as a documentation discrepancy; no data are missing."),
}
(ROOT / "results/phase4/evidence").mkdir(parents=True, exist_ok=True)
(ROOT / "results/phase4/evidence/air_quality_row_count.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
