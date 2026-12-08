# Wissam review integration — current screening branch (7 Dec 2026)

## Which codebase this updates

**Base:** the user's `screening_package.zip` (the modern Claude Code screening tree containing
`bdg2_full.py`, `sf_full.py`, Phase-4 scripts, and the full-coverage reports). **Not** the
original `fyp_unified_checker_v1` / 18-test branch. The original archive is unchanged.

This is a **mergeable update**, not a completed scientific sign-off. It does not rerun
all 53.56 million BDG2 meter-hours or the Smart Factory collections, because those raw
files are not in the uploaded screening package.

## Review point-by-point

| Original review item | Already in the uploaded modern code | New work in this update |
|---|---|---|
| 1. Physical/cross-sensor/scale checks | Penmanshiel export regimes and scale shifts; negative RPM; mean/min/max; wind sensor comparison; Household submeter energy-balance; condition rules | Preserved. No new unsupported physical thresholds. |
| 2. Normal operating-state false alarms | `constant_run.exempt_values` in BATADAL (value-only), per-channel flag categories, aggregated queues | Added **optional, approval-gated** `normal_state_rules` to annotate a matching review flag. Original flags, eligibility actions, and row counts remain. Explained flags receive a compact spot-check queue item. Added exact-time multichannel review grouping for Penmanshiel. |
| 3. Missing single-hour timestamps | Fixed-cadence jobs already set `gap_threshold_s` to the nominal interval (with documented tolerance). Thus a 2-hour difference in hourly data splits a reference segment. | Added a regression test and prevented hold-margin dilation from crossing a recording gap. For irregular streams, cadence assumptions still require dataset-specific review. |
| 4. Review before injection | Phase-3 candidates all `provisional_not_verified`; Phase-4 status policy and human-review outputs already exist. | Added a separate **fail-closed approval export** (`fyp_checker.reference_gate`) that refuses unsigned or stale approvals. **The actual injection CLI was NOT present in the uploaded ZIP**: integrate its consumption of the approved export before injecting. |

## Changed files for integration into Claude's main repository

- `src/fyp_checker/screen.py`: in-segment hold margins; human-approved operating-state explanation annotations (never deletion or un-holding).
- `src/fyp_checker/review.py`: group identical same-time multichannel freeze findings into one review item (preserves per-channel raw flags); compact spot-check for flags explained by approved state rules.
- `src/fyp_checker/reference_gate.py`: human-review approval export for injection staging (new, fail-closed).
- `configs/screening/penmanshiel_wt08.yaml`: enable grouped review of synchronized channel freezes; config version bumped from 0.3.0 to 0.3.1.
- `tests/screening/test_review_integration_v021.py`: six additional regression tests (gaps, margins, approved/unapproved state rules, grouped flags, stale approvals).
- `docs/WISSAM_REVIEW_INTEGRATION.md`: this handoff document.

**Do not overwrite Claude's full-repository `pyproject.toml` when applying the patch.**
The stand-alone screening ZIP has a separate `pyproject.toml` with only `fyp_checker`,
because the uploaded screening-only archive did *not* contain `src/tsdq`. The original
full-repository configuration is retained as `pyproject.full_repository.original.toml`
for comparison. The mergeable `.patch` intentionally does not change `pyproject.toml`.

## Example: enabling an approved state rule

Only add a rule after an actual contextual review and a recorded approval:

```yaml
normal_state_rules:
  - id: batadal_PU4_zero_flow_when_off
    enabled: true
    status: approved
    approved_by: "Reviewer name"
    approved_on: "2026-12-07"
    evidence: "Internal reviewed-evidence ID, plots and source record"
    channels: [F_PU4]
    applies_to: [long_exact_constant]
    normal_when: "S_PU4 == 0"
```

The full flagged interval must match `normal_when`. The original `long_exact_constant`
flag remains in `candidate_flags.csv`, with `operating_state_rule_id` and
`operating_state_rule_evidence`. A compact review-queue item requests a spot-check.
This does **not** mean the observation is confirmed clean and it does **not** lift an
existing `hold` or `exclude` action. Unapproved enabled rules are rejected.

**Do not copy the review PDF's MetroPT suggestion `COMP > 0.5 means running`.**
The source interpretation is `COMP=1`: no air intake (off or unloaded), **not**
necessarily an actively running compressor.

### Unresolved BATADAL exemption policy

