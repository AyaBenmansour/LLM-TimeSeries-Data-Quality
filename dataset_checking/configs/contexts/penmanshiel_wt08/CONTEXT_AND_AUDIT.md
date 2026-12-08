# Penmanshiel WT08 — contextual research and screening audit

## 1. Provenance and whether this dataset is truly clean

**Exact record (dataset-specific):** https://doi.org/10.5281/zenodo.23797057

**Upstream open SCADA collection (site-specific):** https://doi.org/10.5281/zenodo.16807304

**Associated benchmark:** https://github.com/awindmann/SensorFault-Bench and https://arxiv.org/abs/2605.10822

The derived file contains 25,867 hourly observations on turbine WT08, 65 numerical channels, from 2016-08-18 15:00 through 2019-08-01 09:00. The underlying farm has 14 Senvion MM82 turbines, with original 10-minute SCADA and event records available in the upstream release (not inspected here). The turbine family is rated at about 2,050 kW, but a generic rated power should not be applied as an absolute sensor limit on instantaneous or aggregated readouts.

The supplied `README.md` and `croissant.json` explain an essential provenance caveat: this is **not raw, untouched SCADA**. The publishers removed some leakage-prone channels, chose a target-continuous segment, forward-filled shorter gaps in retained channels, and aggregated complete hours from six 10-minute values. They did not backward-fill. Exact source records of individual forward-filled points are absent from the delivered CSV. The record's stated purpose is robustness evaluation for *forecasting*, not independently certifying sensor measurements as defect-free.

**Confirmed:** Uploaded CSV and Parquet byte hashes match the provided checksum manifest, and the CSV has 25,867 hourly rows and 65 numeric channels with no present nulls or timestamp duplicates. The Parquet's logical table was not independently parsed in this environment; its checksum is authoritative for matching the published canonical file.

## 2. What context supports reasoning about the data

- **Wind and weather:** Measured wind speed and two wind-speed sensors, wind direction, nacelle yaw position, hourly extrema and deviations. Two nearby anemometers may differ for physical or site-specific reasons; no documented installation or calibration tolerance was found. Wind direction/yaw are circular, so raw arithmetic extrema may mislead when crossing 0°.
- **Mechanical operation:** Rotor and generator rotational speed are coupled when producing power. On rows with rotor >=8 RPM and generator >800 RPM, the *observed* median generator/rotor ratio is approximately **105.31**. This is a descriptive relation inferred from data, not a manufacturer-certified gearbox ratio. During standstill it does not apply.
- **Electrical power:** Power, reactive power, signed power factor, grid frequency, voltage and currents depend on turbine operating state. Negative low-level active power may represent auxiliary consumption; near-zero power at high wind may represent curtailment, shutdown or disconnection. None of those explanations is proven without event logs.
- **Thermal/lubrication system:** Bearings, stator, hub, motor, gearbox and converter temperatures relate to mechanical loading and ambient conditions with unknown lags. Gear-oil pressure fields contain a major unresolved common shift; avoid using them as universal fixed-scale targets.
- **Measurement preprocessing:** Averaged hourly statistics may obscure minute-scale spikes and naturally vary with the aggregation process. A derived channel called `Long Term Wind` stays constant for many hours; its semantics must not be conflated with an instantaneous wind sensor.

### External references and applicability

| Source | What it supports | Does not prove |
|---|---|---|
| Derived-record README and Croissant metadata, https://doi.org/10.5281/zenodo.23797057 | Exact inputs, columns, processing, use restrictions | Individual point-by-point cleanliness |
| Original site archive, https://doi.org/10.5281/zenodo.16807304 | 14 Senvion MM82 turbines, 10-minute SCADA and event logs | Specific event labels in this subset without aligning logs |
| SensorFault-Bench code and paper, https://github.com/awindmann/SensorFault-Bench ; https://arxiv.org/abs/2605.10822 | Forecasting robustness use and synthetic fault scenarios | Ground-truth naturally occurring quality defects in this WT08 series |
| General Senvion MM82 spec, https://www.thewindpower.net/scripts/fpdf181/turbine.php?id=464 | Model rated-power class | This individual turbine's measured limits, sensor age or calibration |

## 3. Screened findings in supplied hourly CSV

All screening parameters and outputs are saved. Counts below are from the **uploaded file**, not borrowed from the publisher's summary.

