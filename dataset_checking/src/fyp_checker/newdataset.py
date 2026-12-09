"""Add a dataset to the checker without writing Python.

``python -m fyp_checker new-dataset <key> <file>`` looks at the file (CSV/TXT/TSV, Excel or
Parquet, optionally inside a ZIP), finds the time column, its format, the cadence and the numeric
channels, and writes:

* ``configs/screening/<key>.yaml``  - generic checks + the generic reader settings;
* ``configs/contexts/<key>/<key>_context.yaml`` and ``llm_static_context_NO_LABELS.yaml``;
* an entry in ``configs/contexts/context_index.yaml`` (with the SHA-256 of both context files).

Units, descriptions and dataset-specific rules are left for a person to fill in. After editing a
context file, ``python -m fyp_checker rehash-context <key>`` records its new SHA-256 in the index.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import re
import zipfile
from pathlib import Path

import pandas as pd
import yaml

from .context import sha256_bytes

TIME_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%dT%H:%M", "%Y/%m/%d %H:%M:%S",
                "%Y/%m/%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d.%m.%Y %H:%M:%S",
                "%d.%m.%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%m/%d/%Y %H:%M:%S",
                "%m/%d/%Y %H:%M", "%Y-%m-%d", "%d/%m/%Y", "%Y%m%d%H%M%S"]
TIME_WORDS = ("timestamp", "datetime", "date_time", "date", "time", "zeit", "horodatage")
SAMPLE_ROWS = 200_000


def _sample(path: Path, member, sep, sheet, fmt):
    fmt = (fmt or Path(member or path.name).suffix.lstrip(".")).lower()
    data = None
    if member:
        with zipfile.ZipFile(path) as zf:
            if member not in zf.namelist():
                raise ValueError(f"{path.name} has no member {member!r}; members: {zf.namelist()[:20]}")
            data = zf.read(member)
    src = io.BytesIO(data) if data is not None else path
    if fmt in ("parquet", "pq"):
        return pd.read_parquet(src).head(SAMPLE_ROWS).astype("string"), None, fmt
    if fmt in ("xlsx", "xls", "excel"):
        return pd.read_excel(src, sheet_name=sheet, dtype=str, nrows=SAMPLE_ROWS), None, fmt
    if sep is None:
        if data is not None:
            head = data[:65536]
        else:
            with path.open("rb") as fp:
                head = fp.read(65536)
        first = head.decode("utf-8", "replace").split("\n", 1)[0]
        counts = {d: first.count(d) for d in (",", ";", "\t", "|")}
        sep = max(counts, key=counts.get) if max(counts.values()) > 0 else ","
    raw = pd.read_csv(io.BytesIO(data) if data is not None else path, sep=sep, dtype=str,
                      keep_default_na=False, na_values=[], nrows=SAMPLE_ROWS)
    return raw, sep, fmt


def _parse_rate(text: pd.Series, f: str) -> float:
    ok = text.fillna("").str.len() > 0
    if not ok.any():
        return 0.0
    return float(pd.to_datetime(text[ok], format=f, errors="coerce").notna().mean())


def _find_time(raw: pd.DataFrame, time_column, time_format):
    cols = list(raw.columns)
    if time_column:
        cands = [[time_column] if isinstance(time_column, str) else list(time_column)]
    else:
        named = [c for c in cols if any(w in str(c).lower() for w in TIME_WORDS)]
        cands = []
        lower = {str(c).lower(): c for c in cols}
        if "date" in lower and "time" in lower:
            cands.append([lower["date"], lower["time"]])
        cands += [[c] for c in named] + [[c] for c in cols[:3] if c not in named]
    for tcols in cands:
        if any(c not in cols for c in tcols):
            raise ValueError(f"time column(s) {tcols} not in the file; columns: {cols[:30]}")
        text = raw[tcols[0]].astype("string").str.strip()
        for c in tcols[1:]:
            text = text + " " + raw[c].astype("string").str.strip()
        fmts = [time_format] if time_format else TIME_FORMATS
        best = max(((f, _parse_rate(text, f)) for f in fmts), key=lambda x: x[1])
        if best[1] >= 0.99:
            return tcols, best[0], pd.to_datetime(text, format=best[0], errors="coerce")
    raise ValueError("Could not find the time column and its format automatically. Give them with "
                     "--time-column and --time-format (e.g. --time-format \"%d/%m/%Y %H:%M:%S\").")


def _numbers(s: pd.Series, decimal: str) -> pd.Series:
    t = s.astype("string").str.strip()
    t = t[t.fillna("").str.len() > 0]
    if decimal == ",":
        t = t.str.replace(",", ".", regex=False)
    return pd.to_numeric(t, errors="coerce")


def inspect(path: Path, member=None, sep=None, decimal=None, time_column=None, time_format=None,
            sheet=0, fmt=None) -> dict:
    raw, sep, fmt = _sample(path, member, sep, sheet, fmt)
    raw.columns = [str(c).strip() for c in raw.columns]
    tcols, tfmt, ts = _find_time(raw, time_column, time_format)
    others = [c for c in raw.columns if c not in tcols]
    if decimal is None:
        comma = [raw[c].astype("string").str.fullmatch(r"-?\d+,\d+").fillna(False).mean() for c in others[:20]]
        decimal = "," if (sep == ";" and comma and max(comma) > 0.5) else "."
    channels = []
    for c in others:
        n = _numbers(raw[c], decimal)
        if not len(n) or n.notna().mean() < 0.9:
            continue
        vals = set(n.dropna().unique().tolist())
        channels.append((c, "binary" if vals and vals <= {0.0, 1.0} else "continuous"))
    if not channels:
        raise ValueError("No numeric channel found in the file (checked the first rows).")
    d = ts.dropna().sort_values().diff().dt.total_seconds().dropna()
    d = d[d > 0]
    cad = float(d.median()) if len(d) else None
    regular = float((d == cad).mean()) if len(d) else 0.0
    used = {c for c, _ in channels}
    return {"sep": sep, "decimal": decimal, "format": fmt, "time_columns": tcols, "time_format": tfmt,
            "cadence_s": cad, "regular_share": regular, "channels": channels, "rows_sampled": len(raw),
            "columns_skipped": [c for c in others if c not in used]}


def _q(v) -> str:
    out = yaml.safe_dump(v, default_flow_style=True, allow_unicode=True, width=10_000).strip()
    return out[:-3].strip() if out.endswith("...") else out


def _screening_yaml(key: str, rel: str, info: dict, member, sheet, missing_markers, missing_numeric) -> str:
    cad = info["cadence_s"] or 3600.0
    cad_i = int(cad) if float(cad).is_integer() else cad
    tol = 0 if info["regular_share"] >= 0.99 else round(0.3 * cad, 3)
    gap = cad_i if tol == 0 else round(cad + tol, 3)
    const_dur = int(max(7200, 24 * cad))
    const_pts = max(6, int(math.ceil(const_dur / cad)))
    day = max(12, int(round(86400 / cad)))
    week = int(min(max(48, round(7 * 86400 / cad)), 5000))
    seg_min = max(24, min(day, 360))
    tc = info["time_columns"][0] if len(info["time_columns"]) == 1 else info["time_columns"]
    has_bin = any(k == "binary" for _, k in info["channels"])
    lines = [
        f"# Screening configuration - {key}. Created by 'python -m fyp_checker new-dataset' on {dt.date.today()}.",
        "# Generic checks only (gaps, time axis, frozen values, outliers, shifts). Add dataset-specific rules",
        "# under 'rules:' (examples in etth1.yaml and metropt3.yaml) and bump config_version after any change.",
        f"dataset: {key}",
        f"config_version: {key}-screen-0.1.0",
        "inputs:",
        "  - job: full",
        "    reader: generic",
        f"    path: {_q(rel)}",
    ]
    if member:
        lines.append(f"    member: {_q(member)}")
    if info["format"] in ("xlsx", "xls", "excel"):
        lines.append(f"    sheet: {_q(sheet)}")
    lines += [
        "    role: reference_candidate",
        f"    sep: {_q(info['sep'] or ',')}",
        f"    decimal: {_q(info['decimal'])}",
        f"    time_column: {_q(tc)}",
        f"    time_format: {_q(info['time_format'])}",
        f"    missing_markers: {_q(list(missing_markers))}    # text codes meaning 'missing', e.g. ['?', 'NA']",
        f"    missing_numeric: {_q(list(missing_numeric))}    # numbers meaning 'missing', e.g. [-200]",
        "time:",
        f"  nominal_interval_s: {cad_i}            # median spacing found in the file",
        f"  interval_tolerance_s: {tol}",
        f"  gap_threshold_s: {gap}",
    ]
    if has_bin:
        lines += ["discrete_states:", "  default_allowed: [0, 1]", "  category: suspected_measurement_defect",
                  "  action: hold"]
    else:
        lines.append("discrete_states: {}")
    lines += [
        "constant_run:",
        '  channels: ["@continuous"]',
        f"  min_points: {const_pts}",
        f"  min_duration_s: {const_dur}         # one channel exactly constant this long -> review",
        "  category: uncertain_requires_review",
        "  action: review",
        "rules: []",
        "statistical:",
        '  channels: ["@continuous"]',
        "  global_outlier: {k: 8}",
        "  isolated_spike: {k: 8}",
        "  sudden_change: {k: 10}",
        "  local_outlier: {window: 25, k: 6}",
        f"  level_shift: {{window: {week}, k: 6}}",
        f"  variance_change: {{window: {week}, ratio: 4}}",
        f"  low_variability: {{window: {day}, fraction: 0.05}}",
        "calibration:",
        "  source_job: full",
        "  partition: {type: chronological_fraction, fraction: 0.5}",
        "events: {enabled: true, action: reserve}",
        "segments:",
        f"  min_points: {seg_min}",
        "  multivariate_sets:",
        '    all: ["@all"]',
        "review_queue:",
        "  dataset_questions:",
        f"    - id: {key}_units",
        "      question: Units and meaning of the channels are not filled in yet. Complete the context file "
        "before using value-based rules.",
        "      evidence: Dataset documentation.",
    ]
    return "\n".join(lines) + "\n"


def _context_yaml(key: str, info: dict, static: bool) -> str:
    tc = info["time_columns"][0] if len(info["time_columns"]) == 1 else " + ".join(info["time_columns"])
    kind = "LLM-facing static context (no labels, no event dates)" if static else "Full context"
    out = [f"# {kind} - {key}.",
           "# Created by 'python -m fyp_checker new-dataset'. Fill in units and descriptions, then run",
           f"# 'python -m fyp_checker rehash-context {key}'.",
           "schema: fyp-generic-context-1",
           f"dataset_name: {key}"]
    if not static:
        out.append(f"source: see data/original_datasets/{key}/source.txt")
    out += ["time:", f"  column: {_q(tc)}", f"  format: {_q(info['time_format'])}",
            f"  cadence_seconds: {info['cadence_s']}", "  timezone: null     # unknown", "channels:"]
    for name, k in info["channels"]:
        out += [f"  - name: {_q(name)}", f"    kind: {k}",
                f"    role: {'digital_signal' if k == 'binary' else 'measurement'}",
                "    unit: null", "    description: null", "    group: null"]
    if not static:
        out.append("parsing_notes: []")
    return "\n".join(out) + "\n"


def _index_entry(key, full_rel, stat_rel, n, full_b, stat_b) -> str:
    return "\n".join([
        f"- key: {key}", f"  dataset_id: {key}", f"  full_context_path: {full_rel}",
        f"  llm_static_context_path: {stat_rel}", f"  number_of_reported_channels_or_stream_definitions: {n}",
        "  verified_context_scope: Created by new-dataset; units and descriptions to be completed",
        "  source_package: new-dataset", f"  full_context_sha256: {sha256_bytes(full_b)}",
        f"  static_context_sha256: {sha256_bytes(stat_b)}"]) + "\n"


def _entry_span(text: str, key: str):
    m = re.search(rf"^- key: {re.escape(key)}\s*$", text, flags=re.M)
    if not m:
        raise KeyError(f"{key} is not in context_index.yaml")
    nxt = re.search(r"^(- key: |\S)", text[m.end():], flags=re.M)
    end = m.end() + nxt.start() if nxt else len(text)
    return m.start(), end


def create(key: str, file: str, *, data_root: Path, configs: Path, contexts: Path, member=None, sep=None,
           decimal=None, time_column=None, time_format=None, sheet=0, fmt=None, missing_markers=(),
           missing_numeric=(), overwrite=False, log=print) -> dict:
    if not re.fullmatch(r"[a-z0-9_]+", key):
        raise ValueError("The dataset key must use only lowercase letters, digits and '_' (e.g. my_plant)")
    data_root = Path(data_root).resolve()
    p = Path(file)
    path = (p if p.is_absolute() else data_root / p).resolve()
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    try:
        rel = path.relative_to(data_root).as_posix()
    except ValueError:
        raise ValueError(f"Put the file inside the data folder first ({data_root / key / 'data'}), "
                         "so that everybody's checker finds it at the same place.") from None
    cfg_path = Path(configs) / f"{key}.yaml"
    ctx_dir = Path(contexts) / key
    index = Path(contexts) / "context_index.yaml"
    idx_text = index.read_text(encoding="utf-8")
    known = [e["key"] for e in (yaml.safe_load(idx_text) or {}).get("datasets", [])]
    if not overwrite and (cfg_path.exists() or key in known):
        raise FileExistsError(f"Dataset {key!r} already exists (config or context index). "
                              "Use another key, or --overwrite to replace the generated files.")
    info = inspect(path, member, sep, decimal, time_column, time_format, sheet, fmt)
    cfg_path.write_text(_screening_yaml(key, rel, info, member, sheet, missing_markers, missing_numeric),
                        encoding="utf-8")
    ctx_dir.mkdir(parents=True, exist_ok=True)
    full_b = _context_yaml(key, info, static=False).encode("utf-8")
    stat_b = _context_yaml(key, info, static=True).encode("utf-8")
    (ctx_dir / f"{key}_context.yaml").write_bytes(full_b)
    (ctx_dir / "llm_static_context_NO_LABELS.yaml").write_bytes(stat_b)
    entry = _index_entry(key, f"{key}/{key}_context.yaml", f"{key}/llm_static_context_NO_LABELS.yaml",
                         len(info["channels"]), full_b, stat_b)
    if key in known:
        a, b = _entry_span(idx_text, key)
        idx_text = idx_text[:a] + idx_text[b:]
    m = re.search(r"^notes:", idx_text, flags=re.M)
    idx_text = (idx_text[:m.start()] + entry + idx_text[m.start():]) if m else idx_text.rstrip("\n") + "\n" + entry
    index.write_text(idx_text, encoding="utf-8")
    log(f"Dataset '{key}' added: {len(info['channels'])} channels, time column {info['time_columns']} "
        f"({info['time_format']}), one reading every {info['cadence_s']} s.")
    if info["columns_skipped"]:
        log(f"Columns not used (not numeric): {info['columns_skipped']}")
    log(f"Written: {cfg_path}\n         {ctx_dir / (key + '_context.yaml')}\n"
        f"         {ctx_dir / 'llm_static_context_NO_LABELS.yaml'}\n         entry in {index}")
    log("Next: fill in units/descriptions in the context file, run "
        f"'python -m fyp_checker rehash-context {key}', then run the checker.")
    return info


def rehash(key: str, contexts: Path, log=print) -> None:
    """Record the current SHA-256 (and channel count) of a dataset's two context files in the index.
    Run this on purpose after editing a context file: the checker refuses contexts whose hash changed."""
    from .context import _normalize
    index = Path(contexts) / "context_index.yaml"
    text = index.read_text(encoding="utf-8")
    entry = next((e for e in yaml.safe_load(text)["datasets"] if e["key"] == key), None)
    if entry is None:
        raise KeyError(f"{key} is not in {index}")
    fb = (Path(contexts) / entry["full_context_path"]).read_bytes()
    sb = (Path(contexts) / entry["llm_static_context_path"]).read_bytes()
    ds = _normalize(key, entry["dataset_id"], yaml.safe_load(fb), yaml.safe_load(sb), entry["full_context_path"],
                    entry["llm_static_context_path"], sha256_bytes(fb), sha256_bytes(sb), "")
    a, b = _entry_span(text, key)
    block = text[a:b]
    block = re.sub(r"(full_context_sha256: )\S+", lambda m: m.group(1) + sha256_bytes(fb), block)
    block = re.sub(r"(static_context_sha256: )\S+", lambda m: m.group(1) + sha256_bytes(sb), block)
    block = re.sub(r"(number_of_reported_channels_or_stream_definitions: )\S+",
                   lambda m: m.group(1) + str(len(ds.sensors)), block)
    index.write_text(text[:a] + block + text[b:], encoding="utf-8")
    log(f"{key}: hashes updated in {index} ({len(ds.sensors)} channels)")
