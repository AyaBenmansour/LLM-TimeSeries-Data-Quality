# BDG2 | Context, screening and qualification audit

**Scope:** User-supplied `meters.zip`, `metadata.csv`, and `weather.csv`, inspected as received. This is an electricity-only *provisional 15-meter pilot*, not a reproduction of any 15-building list selected outside this chat.

## Official sources and what they establish

1. [BDG2 repository](https://github.com/buds-lab/building-data-genome-project-2): 3,053 meters from 1,636 buildings, 2016–2017 hourly, with raw/cleaned meter tables, metadata and weather.
2. [Scientific Data paper](https://doi.org/10.1038/s41597-020-00712-x): collection across multiple sites, initial harmonization and normalization; electricity is hourly kWh, and weather/building metadata provide context.
3. [Meter definitions and raw/cleaned methodology](https://github.com/buds-lab/building-data-genome-project-2/wiki/Meters-data-features): raw meter tables; cleaned tables mask zero electricity readings and other suspect readings according to publisher's policy. This is NOT ground truth.
4. [Building metadata documentation](https://github.com/buds-lab/building-data-genome-project-2/wiki/Metadata-description): identifiers, uses, floor area, year built (building age, not sensor age), and site time zones.
5. [Weather documentation](https://github.com/buds-lab/building-data-genome-project-2/wiki/Weather-Description): site-level weather 2016–2017, not a meter fault/event log.

## Full archive inspection

- `meters.zip` contains raw, cleaned and Kaggle exports, including eight meter-type tables each for raw/cleaned; the Kaggle table is a separate competition format.
- The electricity raw and cleaned tables each have **17,544 hourly timestamp rows and 1,578 meter columns**.
- Uploaded `metadata.csv`: **1,636 buildings**, and `weather.csv`: **331,166 site/weather records** spanning 19 sites.
- Timestamp headers cover 2016-01-01 through 2017-12-31. No duplicate shared electricity timestamps or missing hour positions in the shared time index.
- Across ALL 1,578 uploaded electricity meters: **1,312,095 raw missing cells**, **1,159,758 raw zero cells**, and **2,471,853 missing cleaned cells**. The cleaned file masks exactly the observed raw zero cells in this export. Its nonmissing values agree with raw to 1e-9; the publisher-cleaning process should **not** be treated as an independent annotation of genuine defects.
- This is the publisher's *raw* export, already harmonized/converted relative to the original site logs. Raw does not mean unprocessed at original acquisition.

## How the 15-meter pilot was selected

The earlier agreed 15-meter list has not been supplied as IDs; hence the selections here are **provisional, reproducible, and subject to your approval**.

Deterministic eligibility thresholds: >=99.5% observed readings; <=0.1% zero readings; longest exact repeated-value run <25 hours; >=100 unique observed values; metadata join available. Eligible electricity meters: **461 of 1,578** across **8 of 19 sites**. Select up to two meters per eligible site, preferring diversity of building usage; the result is exactly 15. `code/select_bdg2_meters.py` reproduces these choices.

Important limitation: choosing high-coverage meters introduces *selection bias*; the pilot is suitable for constructing a qualified injection reference, but not for estimating prevalence of defects across all BDG2.

### Selected meters

| meter_id                  | site_id   | primary_use         | sub_use                 |
|:--------------------------|:----------|:--------------------|:------------------------|
| Bear_education_Bob        | Bear      | Education           | Education               |
| Bear_public_Rayna         | Bear      | Public services     | Public services         |
| Fox_education_Andre       | Fox       | Education           | College Laboratory      |
| Fox_lodging_Helen         | Fox       | Lodging/residential | Dormitory               |
| Hog_public_Octavia        | Hog       | Public services     | Library                 |
| Hog_services_Adrianna     | Hog       | Services            | Maintenance Repair Shop |
| Moose_education_Rene      | Moose     | Education           | College Classroom       |
| Moose_education_Ricardo   | Moose     | Education           | College Classroom       |
| Peacock_education_Yolanda | Peacock   | Education           | College Laboratory      |
| Peacock_lodging_Lou       | Peacock   | Lodging/residential | Dormitory               |
| Rat_education_Theo        | Rat       | Education           | K-12 School             |
| Rat_office_Colby          | Rat       | Office              | Office                  |
| Robin_lodging_Janie       | Robin     | Lodging/residential | Dormitory               |
| Wolf_education_Laurinda   | Wolf      | Education           | College Classroom       |
| Wolf_public_Norma         | Wolf      | Public services     | Library                 |

## Results for these 15 meters

- Total meter cells: **263,160**
- Original missing measurements: **57**, separated into **28 contiguous intervals**.
- Original zero measurements: **2**, both in `Peacock_lodging_Lou`. They are review candidates, not confirmed defects.
- Exact constant-value runs of >=12 hours: **12 intervals / 169 observations**. All occur in `Moose_education_Rene`, frequently over weekends; this could be a stale-value artifact or valid building/meter behaviour. Cause unknown.
- Robust local deviations (window=49 hourly points; multiplier=12): **924 observations in 233 intervals**. Deliberately **review-only**; energy demand changes and schedules can create false spike flags.
- Numeric negative values in the selected meters: **0**.
- **Structural-only candidate observations:** **263,103/263,160** (99.978%). This merely excludes existing NaNs.
- **Additional conservative provisional holds:** **171** observations: 2 zeros and 169 repeated exact values. This leaves **262,932/263,160** (99.913%) as potential reference, *not verified clean*.
- Structural and conservative segments: see `outputs/candidate_segments.csv`. The minimum length for export is 24 hourly readings, and short windows are reported rather than silently mixed with the rest.
- Exclusions and long-period flags affect each building meter separately. **DO NOT build a fake multivariate system from 15 independent buildings.** Weather for the same site may be included as context if timestamps can be aligned.

## What contextual verification can and cannot conclude

**Source-backed:** meter type (electricity), site pseudonym, building use/subuse, floor area, declared site timezone, hourly kWh, and site-level outdoor conditions.

**Not source-backed / not available:** occupancy schedules for each building, timestamped outages/maintenance, actual electrical meter model, calibration, sensor age, and contemporaneous fault labels.

Therefore:
- A sudden electricity peak is **not automatically a sensor spike**. Check usage, day/hour, weather, repetition and documented events when available.
- A constant meter is **not automatically stuck**. A 12h repeat may reflect limited resolution, weekend inactivity or cached values; none is proven.
- A 0 reading is **not automatically missing**. Preserve raw and place under context review.
- Weather anomalies, correlations or changes do **not** prove meter defects. Weather timestamps are site-local but their precise DST treatment must be validated if needed.
- Site context should be frozen before LLM evaluation; `llm_static_context_NO_LABELS.yaml` excludes the flagged locations.

**No timestamp-specific process anomalies, documented maintenance events, or proven real-defect labels have been confirmed** from the uploaded documents. `context/documented_events.csv` therefore has a header but no invented rows.

## Code and reproducibility

- `code/select_bdg2_meters.py` selects the 15 meters using frozen thresholds.
- `code/bdg2_screen.py` flags missingness, zero readings, long exact repeats and statistical local deviations, reports per-meter segments, and compares publisher raw/cleaned without equating masking to defect labels.
- `code/test_bdg2_screen.py` contains nine deterministic regression tests.
- Original data are not redistributed in this package; use your own `meters.zip`, `metadata.csv`, `weather.csv`.
- Each flag contains its start/end and an *unverified* decision, not a ground truth label.
- A full harmonized checker across all nine datasets remains a separate future integration step.

## Priority decisions before freezing segments

1. **Confirm or replace the 15 IDs** if the collaborator already selected a different 15-meter subset.
2. Review the long constant episodes in `Moose_education_Rene`, and the two zeros in `Peacock_lodging_Lou`.
3. Sample local deviation flags across weekday/weekend and weather regimes, but **do not label all as defects**.
4. Decide whether any buildings have independently documented event data. If not, reserve BDG2 primarily for controlled injection and context-dependent *hypotheses* rather than natural-anomaly ground truth.
5. Freeze the selected meters, screening configuration, and eligible segments only after review.
