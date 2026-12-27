"""Command line: python -m fyp_checker <command> ..."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .context import (export_llm_static, load_catalog, save_catalog,
                      scan_static_context_for_leakage, validate_catalog,
                      apply_leakage_allowlist)
from .pipeline import DEFAULTS, dataset_keys, run_all, run_dataset


def validate_contexts(contexts: Path, events: Path) -> list[str]:
    """Schema-validate the normalized catalog and scan every LLM-facing static file for leakage.

    Returns OPEN problems only (non-empty = failure). Reviewed allowlist entries in
    ``<contexts>/leakage_allowlist.yaml`` are reported separately (accepted / pending user decision).
    """
    import pandas as pd
    import yaml
    catalog = load_catalog(contexts)
    validate_catalog(catalog, contexts / "normalized_catalog.schema.json")
    stamps: dict[str, list[str]] = {}
    if events.exists():
        ev = pd.read_csv(events, dtype=str, keep_default_na=False)
        for _, e in ev.iterrows():
            stamps.setdefault(e["dataset"], []).extend([e["start"], e["end_inclusive"]])
    al_path = contexts / "leakage_allowlist.yaml"
    allow = (yaml.safe_load(al_path.read_text(encoding="utf-8")) or {}).get("entries", []) if al_path.exists() else []
    problems = []
    for k, ds in catalog.items():
        text = (contexts / ds.llm_source_path).read_text(encoding="utf-8")
        found = scan_static_context_for_leakage(text, stamps.get(k, []))
        open_, pending, accepted = apply_leakage_allowlist(k, found, allow)
        problems += [f"{k}: {p}" for p in open_]
        for p_ in pending:
            print(f"PENDING  {k}: {p_}")
        for p_ in accepted:
            print(f"accepted {k}: {p_}")
    return problems


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="fyp-checker",
                                description="Unified deterministic screening; outputs are candidates, NOT ground truth.")
    p.add_argument("--contexts", default=str(DEFAULTS["contexts"]))
    p.add_argument("--configs", default=str(DEFAULTS["configs"]))
    p.add_argument("--events", default=str(DEFAULTS["events"]))
    p.add_argument("--data-root", default=str(DEFAULTS["data_root"]))
    p.add_argument("--output", default=str(DEFAULTS["output"]))
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="List dataset keys and sensor counts")
    c = sub.add_parser("compile", help="Verify hashes, validate schema, save normalized catalog")
    c.add_argument("--catalog-out", default=None)
    sub.add_parser("validate-contexts", help="Schema validation + LLM static-context leakage scan")
    e = sub.add_parser("export-llm-context", help="Copy the exact hash-pinned label-free static context")
    e.add_argument("--dataset", required=True)
    e.add_argument("--to", required=True)
    r = sub.add_parser("run", help="Screen one dataset (all or selected jobs)")
    r.add_argument("--dataset", required=True, help="dataset key = file name in configs/screening")
    r.add_argument("--jobs", nargs="*")
    r.add_argument("--force", action="store_true", help="Recompute even if an up-to-date run exists")
    a = sub.add_parser("run-all", help="Screen every dataset whose data is present (or --datasets ...); "
                                       "datasets without data are skipped; completed jobs are skipped")
    a.add_argument("--datasets", nargs="*")
    a.add_argument("--force", action="store_true")
    sub.add_parser("compare", help="Compare outputs with previous dataset-specific screening")
    nd = sub.add_parser("new-dataset", help="Add a dataset from one CSV/TXT/Excel/Parquet file (no Python needed)")
    nd.add_argument("key", help="short name, lowercase letters/digits/_ (e.g. my_plant)")
    nd.add_argument("file", help="the data file, inside the data folder (e.g. my_plant/data/plant.csv)")
    nd.add_argument("--member", help="file name inside a ZIP")
    nd.add_argument("--sep", help="column separator (found automatically)")
    nd.add_argument("--decimal", help="',' for decimal commas (found automatically)")
    nd.add_argument("--time-column", nargs="+", help="time column, or two columns such as: Date Time")
    nd.add_argument("--time-format", help="e.g. %%Y-%%m-%%d %%H:%%M:%%S (found automatically)")
    nd.add_argument("--sheet", default=0, help="Excel sheet")
    nd.add_argument("--missing-markers", nargs="*", default=[], help="text codes meaning missing, e.g. ? NA")
    nd.add_argument("--missing-numeric", nargs="*", type=float, default=[], help="numbers meaning missing, e.g. -200")
    nd.add_argument("--overwrite", action="store_true")
    bd = sub.add_parser("build-datasets", help="Step 2: label the full series (dataset B) and cut the clean "
                                               "pieces (dataset A) from the decisions files")
    bd.add_argument("--datasets", nargs="*")
    ap_ = sub.add_parser("approve", help="Step 3: approve a dataset's labels and pieces (locks them)")
    ap_.add_argument("dataset")
    ap_.add_argument("--reviewer", required=True)
    ap_.add_argument("--note", default="")
    sub.add_parser("datasets-status", help="Which datasets are approved, changed since approval, or not approved")
    rh = sub.add_parser("rehash-context", help="Record the new SHA-256 of a dataset's context files after editing them")
    rh.add_argument("key")
    sf = sub.add_parser("sf-full", help="Screen the COMPLETE Smart Factory collections (streaming, checkpointed)")
    sf.add_argument("--workers", type=int, default=None)
    sf.add_argument("--force", action="store_true")
    sf.add_argument("--passes", default="123", help="any of 1 (parse+checks), 2 (statistics), 3 (aggregate)")
    sf.add_argument("--limit", type=int, default=None, help="testing only: first N files per version")
    sf.add_argument("--sf-output", default=None)
    bf = sub.add_parser("bdg2-full", help="Screen the COMPLETE BDG2 fleet (all meters, cleaned, metadata, weather)")
    bf.add_argument("--force", action="store_true")
    bf.add_argument("--bdg2-output", default=None)
    cv = sub.add_parser("coverage", help="File inventory, archive equivalence, coverage summary")
    cv.add_argument("--skip-archives", action="store_true", help="reuse an existing archive_equivalence.json")
    args = p.parse_args(argv)
    kw = dict(contexts=args.contexts, configs=args.configs, events=args.events, data_root=args.data_root,
              output=args.output)
    if args.cmd == "list":
        for k, ds in load_catalog(args.contexts).items():
            print(f"{k:<28} {len(ds.sensors):>3} sensors  {ds.scope_note}")
        return 0
    if args.cmd == "compile":
        cat = load_catalog(args.contexts)
        validate_catalog(cat, Path(args.contexts) / "normalized_catalog.schema.json")
        dest = args.catalog_out or str(Path(args.output) / "normalized_catalog.json")
        save_catalog(cat, dest)
        print(f"Validated {len(cat)} contexts against schema; catalog written to {dest}")
        return 0
    if args.cmd == "validate-contexts":
        problems = validate_contexts(Path(args.contexts), Path(args.events))
        print(f"schema: OK ({len(load_catalog(Path(args.contexts)))} datasets)")
        if problems:
            print("LEAKAGE PROBLEMS:\n  " + "\n  ".join(problems))
            return 1
        print("leakage scan: OK (no registry event dates or label vocabulary in LLM static contexts)")
        return 0
    if args.cmd == "export-llm-context":
        export_llm_static(args.contexts, args.dataset, args.to)
        print(f"Verified label-free context copied to {args.to}")
        return 0
    if args.cmd in ("run", "run-all"):
        known = dataset_keys(args.configs)
        asked = [args.dataset] if args.cmd == "run" else (args.datasets or [])
        unknown = [k for k in asked if k not in known]
        if unknown:
            print(f"Unknown dataset(s): {unknown}. Known: {', '.join(known)}")
            return 2
    if args.cmd == "new-dataset":
        from .newdataset import create
        tc = args.time_column[0] if args.time_column and len(args.time_column) == 1 else args.time_column
        sheet = int(args.sheet) if str(args.sheet).isdigit() else args.sheet
        create(args.key, args.file, data_root=Path(args.data_root), configs=Path(args.configs),
               contexts=Path(args.contexts), member=args.member, sep=args.sep, decimal=args.decimal,
               time_column=tc, time_format=args.time_format, sheet=sheet, missing_markers=args.missing_markers,
               missing_numeric=args.missing_numeric, overwrite=args.overwrite)
        return 0
    if args.cmd == "build-datasets":
        from .datasets import build_all
        res = build_all(args.datasets, data_root=args.data_root, contexts=args.contexts, configs=args.configs,
                        screening=args.output)
        return 1 if any("error" in v for v in res.values()) else 0
    if args.cmd == "approve":
        from .datasets import approve
        approve(args.dataset, args.reviewer.strip().lower(), args.note)
        return 0
    if args.cmd == "datasets-status":
        from .datasets import status
        status()
        return 0
    if args.cmd == "rehash-context":
        from .newdataset import rehash
        rehash(args.key, Path(args.contexts))
        return 0
    if args.cmd == "run":
        res = run_dataset(args.dataset, force=args.force, jobs=args.jobs, **kw)
        print(json.dumps(res, indent=2))
        return 0 if all(v["status"] in ("complete", "skipped_up_to_date", "blocked") for v in res.values()) else 1
    if args.cmd == "run-all":
        res = run_all(args.datasets, force=args.force, **kw)
        print(json.dumps(res, indent=2))
        bad = [k for k, v in res.items() for j in v.values() if j["status"] == "failed"]
        return 1 if bad else 0
    if args.cmd == "sf-full":
        from .sf_full import run as sf_run
        out = Path(args.sf_output) if args.sf_output else Path(args.output) / "smart_factory_iot_full"
        st = sf_run(Path(args.data_root), out, Path(args.configs) / "smart_factory_iot_full.yaml",
                    workers=args.workers, force=args.force, passes=tuple(args.passes), limit=args.limit)
        print(json.dumps(st, indent=2, default=str))
        return 1 if st.get("pass1", {}).get("failed") else 0
    if args.cmd == "bdg2-full":
        from .bdg2_full import run as bdg2_run
        out = Path(args.bdg2_output) if args.bdg2_output else Path(args.output) / "bdg2_full"
        st = bdg2_run(Path(args.data_root), out, Path(args.configs) / "bdg2_full.yaml", Path(args.contexts),
                      force=args.force)
        print(json.dumps({k: v for k, v in st.items() if k not in ("software", "weather")}, indent=2, default=str))
        return 0
    if args.cmd == "coverage":
        from .coverage import run as cov_run
        print(json.dumps(cov_run(Path(args.data_root), Path(args.output), Path(args.configs),
                                 skip_archives=args.skip_archives), indent=2, default=str))
        return 0
    if args.cmd == "compare":
        from .compare import compare_all
        table = compare_all(Path(args.output), Path(args.configs) / "previous_results.yaml")
        print(table.to_string(index=False))
        return 0
    return 2