The current `batadal.yaml` still contains *value-only* exemptions for zero pump flows
and certain tank-level limits. These were in Claude's existing code. This update
**does not silently replace them** (that would change the full-data flag counts).
Before human sign-off, review representative zero-flow cases with corresponding
pump/valve status and consider replacing broad exemptions with approved state-aware
rules. Do not treat a flat signal as normal solely because its value equals zero.

### Margins require a policy decision

The uploaded current code still explicitly applies `margin_points: 5` to the Household
all-channel freeze and `margin_points: 2` to Penmanshiel scale-shift candidates.
This does **not** agree with a strict interpretation of the PDF's "no extra points
removed around a flag". We retained those configured policy choices to preserve
existing approved or audited counts, while fixing the bug that allowed the margins
to cross a recording gap. If the team decides on **zero margins**, change the values
and rerun the affected jobs with revised config versions and fresh accounting.

## Human approval gate (separate staging command)

This is a helper for the **next** controlled-injection phase, not a substitute for
review nor a cryptographic signature system. It requires an explicit reviewer name,
date, evidence, interval hash and approval decision. It exports only signed intervals
marked `provisional_reference` or `qualified_reference` with `injection_target_role=target`.
Excluded, reserved and approval-pending intervals cannot be exported.

```powershell
python -m fyp_checker.reference_gate prepare `
  --candidates FINAL_REFERENCE_CANDIDATES.csv `
  --output approvals_to_review.csv --limit 100
# Reviewers fill decision=approved_for_injection, reviewer, approved_on, evidence for specific rows.
python -m fyp_checker.reference_gate verify `
  --candidates FINAL_REFERENCE_CANDIDATES.csv `
  --approvals approvals_to_review.csv `
  --output approved_reference_intervals.csv
```

Unsigned templates intentionally fail verification. Changed row bounds, channel,
job, status or target role invalidate the approval hash. **The injector must be wired
to accept only `approved_reference_intervals.csv` before starting any injection**;
this ZIP does not contain the injector.

## Applying the merge patch to the current full repository

From the project root, with the current code backed up or in a Git working tree:

```powershell
git apply --check --ignore-whitespace "path/to/fyp_checker_LATEST_review_fixes_v0_2_1.patch"
git apply --ignore-whitespace "path/to/fyp_checker_LATEST_review_fixes_v0_2_1.patch"
```

The `--ignore-whitespace` option is needed because two source files in the supplied
Windows archive use CRLF line endings. The patch was checked against the exact
uploaded source and tested for identical content after line-ending normalization.
This is an ordinary source patch; it does **not** replace `pyproject.toml`, old
Phase-4 reports or any dataset files. Review and test locally before committing.

## Installation and tests

```powershell
python -m pip install -e ".[test]"  # Internet / wheels required for pyarrow, lxml, rdata, jsonschema
python -m pytest tests/screening -q
```

Environment-local verification performed here:

- Standalone editable installation works with `python -m pip install -e . --no-deps --no-build-isolation`.
- **45 passed, 6 skipped, 5 deselected** for tests that do not require unavailable Parquet support.
- Five further tests require `pyarrow`, which was not available and could not be fetched due to no network.
  Those five were explicitly deselected, **not** claimed passing.
- Synthetic integration tests specifically for this patch: **6 passed**.
- `src/fyp_checker/sf_full.py` and `checks.py` were **unchanged**, so the independent
  Smart Factory per-file `sf_full.code_sha256()` hash is unaffected by these fixes.

## What Claude must do before resuming downstream work

1. Apply the small patch to its current repository, not the old v0.1 branch.
2. Inspect compatibility with any edits made *after* the `screening_package.zip` snapshot.
3. Re-run the full suite in an environment containing `pyarrow`, `rdata`, and the actual raw files.
4. Re-run **affected non-Smart-Factory** screening jobs where screening code/config changed;
   compare flags, review queues, holds and reference segments; re-generate Phase-4 artifacts.
5. Decide on the BATADAL broad exemptions and the two configured margin policies.
6. Review and approve any proposed normal-state rules, then enable them in config.
7. Make the actual injection entrypoint accept **only** the approved export, with a test
   that an unsigned or stale manifest causes the injection command to refuse execution.

**Do not use old `results/screening` / `results/phase4` outputs as if they were recomputed after this patch.**
They remain baseline snapshots until the relevant jobs and Phase-4 reports are regenerated.
