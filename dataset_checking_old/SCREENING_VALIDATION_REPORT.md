# Screening Validation Report: Unified Deterministic Screening (Phase 3)

*Framework `fyp_checker` v0.2.0, run 2026-12-06. All numbers below come from `results/screening/` produced by
`python scripts/run_screening.py`. Run instructions are in [docs/screening.md](docs/screening.md).*

**What this report is.** It validates the unified screening against the earlier dataset-specific screenings
and judges whether each dataset is ready for Phase 4 (contextual verification). It is **not** a statement that
any data is clean. Every reference interval it mentions is a *candidate* (`qualification = provisional_not_verified`).
No defect injection, synthetic corruption, model training or LLM evaluation was done.

**How to read the evidence.** Each finding has one of four evidence levels:

| Level | Meaning | Example |
|---|---|---|
| **Documented evidence** | Stated by the publisher | MetroPT leak windows, BATADAL attack table, Air Quality `-200` marker |
| **Deterministic observation** | Directly countable in the file; anyone re-running gets the same number | 400-minute all-channel freeze in Household, 331 MetroPT gaps |
| **Statistical suspicion** | Exceeds a configured statistical threshold; may well be normal behaviour | Global outliers, isolated spikes |
| **Unverified interpretation** | A plausible explanation not confirmed by any source | "Penmanshiel grid voltage switched from line-to-line to phase voltage" |

---

## 0. Update: full-dataset coverage (second run, 2026-12-06)

This report was first written for the v0.2 run, which screened the TEP fault-free partitions, a 15-meter BDG2
pilot and 5 Smart Factory pairs. Those three datasets have since been screened in full. The details are in
[FULL_DATASET_SCREENING_REPORT.md](FULL_DATASET_SCREENING_REPORT.md), the coverage figures in
[FULL_DATASET_COVERAGE_SUMMARY.csv](FULL_DATASET_COVERAGE_SUMMARY.csv), and the open questions in
[CONTEXTUAL_REVIEW_REPORT.md](CONTEXTUAL_REVIEW_REPORT.md).

| Dataset | Was (v0.2) | Now | Change type |
|---|---|---|---|
| TEP | fault-free training + testing (730,000 rows) | + 40 per-fault jobs (5,000,000 + 9,600,000 rows), MD5-verified; faulty runs never reference; onsets in the registry (`llm_visibility: forbidden`) | coverage |
| BDG2 | 15 electricity meters | 3,053 meters in 8 types (53,561,832 meter-hours), cleaned-vs-raw for all, metadata, weather, `kaggle.csv`/`meters.zip` reconciliation, per-meter/building/site summaries, separate suitability ranking (583 meters) | coverage; pilot meters identical |
| Smart Factory | 5 XES pairs | both complete collections: 5,912 subprocess files, 129.7 GB, 252.7 M raw points; cleaned COMPLETE, issues PARTIAL (1,569,766 malformed publisher records, counted) | coverage |
| Penmanshiel | one calibration across export regimes | 4 regime segments, calibration per regime class | logic: statistical observations 61,214 → 15,791; holds and intervals unchanged |
| Other 5 datasets | complete | re-run, identical counts | none |

Updated readiness (replaces the matching rows in §6):

| Dataset | Readiness | Decision needed |
|---|---|---|
| TEP | **Ready** (fault-free measurement targets); faulty partitions for anomaly benchmarks only | Note that faults 3/9/15/19 are invisible to screening-level statistics |
| Penmanshiel | **Conditional, improved**: per-regime calibration applied | Regime-B channel semantics |
| BDG2 | **Ready per meter** for the 583 meters that meet the pilot thresholds (provisional) | Confirm the pool; 29 all-empty meters; `kaggle.csv` scope |
| Smart Factory | **Cleaned collection ready for Phase 4 review**; issues version diagnostics only | 159 zero-byte and 2 corrupted issues files; duplicate-timestamp convention; content pairing |

Tests: `tests/screening` now has 41 tests (7 new full-coverage tests); the full repository suite has 233; all pass.

---

