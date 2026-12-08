# Full-Dataset Screening Report: All Nine FYP Datasets

*Framework `fyp_checker` 0.2.0 with the full-coverage drivers (`bdg2-full`, `sf-full`, `coverage`). Run on
2026-12-06 on the reference machine (14 cores, 31.5 GB RAM). All numbers come from `results/screening/`.
Coverage accounting is in [FULL_DATASET_COVERAGE_SUMMARY.csv](FULL_DATASET_COVERAGE_SUMMARY.csv) and
[DATASET_COVERAGE_MANIFEST.csv](DATASET_COVERAGE_MANIFEST.csv). Run instructions: [docs/screening.md](docs/screening.md).*

**Scope of this work.** Every observation, channel, timestamp, run, meter, event and trace in the nine datasets
was screened, or was explicitly counted and excluded with a stated reason. Nothing was sampled or truncated.
No defect injection, model training or LLM evaluation was started. No candidate interval is described as clean:
every one carries `qualification = provisional_not_verified`. Publisher annotations (BATADAL attacks, TEP faults,
MetroPT leaks, BDG2 cleaned tables, the Smart Factory "issues" version) are kept apart from screening findings.
They are never treated as confirmed measurement defects and never enter LLM-facing context.

---

## 1. Status per dataset

| Dataset | Status | Records processed / expected | Notes |
|---|---|---|---|
| Household | **COMPLETE** | 2,075,259 / 2,075,259 rows × 7 channels (14,526,813 cells) | 25,979 missing rows (`?` and empty) are counted as structural, not dropped |
| Air Quality | **COMPLETE** | 9,357 / 9,357 rows × 13 channels | `-200` is parsed as the documented missing code. The XLSX twin equals the CSV within CSV rounding (121,641/121,641 cells). The 114 blank trailing `;` lines contain no fields. UCI states 9,358 instances (1-record discrepancy, see §6) |
| BATADAL | **COMPLETE** | train1 8,761, train2 4,177, test 2,089 rows × 43 | Attack windows stay in the event registry (reserved), separate from defects |
| TEP | **COMPLETE** | 2 fault-free + 40 per-fault jobs. Faulty: 5,000,000 training + 9,600,000 testing rows × 52 | All 4 publisher MD5s match. 500 runs per job; every run has samples 1..N with no gaps |
| ETTh1 | **COMPLETE** | 17,420 / 17,420 rows × 7 | unchanged |
| Penmanshiel WT08 | **COMPLETE** (hourly derivative) | 25,867 / 25,867 rows × 65 | Split into 4 regime segments, with regime-specific calibration. The 10-minute upstream SCADA is a separate dataset and is out of scope |
| BDG2 | **COMPLETE** | 3,053 / 3,053 meters × 17,544 h (53,561,832 meter-hours). Weather: 331,166 rows × 8 variables | Raw vs publisher-cleaned compared cell by cell. `kaggle.csv` and `meters.zip` are excluded by scope, after reconciliation |
| MetroPT-3 | **COMPLETE** | 1,516,948 / 1,516,948 rows × 15 | unchanged |
| Smart Factory | **cleaned: COMPLETE; issues: PARTIAL** | cleaned 3,118/3,118 files, 136,208,108/136,208,108 points. issues 2,794/2,794 files, 114,966,087/116,535,853 raw point tags parsed (98.653%) | The 1,569,766 unparsed tags are malformed XML fragments in 2 publisher files. They are counted, not hidden (§4.9) |

71 partitions are accounted for: 61 COMPLETE, 1 COMPLETE_NO_EXTERNAL_COUNT (the earlier 5-pair Smart Factory
subset), 1 PARTIAL (Smart Factory issues) and 8 EXCLUDED_BY_SCOPE (documentation, format twins, archives,
derivatives and the upstream Penmanshiel data).

A partition is COMPLETE only when the processed records equal the expected count and the per-channel
accounting identity holds:
original = invalid + held + reserved + not-reference + eligible, and eligible = retained + short-excluded.
Smart Factory is complete only when the raw byte census of `key="stream:point"` tags = parsed + unparseable
points.

## 2. Execution

