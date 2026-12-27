# MetroPT-3 | source-backed contextual research & full-data screening audit

## 1. Dataset identity and provenance

**Dataset**: MetroPT-3 (UCI ID 791; DOI <https://doi.org/10.24432/C5VW3R>). 2020 observations from a metro-train Air Production Unit compressor. Recorded data have 15 sensor channels (7 analogue + 8 digital). Official original PDF and actual CSV are included in the UCI ZIP.

- Official record (primary): <https://archive.ics.uci.edu/dataset/791/metropt+3+dataset>.
- Embedded first-party source: `Data Description_Metro.pdf` in uploaded ZIP.
- Introductory 2021 paper: <https://doi.org/10.1109/DSAA53316.2021.9564181>.
- Related publication (caution - partly describes a *different later 2022 acquisition*): <https://doi.org/10.1038/s41597-022-01877-3>.
- UCI reuse license: CC BY 4.0.
- No exact manufacturer, hardware age, calibration history, train identifier, timezone or confirmed sensor-maintenance logs are supplied. Don't invent them.

### Important discrepancies in the publisher's documentation

The accompanying PDF states **15,169,480 points at 1 Hz** in one passage; UCI's current record and the actual uploaded CSV state **1,516,948 points** and show samples mostly every **9-13 seconds**. We use the observed file cadence as the screening reference. The original CSV `Unnamed: 0` column increments by 10 on every row, consistent with extraction from a denser index; that column is **not** a timestamp or evidence of missing rows.

The embedded PDF repeats report ID **#1** for two distinct failures; its second event refers to maintenance on **30Apr** even though that air leak occurs **29-30 May**. We preserve the four chronological events with our own stable IDs and do not assert that inconsistent maintenance date.

## 2. Why the context matters for our defect-versus-anomaly question

| Channel | Original meaning | Why a naive detector can be wrong |
|---|---|---|
| TP2 (bar) | Pressure at compressor | Near-zero, slightly negative offsets can occur during nonloaded modes; do not reject negative values automatically. |
| TP3 (bar) | Pneumatic panel pressure | May move during loading, unloading and air leaks. Compare with Reservoirs. |
| H1 (bar) | Cyclonic separator/filter-discharge-associated pressure | Switching the discharge is an operating event, not automatically a measurement spike. |
| DV_pressure (bar) | Differential pressure of dryer towers during discharge | Near zero in loaded mode; other states can show higher values legitimately. |
| Reservoirs (bar) | Downstream reservoir pressure | Should generally track TP3; differences can be normal during transients. |
| Oil_temperature (degC) | Compressor oil temperature | Thermal lag and changing motor duty cycle matter; no validated installation-specific thermal limit. |
| Motor_current (A) | One motor phase current | Approximate nominal modes published: ~0 off, ~4 unloaded, ~7 loaded, ~9 starting; do not treat mode transitions as spikes. |
| COMP | Intake valve electrical signal | **1 means no air intake (off or offloaded)**; NOT equivalent to `compressor_on=1`. |
| DV_eletric | Outlet valve control | 1 corresponds to loaded operation; may lag other state channels. Name includes source's spelling. |
| Towers | Active air-drying tower selector | A change is often expected during alternating drying cycles. |
| MPG | Compressor loading-control signal | Associated with nominal 8.2 bar control threshold; actual switch dynamics unverified. |
| LPS | Low-pressure switch | Associated with nominal 7 bar detection threshold, with unspecified sampling delays/hysteresis. |
| Pressure_switch | Dryer-tower discharge switch | Changes can reflect expected cycles. |
| Oil_level | Low-oil switch | Source describes active below expected level; exact wiring/polarity should be independently established. |
| Caudal_impulses | Flow-pulse signal | Binary in released CSV; cannot be treated as a monotonic integer counter. |

All definitions above are grounded in the official UCI metadata and embedded original PDF. Mechanistic interpretations are *supporting context*, not confirmed samplewise labels.

## 3. Verified full-data screening results

| Property | Observed |
|---|---:|
| Records | **1,516,948** |
| Period | **2020-02-01 00:00:00** to **2020-09-01 03:59:50** |
| Nonfinite or missing sensor readings | **0** |
| Invalid / duplicated timestamps | **0** |
| Median timestamp step | **10 seconds** |
| Fraction of intervals between 9 and 13 seconds | **99.976%** |
| Timestamp interruptions > 60 seconds | **331** |
| Timestamp interruptions > 1 hour | **160** |
| Sum of raw elapsed time across >60-second interruptions | **909.52 hours** (NOT necessarily missing sensor observations) |
| Same 7 analogue readings, continuously, for >= 1 hour | **8 intervals** |
| Approximate combined duration of these eight intervals | **168.97 hours** |
| Rows temporarily held within the eight analogue-freeze intervals | **50,425** |
| Disagreement between TP3 and Reservoirs > exploratory 0.05 bar | **7 points**, report-only |
| Median absolute difference of TP3 and Reservoirs | **0.002 bar** |
| Motor current median when COMP=1 | **0.0425 A** |
| Motor current median when COMP=0 | **5.8275 A** |

There is **no evidence of non-binary readings** in the eight digital channels.

### The eight long analogue-freeze candidates

The 7 **analogue channels** (TP2, TP3, H1, DV_pressure, Reservoirs, Oil_temperature, Motor_current) remain **bitwise/numerically identical** during all eight intervals. Digital channels *do* change during those same intervals, so a whole-record freeze detector would miss them. Such extensive seven-channel plateaus are highly suspicious for stale analogue acquisition, yet the source does not independently confirm the hardware/logging cause. Keep them as **candidate recording defects**; do not label them confirmed sensor failure without further evidence. Exact times in `outputs/analog_freeze_candidates.csv`.

The longest holds from **June 22, 2020 15:06** to **June 25, 2020 05:08** (~62 hours); this is an obvious candidate for inspection, not an acceptable default injection baseline.

### Time gaps and their meaning

The `331` jumps longer than 60 seconds must break time-continuous reference windows. However, they do *not* necessarily establish **missing measurement defects**: operational downtime, connectivity, logging policy and extraction could contribute. Store each gap and its reason for investigation without automatically generating ground-truth missing-value labels.

### Voltage/current and mode interpretation

For `COMP=1`, median motor current is **0.0425 A**, while for `COMP=0` it is **5.8275 A**. This empirically supports the official explanation that `COMP=1` indicates no intake/off or offloaded operation, not simply running. A naive algorithm that reads `COMP=1` as compressor ON will misclassify operating events.

### TP3/Reservoirs relation

These two pressures are very close in the vast majority of records (median absolute difference 0.002 bar). An exploratory difference greater than 0.05 bar occurs only seven times in the uploaded data. This 0.05 bar threshold is **NOT** a manufacturer limit and the records are *review-only*, especially near compressor transients.

## 4. Documented process anomalies versus measurement defects

The official company report records four high-stress **air-leak events**:

| Stable ID | Start (source-local, zone unspecified) | End | Approximate recorded observations |
|---|---|---|---:|
| leak_1 | 2020-04-18 00:00 | 2020-04-18 23:59 | 8,657 |
| leak_2 | 2020-05-29 23:30 | 2020-05-30 06:00 | 2,360 |
| leak_3 | 2020-06-05 10:00 | 2020-06-07 14:30 | 17,315 |
| leak_4 | 2020-07-15 14:30 | 2020-07-15 19:00 | 1,622 |

These are **process-failure intervals**, not ground truth that any individual sensor is corrupt. Whether pressure changes reflect real leaking air, sensor error, or both, cannot be inferred solely from the report. If an LLM is tested for distinguishing process anomalies from injected defects, **hide these timestamps/labels from its prompts**. Keep them for scoring and human contextual adjudication.

## 5. Three reference selections and what they really mean

| Selection | Eligible rows | Segment count | Role |
|---|---:|---:|---|
| Structural-only | **1,516,948** | **332** | Valid numerical readings and unique timestamps, split at 60-second gaps; **not screened for stale analogue channels** |
| Provisional analogue-freeze hold-out | **1,466,523** | **332** | Temporarily excludes eight highly suspicious recording artifacts; future contextual approval necessary |
| Default *candidate* reference excluding documented leak controls | **1,436,660** | **331** | Further reserves four published process-event windows for separate anomaly false-alarm tests |

No global seven-day minimum segment length is imposed. Short windows may be useful for spikes or glitches; family-specific minimum durations must be specified at injection time. The count of segments remains close to 332 because many excluded regions occur alongside existing recording gaps. The published process events are reserved, **not cut because they are data-quality defects**.

## 6. Implementation decisions for the unified checker

- Parse numeric channels and timestamps without modifying the original data.
- Treat `10 s` as *nominal*, permit observed 9-13 s timestamp jitter, split on configurable gaps >60 s.
- Never concatenate records across gaps or across held-out events.
- Use context about COMP, DV_eletric, Towers, Motor_current and pressures to review candidates; do not impose strict physical inequalities without calibrated tolerances and response delay.
- Detect all-seven-analogue staleness, not just all-15-column duplicates.
- Never call process failures sensor-quality ground truth; store `process_events.csv` separately from candidate real defects.
- Preserve both reviewer/context-rich metadata and a label-free LLM-facing static context file.
- Re-run after manual source review before freezing eligible windows; report per-channel and synchronized multivariate eligibility.
- Avoid fitting robust statistical thresholds on the entire time series when it includes future or held-out failure periods. Freeze estimators/thresholds from a fixed training-reference partition if those detectors are added later.

## 7. Confidence and remaining limitations

**High confidence**: file size, observed timestamps, missingness, 8 analogue plateaus, digital changes, 4 reported leak windows, and source-stated channel roles. **Provisional**: the cause of analogue plateaus, whether recording gaps mean missing measurements, and pressure disagreement interpretations. **Unknown**: actual sensor calibration, individual sensor age, validated maintenance history of this exact 2020 APU, full access to physical ground truth, and timezone conventions.

**Decision:** retain MetroPT-3 as a valuable real-world controlled injection reference *after* reviewing the analogue freezes, and as a separate process-anomaly false-alarm control using its reported air leaks. Do not certify the remainder as absolutely defect-free.