## 1. Summary

* **All 9 datasets, 12 jobs, ran to completion** with the single restartable command. No adapter is blocked.
  Scope limits are listed in §5.
* **Reconciliation with the previous screening: 68 metrics compared.** 52 match exactly, 15 differ for a
  documented and checked reason, and 1 has no previous value (Air Quality had no earlier full screening).
  **No difference is unexplained.** Full table: `results/screening/comparison_with_previous.csv`.
* **New finding (Penmanshiel WT08):** the earlier audit reported one scale shift. The data actually contain an
  **export regime that switches three times**: 2018-04-05 14:00, back at 2018-04-21 07:00, and again
  (permanently) at 2018-05-16 11:00. It changes grid voltage, gear-oil pressures, drive-train acceleration and
  the numeric resolution of every channel. Segments are now split at those points. This needs your decision (§6).
* **Bugs found and fixed while validating:** Smart Factory was silently dropping 98 points that have no
  observation attribute; MetroPT and TEP statistical tests were flagging normal duty-cycle and control steps by
  the hundred thousand; the restart check ignored code edits; calibration had no guard against labelled or
  event rows. Details in §4.
* **Tests:** 34 new screening tests pass. The full repository suite has 226 tests; the only failures seen are
  intermittent Windows file-lock errors in two existing `tsdq` tests, which pass when re-run (§5).

---

## 2. Nine-dataset comparison table

"Prev." is the earlier dataset-specific audit; "v0.2" is this run. Retained rows are for the largest
multivariate channel set (the per-channel figures are in each `channel_summary.csv`).

| Dataset (job) | Rows × channels | Timestamp integrity | Missing cells | Flags by category (struct / suspected / uncertain / documented / statistical) | Key suspicious intervals: prev. → v0.2 | Candidate reference (largest set) | Review items |
|---|---|---|---|---|---|---|---|
| **ETTh1** (full) | 17,420 × 7 | 0 invalid, 0 dup, 0 gaps | 0 | 0 / 15 / 107 / 0 / 576 | 14 frozen 31st days (336 h) ✓; 58 h six-load zero ✓; 141 h LUFL/LULL constant ✓ | all7: 16,789 rows, 17 segments | 47 |
| **Household** (full) | 2,075,259 × 7 | 0 / 0 / 0 | 181,853 (25,979 rows × 7) | 497 / 1 / 38 / 0 / 77,554 | 25,979 missing rows in 71 intervals ✓; 400-min freeze ✓; 10 rest_Wh ✓; 57 pts / 24 intervals >253 V ✓ | all7: 2,048,840 rows, 70 segments | 56 |
| **Air Quality** (full) | 9,357 × 13 | 0 / 0 / 0 (114 blank trailing records dropped) | 16,701 (`-200`) | 1,025 / 0 / 0 / 0 / 235 | Missing counts ✓ (NMHC 8,443; MOX/env 366); first full screening | MOX+environment: 8,990 rows, 16 segments; all13: 0 (NMHC) | 26 |
| **BATADAL** (train1) | 8,761 × 43 | 0 / 0 / 0 | 0 | 0 / 0 / 0 / 0 / 2,582 | No status/flow/tank-bound issues ✓ | all43: 8,761 rows, 1 segment | 19 |
| BATADAL (train2) | 4,177 × 43 | 0 / 0 / 0 | 0 | 0 / 0 / 1 / 7 / 1,472 | 1 negative PU7 flow ✓; attacks 1–7 reserved (492 h) | not a reference split (by design) | 34 |
| BATADAL (test) | 2,089 × 43 | 0 / 0 / 0 | 0 | 0 / 0 / 5 / 7 / 753 | 6 V2 zero-flow-while-ON channel-hours ✓; attacks 8–14 reserved (407 h) | not a reference split (by design) | 33 |
| **TEP** (training) | 250,000 × 52, 500 runs | 0 / 0 / 0; run integrity OK | 0 | 0 / 0 / 2,296 / 0 / 449 | xmeas_37 negatives 9,280 ✓; large-change flags 5 → 0 (explained) | default measurement targets: 250,000 rows, 500 segments (one per run) | 7 |
| TEP (testing) | 480,000 × 52, 500 runs | 0 / 0 / 0 | 0 | 0 / 0 / 3,986 / 0 / 943 | xmeas_37 negatives 18,010 ✓; large-change flags 4 → 0 (explained) | 480,000 rows, 500 segments | 9 |
| **Penmanshiel WT08** (hourly) | 25,867 × 65 | 0 / 0 / 0 | 0 | 0 / 14 / 360 / 0 / 7,821 | 13 full-row repeats (70 obs) ✓; 19 h partial staleness ✓; wind disagreement 32 ✓; low power in strong wind 96 ✓; **scale shift 1 → 3 regime switches** | core power curve: 25,760 rows, 15 segments | 140 |
| **BDG2** (15-meter pilot) | 17,544 × 15 meters | 0 / 0 / 0 | 57 in 28 intervals ✓ | 28 / 0 / 13 / 0 / 289 | 2 zeros ✓; 169 constant obs ✓ (11 vs 12 intervals) | per-meter only: 262,932 meter-hours, 56 segments | 43 |
| **MetroPT-3** (full) | 1,516,948 × 15 | 0 / 0 / 331 gaps >60 s ✓ | 0 | 367 / 8 / 74 / 4 / 2,708 | 8 analog freezes, 50,425 rows ✓; 7 TP3/Reservoirs points ✓; 4 leaks reserved | all15: 1,435,360 rows, 290 segments | 47 |
| **Smart Factory** (5 XES pairs) | 59,663 points, 142 stream-groups, 79 channels | 0 invalid, 0 dup; 1,321 long intervals (all vibration) | 0 numeric | 1,323 / 0 / 52 / 0 / 270 | Version comparison 1,397 cleaned-only points ✓; 30 empty colour values ✓ (inside 50 uncatalogued points) | cleaned version only: 68,906 channel-obs, 1,180 segments | 12 |

