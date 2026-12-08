# Unified deterministic screening (Phase 3) — how to run and read it

The screening framework lives in `src/fyp_checker/` (v0.2.0). It screens the nine study datasets with one
engine, writes candidate flags, review queues and **candidate** reference intervals, and never edits the raw
data in `Datasets/`. Its outputs are hypotheses for review. They are not ground truth, and none of the
intervals is certified clean.

## Run everything (restartable)

```bash
python scripts/run_screening.py            # validate contexts -> compile catalog -> screen 9 datasets -> compare
python scripts/run_screening.py --force    # recompute every job
python scripts/run_screening.py --datasets etth1 metropt3
```

Equivalent module commands (run from `src/`, or after `pip install -e .[screening]` use `fyp-checker ...`):

```bash
python -m fyp_checker validate-contexts    # schema + LLM static-context leakage scan
python -m fyp_checker compile              # hash-pinned normalized catalog -> results/screening/normalized_catalog.json
python -m fyp_checker run --dataset batadal [--jobs test] [--force]
python -m fyp_checker run-all [--force]
python -m fyp_checker compare              # reconcile with previous per-dataset audits
python -m fyp_checker export-llm-context --dataset etth1 --to some/folder/static.yaml
```

### Complete-collection runs (full coverage)

```bash
python scripts/run_screening.py --full      # everything above + the two full-collection drivers + coverage
python -m fyp_checker bdg2-full             # all 3,053 BDG2 meters (8 raw tables), cleaned-vs-raw, metadata, weather,
                                            #   kaggle.csv / meters.zip reconciliation -> results/screening/bdg2_full/
python -m fyp_checker sf-full --workers 8   # both Smart Factory collections (5,912 subprocess XES, ~130 GB):
                                            #   streaming lxml parse, per-file checkpoints, 3 passes
                                            #   -> results/screening/smart_factory_iot_full/
python -m fyp_checker coverage              # file inventory + SHA-256, archive/twin equivalence,
                                            #   FULL_DATASET_COVERAGE_SUMMARY.csv
```

* **TEP** is screened in full by the normal `run` command: 2 fault-free jobs and 40 per-fault jobs
  (`faulty_{training|testing}_faultNN`), each checked against the publisher MD5 and run/sample counts. Faulty
  runs are `not_reference_split`; the fault onsets are registry events (`llm_visibility: forbidden`).
* **Penmanshiel** is split into four regime segments at the observed export-regime transitions, and calibration
  is fitted separately per regime class (`partition: per_regime_class`).
* **sf-full** resumes per file: a file is skipped when its checkpoint has the same size, mtime, code hash and
  config hash. Every file is hashed while it is parsed, and raw byte counts of `key="stream:point"` and `<event>`
  tags are compared with the parsed counts. A file that is not well-formed keeps everything before the error. If
  raw point tags remain after the error, a resynchronising per-point salvage parses the rest and counts every
  unparseable fragment (`complete_salvaged`). Records without a `stream:observation` attribute are kept as their own
  stream, and events without measurements are counted separately from missing values.
* **bdg2-full** runs the same `Screener` as the 15-meter pilot, so `pilot_comparison.csv` must show identical
  accounting for the pilot meters.
* Reference machine timings: bdg2-full about 11 min. sf-full is about 40 min with 8 workers (peak about 1.5 GB per
  worker); progress is written to `_run.log`.

A finished job is skipped unless its config, its input files (size and mtime), the context hash, the code
version or the package source hash (`code_sha256`) changed. Each job is written to a temp folder and then
swapped into place, so you can restart an interrupted run.

Full run on the reference machine (14 cores, 32 GB): about 3 minutes. Peak memory is set by MetroPT-3
(1.5 M rows x 15) and Household (2.1 M rows x 7).

Dependencies: numpy, pandas, PyYAML, pyarrow (Parquet), lxml (XES streaming), jsonschema, rdata (TEP `.RData`).
`pyreadr` is not used because its native DLL is blocked by Windows application control on the reference
machine.