| Step | Command | Wall time | Peak memory |
|---|---|---|---|
| 7 small/medium datasets + TEP (52 jobs) | `python -m fyp_checker run-all` | ≈ 25 min (TEP ≈ 20 min) | ≈ 8 GB (decoded 0.84 GB `Faulty_Testing.RData`, cached once per partition) |
| BDG2 fleet | `python -m fyp_checker bdg2-full` | 12 min | ≈ 3 GB |
| Smart Factory, both collections | `python -m fyp_checker sf-full --workers 8` | 26 min pass 1 (129.7 GB), plus passes 2–3 | ≤ 1.5 GB per worker |
| Inventory, SHA-256, archive CRC checks | `python -m fyp_checker coverage` | ≈ 15 min | < 1 GB |

* **Integrity.** Every input file is hashed with SHA-256. TEP members are checked against the publisher MD5s.
  Every zip member (Smart Factory 3,119 + 2,795 + 5 outer, BDG2 17) has its CRC-32 checked against the extracted
  file: all identical.
* **Restart and determinism.**
  * Pipeline jobs resume from manifests. A job is skipped only if config, input size+mtime, context hash and
    package source hash are all unchanged.
  * `sf-full` keeps a JSON checkpoint per file, keyed by size, mtime, code hash and config hash.
  * `bdg2-full` keeps a status file per meter type, keyed by input SHA-256 and code/config hash.
  * Re-running BDG2 reproduced identical flag counts for all 8 types.
* **Cross-chunk state.**
  * XES files are streamed with lxml (32 KiB reads), but each stream's points are kept for the whole file
    before any check runs. A constant run or gap that crosses read chunks is therefore found as one run (test
    `test_streaming_constant_run_spans_parser_chunks_and_census_matches`).
  * Tabular files are screened as whole groups, so there are no chunk boundaries.
  * Groups (TEP runs, BDG2 meters, Smart Factory sub-events, Penmanshiel regime segments) are never crossed.

## 3. Coverage-driven vs logic-driven changes against the previous results

| Dataset | Change | Cause |
|---|---|---|
| Household, Air Quality, BATADAL, ETTh1, MetroPT-3, BDG2 pilot, SF 5-pair | none: identical flag counts to the v0.2 run (78,090 / 1,260 / 2,582+1,480+765 / 698 / 3,161 / 330 / 1,645) | — |
| TEP | 2 → 42 jobs. +40 faulty jobs (14.6 M rows) | **coverage** (faulty partitions added). Fault-free results unchanged (2,745 / 4,929 flags; xmeas_37 negatives 9,280 / 18,010 match the earlier audit) |
| BDG2 | 15 → 3,053 meters, + weather, + cleaned-vs-raw for all types | **coverage**. The 15 pilot meters give identical accounting in the fleet run (`pilot_comparison.csv`: 15/15 identical) |
| Smart Factory | 5 pairs → 5,912 subprocess files, 252.7 M raw points | **coverage** |
| Penmanshiel | statistical flags 7,821 → 5,172 (observations 61,214 → 15,791). Global-outlier observations 49,747 → 8,667 | **logic** (regime-specific calibration). Reproducing the old config on the current code gives exactly the old counts. Holds (5,495 cells), uncertain flags (360 → 357; the 3 `value_resolution_regime_change` flags disappear because the transitions are now group boundaries) and candidate intervals (1,061) are unchanged |

## 4. Findings per dataset

### 4.1 Household, Air Quality, BATADAL, ETTh1, MetroPT-3
These were already screened in full in v0.2. The re-run with the current code reproduces every count; see
SCREENING_VALIDATION_REPORT.md §2. New in this pass: the Air Quality XLSX is shown to be a format twin of the
CSV, cell for cell within CSV rounding.

### 4.2 TEP (all partitions)
* All 4 RData members match the publisher MD5s. Each job has 500 runs with samples 1..500 (training) or 1..960
  (testing). There is no unexpected fault code and no bad sample sequence. Run boundaries are group boundaries.
* Faulty runs are `not_reference_split`, so they contribute no candidate intervals. The documented fault onsets
  are registry events (reserved: 4,810,000 training rows and 8,010,000 testing rows, i.e. 20 × 500 × the samples
  from onset to run end). Their `llm_visibility` is `forbidden`.
* Analyser sample-and-hold is not treated as a freeze. The constant-run rule respects the catalog's
  `sample_and_hold_minutes`, and this was unchanged from v0.2.