✓ = equal to the previous audit. 473 review-queue items in total: 38 suspected defects, 153 uncertain,
18 documented events, 262 aggregated statistical items, 2 gap items.

---

## 3. Discrepancies with the previous screening, investigated

All 15 differences were traced to a specific cause. None of them changes a deterministic finding.

| Dataset | Metric | Prev. | v0.2 | Cause (checked) |
|---|---|---:|---:|---|
| Penmanshiel | scale shifts | 1 | 3 regime switches | Raw data checked. Before 2018-04-05 14:00, 100% of values in every channel are exact multiples of 1/600. That signature breaks at the dates above, and in the same hours grid voltage moves ~703 V ↔ ~405 V (ratio 1.73), gear-oil pressures move ×85–100 and drive-train acceleration ×7–10. *Deterministic observation.* The cause (e.g. line-to-line vs phase voltage, bar vs another unit, a different export pipeline) is an *unverified interpretation*. |
| MetroPT-3 | candidate reference rows | 1,436,660 | 1,436,643 | Exactly 17 rows: the registry treats each published leak end minute as inclusive (+59 s), which adds 6+6+0+5 rows. |
| Household | all7 structural candidate | 2,048,170 | 2,048,870 | The earlier audit also put 5-record margins around the 71 missing intervals (~700 rows); v0.2 adds a margin only around the freeze. |
| Smart Factory | empty colour values | 30 | 50 uncatalogued | The 30 empty values are among 50 SM_1 points (cleaned, pair 5) that have no `stream:observation` attribute (30 empty + 20 `red`); 48 more are in the issues version. v0.1 dropped them silently. v0.2 reports all of them as `uncatalogued_stream_points`. |
| Smart Factory | `NaT` tokens | 46 | 2 | Only **2** `NaT` byte sequences exist in all ten `pairs.zip` XES files, so the earlier 46 cannot come from this file set. **Not reproducible here.** |
| Smart Factory | long intervals (vibration, cleaned) | 663 | 678 | The earlier rule used >5× the within-event median per stream × event; v0.2 uses >5× the per-stream median within one subprocess. All 1,321 v0.2 gap flags are on the 4 ADXL345 streams per version. |
| TEP | large-change flags | 5 + 4 | 0 + 0 | The earlier 9 were all at analyser refresh points and judged non-defects. v0.2 scales first differences by max(MAD σ, std), because xmeas_1 / xmv_3 have heavy-tailed differences (MAD σ about 5× below std). With a MAD-only scale, the first v0.2 run flagged ~25 routine control steps per fault-free run. |
| ETTh1 | OT statistical candidates | 71 | 19 | Different local test (configured window with a 1.0 floor and frozen first-half calibration). Review-only either way. |
| BATADAL | local spikes train1/train2/test | 522 / 323 / 161 | 567 / 382 / 189 | Different spike definition and frozen train1 scale. Review-only. |
| BDG2 | local deviations | 924 | 367 | Same window and k, but v0.2 floors the local scale with the frozen first-difference scale. |
| BDG2 | constant ≥12 h intervals | 12 | 11 | Same 169 observations; two adjacent runs merge into one interval. |
| Household | voltage local deviations | 162 | 107 | Different local test. Review-only. |

