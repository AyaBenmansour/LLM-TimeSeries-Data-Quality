# ETTh1 — Source-backed context, screening, and verification audit

**Purpose:** Qualify candidate reference segments before controlled data-quality defect injection. Original values and timestamps are never modified. All automatically generated defect labels are **candidates**, not confirmed ground truth.

## 1. Provenance and official context

- **Dataset:** ETTh1, the hourly ETT-small transformer 1 subset, originally released by the Informer researchers for time-series forecasting. The complete uploaded CSV matches GitHub blob `a52c4925778c07c1ef1a2cf6fd01594919717d9e` exactly; SHA-256 is `f18de3ad269cef59bb07b5438d79bb3042d3be49bdeecf01c1cd6d29695ee066`.
- **Source 1 (dataset author):** https://github.com/zhouhaoyi/ETDataset/blob/main/README.md
- **Source 2 (originating paper):** https://arxiv.org/abs/2012.07436
- **Source 3 (exact original CSV):** https://github.com/zhouhaoyi/ETDataset/blob/main/ETT-small/ETTh1.csv
- **Source 4 (general physics, not source-specific facts):** IEC 60076-7 transformer loading guide, https://gso-sims-preview-doc-aws.s3-eu-west-1.amazonaws.com/gso-iec-60076-7-2022-en.html
- **Source 5 (license):** https://github.com/zhouhaoyi/ETDataset/blob/main/LICENSE — CC BY-ND 4.0, so redistribute the original through its upstream link; do not publish modified raw data without assessing permission.

The author README says the ETT-small data represent two transformers at two stations in China, with hourly and finer variants. ETTh1 is the hourly first-transformer series. The original paper is a **forecasting** paper, not a sensor-defect annotation publication. The documentation does not provide a maintenance log, sensor model, exact station, calibration history, verified event intervals, load units, precise timezone, or transformer rating. The `OT` unit is not explicitly established in the README; Celsius is likely but deliberately not represented as verified metadata.

### Meaning of channels

| Channel | Dataset-author meaning | Known units |
|---|---|---|
| HUFL | High Useful Load | Not documented |
| HULL | High Useless Load | Not documented |
| MUFL | Middle Useful Load | Not documented |
| MULL | Middle Useless Load | Not documented |
| LUFL | Low Useful Load | Not documented |
| LULL | Low Useless Load | Not documented |
| OT | Oil Temperature, forecasting target | Not explicit in original README |

The authors describe daily and weekly patterns in loads, and smoother seasonal behavior in oil temperature. General transformer-thermal guidance supports a time-lagged thermal response rather than an instantaneous algebraic link, but without the original equipment specification **we cannot impose a specific lag or temperature bound**. No hard-coded numerical constraints, minimum/maximum based on other transformers, or sum-of-load identities are imposed here. Negative load values are observed but cannot be declared invalid without measurement conventions.

## 2. Actual uploaded-file inspection

- **Rows:** 17,420; **timestamps:** 2016-07-01 00:00 through 2018-06-26 19:00, inclusive.
- **Sampling:** every interval exactly one hour. 0 duplicated timestamps, 0 missing timestamps, 0 missing/NaN numerical values.
- **Recurring full-row freeze:** every hour on **14 different calendar 31sts** has identical values across all 7 measurements. Each is a 24-row block; together **336 affected observations** (322 within-day repeated transitions). This calendar concentration is particularly strong evidence of a **recording or preprocessing artifact**. Its actual cause is not documented.
- **Six-load zero block:** all six loads zero for **58 recorded hours**, 2016-12-05 09:00 through 2016-12-07 18:00. Oil temperature changes during the interval. Cannot distinguish real shutdown/outage from a missingness/processing code without external event evidence.
- **Two lower-load channels constant:** `LUFL=8.285` approximately and `LULL=0` for **141 recorded hours** from 2017-07-23 21:00 to 2017-07-29 17:00. Other signals change. Strong stale-measurement suspicion, but cannot prove the original cause. (There are 140 repeated *transitions* after the first value.)
- **Exploratory OT deviations:** The 25-hour rolling median + robust absolute deviation with `k=6`, 1-unit minimum difference, and a three-hour exclusion near the high-priority intervals produces **71 statistical review points**. This is an exploratory screen; these 71 points are **not** automatically excluded, since abrupt values might represent legitimate behavior or the unverified input semantics may distort this rule.