* **Internal, label-derived check** (`INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/fault_onset_flag_rates.csv`):
  * Fault-free baseline: 0.035 (training) and 0.038 (testing) statistical observations per 1,000
    channel-samples.
  * After onset, faults 1, 2, 6, 7, 8, 12, 13, 14 and 18 rise to 42–405 per 1,000. Faults 5, 10, 11, 17 and 20
    rise to 0.5–24 per 1,000.
  * Faults **3, 9 and 15** stay at baseline in both partitions (0.03–0.04), and fault 19 stays at baseline in
    the testing partition (0.035). The screening does not distinguish them from fault-free operation.
  * Testing pre-onset rates are slightly above baseline (up to 0.76 per 1,000). Forward-looking window tests
    (level/variance shift) anticipate the onset.
  * This is expected behaviour: the faults are process disturbances, not measurement defects.

### 4.3 Penmanshiel WT08
Four regime segments are declared from the observed 1/600 value-grid signature:
* A1: until 2018-04-05 13:00
* B1: until 2018-04-21 06:00
* A2: until 2018-05-16 10:00
* B2: from 2018-05-16 11:00

Class A is fitted on 7,442 rows (2016-08-18 → 2017-06-24) and class B on 5,492 rows (2018-04-05 → 2018-12-15).
Grid voltage and gear-oil pressure in regime B are no longer judged against the regime-A scale. Remaining
statistical volume comes from multimodal channels: stator temperature (4,344 observations), power factor
(4,768), hub temperature (2,322) and motor current axis 3 (1,955). These are review-only. The regimes are an observation in the
data; their cause is unverified.

### 4.4 BDG2 (full fleet)
* **Accounting.** 3,053 meters (electricity 1,578, chilled water 555, steam 370, hot water 185, gas 177, water
  146, irrigation 37, solar 5) across 1,636 buildings and 19 sites. Every meter joins to `metadata.csv`, and
  every metadata meter flag agrees with the presence of its column.
  * missing: 3,259,581 cells (6.1%)
  * held: 8,422,494 (exact constants ≥ 12 h, plus electricity zeros)
  * statistical review: 3,595,509 (review only)
  * retained in candidate intervals: 41,210,805 (76.9%) in 53,153 per-meter segments
* **29 meters contain no observation at all**, for example `Eagle_lodging_Garland` (electricity) and
  `Bobcat_office_Justine` (solar).
* **Publisher-cleaned tables.**
  * The cleaned electricity table masks exactly the 1,159,758 raw zero readings, and nothing else.
  * Other types: 1,162,747 zeros masked in total across the fleet, 259,522 non-zero values masked, and no value
    altered or added.
  * These are annotations, not defect labels. Zeros are held only for electricity, because zeros can be
    legitimate for thermal, water and solar meters.
* **Negative readings:** none in any raw table.
* **Weather.** 19 sites. 2,170 site-hours are missing from the hourly grid (Crow and Moose 684 each, Cockatoo
  569). There are 652,836 missing variable cells and 186,397 observations in exact repeats ≥ 24 h (review).
  Negative precipitation codes are present (e.g. −1); their meaning is not documented (§6).
* **Derivatives.**
  * `meters.zip` is byte-identical (CRC) to the extracted folder.
  * `kaggle.csv` has 20,848,800 rows for 2017, 1,449 Kaggle buildings and codes 0–3. Mapped through
    `building_id_kaggle`, it matches the raw electricity table for 91.8% of rows. It matches chilled water,
    steam and hot water for only 16.1%, 15.3% and 40.4%. So it is not a re-keyed copy of the raw tables.
    It stays out of scope as a separate derivative (review item).
* **Suitability (separate analysis, `injection_suitability.csv`).** 583 meters meet the pilot thresholds:
  ≥ 99.5% observed, ≤ 0.1% zeros (gating for electricity only), longest exact repeat < 25 h, ≥ 100 distinct
  values, metadata joined. By type: electricity 461, chilled water 63, steam 44, water 8, gas 5, hot water 2,
  irrigation 0, solar 0. Failed criteria, counted per meter: repeat 1,956, observed 937, zero 682,
  unique 425. The ranking is provisional and is not a clean certification.
* **Summaries:** `meter_summary.csv` (3,053 rows), `building_summary.csv` (1,636), `site_summary.csv` (19),
  `meter_type_summary.csv`, `fleet_summary.json`.

### 4.5 Smart Factory (complete collections)