## Inputs

| What | Where |
|---|---|
| Audited contexts (hash-pinned) | `configs/contexts/` + `context_index.yaml` (SHA-256 of every context and static file) |
| Normalized catalog schema | `configs/contexts/normalized_catalog.schema.json` |
| Leakage-scan reviewed exceptions | `configs/contexts/leakage_allowlist.yaml` |
| Screening configs (versioned) | `configs/screening/<dataset>.yaml` (`config_version`; SHA-256 recorded per run) |
| Documented event registry | `configs/events/event_registry.csv` (publisher events only; `llm_visibility: forbidden`) |
| Previous-audit metrics | `configs/screening/previous_results.yaml` |
| Raw data (read-only) | `Datasets/` |

## Outputs per dataset/job: `results/screening/<dataset>/<job>/`

| File | Content |
|---|---|
| `candidate_flags.csv` | Every flag, with category, evidence level, reference action, rule, channel(s), time span, row ids, score and details |
| `channel_summary.csv` | Exclusive per-channel accounting: original = invalid + held + reserved + not-reference + eligible; eligible = retained + short excluded |
| `candidate_reference_intervals_per_channel.csv` | Per-channel candidate intervals, split at gaps, runs and regime boundaries (`qualification = provisional_not_verified`) |
| `candidate_reference_intervals_multivariate.csv` | Intersections for the configured channel sets |
| `contextual_review_queue.csv` | Phase 4 input: one question per item, reviewer decision columns left blank |
| `time_axis_audit.csv` | Per group: invalid/duplicate/out-of-order timestamps, gaps, irregular intervals |
| `documented_events_applied.csv` | Registry events that touched this job |
| `publisher_annotation__*.csv` | Publisher-provided annotations (for example BDG2 cleaned-vs-raw, Smart Factory version comparison), kept separate from screening |
| `INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/` | Label columns (BATADAL `ATT_FLAG`, TEP `faultNumber`), split off at ingest |
| `value_resolution_regimes.csv` | Penmanshiel only: export-regime runs |
| `screening_summary.json`, `run_manifest.json` | Counts, parameters, software versions, input SHA-256, config/context/code hashes, timings |

The frozen calibration profile is stored once per dataset in `results/screening/<dataset>/_calibration/frozen_profile.json`,
with its provenance (source job, partition, input SHA-256, number of documented-event rows removed).

Cross-dataset outputs: `comparison_with_previous.csv` and `dataset_overview.csv` in `results/screening/`.

## Categories, evidence levels and actions

| Category | Meaning | Typical action |
|---|---|---|
| `structural_issue` | Deterministic file/time-axis problem (missing value, invalid or duplicate timestamp, gap) | exclude / boundary |
| `suspected_measurement_defect` | Strong but unverified artifact candidate (for example an all-channel freeze) | hold |
| `uncertain_requires_review` | Context-dependent finding that might be legitimate operation | review or hold |
| `documented_process_event` | Publisher-documented event (attack, leak) | reserve (excluded from reference, kept for separate anomaly tests) |
| `statistical_candidate` | Statistical outlier or change | review only; never converted into a defect automatically |

Evidence levels: `documented_evidence`, `deterministic_observation`, `statistical_suspicion`,
`unverified_interpretation`.

## Leakage and calibration safeguards

* Label columns are removed at ingest and stored only under `INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/`.
* LLM-facing static contexts are exported byte-for-byte from the hash-pinned `*_NO_LABELS.yaml`. `validate-contexts`
  fails on any registry event date or label/screening term, unless a reviewed allowlist entry covers it.
* Calibration is fitted once, on a declared partition of a `reference_candidate` job. The run refuses any other
  role. Rows inside documented events are removed from the partition. The profile is frozen and reused for
  every other job of the dataset. It is re-fitted only when the calibration config, its events or its inputs change.

## Tests

```bash
python -m pytest tests/screening -q   # 41 tests; the real-data ones skip if Datasets/ is absent
```