---

## 4. What changed in the framework during validation

| Area | Change | Why |
|---|---|---|
| Penmanshiel | New rule `value_resolution_regime` (all channels): regime switches become segment boundaries and review flags; regime table in `value_resolution_regimes.csv` | No candidate interval should mix two export regimes |
| Penmanshiel | Drive-train acceleration tried in `scale_shift`, then removed | It varies with wind/load; a 1.5× weekly ratio fired 38 times |
| Statistical tests | Optional per-test `channels` and `diff_scale: robust / std / max` | MetroPT duty-cycle channels (TP2, H1, DV_pressure, Motor_current) are bimodal: a global median/MAD test flagged **1.24 M observations**, now 398 on 2 non-duty-cycle channels. TEP sudden-change flags: 73,158 → 0. |
| Smart Factory | Version comparison now uses all parsed points; uncatalogued points are flagged, not dropped | Pair 5 counts now equal the context (13,460 / 12,936) and the cleaned-only total is 1,397 |
| Air Quality | Missing-value masks made writable | The adapter crashed on the `-200` marker (pandas 3 copy-on-write) |
| Reproducibility | Resume check now includes `code_sha256` of the package source | Before, editing code without bumping the version reused stale results |
| Calibration | Refuses a calibration job whose role is not `reference_candidate`; removes documented-event rows from the partition; registry rows are part of the profile hash | Prevents leakage of labelled or event data into thresholds |
| Pipeline | Windows-safe retrying directory swap; `compare` ignores outputs whose last run did not complete | A transient lock failed the TEP testing job once; stale outputs were briefly read after a failed SF run |
| Leakage scan | Line-level reporting plus a reviewed allowlist (`configs/contexts/leakage_allowlist.yaml`) | Three hits were statements that the file *omits* flags; one BATADAL line is left for your decision |
| Comparison | `compare.py` + `configs/screening/previous_results.yaml`; outputs `comparison_with_previous.csv`, `dataset_overview.csv` | Repeatable reconciliation |

Config versions were bumped where behaviour changed (`penmanshiel-screen-0.2.1`, `metropt3-screen-0.2.1`,
`tep-screen-0.2.1`). Each run records config SHA-256, context SHA-256, input SHA-256, code version and hash,
and software versions in `run_manifest.json`.

---

## 5. Remaining issues, scope limits and blockers

* **Smart Factory scope:** only the five reviewed subprocess pairs (`pairs.zip`). The full 67 GB / 55 GB logs
  are outside the audited context and were not screened. The vibration-gap definition (stream vs event median)
  is unresolved, so those 1,321 gaps are boundaries, not defects.
* **TEP scope:** only the fault-free training and testing files. The faulty-run files are outside this phase.
  `pyreadr` is blocked by Windows application control, so TEP is read with the pure-Python `rdata` package
  (250,000 × 55 loads in about 0.5 s; row and run counts equal the context).
