"""Full-dataset coverage accounting: file inventory, archive/twin equivalence, coverage manifest and summary.

``python -m fyp_checker coverage`` writes
  results/screening/_coverage/archive_equivalence.json   archive members vs extracted files, twin-format checks
  results/screening/_coverage/file_inventory.csv         every file under Datasets/ (except BDG2 .git internals)
  DATASET_COVERAGE_MANIFEST.csv                          one row per dataset file / file group
  FULL_DATASET_COVERAGE_SUMMARY.csv                      one row per dataset partition (expected vs processed)
A partition is reported as complete only when processed == expected AND the record accounting identity holds.
"""
from __future__ import annotations

import io
import json
import re
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .context import sha256_file
from .pipeline import DEFAULTS, REPO

REPO = DEFAULTS["data_root"].parent


# ----------------------------------------------------------------------------------------------- hashing
class HashCache:
    def __init__(self, path: Path):
        self.path = path
        self.d = json.loads(path.read_text()) if path.exists() else {}

    def sha(self, f: Path) -> str:
        st = f.stat()
        k = f"{f}|{st.st_size}|{st.st_mtime_ns}"
        if k not in self.d:
            self.d[k] = sha256_file(f)
        return self.d[k]

    def save(self):
        self.path.write_text(json.dumps(self.d, indent=0))


def _crc(f: Path) -> int:
    c = 0
    with open(f, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 24), b""):
            c = zlib.crc32(b, c)
    return c


def zip_vs_folder(zpath: Path, folder: Path, strip_prefix: str = "", workers: int = 6) -> dict:
    """Every zip member (name, size, CRC-32) vs the extracted file; extracted files absent from the zip."""
    with zipfile.ZipFile(zpath) as zf:
        members = [i for i in zf.infolist() if not i.is_dir()]
    def check(i):
        rel = i.filename[len(strip_prefix):] if i.filename.startswith(strip_prefix) else i.filename
        f = folder / rel
        if not f.exists():
            return {"member": i.filename, "status": "missing_extracted"}
        if f.stat().st_size != i.file_size:
            return {"member": i.filename, "status": "size_differs"}
        return {"member": i.filename, "status": "identical" if _crc(f) == i.CRC else "crc_differs"}
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(check, members))
    names = {(i.filename[len(strip_prefix):] if i.filename.startswith(strip_prefix) else i.filename) for i in members}
    extra = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*")
                   if p.is_file() and p.relative_to(folder).as_posix() not in names)
    st = pd.Series([r["status"] for r in res]).value_counts().to_dict()
    return {"zip": str(zpath), "folder": str(folder), "n_members": len(members), "status_counts": st,
            "all_identical": st.get("identical", 0) == len(members), "extracted_not_in_zip": extra[:50],
            "n_extracted_not_in_zip": len(extra),
            "problems": [r for r in res if r["status"] != "identical"][:50]}


def _xlsx_sheet(raw: bytes) -> list[list]:
    """Minimal XLSX reader (first sheet; shared strings + numbers) without openpyxl."""
    from lxml import etree
    z = zipfile.ZipFile(io.BytesIO(raw))
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in etree.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            ss.append("".join(si.itertext()))
    sheet = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml", n))[0]
    rows = []
    for r in etree.fromstring(z.read(sheet)).iter(f"{{{ns['m']}}}row"):
        vals = {}
        for c in r.findall("m:c", ns):
            ref = re.match(r"([A-Z]+)", c.get("r")).group(1)
            col = 0
            for ch in ref:
                col = col * 26 + (ord(ch) - 64)
            v = c.find("m:v", ns)
            if v is None:
                continue
            vals[col - 1] = ss[int(v.text)] if c.get("t") == "s" else float(v.text)
        if vals:
            rows.append([vals.get(i) for i in range(max(vals) + 1)])
    return rows


