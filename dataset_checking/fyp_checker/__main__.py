"""Command line: python -m fyp_checker <dataset> [<dataset> ...]"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .checker import Report, check
from .reader import read_table
from .settings import load_settings

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(prog="fyp_checker", description="Light checks before defect injection.")
    parser.add_argument("datasets", nargs="+", help="names of the files in configs/, without .yaml")
    parser.add_argument("--data", type=Path, default=ROOT.parent / "data" / "Phase1_Datasets",
                        help="folder that contains the datasets (default: %(default)s)")
    args = parser.parse_args()

    for name in args.datasets:
        settings = load_settings(ROOT / "configs" / f"{name}.yaml")
        report = check(read_table(args.data / settings.file, settings), settings)
        folder = ROOT / "results" / name
        save(report, folder)
        print_summary(name, report, folder)


def save(report: Report, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    report.problems.to_csv(folder / "problems.csv", index=False)
    report.windows.to_csv(folder / "windows.csv", index=False)
    (folder / "summary.json").write_text(json.dumps(report.summary, indent=2), encoding="utf-8")


def print_summary(name: str, report: Report, folder: Path) -> None:
    summary = report.summary
    print(f"\n{name}")
    print(f"  rows usable   {summary['usable_rows']:,} of {summary['rows']:,}")
    print(f"  windows kept  {summary['windows_kept']:,} of {summary['windows_without_any_problem']:,}")
    for problem, count in summary["problems"].items():
        print(f"  {problem:<20}{count:,}")
    print(f"  saved in      {folder}")


if __name__ == "__main__":
    main()
