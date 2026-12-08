# Contextual Review Report: Phase 4 Input After Full-Dataset Screening

*This report is the reviewer's index. It lists every question that needs a human decision before injection
planning, where its evidence is, and what evidence would settle it. Nothing in it is a confirmed defect.
Reviewer decisions go in the blank `reviewer_decision` columns of each `contextual_review_queue.csv`.*

**Where the review items are**

| Source | Items | Content |
|---|---|---|
| `results/screening/<dataset>/<job>/contextual_review_queue.csv` (52 jobs) | 2,431 | One item per flag group or rule × channel. Categories: suspected 38, uncertain 278, documented events 58, statistical 2,055 (aggregated), structural 2. TEP: 1,977 items over 42 jobs (7–141 per job) |
| `results/screening/bdg2_full/contextual_review_queue.csv` | 13 | Fleet-level questions. Per-meter detail is in `meter_summary.csv` and `candidate_flags.parquet` |
| `results/screening/smart_factory_iot_full/` | §3 below | File-, stream- and pairing-level questions (`file_inventory.csv`, `candidate_flags.parquet`, `version_pairing.csv`) |

Label-bearing material stays in `INTERNAL_labels_DO_NOT_SHARE_WITH_LLM/`. This covers TEP `faultNumber`, BATADAL
`ATT_FLAG`, and the TEP fault-onset rate table. The event registry rows are `llm_visibility: forbidden`. None of
this material is part of any LLM static context.

---

## 1. Decisions that block injection planning (priority 1)

| # | Dataset | Question | Evidence so far | What would settle it |
|---|---|---|---|---|
| 1 | Smart Factory (issues) | 159 subprocess files are **zero bytes**, yet MainProcess references them. File `2d66a7e8…` ends in 1,569,764 identical malformed copies of one point, and file `034dfff5…` has 1 malformed point. Are these intended "data quality issues" from the publisher, or corruption of the release? | `file_inventory.csv` (status, `xml_error`, `unparseable_examples`). The salvage counts are exact | Publisher README or a contact. A re-download from figshare 20130794 to rule out local corruption (the local zips are CRC-consistent with the extracted files, so the corruption is already inside the zip) |
| 2 | Smart Factory (issues) | Conflicting duplicate timestamps (67,326 points) and invalid data types (306,255 points) occur **only** in the issues version. Should they be treated as the publisher's injected issues, i.e. as a separate benchmark and never as reference? | `candidate_flags.parquet` rules `duplicate_timestamp_conflicting_values` and `invalid_data_type`, issues version only | Publisher description of the issue types |
| 3 | Penmanshiel | Export regimes A and B (switches at 2018-04-05 14:00, 2018-04-21 07:00 and 2018-05-16 11:00). Per-regime calibration is now applied. Should regime-B grid-voltage and gear-oil values be used as injection targets? | `value_resolution_regimes` evidence; the per-class profile in `_calibration/frozen_profile.json` | Upstream 10-minute SCADA (Zenodo 16807304) and channel definitions |
| 4 | BDG2 | `kaggle.csv` matches the raw tables for 91.8% of electricity rows, but only 16.1% (chilled water), 15.3% (steam) and 40.4% (hot water). Keep it out of scope as an unexplained derivative? | `bdg2_full/derivative_reconciliation.json` | GEPIII data-processing description (units, site-0 conversion) |
| 5 | BDG2 | Should the 583 meters meeting the pilot thresholds become the injection pool? Should the zero criterion gate non-electric types? | `injection_suitability.csv` | The collaborator's meter list |
| 6 | All | The open decisions from SCREENING_VALIDATION_REPORT.md §6: BATADAL `ATT_FLAG` sentence in the static context, holds, documented-event boundaries, statistical heuristics, and the Smart Factory "46 NaT" count | per-job queues | — |

## 2. Dataset questions (priority 2)

### BDG2 (fleet)
* **All-empty meters.** 29 meter columns have no observation at all, for example chilled water at
  Bobcat_assembly_Franklin and 3 Cockatoo buildings, electricity at Eagle_lodging_Garland and Rat_public_Ulysses,
  and solar at Bobcat_office_Justine. Exclude them from planning?
