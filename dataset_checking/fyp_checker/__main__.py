"""Command line: python -m fyp_checker <dataset> [<dataset> ...]"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from .checker import Report, check
from .reader import find_files, read_table
from .settings import load_settings

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT.parent / "data" / "original_datasets"


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fyp_checker", description="Light checks before defect injection.")
    parser.add_argument("datasets", nargs="+", help="names of the files in configs/, without .yaml")
    parser.add_argument("--data", type=Path, default=DATA,
                        help="folder that contains the datasets (default: %(default)s)")
    parser.add_argument("--configs", type=Path, default=ROOT / "configs", help="folder with the settings files")
    parser.add_argument("--results", type=Path, default=ROOT / "results", help="folder for the results")
    args = parser.parse_args(arguments)

    failed = []
    for name in args.datasets:
        folder = args.results / name
        print(f"\n{name}")
        try:
            report = run(args.configs / f"{name}.yaml", args.data)
            save(report, folder)
        except Exception as error:  # the other datasets are still checked
            failed.append(name)
            print(f"  FAILED: {error if isinstance(error, (ValueError, OSError)) else repr(error)}")
            if folder.exists():
                print(f"  the results in {folder} are from an earlier run")
        else:
            print_summary(report, folder)
    if failed:
        print(f"\nFailed: {', '.join(failed)}")
    return 1 if failed else 0


def run(settings_file: Path, data: Path) -> Report:
    settings = load_settings(settings_file)
    files = find_files(data, settings)
    report = check(read_table(files, settings), settings)
    report.summary["made_from"] = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": {path.relative_to(data).as_posix() if path.is_relative_to(data) else str(path): sha256(path)
                  for path in files},
        "settings": yaml.safe_load(settings_file.read_text(encoding="utf-8")),
        "versions": {"python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__},
    }
    return report


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def save(report: Report, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("problems", "segments"):
        getattr(report, name).to_csv(folder / f"{name}.csv", index=False)
    text = json.dumps(report.summary, indent=2, ensure_ascii=False, default=str)
    (folder / "summary.json").write_text(text, encoding="utf-8")


def print_summary(report: Report, folder: Path) -> None:
    summary = report.summary
    print(f"  rows usable   {summary['usable_rows']:,} of {summary['rows']:,}")
<<<<<<< HEAD
    print(f"  segments      {summary['segments']:,}")
    if summary.get("mode") != "regions":
        print(f"  windows kept  {summary['windows_kept']:,}" + ("" if possible is None else f" of {possible:,}"))
=======
    print(f"  segments      {summary['segments']:,}, with {summary['readings_in_segments']:,} readings "
          f"and {summary['missing_in_segments']:,} missing")
>>>>>>> 339ce64416ce749f449c274f65fca893fea4297b
    for channel, problems in summary["problems_by_channel"].items():
        for problem, count in problems.items():
            print(f"  {problem:<21}{count:>9,}  {channel}")
    if summary["lost_records"]:
        print(f"  lost records  {summary['lost_records']:,}")
    for warning in summary["warnings"]:
        print(f"  WARNING: {warning}")
    print(f"  saved in      {folder}")


if __name__ == "__main__":
    sys.exit(main())
