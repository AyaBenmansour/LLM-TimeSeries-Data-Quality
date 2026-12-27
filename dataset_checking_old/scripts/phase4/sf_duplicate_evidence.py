"""Phase 4 evidence: structure of duplicate timestamps in Smart Factory subprocess streams.

Reads a few XES files (read-only) and, per stream, measures:
  * how many points share each timestamp (the group size);
  * whether the values inside a group are identical;
  * whether identical duplicates sit next to each other or interleave with other timestamps;
  * the step between distinct timestamps;
  * for the conflicting-duplicate stream in the issues version, how the values differ.
It also compares a cleaned/issues pair: are the duplicates present in both versions?
Output: results/phase4/evidence/smart_factory_duplicate_timestamps.csv (+ .json summary).
Nothing in the screening outputs is modified.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from lxml import etree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "phase4" / "evidence"
XES = "{http://code.deckfour.org/xes}"
ST = "{https://cpee.org/datastream/datastream.xesext}"
MAX_POINTS = 2_000_000  # cap per file for the very large files


def read_points(path: Path, cap: int = MAX_POINTS):
    rows = []
    ctx = etree.iterparse(str(path), events=("end",), tag=f"{XES}list", recover=False, huge_tree=True)
    try:
        for _, el in ctx:
            if el.get("key") != "stream:point":
                continue
            ts = val = None
            for ch in el:
                k = ch.get("key")  # cleaned log: key/value form; issues log: namespaced attributes
                if k == "stream:timestamp" or ch.get(f"{ST}timestamp") is not None:
                    ts = ch.get("value") if k else ch.get(f"{ST}timestamp")
                elif k == "stream:value" or ch.get(f"{ST}value") is not None:
                    val = ch.get("value") if k else ch.get(f"{ST}value")
            rows.append((el.get(f"{ST}system"), el.get(f"{ST}observation"), ts, val))
            el.clear()
            if len(rows) >= cap:
                break
    except etree.XMLSyntaxError as e:  # files with trailing content: keep what parsed
        rows.append(("__xml_error__", str(e)[:80], None, None))
    df = pd.DataFrame([r for r in rows if r[0] != "__xml_error__"], columns=["system", "observation", "ts", "value"])
    df["stream"] = df["system"].fillna("") + "|" + df["observation"].fillna("")
    return df


def profile(df: pd.DataFrame, label: str) -> list[dict]:
    out = []
    for stream, g in df.groupby("stream", sort=False):
        if len(g) < 5:
            continue
        ts = pd.to_datetime(g["ts"], errors="coerce", format="ISO8601")
        key = pd.DataFrame({"ts": ts.values, "value": g["value"].values})
        size = key.groupby("ts", sort=False).size()
        n_dup_ts = int((size > 1).sum())
        if n_dup_ts == 0:
            continue
        nunique_val = key.groupby("ts", sort=False)["value"].nunique()
        dup = size[size > 1]
        # adjacency: are equal timestamps consecutive in file order?
        same_as_prev = (key["ts"].values[1:] == key["ts"].values[:-1])
        n_extra = int((size - 1).clip(lower=0).sum())
        uniq_ts = np.sort(key["ts"].dropna().unique())
        steps = np.diff(uniq_ts).astype("timedelta64[us]").astype(np.int64) / 1e3 if len(uniq_ts) > 1 else np.array([])
        # value change between consecutive distinct timestamps (does the signal move at all?)
        first_val = key.drop_duplicates("ts")["value"].values
        moving = float(np.mean(first_val[1:] != first_val[:-1])) if len(first_val) > 1 else np.nan
        vals_ns = key["ts"].dropna().astype("int64") if hasattr(key["ts"], "astype") else None
        sub_ms = int(((key["ts"].dropna().astype("int64") // 1000) % 1000 != 0).sum())
        out.append({
            "file_label": label, "stream": stream, "n_points": len(g), "n_distinct_ts": int(len(size)),
            "n_ts_with_duplicates": n_dup_ts, "n_extra_duplicate_points": n_extra,
            "dup_group_size_mode": int(dup.mode().iloc[0]), "dup_group_size_min": int(dup.min()),
            "dup_group_size_max": int(dup.max()),
            "share_dup_groups_identical_values": float((nunique_val[size > 1] == 1).mean()),
            "share_duplicates_adjacent_in_file": float(same_as_prev.sum() / max(n_extra, 1)),
            "median_step_between_distinct_ts_ms": float(np.median(steps)) if len(steps) else np.nan,
            "p10_step_ms": float(np.percentile(steps, 10)) if len(steps) else np.nan,
            "p90_step_ms": float(np.percentile(steps, 90)) if len(steps) else np.nan,
            "share_distinct_ts_where_value_changes": moving,
            "points_with_sub_millisecond_digits": sub_ms,
            "timestamp_example": str(g["ts"].iloc[0]),
        })
    return out


def conflicting_detail(df: pd.DataFrame, stream_sub: str) -> dict:
    g = df[df["stream"].str.contains(stream_sub, regex=False)]
    key = g.groupby("ts")["value"].agg(["size", "nunique", lambda s: list(pd.unique(s))[:4]])
    c = key[key["nunique"] > 1]
    return {"stream": stream_sub, "n_points": int(len(g)), "n_ts": int(len(key)), "n_conflicting_ts": int(len(c)),
            "examples": [{"ts": i, "n": int(r["size"]), "values": r["<lambda_0>"]} for i, r in c.head(5).iterrows()]}


def main(argv: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    inv = pd.read_csv(ROOT / "results/screening/smart_factory_iot_full/file_inventory.csv")
    path = dict(zip(inv["file"] + "|" + inv["version"], inv["path"]))
    samples = [  # (file id, version, why)
        ("2baad95e-4672-4d31-a2ff-7be48719a8a2", "cleaned", "small paired file with vector3 duplicates"),
        ("0ead3b64-560c-46a8-8d87-446d87281846", "issues", "issues partner of 2baad95e (content match)"),
        ("164e6407-d9e5-436b-a83e-709e2ed4c739", "cleaned", "second small paired file"),
        ("6651e337-8cc6-4d91-ad8e-96c3714e7946", "issues", "issues partner of 164e6407"),
        ("7e512b05-c8ff-4b44-bb9e-734f147dceed", "cleaned", "largest duplicate volume (first 2M points)"),
        ("4c288c22-ecef-4486-9d53-3d19101a69b7", "issues", "issues partner of 7e512b05 (first 2M points)"),
        ("4f68e445-8be6-4d3f-941d-c85051d5476d", "issues", "file with conflicting duplicates"),
    ]
    rows, summary = [], {"samples": []}
    for fid, ver, why in samples:
        p = Path(path[f"{fid}|{ver}"])
        df = read_points(p)
        prof = profile(df, f"{ver}:{fid[:8]}")
        rows += prof
        summary["samples"].append({"file": fid, "version": ver, "why": why, "points_read": int(len(df)),
                                   "streams_with_duplicates": len(prof)})
        if fid.startswith("4f68e445"):
            summary["conflicting_examples"] = [conflicting_detail(df, "VGR_1_Temperature"),
                                               conflicting_detail(df, "VGR_1_Pneumatic_System_Pressure")]
        print(fid, ver, len(df), len(prof), flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "smart_factory_duplicate_timestamps.csv", index=False)
    (OUT / "smart_factory_duplicate_timestamps.json").write_text(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main(sys.argv[1:])