### How we distinguish flagged segments from real defects

| Observation | Provisional classification | Ground truth? | Default reference treatment |
|---|---|---|---|
| 14 all-channel frozen days | Probable logging/preprocessing artifact | No | Hold all channels, plus margin |
| 58-hour simultaneous-zero loads | Unknown: process event, missingness, or processing | No | Hold six load channels; OT may remain eligible |
| 141-hour constant `LUFL`/`LULL` | Suspected stale readings | No | Hold only those two channels |
| 71 OT statistical candidates | Numerical outliers for human review | No | Keep eligible pending further review; do not call defective |

**We found no authoritative timestamped process events** attached to the original dataset. The `documented_events.csv` therefore intentionally contains headers but no fabricated rows. Re-labeling the zero-load period as a confirmed outage would be unjustified.

## 3. Qualification procedure and segmentation

Standalone reproducible pilot in `screen_etth1.py`; its logic is deliberately conservative and should eventually migrate into the unified checker.

1. Parse schema and 1-hour timestamps; detect duplicate/non-monotonic/missing positions.
2. Flag all-seven exact repeats >= 6 points, six-load simultaneous zero >= 12 points, or joint constant low-load pair >= 72 points; statistical OT review candidates recorded separately. (Durations are explicit fixed **heuristic parameters**, not stochastic estimates or physical impossibility thresholds.)
3. Produce provisional **holds** for the three long-pattern families and expand each by three hours, within continuous recording boundaries only.
4. Compute per-channel candidate eligibility and the intersection for 7-channel multivariate windows. Apply configurable 24-point minimum only for reference-window export.
5. Export detailed flags, a manual review queue, channel summaries and candidate segments. An unreviewed flagged area is not called a verified defect.

**Result with the above rules:** 16 high-priority flagged intervals; 535 distinct observations directly flagged across affected channels, **631 held after ±3-hour margins**, and **16,789 observations provisionally eligible for 7-channel aligned windows**, split into **17 stretches** with at least 24 observations. This corresponds to 96.38% provisionally retained and 3.62% held. Zero additional samples were dropped due to the 24-observation minimum in this run. The OT statistical candidates are not part of the automatic 631-point hold. The gap-free raw series remains intact.

These percentages are **not comparable to the previous checker's 10.3% cut/32 segments** because the check set, exclusion decisions, and minimum segment length differ. The difference does not establish which screen is more accurate. Do not use the larger retained fraction as evidence that more of the data is truly clean.

## 4. Relevance to our FYP

- **Strong:** timestamps, missing values, long freezes, zero blocks, bias, drift, scaling and noise experiments over long contextual windows; benchmark for context-aware false positives.
- **Conditional:** spikes and bursts, since hourly readings may hide fast sensor events; injection must use hour-level event scales rather than claim second-level defect realism.
- **Weak for independently labeled anomalies:** no published time-stamped transformer failures, faults or maintenance events. Theoretical or domain context is not an actual event label.
- **Multivariate:** physically related measurements help reasoning, but the exact control links and true operating states are unknown; avoid unverifiable hard constraints or causal claims.
- **Evaluation validity:** build injected-defect ground truth only on approved reference segments; keep observed suspicious regions separate as *unverified real-quality candidates*. The LLM input should use `llm_static_context_NO_LABELS.yaml`, never the screening flags or injection answer keys.

## 5. Outstanding verification work

1. Inspect plots and manually review all 16 flagged intervals, especially the six-load zero interval and lower-load constant pair.
2. If possible, ask the dataset authors whether the 31st days were padded and whether the December 2016 and July 2017 segments correspond to events or preprocessing.
3. Freeze the screening rules/configuration before final experiments; add human-reviewed evidence and audit trail for every overridden decision.
4. Distinguish univariate segments from aligned multivariate segments; do not concatenate across exclusions or across other datasets.
5. Verify license applicability before redistributing transformed raw samples. Share code, flags, metadata and links freely with proper attribution, but do not publish modified ETTh1 raw rows without appropriate rights.