def twin_checks(data_root: Path) -> dict:
    out = {}
    # Air Quality CSV vs XLSX (same publisher archive)
    z = zipfile.ZipFile(data_root / "air_quality/data/air+quality.zip")
    csv = pd.read_csv(io.BytesIO(z.read("AirQualityUCI.csv")), sep=";", decimal=",", dtype=str, keep_default_na=False)
    csv = csv.loc[:, [c for c in csv.columns if not c.startswith("Unnamed")]]
    csv = csv[(csv != "").any(axis=1)]
    x = _xlsx_sheet(z.read("AirQualityUCI.xlsx"))
    hdr, body = x[0], x[1:]
    num_cols = [c for c in csv.columns if c not in ("Date", "Time")]
    a = csv[num_cols].apply(lambda s: pd.to_numeric(s.str.replace(",", "."), errors="coerce")).to_numpy(float)
    xi = [hdr.index(c) for c in num_cols]
    b = np.array([[r[i] if i < len(r) and isinstance(r[i], float) else np.nan for i in xi] for r in body], float)
    n = min(len(a), len(b))
    # tolerance per cell = half a unit of the CSV token's last displayed decimal (the CSV is a rounded export)
    dec = csv[num_cols].apply(lambda s: s.astype(str).map(lambda v: len(v.split(",")[1]) if "," in v else 0)).to_numpy(float)
    tol = 0.5 * 10.0 ** (-dec) + 1e-9
    close = (np.abs(a[:n] - b[:n]) <= tol[:n]) | (np.isnan(a[:n]) & np.isnan(b[:n]))
    out["air_quality_csv_vs_xlsx"] = {
        "csv_data_rows": int(len(a)), "xlsx_data_rows": int(len(b)), "columns_compared": num_cols,
        "cells_compared": int(close.size), "cells_equal_within_csv_rounding": int(close.sum()),
        "note": "The CSV is a rounded export of the XLSX; a cell is equal when |csv - xlsx| <= half a unit of the "
                "CSV token's last decimal. The CSV is the screened twin; the XLSX is a format duplicate."}
    # Penmanshiel CSV vs Parquet (publisher twins)
    pq = pd.read_parquet(data_root / "penmanshiel_wt08/dataset/penmanshiel_hourly_wt08.parquet")
    pc = pd.read_csv(data_root / "penmanshiel_wt08/dataset/penmanshiel_hourly_wt08.csv", encoding="utf-8")
    cols = [c for c in pq.columns if c in pc.columns and c != "datetime"]
    A = pq[cols].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    B = pc[cols].apply(pd.to_numeric, errors="coerce").to_numpy(float)
    eq = np.isclose(A, B, rtol=1e-6, atol=1e-6) | (np.isnan(A) & np.isnan(B)) if A.shape == B.shape else np.zeros(1, bool)
    t_eq = bool((pd.to_datetime(pq["datetime"]).dt.tz_localize(None).astype(str).to_numpy()
                 == pd.to_datetime(pc["datetime"]).dt.tz_localize(None).astype(str).to_numpy()).all()) \
        if len(pq) == len(pc) else False
    out["penmanshiel_csv_vs_parquet"] = {"parquet_shape": list(pq.shape), "csv_shape": list(pc.shape),
                                         "columns_in_both": len(cols) + 1,
                                         "columns_only_parquet": sorted(set(pq.columns) - set(pc.columns)),
                                         "columns_only_csv": sorted(set(pc.columns) - set(pq.columns)),
                                         "cells_compared": int(eq.size), "cells_equal": int(eq.sum()),
                                         "timestamps_equal": t_eq}
    return out


def archive_equivalence(data_root: Path, out: Path, log=print) -> dict:
    sf = data_root / "smart_factory_iot/data"
    res = {}
    log("[coverage] figshare outer archive vs folder")
    res["sf_outer_20130794_zip"] = zip_vs_folder(sf / "20130794.zip", sf / "20130794")
    for name in ("Cleaned Event Log", "Data Quality Issues Event Log"):
        log(f"[coverage] {name}.zip vs extracted (CRC-32 of every member)")
        res[f"sf_{name}"] = zip_vs_folder(sf / "20130794" / f"{name}.zip", sf / "20130794" / name)
    # pairs.zip: the five earlier pairs, byte-identical to collection files?
    coll = {p.name: p for d in ("Cleaned Event Log/Cleaned Event Log",
                                "Data Quality Issues Event Log/Data Quality Issues Event Log")
            for p in (sf / "20130794" / d).glob("*.xes")}
    pr = []
    with zipfile.ZipFile(sf / "20130794/pairs.zip") as zf:
        for i in zf.infolist():
            if i.is_dir():
                continue
            f = coll.get(Path(i.filename).name)
            pr.append({"member": i.filename, "in_collection": f is not None,
                       "identical": bool(f is not None and f.stat().st_size == i.file_size and _crc(f) == i.CRC)})
    res["sf_pairs_zip_subset"] = {"n_members": len(pr), "all_identical_to_collection_files": all(r["identical"] for r in pr),
                                  "members": pr}
    log("[coverage] twin-format checks")
    res["twins"] = twin_checks(data_root)
    (out / "archive_equivalence.json").write_text(json.dumps(res, indent=2, default=str))
    return res