* **Penmanshiel regimes:** the per-channel transition hold covers only the transition hours, and the frozen
  calibration (first half of the record, regime A) makes regime-B values of the affected channels show up as
  global outliers (about 11k observations each on grid voltage, gear oil and drive-train acceleration). These
  are review-only, but they are noise until the regime question is decided.
* **Statistical volume:** Household has 77,554 statistical flags (1.3% of channel-observations, mostly appliance
  switching) and Penmanshiel 7,821. They stay eligible and are aggregated to one review item per rule × channel.
  Thresholds were not tuned to match earlier counts.
* **Not reproducible from the files:** the earlier Smart Factory "46 NaT" count.
* **Configured but unchanged by design:** TEP `all52` and Air Quality `all13` sets keep 0 rows (xmeas_37 is held;
  NMHC(GT) is 90% missing). BATADAL train2/test produce no reference intervals (diagnostic splits).
* **Test environment:** two existing `tsdq` tests (`test_reproducibility.py`) fail intermittently under the full
  suite with `PermissionError` on a temp-directory rename. They pass when re-run alone, and the `tsdq` code was
  not modified. This looks like the same Windows antivirus/indexer lock that `fyp_checker` now retries around.
* **Air Quality observation:** the 16 C6H6(GT) missing intervals are identical to the MOX/environment device
  missing intervals (*deterministic observation*). That C6H6(GT) is derived from the device is an *unverified
  interpretation*, recorded as a review question.

---

## 6. Readiness assessment and decisions needed before injection

| Dataset | Readiness for Phase 4 → injection | Blocking decision |
|---|---|---|
| ETTh1 | **Ready** after approval of holds | Approve the 14 frozen days, 58 h six-load zero and 141 h LUFL/LULL holds |
| Household | **Ready** | Approve the 400-min freeze hold; sample-review statistical items |
| Air Quality | **Ready for the MOX+environment set**; GT analysers limited by missingness | Accept the C6H6(GT)–device coupling as a review question, not a defect |
| BATADAL | **train1 ready**; train2/test diagnostics only | Decide on the `ATT_FLAG` sentence in the LLM static context (below) |
| TEP | **Ready** (measurement targets) | Confirm xmeas_37 stays held as an injection target |
| Penmanshiel | **Conditional** | Decide how to treat export regimes A/B (below) |
| BDG2 | **Ready** (per meter) | Approve the 169 Moose constant-run holds and 2 zero holds |
| MetroPT-3 | **Ready** with holds | Approve the 8 analog-freeze holds (50,425 rows, longest 2020-06-22 → 06-25); confirm leak-time alignment (timezone unspecified) |
| Smart Factory | **Partial** (cleaned version of 5 pairs) | Decide the vibration-gap definition and how to treat the 98 SM_1 points without an observation attribute |

**Please review and approve before any injection work starts:**

1. **Penmanshiel export regimes.** Should regime-B values (from 2018-05-16 on, and 2018-04-05 → 04-21) of grid
   voltage, gear-oil pressures and drive-train acceleration be used as reference or injection targets? And
   should calibration be fitted per regime? The upstream Zenodo 10-minute data for both periods would resolve it.
2. **BATADAL static context.** `llm_input_context_NO_LABELS.yaml` contains "ATT_FLAG only in training files".
   It discloses no label values or times, but it does tell the evaluated model that labels exist. Removing it
   needs a new audited static file and an updated `context_index.yaml` hash. Left pending in the allowlist.
3. **Provisional holds** (`suspected_measurement_defect`, 38 queue items) and the **documented-event
   reservations** (18): confirm boundaries in each `contextual_review_queue.csv`.
4. **Statistical-test changes:** the per-test restrictions for MetroPT and the `diff_scale: max` choice for TEP
   and MetroPT. These are documented heuristics, not physical limits.
5. **Smart Factory "46 NaT" discrepancy:** confirm which file set the earlier count came from.

Until these are decided, the candidate reference intervals stay `provisional_not_verified` and must not be
described as clean.