| Check | Observation | Decision |
|---|---|---|
| File integrity | Both SHA-256 manifest checks match | Verified provenance |
| Structural continuity | 25,867 rows, 65 numeric channels, one-hour step, no NaN, no time duplicates or missing rows | Structurally continuous, not certified clean |
| Exact total-row repetition | 13 repeated-row runs, 57 repeated transitions, 70 observations within these runs | Provisional hold and review; possibly a recording/reuse artifact |
| Partial multi-channel staleness | 19-hour window, **2019-07-11 20:00 to 2019-07-12 14:00** | Provisional hold; may reflect preprocessing forward-fill |
| Shared scale/definition shift | On **2018-04-05 14:00–15:00**, grid voltage ~700→405 V and both gear-oil pressure columns move from single digits to hundreds | Provisional hold for transition; do **not** relabel every later value as a spontaneous defect |
| Negative generator speed | 5 negative observations, 2 of them below −11,000 RPM | Review source mapping and conversion; likely impossible as ordinary turbine speed, not yet confirmed label |
| Wind sensor discrepancy | 32 observations differ by more than 2 m/s | Review only; preliminary threshold not manufacturer-approved |
| Power near zero in stronger wind | 96 observations with power <10 kW and wind >8 m/s | Process-event candidates; not automatically data defects |
| Min/mean/max: wind sensor 1 | 334 rows violate naive linear ordering | Review upstream aggregation/mapping; no auto cut |
| Min/mean/max: angular variables | Wind direction 1,896 rows; nacelle yaw 599 rows violate naive linear ordering | Circular-data issue; cannot directly classify as corruption |
| Min/mean/max: signed power factor | 12,384 rows violate naive linear ordering | Sign/field-semantic mismatch suspected; do not mass-delete |

The April shift is visually apparent. At **2018-04-05 13:00**, grid voltage is ~698.9 V, gear-oil inlet pressure ~1.29 bar and gear-oil pump pressure ~4.06 bar. By **15:00**, the reported values are ~406.3 V, ~194.9 bar and ~525.2 bar. The voltage ratio (~700/405) is close to √3 and could mean a phase-versus-line reporting convention changed. The pressure scale leap is inconsistent with a simple turbine load change. These are **hypotheses**, not established causes. Verify against the upstream 10-minute data, measurement mapping and event records.

Some exact repeated total rows happen during zero/near-zero rotor operation. Zero power is not proof of a sensor fault, but **65 different channels simultaneously staying numerically identical for hours** deserves audit for data reuse. The source's documented forward-fill processing is a plausible explanation, not independently established for each block.

## 4. Qualification and injection applicability

The structurally continuous series is **one 25,867-hour candidate**. A deliberately *provisional* conservative mask excludes 93 rows in exact total-row repeats, the 19-hour multi-channel staleness candidate and four hours surrounding the April reporting transition, leaving **25,774 observations in 16 candidate segments**. These are **not** certified reference segments. The mask does not exclude all unresolved min/max inconsistencies or ambiguous turbine events; manual adjudication is required before freezing the injection reference.

**Suggested injection target policy**:

- **Good initial targets, subject to reviewed windows:** rotor and generator speeds during running state; wind speed sensors; active power; selected temperatures.
- **Conditional targets:** grid voltage only within a stable pre- or post-April-2018 reporting regime; wind-direction/yaw with circular-aware checks; gear-oil pressure only once unit/scale semantics are resolved; signed power factor only after raw source semantics are verified.
- **Strong for:** bias, drift, scaling, missing values, timestamp changes, long flat-line, longer bursts. A one-hour sample cannot capture sub-hour single-sample glitches from the original 10-minute series.
- **Contextual negative controls:** valid turbine shutdowns, curtailments, low wind and high-wind shutdowns can be part of a false-positive study **only if supported by independent event logs**.
- **Multivariate:** retain timestamp alignment and only approve windows where every intended sensor channel is qualified. Do not run a global 65-channel cut based on a single poorly understood field.

## 5. The most valuable external evidence to add

Ask for **WT08-specific event logs around 2018-04-05** (change of reporting conventions), **2019-07-11 to July 12** (partial staleness), and the full-row repeat dates. Ideally obtain the corresponding **10-minute WT08** rows from the upstream original release to check whether the data were already repeated or were created by forward-fill/aggregation. Also obtain WT08 channel mappings identifying signed power factor, directional extrema, and gear-oil pressure units.

Do not claim that uploaded numerical anomalies were real sensor faults before this validation. Keep final source-backed context provided to an LLM free of review timestamps and benchmark labels to avoid leaking the answer.
