# Screening and injection review — 29 December 2026

This is an implementation and data audit, not a new set of assumed scientific labels. Reproduce core counts with:

```powershell
python dataset_preparation/scripts/audit_screening_and_injection.py
```

## 1. Checker

| Remark | Verdict and implementation |
|---|---|
| New checker already removed windows, unrestricted max_gap, independent channels | The local branch at start was c536589 (27 Dec); its actual checker still required windows and max_gap < length. A teammate may have a newer checkout. All supplied settings now use region-first screening, independent channels by default, configurable gap threshold and minimum available readings. Explicit old windows configs remain a deprecated historical preview. |
| Small gaps should not split | Accepted. Preserve actual gaps and unavailable points; split only at configured large gaps or a clock-period boundary. No universal threshold selected. An irregular step with zero estimated missing slots is not a phantom missing reading. |
| Intel epoch clock, 30 seconds | Accepted for selected data, but **not** as globally monotonic. Scan of ten raw node files: 486,676 rows, 1,122 backward epoch steps. Selected week Feb 29–Mar 6: 123,592 rows, 733 backward steps. Excluding Mar 2 (existing preparation rule): 105,888 rows, FOUR backward steps. The scoped new checker found 105,888 structurally usable rows, 56 channel-regions across four channels and four reset steps; it is not a proof of measurement quality. The exact old 4,172 and 105,310 counts depend on previous review's segmentation settings; not independently reproduced. Epoch × 30 seconds is a nominal sequence coordinate, not an absolute timestamp. |
| SensorScope -1 | Accepted ambiguity, rejected blanket exclusion and unsupported definite label of frost. 47,362 occurrences across 588,525 raw rows; prepared temperature has 71 occurrences: 41 accepted, 30 rejected. All 41 accepted have previous and next accepted temperatures within 1°C; neighbouring temperatures average -1.43°C and -0.99°C where available. Strong evidence of plausible ambient subzero observations, not a proof of their physical provenance. The checker reports ambiguous codes; contextual preparation decides whether unavailable. |
| Duplicates and reversals negligible | Rejected. 79/357 original batch sensor CSVs (22.13%) contain a repeated Time; 1,122 Intel backward steps. Equal values and equal flags: keep one per channel. Conflicts: unavailable at that channel/time. Clock reversal/unreadable time: new period, retain both periods. Do not sort/reuse absolute overlapping clock ranges. |
| Keep checker small; masks/events in preparation | Accepted. No automatic causal labels or predictive anomaly classifier. Explicit ambiguous codes and unsourced ranges are warnings; binding ranges need a declared source. Removed unsupported numerical bounds from shipped example configs. |

Actual smoke checks: Intel 105,888 input rows; SensorScope scoped nodes 193,962 structurally usable of 194,012 (6,947 ambiguous -1 values reported); batch first three operating points 55,428 of 55,430 (two redundant observations). These counts use the new region policy, not a claim of clean references.

## 2. Native observations and context

- **Four categories:** ordinary/normal; genuine anomaly or event; confirmed defect; unknown. Only independent source evidence (publisher, paper, log, a documented operational event) should establish a *physical native* anomaly/defect. Deterministic Python structural violations and synthetic ground truth are separate; no need to ask an LLM to rediscover duplicate timestamps or parse NaNs. Suspicious jump, flatline, rare value or unclassified absence is not automatically a fault.
- **Expected absence** is an operational event when documented (before installation, shutdown, maintenance). Keep genuine nights/plateaus. Natural missingness of unknown cause is unknown, not assumed MCAR; classify MCAR/MAR/MNAR only when evidence supports it or its synthetic generative mechanism is known.
- **Eye2Sky events:** local eclipse evidence and context already describe 25 Oct 2022 as weak due to clouds; retain as an explicitly weak real event rather than claim successful visual detection. Temperature reaches **36.8°C** on the 19–20 July heat interval. Utrecht 20 March 2015 eclipse is the primary clearer solar control (local event catalogue). Both Eye2Sky blocks are forced into test. Utrecht controls use only held-out systems with accepted measurements: ID009 and ID128, 271 accepted readings each; ID102 had zero and was dropped as a control. No event interval is allowed in synthetic candidate rows (including training).
- **Channel choice:** accept Temperature (T) and DHI as initial Eye2Sky pilot priorities, not permanent restrictions on GHI/DNI or automatic anomaly labels. The previous quiet-window reports count windows with classified point/run/step look-alikes; independent rerun counts any threshold jump in consecutive 300 accepted readings.

| Eye2Sky channel | Prior candidate group count (%) | Independent any-jump group count (%) |
|---|---:|---:|
| GHI | 243/432 (56.25%) | 266/432 (61.57%) |
| DNI | 282/328 (85.98%) | 289/328 (88.11%) |
| DHI | 5/246 (2.03%) | 10/246 (4.07%) |
| Temperature | 55/1734 (3.17%) | 58/1734 (3.34%) |

Independent threshold: absolute adjacent difference exceeds max(10 × 1.4826 × local 61-reading median absolute step, 0.3 units), consecutive mark-0 blocks of 300. Both tests are heuristic, not native defect prevalence. The group denominators differ by channel because the usable intervals differ. Whole prepared year scanned, not a random portion.

