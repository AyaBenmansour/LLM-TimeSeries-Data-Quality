"""One restartable command for the whole Phase 3 screening.

    python scripts/run_screening.py            # validate contexts, compile catalog, screen all 9 datasets, compare
    python scripts/run_screening.py --force    # recompute every job even if up to date
    python scripts/run_screening.py --datasets etth1 bdg2
    python scripts/run_screening.py --full     # + complete BDG2 fleet, complete Smart Factory collections
                                               #   (~130 GB XES, streaming, checkpointed) and coverage accounting

Completed jobs are skipped unless the config, input files (size+mtime), context hash, code version or code
hash changed. Each job is written atomically, so an interrupted run can simply be started again.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fyp_checker.cli import main  # noqa: E402


def run(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--force", action="store_true")
    p.add_argument("--datasets", nargs="*")
    p.add_argument("--full", action="store_true", help="also run bdg2-full, sf-full and coverage")
    p.add_argument("--workers", type=int, default=None, help="sf-full worker processes")
    a = p.parse_args(argv)
    for step in (["validate-contexts"], ["compile"]):
        rc = main(step)
        if rc:
            print(f"step {step[0]} failed (exit {rc}); stopping before screening.")
            return rc
    run_args = ["run-all"] + (["--force"] if a.force else []) + (["--datasets", *a.datasets] if a.datasets else [])
    rc = main(run_args)
    if a.full:
        rc = main(["bdg2-full"] + (["--force"] if a.force else [])) or rc
        rc = main(["sf-full"] + (["--force"] if a.force else []) +
                  (["--workers", str(a.workers)] if a.workers else [])) or rc
        main(["coverage"])
    main(["compare"])
    return rc


if __name__ == "__main__":
    raise SystemExit(run())