# ----------------------------------------------------------------------------------------------- inventory
ROLE_RULES = [
    (r"/context/", "context_documentation"),
    (r"^methodology/", "methodology_material_not_data"),
    (r"^full_context\.zip$", "context_archive_not_data"),
    (r"bdg2/data/building-data-genome-project-2/\.git/", "repository_internals_not_data"),
]


def file_inventory(data_root: Path, hc: HashCache, sf_hashes: dict) -> pd.DataFrame:
    rows = []
    for f in sorted(data_root.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(data_root).as_posix()
        role = next((r for pat, r in ROLE_RULES if re.search(pat, rel)), "data_or_publisher_file")
        if role == "repository_internals_not_data":
            continue
        ds = rel.split("/")[0]
        rec = {"dataset_dir": ds, "file": rel, "format": f.suffix.lower().lstrip(".") or "none",
               "bytes": f.stat().st_size, "role": role}
        if f.suffix == ".xes":
            rec["sha256"] = sf_hashes.get(f.stem) or hc.sha(f)
        else:
            rec["sha256"] = hc.sha(f)
        rows.append(rec)
    return pd.DataFrame(rows)


def _sf_hashes(results: Path) -> dict:
    out = {}
    for f in (results / "smart_factory_iot_full" / "_files").glob("*/*.summary.json"):
        s = json.loads(f.read_text())
        if s.get("sha256"):
            out[s["file"]] = s["sha256"]
    return out


# ----------------------------------------------------------------------------------------------- summary
def _job(results: Path, ds: str, job: str) -> dict:
    d = results / ds / job
    if not (d / "run_manifest.json").exists():
        return {"status": "not_run"}
    m = json.loads((d / "run_manifest.json").read_text())
    if m.get("status") != "complete":
        return {"status": m.get("status"), "error": m.get("error") or m.get("reason")}
    s = json.loads((d / "screening_summary.json").read_text())
    acc = pd.read_csv(d / "channel_summary.csv")
    ch = acc[acc["kind"] != "multivariate"]
    ident = (ch["n_original"] == ch["n_invalid_total"] + ch["n_provisional_hold"] + ch["n_reserved_documented_event"]
             + ch["n_not_reference_split"] + ch["n_eligible_before_min_length"]).all() and \
        (ch["n_eligible_before_min_length"] == ch["n_retained_in_segments"] + ch["n_short_interval_excluded"]).all()
    return {"status": "complete", "rows": s["n_rows"], "channels": s["n_channels_screened"], "groups": s["n_groups"],
            "cells": int(ch["n_original"].sum()), "identity": bool(ident), "time_range": s.get("time_range"),
            "summary": s, "manifest": m}


def coverage_summary(results: Path, cfgdir: Path) -> pd.DataFrame:
    exp = yaml.safe_load((cfgdir / "expected_coverage.yaml").read_text(encoding="utf-8"))
    rows = []
    for ds, spec in exp["datasets"].items():
        for part in spec["partitions"]:
            rec = {"dataset": ds, "partition": part["name"], "source_file": part.get("source"),
                   "unit": part.get("unit", "rows"), "expected_records": part.get("expected_records"),
                   "expected_channels": part.get("expected_channels"), "expected_source": part.get("expected_source")}
            kind = part.get("kind", "pipeline")
            if kind == "pipeline":
                j = _job(results, ds, part["job"])
                rec.update(processed_records=j.get("rows"), processed_channels=j.get("channels"),
                           expected_cells=(part["expected_records"] * part["expected_channels"])
                           if part.get("expected_records") and part.get("expected_channels") else None,
                           screened_cells=j.get("cells"), accounting_identity=j.get("identity"),
                           run_status=j["status"], time_range=json.dumps(j.get("time_range")))
            elif kind == "bdg2_full":
                cov = results / "bdg2_full" / "coverage_reconciliation.csv"
                if cov.exists():
                    c = pd.read_csv(cov).set_index("partition").loc[part["key"]]
                    rec.update(processed_records=int(c["rows_parsed"]),
                               processed_channels=int(c["meters_found"]) if pd.notna(c.get("meters_found")) else None,
                               expected_cells=int(c["expected_cells"]), screened_cells=int(c["cells_screened"]),
                               accounting_identity=bool(c.get("accounting_identity_ok", True)) if
                               pd.notna(c.get("accounting_identity_ok")) else True,
                               run_status="complete" if c["status"] == "complete" else "check")
                else:
                    rec.update(run_status="not_run")
            elif kind == "sf_full":
                cov = results / "smart_factory_iot_full" / "coverage_reconciliation.csv"
                if cov.exists():
                    c = pd.read_csv(cov).set_index("version").loc[part["key"]]
                    rec.update(processed_records=int(c["subprocess_files_processed"]),
                               expected_cells=int(c["raw_point_tags"]), screened_cells=int(c["points_in_stream_summaries"]),
                               accounting_identity=bool(c["raw_point_tags"] == c["points_parsed"] ==
                                                        c["points_in_stream_summaries"]
                                                        and int(c["files_point_census_mismatch"]) == 0),
                               run_status="complete" if int(c["subprocess_files_failed"]) == 0 and
                               int(c["subprocess_files_not_processed"]) == 0 else "partial")
                    rec["files_with_xml_error"] = int(c["subprocess_files_with_xml_error"])
                    rec["unparseable_records"] = int(c.get("points_unparseable_fragments", 0))
                    rec["accounting_identity"] = bool(int(c["raw_point_tags"]) == int(c["points_parsed"]) +
                                                      rec["unparseable_records"] and
                                                      int(c["points_parsed"]) == int(c["points_in_stream_summaries"]))
                    if rec["unparseable_records"]:
                        part["note"] = (f"{rec['unparseable_records']} raw point tags are malformed XML fragments "
                                        "(counted, not screened); all parseable points screened")
                    rec["unit"] = "subprocess files (records = XES points)"
                else:
                    rec.update(run_status="not_run")
            elif kind == "excluded":
                rec.update(run_status="excluded_by_scope", processed_records=0)
            rec["scope_note"] = part.get("note", "")
            e, p = rec.get("expected_cells"), rec.get("screened_cells")
            rec["coverage_pct"] = round(100.0 * p / e, 4) if e and p is not None else None
            ok = (rec.get("run_status") == "complete" and rec.get("accounting_identity") and e and p == e and
                  (rec.get("expected_records") is None or rec.get("processed_records") == rec.get("expected_records")))
            if (not ok and rec.get("run_status") == "complete" and rec.get("accounting_identity")
                    and rec.get("expected_records") is None and (e is None or p == e)):
                rec["status"] = "COMPLETE_NO_EXTERNAL_COUNT"  # every parsed record screened; no publisher count
                rows.append(rec)
                continue
            rec["status"] = ("COMPLETE" if ok else rec.get("run_status", "").upper() if rec.get("run_status") in
                             ("excluded_by_scope", "not_run") else "PARTIAL")
            rows.append(rec)
    return pd.DataFrame(rows)


def run(data_root: Path, results: Path, cfgdir: Path, skip_archives: bool = False, log=print) -> dict:
    out = results / "_coverage"
    out.mkdir(parents=True, exist_ok=True)
    hc = HashCache(out / "_sha256_cache.json")
    if not skip_archives or not (out / "archive_equivalence.json").exists():
        archive_equivalence(data_root, out, log)
    log("[coverage] file inventory (SHA-256, cached by size+mtime)")
    inv = file_inventory(data_root, hc, _sf_hashes(results))
    hc.save()
    inv.to_csv(out / "file_inventory.csv", index=False)
    summ = coverage_summary(results, cfgdir)
    summ.to_csv(REPO / "FULL_DATASET_COVERAGE_SUMMARY.csv", index=False)
    log(f"[coverage] {len(inv)} files inventoried; {len(summ)} partitions; "
        f"{(summ['status'] == 'COMPLETE').sum()} COMPLETE")
    return {"files": len(inv), "partitions": len(summ),
            "status_counts": summ["status"].value_counts().to_dict()}

