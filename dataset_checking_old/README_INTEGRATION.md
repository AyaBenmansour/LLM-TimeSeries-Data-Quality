# Unified checker — current-branch review update (v0.2.1)

This ZIP is based on the **actual uploaded `screening_package.zip`**, including Claude's
full-scale dataset adapters, Phase-4 scripts, nine dataset contexts, and archived reports.
It is **not** the original v0.1 branch and does not replace Claude's newer repository.

Read [docs/WISSAM_REVIEW_INTEGRATION.md](docs/WISSAM_REVIEW_INTEGRATION.md) for a
point-by-point comparison of Wissam's review, the original fixes already present,
and the exact updates introduced here.

- This ZIP can be installed standalone; its `pyproject.toml` refers only to the
  included `fyp_checker` module. The original full-repository `pyproject.toml` is
  retained as `pyproject.full_repository.original.toml`.
- To update Claude's *actual* full repository, use the separate
  `fyp_checker_LATEST_review_fixes_v0_2_1.patch` instead of replacing the project
  folder. The patch deliberately leaves that repository's `pyproject.toml` alone.
- Original `results/screening/` and `results/phase4/` are preserved snapshots.
  Their output counts **have not** been regenerated after these code changes.
- The complete raw datasets were not included in your upload; do not interpret
  the included historical reports as fresh end-to-end validation.

Verification in this environment: 45 passed, 6 skipped and 5 explicitly deselected
because `pyarrow` could not be installed here. Six new integration tests passed.
All nine context files passed the current `validate-contexts` command.

No synthetic injection or LLM evaluation was performed.