| | Cleaned | Issues |
|---|---|---|
| Subprocess files | 3,118 (all referenced by MainProcess, none unreferenced) | 2,794 (all referenced) |
| Bytes hashed | 71,504,472,336 | 58,164,618,319 |
| Raw point tags / parsed | 136,208,108 / 136,208,108 | 116,535,853 / 114,966,087 (+1,569,766 unparseable) |
| Events / events without measurements | 16,486 / 26 | 13,424 / 10 |
| Points without `stream:observation` (kept, own stream) | 18,791 (SM_1, SM_2) | 14,042 |
| Points with empty value / `NaT` token | 16,613 / 16,783 | 12,336 / 13,129 |
| Identical-duplicate timestamps (vector streams) | 75,936,861 | 67,085,110 |
| **Conflicting duplicates** | **0** | **67,326** |
| **Invalid data type** | **0** | **306,255** |
| Unexpected binary state | 30,118 | 23,052 |
| Long exact constants (≥ 50 pts and ≥ 5 s) | 961,445 | 755,448 |
| Recording gaps (> 5 × within-event median) | 17,637 flags | 14,403 flags |
| XML not well-formed | 72 files (trailing content after a complete document; census exact) | 183 files: **159 zero-byte files**, 22 trailing content, 2 salvaged |
| Candidate intervals | 613,585 (58,477,440 points) | 486,744 (46,393,953; diagnostics only, not a reference) |
| MainProcess | 301 traces, 9,471 events (95 failures) | 271 traces, 8,607 events (91 failures) |

* **Malformed publisher records (issues version).**
  * File `2d66a7e8…` breaks at line 1,285,831. From that point on it holds 1,569,764 copies of one point whose
    `stream:system` attribute is corrupted, all with timestamp 2021-07-06T17:02:27.040628 and the same value,
    and the file ends mid-tag.
  * File `034dfff5…` has 1 malformed point.
  * A resynchronising salvage parses every well-formed point after the break and counts each malformed
    fragment, so the census is exact. This is why the issues version is PARTIAL rather than complete.
* **Version pairing**, by content: hashed (timestamp, value, stream) samples, mutual best, ≥ 50% coverage,
  runner-up < 20%. No UUIDs are used.
  * 2,420 content pairs: 110,157,841 shared points; 2,477,614 cleaned-only points before the first
    issues-version point.
  * 277 structural fallback pairs (case|activity|resource|occurrence), including 99 of the zero-byte issues files.
  * 37 ambiguous, 421 unmatched cleaned files, 60 unmatched issues files (all zero-byte).
  * Activity+resource agree for 2,406 of the 2,420 content pairs. The other 14 are milling-machine files with
    identical content but a different activity label (`/mm/deburr` vs `/mm/mill` or `/mm/drill`).
  * Sub-instance numbers differ between versions (e.g. `WF_103_34` ↔ `WF_103_33`), so case IDs are not a pairing key.
* **Calibration.** Statistical profiles (115 stream types) are fitted on the cleaned collection only and frozen.

## 5. Tests
* `tests/screening`: **41 passed**. Seven are new (`test_full_coverage.py`):
  * a constant run spanning parser chunks, plus the point and event census;
  * a truncated XES file;
  * a mid-file corrupted point salvaged with exact accounting;
  * restart skip and recompute;
  * TEP fault filter and MD5 check;
  * Penmanshiel regime segments and per-class calibration;
  * BDG2 fleet cell accounting and restart.
* Full repository suite: **233 passed**.

## 6. Remaining issues for human review
See [CONTEXTUAL_REVIEW_REPORT.md](CONTEXTUAL_REVIEW_REPORT.md) for the full list. The main items are:
1. Smart Factory issues version: 159 zero-byte files and 1.57 M malformed records. Treat them as publisher
   corruption, or as intended "quality issues"?
2. `kaggle.csv` value differences from the raw BDG2 tables.
3. The 29 all-empty BDG2 meters.
4. Weather negative precipitation codes.
5. Penmanshiel regime semantics.
6. TEP faults 3/9/15/19 are invisible to screening. This matters if they are used as anomaly benchmarks.
7. The Air Quality 9,357 vs 9,358 instance count.
8. The 14 Smart Factory activity-label differences between content-identical files.
9. The decisions still open from SCREENING_VALIDATION_REPORT.md §6.