- **Intel light:** 101,680/123,536 adjacent row pairs share exactly the same light value (82.31%). Accept caution for value-domain injection, especially stuck/noise and scaling. Reject the unrestricted statement "only spikes are mathematically possible": clock and missingness defects remain meaningfully possible under suitable context. Its current prepared candidate lists are temperature-only; do not silently add light as a production target. First pilot use currently eligible targets, then separately prepare light if desired.
- **Companions:** maximum two initially, select user-specified/physically relevant channels. Same split for Utrecht pilot companions; do not treat ranking from historical prepared data as train-only validated selection. Pilot demonstration retains existing context choices and filters them by group. Final companion ranking and reference provenance must be validated on training data.

## 3. Injector

| Remark | Verdict and change |
|---|---|
| Do not modify interpolated points | Reject as universal. Short value/time defects must use recorded support, and synthetic missingness never masks reconstructed/invalid observations. Bias, drift and scaling can change finite interpolated points and cross native gaps, retaining original missingness and excluding rebuilt readings from repair scoring. Known-invalid sentinels stay unavailable in prepared injection copies. On batch T703, mark 0 only gives 9 contiguous pieces >=300 across 3 runs; 0+1 gives one such piece in each of 36 runs. |
| Drift through enormous region | Confirmed. Temperature with G=120 has 4 original regions before group/event boundaries, with 26,927; 17,322; 10,794; 466,921 available readings. For the prepared drift demo, predefine independent 24-hour observation blocks, configurable via --block-hours. Choose a block BEFORE choosing the onset; ramp continues to its end, no artificial instant repair. Keep the source region intact. |
| 5 per 1,000 for long defects excessive | Accepted. With typical 180-reading support, nominal burden is 5×180/1000 = 90% for just one long family, before tails; 94% is not a fixed consequence. Proposed corpus-scale combined long-support budget 15%, configurable `validation.max_long_support_fraction`. Counts actual scheduled support including native holes/long tails and existing long episodes; reject over-budget candidates. At 1,000 readings and 188 support, even one would exceed 15%; independent pilot examples are exempt from the corpus-wide ceiling. Do not force arbitrary one-per-window injections. Short occurrences separate. |
| Small pilot | Accepted as feasibility experiment: 3 independent copies for each feasible type at severity 0.2/0.5/0.8, initially one target per dataset (Eye2Sky T then DHI). Do not interpret insufficient candidates as failed model predictions. Full experiments require coverage across multiple systems and defect types. No overlapping synthetic defects in the first pilot. |
| Native flatline/stuck | Never label a plateau as a fault solely by values. Reject synthetic flat-line placement if one identical-value run occupies at least 80% of its support; this is a conservative *placement* rule, not a classifier or validated scientific threshold. Movement and other taxonomy checks still apply. |
| 70/15/15; batch repeated runs | Accepted as target by indivisible group, not exact by number of readings. OP014 and OP031 each have two runs, grouping uses mixture + operating point. Every dataset has train/validation/test candidates in the separate regenerated list. |
| 300 windows, no overlap, untouched test | Enabled for prepared injections (300/stride 300; final partial window retained and explicitly shorter). Test and validation examples require externally supplied training references, not fit on their own clean evaluation copy. Pilot references must declare source_group and split=train and pass allocation and applicable timestamp-range checks; provenance still requires verification. |

## 4. Pilot allocation, not a full benchmark

| Dataset | Group type | Train | Validation | Test |
|---|---|---:|---:|---:|
| Batch | operating point | 22 | 5 | 4 |
| Eye2Sky | 14-day blocks (original day buffers retained) | 18 | 4 | 4 |
| Intel | days shared across nodes | 4 | 1 | 1 |
| SensorScope | days with actual prepared records, shared across nodes | 16 | 3 | 3 |
| Utrecht | whole systems | 30 | 6 | 6 |

Pilot split counts are by group, not readings. Files: `exclusions_and_splits/pilot_splits.csv`, `data_for_injection/pilot_segments_long.csv`, `pilot_segments_short.csv`, `pilot_segments_summary.csv`. All five contain synthetic candidates in every partition, but individual defect/target combinations can be infeasible. Original dev/test lists and source data were not modified. Pilot selection reuses existing prepared values and eligibility rules; rebuilding from raw with revised checker, resolving event/provenance masks and fitting thresholds/companions on training alone remain necessary before the full benchmark. This review does not establish final dataset-specific gap thresholds, final long coverage ceiling, or the physical status of unknown measurements.

Reproduce pilot lists, without overwriting old snapshots:

```powershell
python dataset_preparation/scripts/plan_pilot_splits.py
foreach ($d in @("eye","bat","int","ssc","utr")) { python dataset_preparation/scripts/make_segments.py $d --pilot }
python dataset_preparation/scripts/make_segments.py join --pilot
python defect_injection/examples/inject_prepared_segment.py eye2sky drift --pilot --target-channel T --severity .5
```

A held-out run requires `--training-reference` with training-only provenance; the previous dev mode is a diagnostic and is not a benchmark. See the encoder/adapter documentation for reference input. No commits or pushes were performed as part of this review.