* **Exact constants ≥ 12 h (held).** Observations in held constant runs, by type:
  * electricity 3.09 M
  * chilled water 1.45 M
  * hot water 1.02 M
  * gas 0.97 M
  * water 0.78 M
  * steam 0.61 M
  * irrigation 0.44 M
  * solar 0.02 M (review only, not held)

  Are long flat or zero runs genuine operation (seasonal shutdown, no demand) for thermal and water meters?
* **Electricity zeros (held).** 1,159,758 hours across 1,006 meters. The publisher-cleaned table masks exactly
  these hours. That makes them an annotation, not a confirmed defect.
* **Timezone / DST.** Timestamps are site-local (metadata `timezone`), and the DST convention is unverified.
* **Weather.**
  * 2,170 site-hours are missing from the grid (Crow and Moose 684 each, Cockatoo 569).
  * 186,397 observations are in exact repeats ≥ 24 h.
  * Negative precipitation depths (e.g. −1) occur at 12 sites, and their meaning is undocumented.
* **Statistical candidates on non-electric meters.** The pilot's electricity parameters were applied unchanged.
  Solar, irrigation and seasonal meters produce many review-only candidates, so sample-review before trusting them.

### TEP
* Faults 3, 9, 15 (both partitions) and fault 19 (testing) leave statistical flag rates at the fault-free
  baseline (0.03–0.04 per 1,000 channel-samples). If these faults are planned as anomaly benchmarks, record that
  a screening-level detector does not see them.
* Should the documented onset reservation keep the ±1-sample convention (sample 20 / 160 included)? The
  sample-time convention is not documented by the publisher.
* Should xmeas_37 stay held as an injection target? It has a channel-qualification hold and negative mole-percent
  readings: 9,280 in training and 18,010 in testing.

### Smart Factory (complete collections)
* **Pairing.**
  * 37 ambiguous content matches, 421 cleaned files without an issues partner, and 60 issues files without a
    partner (all zero-byte).
  * 14 content-identical pairs carry different milling-machine activities (`/mm/deburr` vs `/mm/mill` or `/mm/drill`).
  * Sub-instance numbering differs between versions.

  Accept content pairing as the version mapping?
* **Points without `stream:observation`.** 18,791 cleaned and 14,042 issues points, all from systems SM_1 and
  SM_2. They are kept as their own streams. Should they be catalogued?
* **Identical-duplicate timestamps.** These are 56% of cleaned points, 99% of them in 3-component vector streams.
  Are batches of samples stamped with one timestamp at acquisition? If so, the duplicates are a recording
  convention and not a defect.
* **Gap definition.** Gaps are judged at > 5 × the within-event median step (17,637 cleaned flags). Confirm this,
  or supply a sampling specification. No sampling semantics were invented.
* **Trailing content.** 72 cleaned and 22 issues files have content after a complete document, with an exact
  census. Treat this as harmless serialisation residue?

### Air Quality
* UCI documents 9,358 instances, but the CSV and XLSX both hold 9,357 data rows. Is the 1-record difference a
  documentation error?

### Penmanshiel
* After regime-specific calibration, the remaining statistical volume is on multimodal channels: stator
  temperature 4,344, power factor 4,768, hub temperature 2,322 and motor current axis 3 1,955. Exclude power
  factor (signed and quantised) from injection targets?

## 3. Items that need no decision (recorded for completeness)
* Archive integrity:
  * Every Smart Factory and BDG2 zip member is CRC-identical to its extracted file.
  * `pairs.zip` is a byte-identical subset of the collections.
  * The Penmanshiel CSV equals the Parquet file (1,681,355 / 1,681,355 cells).
  * The Air Quality XLSX equals the CSV within CSV rounding (121,641 / 121,641).
* MainProcess integrity, both versions:
  * Every SubProcess reference resolves to a file on disk, with no duplicates and no unreferenced files.
  * Lifecycle counts are consistent (scheduled = start = complete).
* BDG2 metadata: all 3,053 meters join, and every meter flag agrees with the presence of its column.
* BDG2 pilot: identical accounting in the fleet run.
